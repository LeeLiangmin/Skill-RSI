#!/usr/bin/env python3
"""Unit tests for shared deterministic grader primitives (Spec AC-5.1)."""

from __future__ import annotations

import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from graders import (  # noqa: E402
    extract_activated_skills,
    extract_bash_commands,
    find_mcp_calls,
    has_premature_cargo_exec,
    snapshot_workspace_artifacts,
    strip_rust_comments_and_tests,
    write_harbor_rewards,
)
from export_review_pack import (  # noqa: E402
    build_scorecard,
    export_task_artifact_comparisons,
    render_scorecard_lines,
)
from judge_artifacts import (  # noqa: E402
    judge_holdout_pair,
    parse_judge_json,
    reconcile_pairwise_orders,
)
from evolve_gepa import (  # noqa: E402
    CandidateNode,
    compute_pareto_frontier,
    find_complementary_merge_pair,
    run_gepa_evolution,
    select_minibatch,
)
from harness_core.agents import resolve_harbor_agent_invocation  # noqa: E402
from harness_core.config import TargetSpec, load_pack_config  # noqa: E402
from harness_core.pack_scaffold import init_pack_workspace, init_skill_scaffold  # noqa: E402
from harness_core.workflow import (  # noqa: E402
    deliver_release_patch,
    infer_skill_status,
    lock_skill_dataset,
    record_decision,
    render_dev_diagnosis,
    rotate_holdout_to_dev,
    verify_holdout_lock,
)
from summarize_run import analyze_trial_tool_efficiency, summarize_job  # noqa: E402


class GraderPrimitivesTest(unittest.TestCase):
    def test_strip_rust_comments_and_tests_avoids_doctest_false_positive(self) -> None:
        rust_src = '''\
/// Example:
/// ```
/// let v = Some(1).unwrap();
/// ```
pub fn parse_id(input: &str) -> Result<u32, String> {
    /* hidden .unwrap() in block comment */
    input.trim().parse::<u32>().map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ok() {
        assert_eq!(parse_id("7").unwrap(), 7);
    }
}
'''
        cleaned = strip_rust_comments_and_tests(rust_src)
        self.assertNotIn(".unwrap()", cleaned)
        self.assertIn("pub fn parse_id", cleaned)

        violating_src = rust_src.replace(
            "input.trim().parse::<u32>().map_err(|e| e.to_string())",
            "Ok(input.trim().parse::<u32>().unwrap())",
        )
        self.assertIn(".unwrap()", strip_rust_comments_and_tests(violating_src))

    def test_premature_cargo_exec_avoids_filename_false_positive(self) -> None:
        safe_cmds = [
            "ls -la .cargo clippy.toml",
            "cargo clippy --help",
            "cargo test -h",
            "rustc -V && cargo -V",
        ]
        self.assertFalse(has_premature_cargo_exec(safe_cmds, {"clippy", "test"}))

        bad_cmds = [
            "ls -la && RUSTFLAGS='-D warnings' cargo +stable clippy --all-targets",
        ]
        self.assertTrue(has_premature_cargo_exec(bad_cmds, {"clippy", "test"}))

    def test_trajectory_skill_and_mcp_extraction(self) -> None:
        sample_traj = [
            {
                "steps": [
                    {
                        "tool_calls": [
                            {"function_name": "skill", "arguments": '{"name": "rust-coding"}'},
                            {"name": "bash", "arguments": {"command": "cargo -V"}},
                            {
                                "name": "mcp__rust_diagnostics",
                                "arguments": {"mode": "clippy", "clippyTarget": "all-targets"},
                            },
                            {
                                "name": "read",
                                "arguments": {"filePath": "/opt/pilot-skills/rust-tree/SKILL.md"},
                            },
                        ]
                    }
                ]
            }
        ]
        self.assertEqual(extract_activated_skills(sample_traj), {"rust-coding", "rust-tree"})
        self.assertEqual(extract_bash_commands(sample_traj), ["cargo -V"])
        mcp = find_mcp_calls(sample_traj, "rust_diagnostics")
        self.assertEqual(len(mcp), 1)
        self.assertEqual(mcp[0]["clippyTarget"], "all-targets")

    def test_write_harbor_rewards_flat_schema_and_workspace_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            (ws / "src").mkdir(parents=True)
            (ws / "target" / "debug").mkdir(parents=True)
            (ws / "src" / "lib.rs").write_text("pub fn add(a: i32, b: i32) -> i32 { a + b }\n", encoding="utf-8")
            (ws / "report.md").write_text("# Report\n", encoding="utf-8")
            (ws / "Cargo.lock").write_text("# lock\n", encoding="utf-8")
            (ws / "target" / "debug" / "bin").write_bytes(b"\x00\x01\x02")

            rj = root / "verifier" / "reward.json"
            rt = root / "verifier" / "reward.txt"
            payload = write_harbor_rewards(
                {"contract_a": True, "skill_activated": False},
                reward_json_path=rj,
                reward_txt_path=rt,
                non_gating_keys={"skill_activated"},
                workspace_dir=ws,
            )
            self.assertEqual(payload["overall"], 1.0)
            self.assertEqual(payload["reward"], 1.0)
            self.assertEqual(json.loads(rj.read_text(encoding="utf-8"))["skill_activated"], 0.0)

            snap = root / "verifier" / "workspace_snapshot"
            self.assertTrue((snap / "src" / "lib.rs").is_file())
            self.assertTrue((snap / "report.md").is_file())
            self.assertFalse((snap / "Cargo.lock").exists())
            self.assertFalse((snap / "target").exists())
            copied = snapshot_workspace_artifacts(ws, root / "explicit_snap")
            self.assertEqual(copied, ["report.md", "src/lib.rs"])

    def test_summarize_and_export_artifact_comparison_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            suite_dir = root / "suite"
            init_ws = suite_dir / "task-01" / "environment" / "workspace" / "src"
            init_ws.mkdir(parents=True)
            (init_ws / "lib.rs").write_text("pub fn calc(x: i32) -> i32 {\n    x\n}\n", encoding="utf-8")

            prices = {"input_per_mtok": 0.30, "cached_input_per_mtok": 0.006, "output_per_mtok": 1.20}

            for arm_name, new_body, reply_msg in (
                ("orig_job", "pub fn calc(x: i32) -> i32 {\n    x + 1\n}\n", "已完成原版修订。"),
                ("rel_job", "/// Adds one.\npub fn calc(x: i32) -> i32 {\n    x + 1\n}\n", "已完成冻结版修订并补充文档。"),
            ):
                tdir = root / arm_name / "task-01__trial1"
                (tdir / "agent").mkdir(parents=True)
                (tdir / "verifier" / "workspace_snapshot" / "src").mkdir(parents=True)
                (tdir / "verifier" / "workspace_snapshot" / "src" / "lib.rs").write_text(new_body, encoding="utf-8")
                (tdir / "agent" / "trajectory.json").write_text(
                    json.dumps(
                        {
                            "steps": [
                                {"source": "agent", "message": reply_msg, "tool_calls": [{"name": "skill", "arguments": {"name": "rust-docs"}}]}
                            ],
                            "final_metrics": {"total_prompt_tokens": 1000, "total_cached_tokens": 500, "total_completion_tokens": 200},
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
                (tdir / "result.json").write_text(
                    json.dumps(
                        {
                            "task_name": "task-01",
                            "started_at": "2026-12-01T00:00:00Z",
                            "finished_at": "2026-12-01T00:00:10Z",
                            "verifier_result": {"rewards": {"reward": 1.0, "overall": 1.0, "code_ok": 1.0}},
                        }
                    ),
                    encoding="utf-8",
                )

            sum_orig = summarize_job(root / "orig_job", prices, target_skill="rust-docs", suite_dir=suite_dir)
            sum_rel = summarize_job(root / "rel_job", prices, target_skill="rust-docs", suite_dir=suite_dir)
            (root / "orig_job" / "summary.json").write_text(json.dumps(sum_orig), encoding="utf-8")
            (root / "rel_job" / "summary.json").write_text(json.dumps(sum_rel), encoding="utf-8")

            self.assertEqual(sum_rel["tasks"]["task-01"]["trials"][0]["changed_files"], ["src/lib.rs"])

            out_export = root / "export_pack"
            links = export_task_artifact_comparisons(
                out_dir=out_export,
                skill="rust-docs",
                version="v1",
                ex_b=sum_orig,
                ex_c=sum_rel,
                orig_summary_path=root / "orig_job" / "summary.json",
                rel_summary_path=root / "rel_job" / "summary.json",
            )
            self.assertEqual(links["task-01"], "artifacts/task-01.md")
            md_content = (out_export / "artifacts" / "task-01.md").read_text(encoding="utf-8")
            self.assertIn("已完成原版修订。", md_content)
            self.assertIn("已完成冻结版修订并补充文档。", md_content)
            self.assertIn("+/// Adds one.", md_content)
            self.assertTrue((out_export / "artifacts" / "raw" / "task-01" / "release" / "attempt-1" / "src" / "lib.rs").is_file())

    def test_tool_efficiency_recognizes_opencode_mcp_and_waste_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp) / "trial_1"
            (tdir / "agent").mkdir(parents=True)
            (tdir / "agent" / "trajectory.json").write_text(
                json.dumps(
                    {
                        "steps": [
                            {
                                "source": "agent",
                                "tool_calls": [
                                    {"name": "skill", "arguments": {"name": "rust-docs"}},
                                    {"name": "todowrite", "arguments": {"todos": []}},
                                    {
                                        "name": "rust-diagnostics_rust_diagnostics",
                                        "arguments": {"mode": "clippy"},
                                    },
                                    {
                                        "name": "mcp__rust_diagnostics",
                                        "arguments": {"mode": "check"},
                                    },
                                    {"name": "bash", "arguments": {"command": "cargo clippy --help"}},
                                    {"name": "bash", "arguments": {"command": "find / -name Cargo.toml"}},
                                    {"name": "bash", "arguments": {"command": "cargo install cargo-nextest"}},
                                    {"name": "read", "arguments": {"filePath": "/workspace/src/lib.rs"}},
                                    {"name": "read", "arguments": {"filePath": "/workspace/src/lib.rs"}},
                                    {"name": "glob", "arguments": {"path": "/", "pattern": "*.rs"}},
                                ],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            eff = analyze_trial_tool_efficiency(tdir)
            assert eff is not None
            # Neutral: todowrite (1)
            # Productive: skill, rust-diagnostics_rust_diagnostics, mcp__rust_diagnostics, first read (4)
            # Wasted: --help, find /, cargo install, duplicate read, glob at / (5)
            self.assertEqual(eff["neutral_calls"], 1)
            self.assertEqual(eff["productive_calls"], 4)
            self.assertEqual(eff["wasted_calls"], 5)
            self.assertEqual(eff["scored_calls"], 9)
            self.assertAlmostEqual(eff["rate"], round(4 / 9, 4))
            rules = [item["rule"] for item in eff["wasted_details"]]
            self.assertEqual(
                rules,
                [
                    "help_or_version",
                    "root_search",
                    "redundant_install",
                    "consecutive_duplicate",
                    "root_search",
                ],
            )

    def test_scorecard_builder_and_legacy_summary_fallback(self) -> None:
        tr_b = {
            "total_passed": 24,
            "total_trials": 30,
            "overall_pass_rate": 0.8,
            "contracts": {
                "false_negative": {"passed": 4, "total": 30, "rate": 0.1333},
                "false_positive": {"passed": 2, "total": 30, "rate": 0.0667},
            },
        }
        tr_c = {
            "total_passed": 27,
            "total_trials": 30,
            "overall_pass_rate": 0.9,
            "contracts": {
                "false_negative": {"passed": 2, "total": 30, "rate": 0.0667},
                "false_positive": {"passed": 1, "total": 30, "rate": 0.0333},
            },
        }
        ex_b = {
            "total_passed": 18,
            "total_trials": 24,
            "overall_pass_rate": 0.75,
            "avg_cost_usd": 0.004,
            "contracts": {
                "code_ok": {"passed": 20, "total": 24, "rate": 0.8333},
                "skill_activated": {"passed": 24, "total": 24, "rate": 1.0},
            },
            "tool_efficiency": {
                "productive_calls": 40,
                "wasted_calls": 10,
                "scored_calls": 50,
                "score": 80.0,
                "wasted_by_rule": {"help_or_version": 10},
                "wasted_examples": [
                    {"task": "t1", "attempt": 1, "tool": "bash", "rule": "help_or_version", "target": "cargo -h"}
                ],
            },
        }
        ex_c = {
            "total_passed": 24,
            "total_trials": 24,
            "overall_pass_rate": 1.0,
            "avg_cost_usd": 0.003,
            "contracts": {
                "code_ok": {"passed": 24, "total": 24, "rate": 1.0},
                "skill_activated": {"passed": 24, "total": 24, "rate": 1.0},
            },
            "tool_efficiency": {
                "productive_calls": 45,
                "wasted_calls": 0,
                "scored_calls": 45,
                "score": 100.0,
                "wasted_by_rule": {},
                "wasted_examples": [],
            },
        }
        sc = build_scorecard(tr_b, tr_c, ex_b, ex_c, 10000, 6000, {"elapsed_s": 100.0}, {"elapsed_s": 80.0})
        self.assertEqual(sc["trigger"]["original_score"], 80.0)
        self.assertEqual(sc["trigger"]["release_score"], 90.0)
        self.assertEqual(sc["execution"]["release_score"], 100.0)
        self.assertEqual(sc["tool_efficiency"]["delta_points"], 20.0)
        self.assertEqual(sc["cost_and_volume"]["chars_delta_pct"], -40.0)
        self.assertEqual(sc["cost_and_volume"]["avg_cost_delta_pct"], -25.0)
        md = "\n".join(render_scorecard_lines(sc, ex_b, ex_c))
        self.assertIn("工具效率分（0～100） | 80.0 | 100.0 | +20.0", md)
        self.assertIn("help_or_version", md)

        # Legacy summary without tool_efficiency degrades gracefully to N/A
        ex_b_legacy = {k: v for k, v in ex_b.items() if k != "tool_efficiency"}
        ex_c_legacy = {k: v for k, v in ex_c.items() if k != "tool_efficiency"}
        sc_legacy = build_scorecard(tr_b, tr_c, ex_b_legacy, ex_c_legacy, 10000, 6000, {"elapsed_s": 100.0}, {"elapsed_s": 80.0})
        self.assertIsNone(sc_legacy["tool_efficiency"]["original_score"])
        md_legacy = "\n".join(render_scorecard_lines(sc_legacy, ex_b_legacy, ex_c_legacy))
        self.assertIn("未采集（N/A）", md_legacy)
        self.assertIn("未运行", md_legacy)

    def test_blind_pairwise_judge_position_consistency_and_report(self) -> None:
        # Position-consistent wins & position-biased tie
        self.assertEqual(reconcile_pairwise_orders("B", "A"), ("release", True, 100.0))
        self.assertEqual(reconcile_pairwise_orders("A", "B"), ("original", True, 0.0))
        self.assertEqual(reconcile_pairwise_orders("A", "A"), ("tie", False, 50.0))
        self.assertEqual(reconcile_pairwise_orders("B", "B"), ("tie", False, 50.0))

        parsed = parse_judge_json('```json\n{"winner": "B", "criteria": {}, "reason": "文档更清晰"}\n```')
        self.assertEqual(parsed["winner"], "B")
        self.assertEqual(parsed["reason"], "文档更清晰")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            suite_dir = root / "suite"
            (suite_dir / "t1").mkdir(parents=True)
            (suite_dir / "t1" / "instruction.md").write_text("补充文档注释", encoding="utf-8")
            (suite_dir / "t2").mkdir(parents=True)
            (suite_dir / "t2" / "instruction.md").write_text("审查代码", encoding="utf-8")

            for arm, suffix in (("orig", "v0"), ("rel", "v1")):
                for tname in ("t1", "t2"):
                    mdir = root / arm / "artifacts" / tname / "attempt-1"
                    mdir.mkdir(parents=True)
                    (mdir / "meta.json").write_text(
                        json.dumps({"replies": [{"step": "main", "reply": f"{tname}-{suffix}"}], "changed_files": []}),
                        encoding="utf-8",
                    )
                (root / arm / "summary.json").write_text(
                    json.dumps({"tasks": {"t1": {"attempts": 1}, "t2": {"attempts": 1}}}),
                    encoding="utf-8",
                )

            # t1: consistent release win (fwd=B, rev=A); t2: position bias always A (fwd=A, rev=A -> tie)
            calls = iter([
                ({"winner": "B", "criteria": {}, "reason": "v1更准确"}, {"prompt_tokens": 100, "cached_tokens": 0, "completion_tokens": 20}),
                ({"winner": "A", "criteria": {}, "reason": "v1更准确"}, {"prompt_tokens": 100, "cached_tokens": 0, "completion_tokens": 20}),
                ({"winner": "A", "criteria": {}, "reason": "偏好先出现的方案"}, {"prompt_tokens": 100, "cached_tokens": 0, "completion_tokens": 20}),
                ({"winner": "A", "criteria": {}, "reason": "偏好先出现的方案"}, {"prompt_tokens": 100, "cached_tokens": 0, "completion_tokens": 20}),
            ])

            def fake_call(_base_url: str, _key: str, _model: str, _prompt: str) -> tuple[dict, dict]:
                return next(calls)

            jdoc = judge_holdout_pair(
                orig_summary_path=root / "orig" / "summary.json",
                rel_summary_path=root / "rel" / "summary.json",
                suite_dir=suite_dir,
                model="deepseek-reasoner",
                base_url="http://mock",
                api_key="mock",
                call_fn=fake_call,
            )
            self.assertEqual(jdoc["total_pairs"], 2)
            self.assertEqual(jdoc["release_wins"], 1)
            self.assertEqual(jdoc["ties"], 1)
            self.assertEqual(jdoc["original_wins"], 0)
            self.assertEqual(jdoc["position_consistent_pairs"], 1)
            self.assertEqual(jdoc["quality_score"], 75.0)
            self.assertEqual(jdoc["delta_vs_baseline"], 25.0)

            dummy_tr = {"total_passed": 10, "total_trials": 10, "overall_pass_rate": 1.0, "contracts": {}}
            dummy_ex = {"total_passed": 6, "total_trials": 6, "overall_pass_rate": 1.0, "avg_cost_usd": 0.002, "contracts": {}}
            sc = build_scorecard(dummy_tr, dummy_tr, dummy_ex, dummy_ex, 1000, 800, {"elapsed_s": 10.0}, {"elapsed_s": 9.0}, judge_doc=jdoc)
            md = "\n".join(render_scorecard_lines(sc, dummy_ex, dummy_ex, judge_doc=jdoc))
            self.assertIn("产物质量分（双盲 A/B，基准 50） | 50.0 | 75.0 | +25.0", md)
            self.assertIn("冻结胜 1 / 平 1 / 原版胜 0", md)
            self.assertIn("不一致（记平局）", md)

    def test_gepa_evolution_static_gate_minibatch_and_pareto_merge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig_dir = root / "orig"
            orig_dir.mkdir()
            orig_md = "---\nname: demo-skill\ndescription: demo\n---\n# Demo\nANCHOR_A\n" + ("冗余说明。" * 40) + "\n"
            (orig_dir / "SKILL.md").write_text(orig_md, encoding="utf-8")

            suite = root / "dev_exec"
            for t in ("t1", "t2", "t3"):
                (suite / t).mkdir(parents=True)
                (suite / t / "task.toml").write_text("name = 'x'\n", encoding="utf-8")
                (suite / t / "instruction.md").write_text(f"执行 {t}", encoding="utf-8")

            # Seed gets t1=1, t2=0, t3=0
            # Round 1: static gate reject (missing ANCHOR_A) -> 0 eval calls
            # Round 2: fixes t2 & shorter -> minibatch pass -> full dev gets t1=1, t2=1, t3=0
            # Round 3: fixes t3 & shorter -> minibatch pass -> full dev gets t1=1, t2=1, t3=1
            reflect_responses = iter([
                ({"diagnosis": "bad", "changes_summary": "dropped anchor", "skill_md": "---\nname: demo-skill\ndescription: demo\n---\nshort"}, {"prompt_tokens": 10, "completion_tokens": 10}),
                ({"diagnosis": "fix t2", "changes_summary": "add t2 rule", "skill_md": "---\nname: demo-skill\ndescription: demo\n---\nANCHOR_A\nFIX_T2\n"}, {"prompt_tokens": 10, "completion_tokens": 10}),
                ({"diagnosis": "fix t3", "changes_summary": "add t3 rule", "skill_md": "---\nname: demo-skill\ndescription: demo\n---\nANCHOR_A\nFIX_T2\nFIX_T3\n"}, {"prompt_tokens": 10, "completion_tokens": 10}),
            ])

            def fake_reflect(_url: str, _key: str, _model: str, _sys: str, _usr: str) -> tuple[dict, dict]:
                return next(reflect_responses)

            def fake_eval(
                _skill: str,
                _orig: Path,
                _suite: Path,
                cand_dir: Path | None,
                job_name: str,
                jobs_dir: Path,
                include_tasks: list[str] | None,
                _conc: int,
                **_kw: object,
            ) -> dict:
                txt = (cand_dir / "SKILL.md").read_text(encoding="utf-8") if cand_dir else orig_md
                tasks_to_run = include_tasks or ["t1", "t2", "t3"]
                tasks_map = {}
                passed_n = 0
                for t in tasks_to_run:
                    ok = (t == "t1") or (t == "t2" and "FIX_T2" in txt) or (t == "t3" and "FIX_T3" in txt)
                    if ok:
                        passed_n += 1
                    tasks_map[t] = {
                        "attempts": 1,
                        "passed": 1 if ok else 0,
                        "pass_rate": 1.0 if ok else 0.0,
                        "trials": [{"passed": ok, "contracts": {"c1": 1.0 if ok else 0.0}}],
                    }
                sdir = jobs_dir / job_name
                sdir.mkdir(parents=True, exist_ok=True)
                sp = sdir / "summary.json"
                doc = {
                    "overall_pass_rate": round(passed_n / len(tasks_to_run), 4),
                    "avg_cost_usd": 0.002,
                    "tool_efficiency": {"score": 100.0},
                    "tasks": tasks_map,
                }
                sp.write_text(json.dumps(doc), encoding="utf-8")
                doc["_summary_path"] = sp
                return doc

            trace = run_gepa_evolution(
                skill_name="demo-skill",
                orig_dir=orig_dir,
                dev_exec_suite=suite,
                required_anchors=["ANCHOR_A"],
                work_dir=root / "work",
                out_cand_dir=root / "out_cand",
                run_id="gepa-test",
                reflect_model="deepseek-reasoner",
                base_url="http://mock",
                api_key="mock",
                max_rounds=3,
                minibatch_size=2,
                eval_fn=fake_eval,
                reflect_fn=fake_reflect,
            )
            self.assertEqual(trace["history"][0]["status"], "rejected_static_gate")
            self.assertEqual(trace["winner"]["overall_pass_rate"], 1.0)
            self.assertLess(trace["winner"]["total_chars"], trace["seed"]["total_chars"])
            self.assertTrue((root / "out_cand" / "SKILL.md").is_file())
            self.assertTrue((root / "work" / "evolution_trace.json").is_file())

            # Test Pareto frontier & complementary merge detection
            n1 = CandidateNode("a", root, None, total_chars=100, task_scores={"t1": 1.0, "t2": 0.0}, overall_pass_rate=0.5)
            n2 = CandidateNode("b", root, None, total_chars=100, task_scores={"t1": 0.0, "t2": 1.0}, overall_pass_rate=0.5)
            front = compute_pareto_frontier([n1, n2], ["t1", "t2"])
            self.assertEqual({n.cand_id for n in front}, {"a", "b"})
            pair = find_complementary_merge_pair(front, ["t1", "t2"])
            self.assertIsNotNone(pair)
            self.assertEqual(select_minibatch(n1, ["t1", "t2"], 1, random.Random(1)), ["t2"])

            # Test seeding GEPA from linear `cand-1` (inherits compressed references/ + enforces template Step check)
            (orig_dir / "references").mkdir()
            (orig_dir / "references" / "guide.md").write_text("原版长参考。" * 50, encoding="utf-8")
            cand1_dir = root / "cand-1"
            (cand1_dir / "references").mkdir(parents=True)
            (cand1_dir / "templates").mkdir(parents=True)
            (cand1_dir / "SKILL.md").write_text("---\nname: demo-skill\n---\n## Step 7y\nANCHOR_A\nFIX_T2\n", encoding="utf-8")
            (cand1_dir / "references" / "guide.md").write_text("精简参考。\n", encoding="utf-8")
            (cand1_dir / "templates" / "worker.md").write_text("参见 Step 7y 执行。\n", encoding="utf-8")

            seed_reflect = iter([
                # Round 1 breaks template reference Step 7y -> caught by static gate
                ({"diagnosis": "dropped step", "changes_summary": "bad", "skill_md": "---\nname: demo-skill\n---\nANCHOR_A\nFIX_T2\nFIX_T3\n"}, {"prompt_tokens": 10, "completion_tokens": 10}),
                # Round 2 preserves Step 7y & fixes t3
                ({"diagnosis": "fix t3 on cand-1", "changes_summary": "keep Step 7y + add FIX_T3", "skill_md": "---\nname: demo-skill\n---\n## Step 7y\nANCHOR_A\nFIX_T2\nFIX_T3\n"}, {"prompt_tokens": 10, "completion_tokens": 10}),
            ])

            trace_seeded = run_gepa_evolution(
                skill_name="demo-skill",
                orig_dir=orig_dir,
                seed_cand_dir=cand1_dir,
                dev_exec_suite=suite,
                required_anchors=["ANCHOR_A"],
                work_dir=root / "work_seeded",
                out_cand_dir=root / "out_seeded",
                run_id="cand-gepa",
                reflect_model="deepseek-reasoner",
                base_url="http://mock",
                api_key="mock",
                max_rounds=2,
                minibatch_size=2,
                eval_fn=fake_eval,
                reflect_fn=lambda *_a: next(seed_reflect),
            )
            self.assertEqual(trace_seeded["seed"]["cand_id"], "seed-cand-1")
            self.assertEqual(trace_seeded["history"][0]["status"], "rejected_static_gate")
            self.assertIn("Step ['7y']", trace_seeded["history"][0]["reason"])
            self.assertEqual(trace_seeded["winner"]["overall_pass_rate"], 1.0)
            self.assertEqual((root / "out_seeded" / "references" / "guide.md").read_text(encoding="utf-8"), "精简参考。\n")

    def test_generic_pack_scaffold_and_multi_agent_presets(self) -> None:
        # 1. Agent presets + custom pass-through + fingerprint isolation
        oc = TargetSpec(preset="opencode", model="deepseek-compat/deepseek-flash")
        inv_oc_trig = resolve_harbor_agent_invocation(oc, track="trigger", early_stop=True)
        self.assertEqual(inv_oc_trig["agent_spec"], "preinstalled_opencode:TriggerEarlyStopOpenCode")
        self.assertTrue(any(ak.startswith("opencode_config=") for ak in inv_oc_trig["ak_flags"]))

        cc = TargetSpec(preset="claude_code", model="anthropic/claude-sonnet-4-5", api_base_env="", api_key_env="")
        inv_cc = resolve_harbor_agent_invocation(cc, track="trigger", early_stop=True)
        self.assertEqual(inv_cc["agent_spec"], "claude_code")
        self.assertEqual(inv_cc["api_key_env"], "ANTHROPIC_API_KEY")
        self.assertNotEqual(oc.fingerprint, cc.fingerprint)

        custom = TargetSpec(preset="custom", harbor_agent="goose", model="openai/gpt-4.1", agent_kwargs={"foo": "bar"})
        inv_cu = resolve_harbor_agent_invocation(custom, track="execution")
        self.assertEqual(inv_cu["agent_spec"], "goose")
        self.assertIn("foo=bar", inv_cu["ak_flags"])

        # 2. Generic external skill pack init & discovery
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext_skills = root / "external-repo" / "skills"
            (ext_skills / "web-audit").mkdir(parents=True)
            (ext_skills / "web-audit" / "SKILL.md").write_text("---\nname: web-audit\n---\n# Web\n", encoding="utf-8")
            (ext_skills / "sql-tune").mkdir(parents=True)
            (ext_skills / "sql-tune" / "SKILL.md").write_text("---\nname: sql-tune\n---\n# SQL\n", encoding="utf-8")

            pack_dir = init_pack_workspace(
                name="ext-demo",
                upstream_roots=[str(ext_skills)],
                agent="codex",
                model="openai/codex-mini-latest",
                out_dir=root / "packs" / "ext-demo",
            )
            loaded = load_pack_config(str(pack_dir / "pack.toml"))
            discovered = loaded.discover_upstream_skills()
            self.assertEqual(sorted(discovered.keys()), ["sql-tune", "web-audit"])
            self.assertEqual(loaded.target.preset, "codex")
            self.assertEqual(loaded.target.model, "openai/codex-mini-latest")
            self.assertEqual(loaded.meta_llm.judge_model, "deepseek-reasoner")

    def test_subject_meta_llm_decoupling_and_cli_agent_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext = root / "skills"
            (ext / "py-lint").mkdir(parents=True)
            (ext / "py-lint" / "SKILL.md").write_text("---\nname: py-lint\n---\n# Lint\n", encoding="utf-8")

            pack_dir = init_pack_workspace(
                name="multi-target",
                upstream_roots=[str(ext)],
                agent="opencode",
                model="deepseek-compat/deepseek-flash",
                out_dir=root / "packs" / "multi-target",
            )
            # Overriding --agent to claude_code must clear opencode's default_api_base/env
            overridden = load_pack_config(
                str(pack_dir / "pack.toml"),
                override_agent="claude_code",
                override_model="anthropic/claude-sonnet-4-5",
            )
            inv = resolve_harbor_agent_invocation(overridden.target, track="execution")
            self.assertEqual(inv["agent_spec"], "claude_code")
            self.assertEqual(inv["api_base_env"], "ANTHROPIC_BASE_URL")
            self.assertEqual(inv["api_key_env"], "ANTHROPIC_API_KEY")
            self.assertEqual(inv["default_api_base"], "")
            # Meta-LLM stays decoupled on deepseek-reasoner / OPENAI_*
            self.assertEqual(overridden.meta_llm.judge_model, "deepseek-reasoner")
            self.assertEqual(overridden.meta_llm.api_key_env, "OPENAI_API_KEY")

    def test_skill_init_scaffold_passes_preflight_zero_rust_hardcode(self) -> None:
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext = root / "skills"
            (ext / "py-audit").mkdir(parents=True)
            (ext / "py-audit" / "SKILL.md").write_text(
                "---\nname: py-audit\ndescription: Audit python packages.\n---\n# Py Audit\n## Step 1\n",
                encoding="utf-8",
            )
            pack_dir = init_pack_workspace(
                name="py-pack",
                upstream_roots=[str(ext)],
                out_dir=root / "packs" / "py-pack",
            )
            pack = load_pack_config(str(pack_dir / "pack.toml"))
            ds_dir = init_skill_scaffold(pack, "py-audit", skill_type="workflow", profile="lite")

            self.assertTrue((ds_dir / "clauses.md").is_file())
            self.assertTrue((ds_dir / "manifest.json").is_file())
            # Zero Rust hardcoding in generated trigger/execution fixtures
            dev_trig = (ds_dir / "dev" / "trigger" / "evals.json").read_text(encoding="utf-8")
            self.assertNotIn("Cargo.toml", dev_trig)

            preflight_py = Path(__file__).resolve().parents[1] / "preflight_skill.py"
            res = subprocess.run(
                [sys.executable, str(preflight_py), "--skill", "py-audit", "--datasets-dir", str(ds_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("PREFLIGHT=PASS (errors=0", res.stdout)

    def test_holdout_lock_tamper_detection_and_rotation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext = root / "skills"
            (ext / "doc-gen").mkdir(parents=True)
            (ext / "doc-gen" / "SKILL.md").write_text("---\nname: doc-gen\n---\n# Doc\n", encoding="utf-8")
            pack_dir = init_pack_workspace(name="doc-pack", upstream_roots=[str(ext)], out_dir=root / "packs" / "doc-pack")
            pack = load_pack_config(str(pack_dir / "pack.toml"))
            ds_dir = init_skill_scaffold(pack, "doc-gen", profile="lite")

            lock_info = lock_skill_dataset(pack, "doc-gen", smoke_passed=True)
            self.assertTrue(lock_info["holdout_sha256"])
            ok, _ = verify_holdout_lock(pack, "doc-gen")
            self.assertTrue(ok)

            # Tamper holdout after locking -> must be caught
            (ds_dir / "holdout" / "execution" / "task-01-smoke" / "instruction.md").write_text("tampered\n", encoding="utf-8")
            ok_after, msg_after = verify_holdout_lock(pack, "doc-gen")
            self.assertFalse(ok_after)
            self.assertIn("已被修改", msg_after)

            # Rotate holdout into dev/
            rot = rotate_holdout_to_dev(pack, "doc-gen", tag="test")
            self.assertGreaterEqual(rot["migrated_trigger_evals"], 2)
            self.assertEqual(rot["migrated_execution_tasks"], 1)
            self.assertTrue(Path(rot["backup_dir"]).is_dir())
            dev_evals = json.loads((ds_dir / "dev" / "trigger" / "evals.json").read_text(encoding="utf-8"))
            self.assertTrue(any(str(e["id"]).startswith("rot-") for e in dev_evals["evals"]))

    def test_workflow_status_diagnosis_decide_and_deliver(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext = root / "skills"
            (ext / "api-check").mkdir(parents=True)
            orig_txt = "---\nname: api-check\n---\n# API Check\nVerbose background.\n"
            (ext / "api-check" / "SKILL.md").write_text(orig_txt, encoding="utf-8")
            (ext / "api-check" / "scripts").mkdir()
            (ext / "api-check" / "scripts" / "run.sh").write_text("#!/bin/sh\necho ok\n", encoding="utf-8")

            pack_dir = init_pack_workspace(name="api-pack", upstream_roots=[str(ext)], out_dir=root / "packs" / "api-pack")
            pack = load_pack_config(str(pack_dir / "pack.toml"))

            row0 = infer_skill_status(pack, "api-check", pack.runs_dir / "api-check", pack.exports_dir / "api-check")
            self.assertEqual(row0["stage"], "uninitialized")

            init_skill_scaffold(pack, "api-check", profile="lite")
            lock_skill_dataset(pack, "api-check")

            cand_dir = pack.candidates_dir / "api-check" / "v1-rc1"
            cand_dir.mkdir(parents=True)
            (cand_dir / "SKILL.md").write_text("---\nname: api-check\n---\n# API Check\n", encoding="utf-8")
            row_cand = infer_skill_status(pack, "api-check", pack.runs_dir / "api-check", pack.exports_dir / "api-check")
            self.assertEqual(row_cand["stage"], "candidate_ready")
            self.assertEqual(row_cand["latest_cand"], "v1-rc1")

            # Diagnosis report & routing suggestion
            base_sum = {"total_passed": 1, "total_trials": 2, "overall_pass_rate": 0.5, "avg_cost_usd": 0.004, "tool_efficiency": {"score": 75.0}, "tasks": {"t1": {"attempts": 1, "passed": 1, "avg_cost_usd": 0.002, "avg_elapsed_s": 5.0, "trials": [{"passed": True, "contracts": {}}]}, "t2": {"attempts": 1, "passed": 0, "avg_cost_usd": 0.006, "avg_elapsed_s": 12.0, "trials": [{"passed": False, "contracts": {"c_err": 0.0}}]}}}
            cand_sum = {"total_passed": 2, "total_trials": 2, "overall_pass_rate": 1.0, "avg_cost_usd": 0.002, "tool_efficiency": {"score": 100.0}, "tasks": {"t1": {"attempts": 1, "passed": 1, "avg_cost_usd": 0.001, "avg_elapsed_s": 3.0, "trials": [{"passed": True, "contracts": {}}]}, "t2": {"attempts": 1, "passed": 1, "avg_cost_usd": 0.003, "avg_elapsed_s": 6.0, "trials": [{"passed": True, "contracts": {"c_err": 1.0}}]}}}
            diag_txt = render_dev_diagnosis(cand_sum, base_summary=base_sum, label="v1-rc1")
            self.assertIn("dev verify", diag_txt)
            self.assertIn("工具效率", diag_txt)

            # Freeze, decide, and deliver read-only patch
            rel_dir = pack.releases_dir / "api-check" / "v1"
            rel_dir.mkdir(parents=True)
            (rel_dir / "SKILL.md").write_text("---\nname: api-check\n---\n# API Check\n", encoding="utf-8")
            exp_v1 = pack.exports_dir / "api-check" / "v1"
            exp_v1.mkdir(parents=True)
            record_decision(pack, "api-check", "v1", "adopt", note="LGTM", exports_dir=exp_v1)
            self.assertTrue((exp_v1 / "decision.json").is_file())

            deliv_dir = deliver_release_patch(pack, "api-check", "v1")
            patch_txt = (deliv_dir / "api-check-v1.patch").read_text(encoding="utf-8")
            self.assertIn("-Verbose background.", patch_txt)
            self.assertFalse((deliv_dir / "files" / "scripts").exists())
            # Upstream untouched
            self.assertEqual((ext / "api-check" / "SKILL.md").read_text(encoding="utf-8"), orig_txt)

            row_adopted = infer_skill_status(pack, "api-check", pack.runs_dir / "api-check", pack.exports_dir / "api-check")
            self.assertEqual(row_adopted["stage"], "adopted")

    def test_gepa_frontmatter_lock_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig_dir = root / "orig"
            orig_dir.mkdir()
            orig_md = "---\nname: fm-skill\ndescription: keep exact trigger desc\n---\n# Body\nANCHOR_X\n" + ("冗余内容。" * 20) + "\n"
            (orig_dir / "SKILL.md").write_text(orig_md, encoding="utf-8")

            suite = root / "dev_exec"
            (suite / "t1").mkdir(parents=True)
            (suite / "t1" / "task.toml").write_text("name = 'x'\n", encoding="utf-8")
            (suite / "t1" / "instruction.md").write_text("run t1", encoding="utf-8")

            reflect_responses = iter([
                ({"diagnosis": "mutated fm", "changes_summary": "changed desc", "skill_md": "---\nname: fm-skill\ndescription: CHANGED\n---\nANCHOR_X\nFIX\n"}, {"prompt_tokens": 5, "completion_tokens": 5}),
                ({"diagnosis": "kept fm", "changes_summary": "fixed body", "skill_md": "---\nname: fm-skill\ndescription: keep exact trigger desc\n---\nANCHOR_X\nFIX\n"}, {"prompt_tokens": 5, "completion_tokens": 5}),
            ])

            def fake_eval(_sk: str, _orig: Path, _su: Path, cdir: Path | None, jname: str, jdir: Path, _inc: list[str] | None, _conc: int, **_kw: object) -> dict:
                txt = (cdir / "SKILL.md").read_text(encoding="utf-8") if cdir else orig_md
                ok = "FIX" in txt
                sdir = jdir / jname
                sdir.mkdir(parents=True, exist_ok=True)
                sp = sdir / "summary.json"
                doc = {"overall_pass_rate": 1.0 if ok else 0.0, "avg_cost_usd": 0.001, "tool_efficiency": {"score": 100.0}, "tasks": {"t1": {"attempts": 1, "passed": 1 if ok else 0, "pass_rate": 1.0 if ok else 0.0, "trials": [{"passed": ok, "contracts": {}}]}}}
                sp.write_text(json.dumps(doc), encoding="utf-8")
                doc["_summary_path"] = sp
                return doc

            trace = run_gepa_evolution(
                skill_name="fm-skill",
                orig_dir=orig_dir,
                dev_exec_suite=suite,
                required_anchors=["ANCHOR_X"],
                work_dir=root / "work",
                out_cand_dir=root / "out_cand",
                run_id="v1-gepa",
                reflect_model="deepseek-reasoner",
                base_url="http://mock",
                api_key="mock",
                max_rounds=2,
                minibatch_size=1,
                lock_frontmatter=True,
                eval_fn=fake_eval,
                reflect_fn=lambda *_a: next(reflect_responses),
            )
            self.assertEqual(trace["history"][0]["status"], "rejected_static_gate")
            self.assertIn("frontmatter", trace["history"][0]["reason"])
            self.assertEqual(trace["winner"]["overall_pass_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
