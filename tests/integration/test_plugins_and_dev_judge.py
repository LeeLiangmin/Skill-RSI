#!/usr/bin/env python3
"""Phase 4 tests: external L4 CLI plugins, judge rubric & filtering, freeze hard-blocking, and full independent-pack E2E."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.core.layout import skill_layout  # noqa: E402
from skill_rsi.evaluation.gate import evaluate_six_rule_gate  # noqa: E402
from skill_rsi.evaluation.judge import (  # noqa: E402
    build_judge_user_prompt,
    judge_holdout_pair,
    parse_judge_json,
    summarize_judge_tasks,
)
from skill_rsi.runtime.config import load_host_config, load_pack_config  # noqa: E402
from skill_rsi.strategies.cli_plugins import ExternalGeneratorPlugin, ExternalOptimizerPlugin  # noqa: E402
from skill_rsi.strategies.scaffold_generator import upstream_path_var  # noqa: E402
from skill_rsi.workflow.orchestrator import cmd_dev, cmd_freeze  # noqa: E402
from tests._workspace import set_stage  # noqa: E402


class PluginsAndDevJudgeTest(unittest.TestCase):
    def test_judge_tasks_filter_rubric_injection_regressions_and_insufficient(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            suite_dir = root / "suite"
            (suite_dir / "t1" / "tests").mkdir(parents=True)
            (suite_dir / "t1" / "instruction.md").write_text("Fix lint warnings.", encoding="utf-8")
            (suite_dir / "t1" / "tests" / "rubric.md").write_text("MUST NOT add #[allow(...)].", encoding="utf-8")
            (suite_dir / "t2" / "tests").mkdir(parents=True)
            (suite_dir / "t2" / "instruction.md").write_text("Write docs.", encoding="utf-8")

            prompt = build_judge_user_prompt("t1", "Fix lint", None, None, rubric_text="MUST NOT add #[allow(...)].")
            self.assertIn("评审要点（rubric.md）", prompt)
            self.assertIn("MUST NOT add #[allow(...)].", prompt)

            for arm, txt in (("orig", "good"), ("rel", "bad")):
                mdir = root / arm / "artifacts" / "t1" / "attempt-1"
                mdir.mkdir(parents=True)
                (mdir / "meta.json").write_text(json.dumps({"replies": [{"step": "main", "reply": txt}], "changed_files": []}), encoding="utf-8")
                (root / arm / "summary.json").write_text(
                    json.dumps({"tasks": {"t1": {"attempts": 1}, "t2": {"attempts": 1}}}),
                    encoding="utf-8",
                )

            seen_prompts: list[str] = []
            # t1: both orders pick original -> reproducible regression!
            calls = iter([
                ({"winner": "A", "criteria": {}, "reason": "orig遵循rubric"}, {"prompt_tokens": 10, "cached_tokens": 0, "completion_tokens": 5}),
                ({"winner": "B", "criteria": {}, "reason": "orig遵循rubric"}, {"prompt_tokens": 10, "cached_tokens": 0, "completion_tokens": 5}),
            ])

            def fake_call(_u, _k, _m, p):
                seen_prompts.append(p)
                return next(calls)

            res = judge_holdout_pair(
                orig_summary_path=root / "orig" / "summary.json",
                rel_summary_path=root / "rel" / "summary.json",
                suite_dir=suite_dir,
                model="deepseek-reasoner",
                base_url="http://mock",
                api_key="mock",
                tasks=["t1", "t_missing"],
                call_fn=fake_call,
            )
            self.assertEqual(res["total_pairs"], 1)
            self.assertIn("MUST NOT add #[allow(...)].", seen_prompts[0])
            self.assertEqual(res["reproducible_regressions"], ["t1"])
            self.assertEqual(res["insufficient_tasks"], ["t_missing"])
            self.assertEqual(res["pairs"][0]["evidence_status"], "sufficient")

    def test_external_cli_generator_and_optimizer_plugins_with_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up_dir = root / "up" / "ext-skill"
            up_dir.mkdir(parents=True)
            (up_dir / "SKILL.md").write_text(
                "---\nname: ext-skill\ndescription: demo\n---\n# Ext\nREQ_ANCHOR\n" + ("冗余。" * 30) + "\n",
                encoding="utf-8",
            )

            gen_script = root / "gen_plugin.py"
            gen_script.write_text(
                f"""import os, sys
from pathlib import Path
sys.path.insert(0, {str(SRC_DIR)!r})
from skill_rsi.strategies.scaffold_generator import init_skill_scaffold
init_skill_scaffold(
    pack_name=os.environ["SKILL_RSI_PACK"],
    upstream_skill_dir=Path(os.environ["SKILL_RSI_UPSTREAM_DIR"]),
    datasets_dir=Path(os.environ["SKILL_RSI_OUT_DIR"]).parent,
    skill=os.environ["SKILL_RSI_SKILL"],
    profile="lite",
    force=True,
)
""",
                encoding="utf-8",
            )
            gen = ExternalGeneratorPlugin(f'"{sys.executable}" "{gen_script}"')
            ds_parent = root / "datasets"
            ds_parent.mkdir()
            g_res = gen.generate(
                pack_name="plug-pack",
                skill="ext-skill",
                upstream_skill_dir=up_dir,
                datasets_dir=ds_parent,
                profile="lite",
            )
            self.assertTrue(g_res.manifest_path.is_file())

            # Optimizer guard 1: non-dev diagnosis must raise PermissionError
            holdout_diag = root / "holdout-diag.json"
            holdout_diag.write_text(json.dumps({"split": "holdout"}), encoding="utf-8")
            opt_ok_script = root / "opt_plugin.py"
            opt_ok_script.write_text(
                """import os
from pathlib import Path
out = Path(os.environ["SKILL_RSI_OUT_DIR"])
out.mkdir(parents=True, exist_ok=True)
(out / "SKILL.md").write_text("---\\nname: ext-skill\\ndescription: demo\\n---\\n# Ext\\nREQ_ANCHOR\\n", encoding="utf-8")
""",
                encoding="utf-8",
            )
            opt = ExternalOptimizerPlugin(f'"{sys.executable}" "{opt_ok_script}"')
            with self.assertRaises(PermissionError):
                opt.optimize(
                    skill="ext-skill",
                    orig_dir=up_dir,
                    out_cand_dir=root / "cands" / "v1-bad",
                    revision="v1-bad",
                    diagnosis_path=holdout_diag,
                )

            # Optimizer guard 2: dev diagnosis works and passes static gate
            dev_diag = root / "dev-diag.json"
            dev_diag.write_text(json.dumps({"split": "dev"}), encoding="utf-8")
            o_res = opt.optimize(
                skill="ext-skill",
                orig_dir=up_dir,
                out_cand_dir=root / "cands" / "v1-rc1",
                revision="v1-rc1",
                diagnosis_path=dev_diag,
                extra={"required_anchors": ["REQ_ANCHOR"], "goal_mode": "prune"},
            )
            self.assertTrue((o_res.candidate_dir / "SKILL.md").is_file())

            # Optimizer guard 3: plugin writing `scripts/` must be blocked
            opt_bad_scripts = root / "opt_bad_scripts.py"
            opt_bad_scripts.write_text(
                """import os
from pathlib import Path
out = Path(os.environ["SKILL_RSI_OUT_DIR"])
(out / "scripts").mkdir(parents=True, exist_ok=True)
(out / "scripts" / "hack.sh").write_text("echo 1", encoding="utf-8")
(out / "SKILL.md").write_text("---\\nname: ext-skill\\n---\\nREQ_ANCHOR\\n", encoding="utf-8")
""",
                encoding="utf-8",
            )
            with self.assertRaises(RuntimeError):
                ExternalOptimizerPlugin(f'"{sys.executable}" "{opt_bad_scripts}"').optimize(
                    skill="ext-skill",
                    orig_dir=up_dir,
                    out_cand_dir=root / "cands" / "v1-scripts",
                    revision="v1-scripts",
                    diagnosis_path=dev_diag,
                )

    def test_independent_pack_e2e_freeze_pass_and_freeze_hard_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up_root = root / "upstream"
            skill_src = up_root / "e2e-skill"
            skill_src.mkdir(parents=True)
            (skill_src / "SKILL.md").write_text(
                "---\nname: e2e-skill\ndescription: E2E skill\n---\n# E2E\nANCHOR_1\n" + ("冗余说明。" * 25) + "\n",
                encoding="utf-8",
            )
            pack_dir = root / "packs" / "e2e-pack"
            host_toml = root / "harness.toml"
            host_toml.write_text(
                f'[executor]\nbackend = "local"\nremote_root = "{(root / "remote").as_posix()}"\n',
                encoding="utf-8",
            )

            # 1. CLI pack init + skill generate（上游在临时目录，init 写入路径变量）
            os.environ[upstream_path_var("e2e-pack")] = str(up_root)
            r1 = subprocess.run(
                [sys.executable, "-m", "skill_rsi", "workspace", "init", "--name", "e2e-pack", "--upstream-root", str(up_root), "--out-dir", str(pack_dir)],
                cwd=str(REPO_ROOT),
                env={**os.environ, "PYTHONPATH": str(SRC_DIR)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)

            r2 = subprocess.run(
                [sys.executable, "-m", "skill_rsi", "dataset", "generate", "--workspace", str(pack_dir / "pack.toml"), "--host-config", str(host_toml), "--skill", "e2e-skill", "--profile", "lite"],
                cwd=str(REPO_ROOT),
                env={**os.environ, "PYTHONPATH": str(SRC_DIR)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)

            # Configure key_review_tasks in manifest.json and add rubric.md
            ds_dir = pack_dir / "datasets" / "e2e-skill"
            mf = json.loads((ds_dir / "manifest.json").read_text(encoding="utf-8"))
            mf["required_anchors"] = ["ANCHOR_1"]
            mf["key_review_tasks"] = ["task-01-smoke"]
            (ds_dir / "manifest.json").write_text(json.dumps(mf, ensure_ascii=False, indent=2), encoding="utf-8")

            # Lock dataset (without probes in Windows local test)
            r3 = subprocess.run(
                [sys.executable, "-m", "skill_rsi", "dataset", "lock", "--workspace", str(pack_dir / "pack.toml"), "--host-config", str(host_toml), "--skill", "e2e-skill"],
                cwd=str(REPO_ROOT),
                env={**os.environ, "PYTHONPATH": str(SRC_DIR)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r3.returncode, 0, r3.stdout + r3.stderr)

            # Create candidate v1-rc1
            cand_dir = pack_dir / ".artifacts" / "candidates" / "e2e-skill" / "v1-rc1"
            cand_dir.mkdir(parents=True)
            (cand_dir / "SKILL.md").write_text("---\nname: e2e-skill\ndescription: E2E skill\n---\n# E2E\nANCHOR_1\n", encoding="utf-8")

            pack = load_pack_config(str(pack_dir / "pack.toml"), host_cfg=load_host_config(host_toml))
            runs_dir = skill_layout(pack, "e2e-skill").runs_dir

            # Branch A: Failed verification -> freeze MUST be hard-blocked!
            # A1: Missing dev-gate
            rc_no_gate = cmd_freeze(argparse.Namespace(
                pack=str(pack_dir / "pack.toml"),
                host_config=str(host_toml),
                skill="e2e-skill",
                revision="v1-rc1",
                version="v1",
                force=False,
                allow_unverified=False,
            ))
            self.assertNotEqual(rc_no_gate, 0)
            self.assertFalse((pack.releases_dir / "e2e-skill" / "v1").exists())

            # A2: dev verify runs with key_review_tasks producing a reproducible regression -> blocked!
            def fake_suite_maker(cand_tokens: int):
                def _fake(_p, _s, split, track, arm, **_kw):
                    tag_arm = "original" if arm == "original" else "v1-rc1"
                    jdir = runs_dir / f"{split}-{track}-{tag_arm}-3x"
                    art = jdir / "artifacts" / "task-01-smoke" / "attempt-1"
                    art.mkdir(parents=True, exist_ok=True)
                    (art / "meta.json").write_text(json.dumps({"replies": [{"step": "main", "reply": arm}], "changed_files": []}), encoding="utf-8")
                    tok = 2000 if arm == "original" else cand_tokens
                    doc = {
                        "job_dir": str(jdir),
                        "total_trials": 3,
                        "total_passed": 3,
                        "overall_pass_rate": 1.0,
                        "avg_physical_tokens": float(tok),
                        "total_physical_tokens": tok * 3,
                        "missing_token_trials": 0,
                        "missing_cost_trials": 0,
                        "contracts": ({"false_negative": {"passed": 0, "total": 3, "rate": 0.0}, "false_positive": {"passed": 0, "total": 3, "rate": 0.0}} if track == "trigger" else {"workspace_ready": {"passed": 3, "total": 3, "rate": 1.0}}),
                        "tasks": {"task-01-smoke": {"attempts": 3, "passed": 3, "avg_physical_tokens": float(tok), "trials": [{"passed": True, "tokens_ok": True, "physical_total_tokens": tok}] * 3}},
                    }
                    sp = jdir / "summary.json"
                    sp.write_text(json.dumps(doc), encoding="utf-8")
                    return sp
                return _fake

            with patch.dict("os.environ", {"OPENAI_API_KEY": "mock-key"}):
                with patch("skill_rsi.workflow.orchestrator._run_single_suite", side_effect=fake_suite_maker(1500)):
                    # Mock judge returning reproducible regression on task-01-smoke (orig beats cand both ways)
                    with patch(
                        "skill_rsi.evaluation.judge.call_openai_compatible_judge",
                        side_effect=lambda *_a: ({"winner": "A" if "=== 方案 A ===\n[最终回复]\noriginal" in _a[3] else "B", "criteria": {}, "reason": "orig better"}, {"prompt_tokens": 10, "cached_tokens": 0, "completion_tokens": 5}),
                    ):
                        rc_ver_bad = cmd_dev(argparse.Namespace(
                            pack=str(pack_dir / "pack.toml"),
                            host_config=str(host_toml),
                            dev_action="verify",
                            skill="e2e-skill",
                            revision="v1-rc1",
                            attempts=1,
                            rerun_original=True,
                            skip_dev_judge=False,
                            judge_model="",
                        ))
            self.assertEqual(rc_ver_bad, 1)
            self.assertTrue((runs_dir / "dev-judge-v1-rc1.json").is_file())
            rc_freeze_blocked = cmd_freeze(argparse.Namespace(
                pack=str(pack_dir / "pack.toml"),
                host_config=str(host_toml),
                skill="e2e-skill",
                revision="v1-rc1",
                version="v1",
                force=False,
                allow_unverified=False,
            ))
            self.assertNotEqual(rc_freeze_blocked, 0)
            self.assertFalse((pack.releases_dir / "e2e-skill" / "v1").exists())

            # Branch B: Dev verify passes (adopt + no regressions) -> freeze succeeds -> export REPORT.md succeeds!
            with patch.dict("os.environ", {"OPENAI_API_KEY": "mock-key"}):
                with patch("skill_rsi.workflow.orchestrator._run_single_suite", side_effect=fake_suite_maker(1500)):
                    with patch(
                        "skill_rsi.evaluation.judge.call_openai_compatible_judge",
                        return_value=({"winner": "tie", "criteria": {}, "reason": "等效"}, {"prompt_tokens": 10, "cached_tokens": 0, "completion_tokens": 5}),
                    ):
                        rc_ver_ok = cmd_dev(argparse.Namespace(
                            pack=str(pack_dir / "pack.toml"),
                            host_config=str(host_toml),
                            dev_action="verify",
                            skill="e2e-skill",
                            revision="v1-rc1",
                            attempts=3,
                            rerun_original=True,
                            skip_dev_judge=False,
                            judge_model="",
                        ))
            self.assertEqual(rc_ver_ok, 0)
            # dev verify 直接调用处理函数（未经 CLI 契约），这里补写它推进的阶段
            set_stage(pack, "e2e-skill", "dev_verified", revision="v1-rc1")

            r_freeze_ok = subprocess.run(
                [sys.executable, "-m", "skill_rsi", "release", "freeze", "--workspace", str(pack_dir / "pack.toml"), "--host-config", str(host_toml), "--skill", "e2e-skill", "--revision", "v1-rc1", "--version", "v1"],
                cwd=str(REPO_ROOT),
                env={**os.environ, "PYTHONPATH": str(SRC_DIR)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_freeze_ok.returncode, 0, r_freeze_ok.stdout + r_freeze_ok.stderr)
            self.assertTrue((pack.releases_dir / "e2e-skill" / "v1" / "SKILL.md").is_file())

            # Stage holdout summaries + gate and run CLI export
            for jname, tok in (
                ("holdout-execution-original-v1", 2000),
                ("holdout-execution-release-v1", 1500),
                ("holdout-trigger-original-v1", 200),
                ("holdout-trigger-release-v1", 180),
            ):
                jd = runs_dir / jname
                jd.mkdir(parents=True, exist_ok=True)
                doc = {
                    "job_dir": str(jd),
                    "total_trials": 3,
                    "total_passed": 3,
                    "overall_pass_rate": 1.0,
                    "avg_physical_tokens": float(tok),
                    "total_physical_tokens": tok * 3,
                    "missing_token_trials": 0,
                    "missing_cost_trials": 0,
                    "contracts": ({"false_negative": {"passed": 0, "total": 3, "rate": 0.0}, "false_positive": {"passed": 0, "total": 3, "rate": 0.0}} if "trigger" in jname else {"workspace_ready": {"passed": 3, "total": 3, "rate": 1.0}}),
                    "tasks": {"task-01-smoke": {"attempts": 3, "passed": 3, "avg_physical_tokens": float(tok), "trials": [{"passed": True, "tokens_ok": True, "physical_total_tokens": tok}] * 3}},
                }
                (jd / "summary.json").write_text(json.dumps(doc), encoding="utf-8")

            ex_b = json.loads((runs_dir / "holdout-execution-original-v1" / "summary.json").read_text(encoding="utf-8"))
            ex_c = json.loads((runs_dir / "holdout-execution-release-v1" / "summary.json").read_text(encoding="utf-8"))
            hgate = evaluate_six_rule_gate(ex_c, ex_b, 40, 140)
            (runs_dir / "holdout-gate-v1.json").write_text(json.dumps({"gate": hgate}), encoding="utf-8")

            r_exp = subprocess.run(
                [sys.executable, "-m", "skill_rsi", "tool", "export", "--workspace", str(pack_dir / "pack.toml"), "--host-config", str(host_toml), "--skill", "e2e-skill", "--version", "v1", "--change-summary", "精简冗余"],
                cwd=str(REPO_ROOT),
                env={**os.environ, "PYTHONPATH": str(SRC_DIR)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_exp.returncode, 0, r_exp.stdout + r_exp.stderr)
            report_p = skill_layout(pack, "e2e-skill").export_dir("v1") / "REPORT.md"
            self.assertTrue(report_p.is_file())
            self.assertIn("物理总 Token（主指标）", report_p.read_text(encoding="utf-8"))

    def test_summarize_judge_tasks_regression_aggregation(self) -> None:
        pairs = [
            # 1-attempt consistent original win -> regression
            {"task": "t-1att-loss", "winner": "original", "position_consistent": True, "score": 0.0},
            # 3-attempt 2W/0T/1L (avg 66.7) -> not regression
            {"task": "t-2w1l", "winner": "release", "position_consistent": True, "score": 100.0},
            {"task": "t-2w1l", "winner": "release", "position_consistent": True, "score": 100.0},
            {"task": "t-2w1l", "winner": "original", "position_consistent": True, "score": 0.0},
            # 3-attempt 1W/1T/1L (avg 50.0) -> not regression
            {"task": "t-1w1t1l", "winner": "tie", "position_consistent": False, "score": 50.0},
            {"task": "t-1w1t1l", "winner": "original", "position_consistent": True, "score": 0.0},
            {"task": "t-1w1t1l", "winner": "release", "position_consistent": True, "score": 100.0},
            # 3-attempt 1W/0T/2L (avg 33.3) -> regression
            {"task": "t-1w2l", "winner": "release", "position_consistent": True, "score": 100.0},
            {"task": "t-1w2l", "winner": "original", "position_consistent": True, "score": 0.0},
            {"task": "t-1w2l", "winner": "original", "position_consistent": True, "score": 0.0},
            # 3-attempt 0W/2T/1L (avg 33.3) -> regression
            {"task": "t-0w2t1l", "winner": "tie", "position_consistent": False, "score": 50.0},
            {"task": "t-0w2t1l", "winner": "tie", "position_consistent": True, "score": 50.0},
            {"task": "t-0w2t1l", "winner": "original", "position_consistent": True, "score": 0.0},
        ]
        per_task, regressions = summarize_judge_tasks(pairs)
        self.assertEqual(regressions, ["t-0w2t1l", "t-1att-loss", "t-1w2l"])
        self.assertTrue(per_task["t-1att-loss"]["is_regression"])
        self.assertFalse(per_task["t-2w1l"]["is_regression"])
        self.assertEqual(per_task["t-2w1l"]["avg_score"], 66.7)
        self.assertFalse(per_task["t-1w1t1l"]["is_regression"])
        self.assertEqual(per_task["t-1w1t1l"]["avg_score"], 50.0)
        self.assertTrue(per_task["t-1w2l"]["is_regression"])
        self.assertEqual(per_task["t-1w2l"]["avg_score"], 33.3)
        self.assertTrue(per_task["t-0w2t1l"]["is_regression"])
        self.assertEqual(per_task["t-0w2t1l"]["avg_score"], 33.3)

    def test_parse_judge_json_unescaped_quotes_recovery(self) -> None:
        malformed = '{"winner": "A", "criteria": {"task_fit": "A", "conciseness": "tie"}, "reason": "A 遵循 "开始门禁" 要求，B 缺少字段"}'
        parsed = parse_judge_json(malformed)
        self.assertEqual(parsed["winner"], "A")
        self.assertEqual(parsed["criteria"], {"task_fit": "A", "conciseness": "tie"})
        self.assertIn("开始门禁", parsed["reason"])

        with self.assertRaises(json.JSONDecodeError):
            parse_judge_json('{"criteria": {}, "reason": "broken "quotes" missing winner"}')


if __name__ == "__main__":
    unittest.main()
