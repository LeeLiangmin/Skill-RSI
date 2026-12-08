#!/usr/bin/env python3
"""Phase 2 tests: physical total tokens dual-metric, prune/enhance dual gate, diagnosis.json, and GEPA token selection."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.evaluation.diagnosis import build_dev_diagnosis_payload, compute_routing_hint  # noqa: E402
from skill_rsi.evaluation.export_report import export_review_pack  # noqa: E402
from skill_rsi.evaluation.gate import evaluate_six_rule_gate  # noqa: E402
from skill_rsi.evaluation.token_metrics import compute_physical_token_comparison  # noqa: E402
from skill_rsi.runtime.config import GoalSpec, load_pack_config, resolve_skill_goal  # noqa: E402
from skill_rsi.strategies.gepa import CandidateNode, pick_best_candidate, run_gepa_evolution  # noqa: E402
from skill_rsi.strategies.scaffold_generator import init_skill_scaffold  # noqa: E402
from tests._workspace import init_test_workspace  # noqa: E402


def _make_summary(task_toks: dict[str, list[int]], pass_all: bool = True, missing: int = 0, avg_cost: float = 0.002) -> dict:
    tasks = {}
    all_vals = []
    tot_n = 0
    tot_p = 0
    for tname, vals in task_toks.items():
        trials = []
        for idx, tok in enumerate(vals, start=1):
            all_vals.append(tok)
            tot_n += 1
            passed = pass_all
            if passed:
                tot_p += 1
            trials.append({
                "attempt": idx,
                "passed": passed,
                "contracts": {"c1": 1.0 if passed else 0.0},
                "tokens_ok": True,
                "uncached_in": int(tok * 0.4),
                "cached_in": int(tok * 0.5),
                "output_tokens": tok - int(tok * 0.4) - int(tok * 0.5),
                "physical_total_tokens": tok,
                "cost_usd": avg_cost,
                "elapsed_s": 5.0,
            })
        tasks[tname] = {
            "attempts": len(vals),
            "passed": len(vals) if pass_all else 0,
            "pass_rate": 1.0 if pass_all else 0.0,
            "avg_physical_tokens": round(sum(vals) / len(vals), 1),
            "total_physical_tokens": sum(vals),
            "avg_cost_usd": avg_cost,
            "trials": trials,
        }
    return {
        "job_dir": "mock",
        "total_trials": tot_n,
        "total_passed": tot_p,
        "overall_pass_rate": round(tot_p / tot_n, 4) if tot_n else 0.0,
        "avg_physical_tokens": round(sum(all_vals) / len(all_vals), 1) if all_vals else None,
        "total_physical_tokens": sum(all_vals),
        "missing_token_trials": missing,
        "missing_cost_trials": missing,
        "avg_cost_usd": avg_cost,
        "total_cost_usd": round(avg_cost * tot_n, 6),
        "contracts": {"c1": {"passed": tot_p, "total": tot_n, "rate": 1.0 if pass_all else 0.0}},
        "tasks": tasks,
    }


class TokenGateAndDiagnosisTest(unittest.TestCase):
    def test_big_task_reduction_masking_small_task_increases_is_rejected(self) -> None:
        base = _make_summary({"big": [10000], "s1": [1000], "s2": [1000], "s3": [1000]})
        # big drops -2000 (-20%), s1/s2/s3 each +100 (+10%) -> total 13000 -> 11300 (+13.08% reduction)
        # but task avg delta = (+20 - 10 - 10 - 10)/4 = -2.5% <= 0 -> MUST REJECT!
        cand = _make_summary({"big": [8000], "s1": [1100], "s2": [1100], "s3": [1100]})
        gate = evaluate_six_rule_gate(cand, base, cand_chars=500, base_chars=600)
        self.assertGreater(gate["token_comparison"]["delta_total_pct"], 5.0)
        self.assertLessEqual(gate["token_comparison"]["delta_task_avg_pct"], 0.0)
        self.assertEqual(gate["verdict_code"], "reject")
        self.assertTrue(any("单题物理 Token 相对降幅均值" in r for r in gate["reasons_reject"]))

    def test_short_task_spike_warns_without_false_rejection_and_usd_cost_is_non_gating(self) -> None:
        base = _make_summary({"t_m1": [10000], "t_m2": [10000], "t_tiny": [100]}, avg_cost=0.001)
        # t_m1, t_m2 each drop 15% (10000 -> 8500), t_tiny rises +15% (100 -> 115)
        # total: 20100 -> 17115 (+14.85% >= 5%), task_avg_delta: (+15+15-15)/3 = +5.0% > 0
        # Even if cand avg_cost_usd is higher, USD is display-only and must not reject!
        cand = _make_summary({"t_m1": [8500], "t_m2": [8500], "t_tiny": [115]}, avg_cost=0.005)
        gate = evaluate_six_rule_gate(cand, base, cand_chars=500, base_chars=600, min_token_reduction_pct=5.0)
        self.assertEqual(gate["verdict_code"], "adopt")
        self.assertEqual(len(gate["token_comparison"]["spike_warnings"]), 1)
        self.assertEqual(gate["token_comparison"]["spike_warnings"][0]["task"], "t_tiny")
        self.assertTrue(any("t_tiny" in w for w in gate["warnings"]))

    def test_missing_token_trials_forces_insufficient(self) -> None:
        base = _make_summary({"t1": [1000]})
        cand = _make_summary({"t1": [800]}, missing=1)
        gate = evaluate_six_rule_gate(cand, base, cand_chars=500, base_chars=600)
        self.assertEqual(gate["verdict_code"], "insufficient")
        self.assertTrue(any("缺证" in r for r in gate["reasons_insufficient"]))

    def test_enhance_mode_respects_char_and_token_budgets_only(self) -> None:
        base = _make_summary({"t1": [1000]})
        cand = _make_summary({"t1": [1400]})
        # In enhance mode, chars > base_chars and higher tokens are allowed within explicit budget
        gate_ok = evaluate_six_rule_gate(
            cand,
            base,
            cand_chars=1200,
            base_chars=800,
            goal_mode="enhance",
            max_chars_budget=1500,
            max_tokens_budget=1500,
        )
        self.assertEqual(gate_ok["verdict_code"], "adopt")

        gate_over = evaluate_six_rule_gate(
            cand,
            base,
            cand_chars=1600,
            base_chars=800,
            goal_mode="enhance",
            max_chars_budget=1500,
            max_tokens_budget=1300,
        )
        self.assertEqual(gate_over["verdict_code"], "reject")
        self.assertEqual(len(gate_over["reasons_reject"]), 2)

    def test_dev_verify_and_accept_summarize_cli_produce_identical_gate_verdict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = _make_summary({"t1": [2000, 2000, 2000], "t2": [1000, 1000, 1000]})
            cand = _make_summary({"t1": [1700, 1700, 1700], "t2": [900, 900, 900]})
            trig = {
                "total_trials": 2,
                "total_passed": 2,
                "overall_pass_rate": 1.0,
                "missing_token_trials": 0,
                "missing_cost_trials": 0,
                "contracts": {
                    "false_negative": {"passed": 0, "total": 2, "rate": 0.0},
                    "false_positive": {"passed": 0, "total": 2, "rate": 0.0},
                },
                "tasks": {
                    "tr1": {"attempts": 3, "passed": 3, "trials": [{"tokens_ok": True, "physical_total_tokens": 100}] * 3},
                },
            }
            base_p = root / "base.json"
            cand_p = root / "cand.json"
            trig_b_p = root / "trig_b.json"
            trig_c_p = root / "trig_c.json"
            out_p = root / "cli_gate.json"
            base_p.write_text(json.dumps(base), encoding="utf-8")
            cand_p.write_text(json.dumps(cand), encoding="utf-8")
            trig_b_p.write_text(json.dumps(trig), encoding="utf-8")
            trig_c_p.write_text(json.dumps(trig), encoding="utf-8")

            # Same GoalSpec resolved from manifest.json override
            ext = root / "skills"
            (ext / "gskill").mkdir(parents=True)
            (ext / "gskill" / "SKILL.md").write_text("---\nname: gskill\n---\n# G\n", encoding="utf-8")
            pack_dir = init_test_workspace(name="gpack", upstream_roots=[str(ext)], out_dir=root / "packs" / "gpack")
            pack = load_pack_config(str(pack_dir / "pack.toml"))
            ds_dir = init_skill_scaffold(
                pack_name=pack.name,
                upstream_skill_dir=pack.resolve_upstream_skill_dir("gskill"),
                datasets_dir=pack.datasets_dir,
                skill="gskill",
                goal_mode="prune",
                min_token_reduction_pct=8.0,
                profile="lite",
            )
            self.assertTrue((ds_dir / "manifest.json").is_file())
            goal: GoalSpec = resolve_skill_goal(pack, "gskill")
            self.assertEqual(goal.min_token_reduction_pct, 8.0)

            direct_gate = evaluate_six_rule_gate(
                cand,
                base,
                cand_chars=400,
                base_chars=500,
                trig_cand=trig,
                trig_base=trig,
                goal_mode=goal.goal_mode,
                min_token_reduction_pct=goal.min_token_reduction_pct,
                max_chars_budget=goal.max_chars_budget,
                max_tokens_budget=goal.max_tokens_budget,
            )

            res = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skill_rsi.evaluation.summarize_run",
                    "--compare",
                    str(base_p),
                    str(cand_p),
                    "--trigger-base",
                    str(trig_b_p),
                    "--trigger-cand",
                    str(trig_c_p),
                    "--cand-chars",
                    "400",
                    "--base-chars",
                    "500",
                    "--goal-mode",
                    goal.goal_mode,
                    "--min-token-reduction-pct",
                    str(goal.min_token_reduction_pct),
                    "--out",
                    str(out_p),
                ],
                cwd=str(REPO_ROOT),
                env={**os.environ, "PYTHONPATH": str(SRC_DIR)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            cli_gate = json.loads(out_p.read_text(encoding="utf-8"))["gate"]
            self.assertEqual(cli_gate["verdict_code"], direct_gate["verdict_code"])
            self.assertEqual(cli_gate["reasons_reject"], direct_gate["reasons_reject"])
            self.assertEqual(cli_gate["reasons_insufficient"], direct_gate["reasons_insufficient"])
            self.assertEqual(cli_gate["token_comparison"], direct_gate["token_comparison"])

    def test_diagnosis_json_five_routing_hints(self) -> None:
        base_ok = _make_summary({"t1": [1000], "t2": [1000]})
        cand_ready = _make_summary({"t1": [800], "t2": [800]})
        diag = build_dev_diagnosis_payload(pack="p", skill="s", revision="v1-rc1", cand_summary=cand_ready, base_summary=base_ok)
        self.assertEqual(diag["split"], "dev")
        self.assertEqual(diag["routing_hint"], "ready_to_verify")
        self.assertAlmostEqual(diag["tokens"]["delta_total_pct"], 20.0)

        # baseline 100% pass must still route to linear_fix (prune hasn't run yet)
        self.assertEqual(compute_routing_hint(base_ok, is_baseline_run=True, goal_mode="prune"), "linear_fix")
        # candidate 100% pass with <5% token reduction in prune mode keeps optimizing
        cand_insufficient = _make_summary({"t1": [980], "t2": [980]})
        self.assertEqual(
            compute_routing_hint(cand_insufficient, base_summary=base_ok, goal_mode="prune", min_token_reduction_pct=5.0),
            "linear_fix",
        )

        # linear_fix (1 task failing)
        cand_1fail = _make_summary({"t1": [800], "t2": [800]})
        cand_1fail["tasks"]["t2"]["passed"] = 0
        cand_1fail["overall_pass_rate"] = 0.5
        self.assertEqual(compute_routing_hint(cand_1fail, base_summary=base_ok), "linear_fix")

        # run_gepa (>= 2 tasks failing)
        cand_2fail = _make_summary({"t1": [800], "t2": [800], "t3": [800]}, pass_all=False)
        self.assertEqual(compute_routing_hint(cand_2fail, base_summary=base_ok), "run_gepa")

        # switch_to_enhance (baseline weak < 50% in prune mode)
        weak_base = _make_summary({"t1": [1000], "t2": [1000]}, pass_all=False)
        self.assertEqual(compute_routing_hint(weak_base, is_baseline_run=True, goal_mode="prune"), "switch_to_enhance")

        # consider_deprecate (original <= no_skill)
        ns = _make_summary({"t1": [1000], "t2": [1000]})
        self.assertEqual(compute_routing_hint(base_ok, no_skill_summary=ns, is_baseline_run=True), "consider_deprecate")

    def test_gepa_prefers_lower_physical_tokens_and_blocks_non_dev_diagnosis(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            n_hi_tok = CandidateNode("a", root, None, total_chars=300, avg_physical_tokens=2000.0, overall_pass_rate=1.0)
            n_lo_tok = CandidateNode("b", root, None, total_chars=350, avg_physical_tokens=1200.0, overall_pass_rate=1.0)
            self.assertEqual(pick_best_candidate([n_hi_tok, n_lo_tok]).cand_id, "b")

            orig_dir = root / "orig"
            orig_dir.mkdir()
            (orig_dir / "SKILL.md").write_text("---\nname: x\n---\n# X\n", encoding="utf-8")
            suite = root / "dev_exec"
            (suite / "t1").mkdir(parents=True)
            (suite / "t1" / "task.toml").write_text("name = 'x'\n", encoding="utf-8")

            bad_diag = root / "bad_diag.json"
            bad_diag.write_text(json.dumps({"split": "holdout"}), encoding="utf-8")
            with self.assertRaises(PermissionError):
                run_gepa_evolution(
                    skill_name="x",
                    orig_dir=orig_dir,
                    dev_exec_suite=suite,
                    required_anchors=[],
                    work_dir=root / "w",
                    out_cand_dir=root / "o",
                    run_id="r1",
                    reflect_model="deepseek-reasoner",
                    base_url="http://mock",
                    api_key="k",
                    diagnosis_path=bad_diag,
                    eval_fn=lambda *_a, **_k: {},
                )

    def test_legacy_pilot_summary_compatibility_and_report_export(self) -> None:
        # Legacy summary dicts without `physical_total_tokens` or `missing_token_trials`
        legacy_base = {
            "job_dir": "legacy-orig",
            "total_trials": 2,
            "total_passed": 2,
            "overall_pass_rate": 1.0,
            "missing_cost_trials": 0,
            "avg_cost_usd": 0.002,
            "total_cost_usd": 0.004,
            "contracts": {"ok": {"passed": 2, "total": 2, "rate": 1.0}},
            "tasks": {
                "t1": {
                    "attempts": 2,
                    "passed": 2,
                    "avg_cost_usd": 0.002,
                    "trials": [
                        {"passed": True, "tokens_ok": True, "uncached_in": 400, "cached_in": 400, "output_tokens": 200, "elapsed_s": 4.0},
                        {"passed": True, "tokens_ok": True, "uncached_in": 400, "cached_in": 400, "output_tokens": 200, "elapsed_s": 4.0},
                    ],
                }
            },
        }
        legacy_cand = {
            "job_dir": "legacy-rel",
            "total_trials": 2,
            "total_passed": 2,
            "overall_pass_rate": 1.0,
            "missing_cost_trials": 0,
            "avg_cost_usd": 0.0015,
            "total_cost_usd": 0.003,
            "contracts": {"ok": {"passed": 2, "total": 2, "rate": 1.0}},
            "tasks": {
                "t1": {
                    "attempts": 2,
                    "passed": 2,
                    "avg_cost_usd": 0.0015,
                    "trials": [
                        {"passed": True, "tokens_ok": True, "uncached_in": 300, "cached_in": 350, "output_tokens": 150, "elapsed_s": 3.0},
                        {"passed": True, "tokens_ok": True, "uncached_in": 300, "cached_in": 350, "output_tokens": 150, "elapsed_s": 3.0},
                    ],
                }
            },
        }
        cmp_res = compute_physical_token_comparison(legacy_cand, legacy_base)
        self.assertEqual(cmp_res["base_total_physical_tokens"], 2000)
        self.assertEqual(cmp_res["cand_total_physical_tokens"], 1600)
        self.assertAlmostEqual(cmp_res["delta_total_pct"], 20.0)
        gate = evaluate_six_rule_gate(legacy_cand, legacy_base, cand_chars=100, base_chars=150)
        self.assertEqual(gate["verdict_code"], "adopt")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig_d = root / "orig"
            rel_d = root / "rel"
            orig_d.mkdir()
            rel_d.mkdir()
            (orig_d / "SKILL.md").write_text("---\nname: s\n---\n# Orig\nExtra\n", encoding="utf-8")
            (rel_d / "SKILL.md").write_text("---\nname: s\n---\n# Orig\n", encoding="utf-8")
            for name, doc in (("ex_b.json", legacy_base), ("ex_c.json", legacy_cand), ("tr_b.json", legacy_base), ("tr_c.json", legacy_cand)):
                (root / name).write_text(json.dumps(doc), encoding="utf-8")
            (root / "gate.json").write_text(json.dumps({"gate": gate}), encoding="utf-8")

            out_exp = export_review_pack(
                skill="s",
                version="v1",
                original_dir=orig_d,
                release_dir=rel_d,
                holdout_exec_orig=root / "ex_b.json",
                holdout_exec_rel=root / "ex_c.json",
                holdout_trig_orig=root / "tr_b.json",
                holdout_trig_rel=root / "tr_c.json",
                gate_json=root / "gate.json",
                change_summary="精简冗余",
                out_dir=root / "export",
            )
            report_txt = (out_exp / "REPORT.md").read_text(encoding="utf-8")
            self.assertIn("物理总 Token（主指标）", report_txt)
            self.assertIn("净降幅 +20.00%", report_txt)
            self.assertIn("费用参考（辅助展示）", report_txt)


if __name__ == "__main__":
    unittest.main()
