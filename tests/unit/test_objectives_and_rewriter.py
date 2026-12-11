#!/usr/bin/env python3
"""Unit tests for unified Objective modes, split GEPA submodules, and DiagnosisGuidedRewriter."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.core.models import GoalSpec  # noqa: E402
from skill_rsi.core.objectives import build_objective  # noqa: E402
from skill_rsi.evaluation.diagnosis import compute_routing_hint  # noqa: E402
from skill_rsi.evaluation.gate import evaluate_six_rule_gate  # noqa: E402
from skill_rsi.evaluation.static_gate import evaluate_static_gate  # noqa: E402
from skill_rsi.strategies.diagnosis_rewriter import DiagnosisGuidedRewriter  # noqa: E402
from skill_rsi.strategies.gepa import CandidateNode, apply_bounded_edits  # noqa: E402
from skill_rsi.strategies.pareto import compute_pareto_frontier  # noqa: E402
from skill_rsi.strategies.patcher import extract_frontmatter  # noqa: E402
from skill_rsi.strategies.reflector import parse_llm_json  # noqa: E402


def _make_summary(pass_rate: float, phys_tok: int, passed: int = 1, attempts: int = 1) -> dict:
    return {
        "total_trials": attempts,
        "total_passed": passed,
        "overall_pass_rate": pass_rate,
        "avg_physical_tokens": float(phys_tok),
        "total_physical_tokens": phys_tok * attempts,
        "missing_token_trials": 0,
        "contracts": {"workspace_ready": {"passed": passed, "total": attempts, "rate": pass_rate}},
        "tasks": {
            "t1": {
                "attempts": attempts,
                "passed": passed,
                "avg_physical_tokens": float(phys_tok),
                "trials": [{"passed": pass_rate >= 1.0, "tokens_ok": True, "physical_total_tokens": phys_tok}] * attempts,
            }
        },
    }


class ObjectivesAndRewriterTest(unittest.TestCase):
    def test_four_objective_modes_in_static_and_dynamic_gates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig = root / "orig"
            cand = root / "cand"
            orig.mkdir()
            cand.mkdir()
            (orig / "SKILL.md").write_text("---\nname: s\n---\n# S\nSHORT\n", encoding="utf-8")
            (cand / "SKILL.md").write_text("---\nname: s\n---\n# S\nSHORT AND EXTRA FIXES\n", encoding="utf-8")

            sg_prune = evaluate_static_gate(cand, orig, goal_mode="prune")
            self.assertFalse(sg_prune["passed"])

            sg_repair = evaluate_static_gate(cand, orig, goal_mode="repair")
            self.assertTrue(sg_repair["passed"])

            sg_adapt = evaluate_static_gate(cand, orig, goal_mode="adapt", max_chars_budget=500)
            self.assertTrue(sg_adapt["passed"])

        # repair mode requires raising pass_rate when baseline < 1.0
        base_fail = _make_summary(0.0, 1000, passed=0, attempts=1)
        cand_still_fail = _make_summary(0.0, 900, passed=0, attempts=1)
        cand_fixed = _make_summary(1.0, 1100, passed=1, attempts=1)

        g_rep_bad = evaluate_six_rule_gate(cand_still_fail, base_fail, 120, 100, goal_mode="repair")
        self.assertEqual(g_rep_bad["verdict_code"], "reject")
        self.assertTrue(any("修复模式未提升总体通过率" in r for r in g_rep_bad["reasons_reject"]))

        g_rep_ok = evaluate_six_rule_gate(cand_fixed, base_fail, 120, 100, goal_mode="repair")
        self.assertEqual(g_rep_ok["verdict_code"], "adopt")

        # adapt mode allows maintaining pass_rate with optional token budget
        base_ok = _make_summary(1.0, 1000, passed=1, attempts=1)
        cand_adapt = _make_summary(1.0, 1050, passed=1, attempts=1)
        g_adapt_ok = evaluate_six_rule_gate(
            cand_adapt, base_ok, 120, 100, goal_mode="adapt", max_tokens_budget=1200
        )
        self.assertEqual(g_adapt_ok["verdict_code"], "adopt")

        g_adapt_over = evaluate_six_rule_gate(
            cand_adapt, base_ok, 120, 100, goal_mode="adapt", max_tokens_budget=1000
        )
        self.assertEqual(g_adapt_over["verdict_code"], "reject")

        self.assertEqual(build_objective(GoalSpec(goal_mode="repair")).mode, "repair")
        self.assertEqual(compute_routing_hint(cand_fixed, base_fail, gate=g_rep_ok, goal_mode="repair"), "ready_to_verify")

    def test_split_gepa_submodules_work_independently(self) -> None:
        self.assertEqual(extract_frontmatter("---\nname: a\n---\nbody"), "name: a")
        parsed = parse_llm_json('{"diagnosis":"d","changes_summary":"c","edits":[{"target":"x","replacement":"y"}]}')
        self.assertEqual(len(parsed["edits"]), 1)
        n = CandidateNode(cand_id="c1", skill_dir=Path("."), parent_id=None, total_chars=10, task_scores={"t1": 1.0})
        self.assertEqual(len(compute_pareto_frontier([n], ["t1"])), 1)
        self.assertTrue(callable(apply_bounded_edits))

    def test_diagnosis_guided_rewriter_guards_and_applies_edits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig = root / "orig"
            orig.mkdir()
            (orig / "SKILL.md").write_text(
                "---\nname: rw-skill\ndescription: keep exact.\n---\n# RW\nANCHOR_REQ\nVERBOSE_LINE\n",
                encoding="utf-8",
            )

            bad_diag = root / "holdout-diag.json"
            bad_diag.write_text(json.dumps({"split": "holdout"}), encoding="utf-8")
            rw = DiagnosisGuidedRewriter(
                reflect_fn=lambda *_a: (
                    {"diagnosis": "ok", "changes_summary": "trim", "edits": [{"file": "SKILL.md", "target": "VERBOSE_LINE\n", "replacement": ""}]},
                    {"prompt_tokens": 10, "completion_tokens": 5},
                )
            )
            with self.assertRaises(PermissionError):
                rw.optimize(skill="rw-skill", orig_dir=orig, out_cand_dir=root / "c0", revision="v1-rc1", diagnosis_path=bad_diag)

            dev_diag = root / "dev-diag.json"
            dev_diag.write_text(
                json.dumps({"split": "dev", "goal": {"goal_mode": "prune"}, "ability": {"overall_pass_rate": 1.0, "failed_tasks": []}, "tokens": {"delta_total_pct": 1.0}, "routing_hint": "linear_fix"}),
                encoding="utf-8",
            )
            doc = json.loads(dev_diag.read_text(encoding="utf-8"))
            doc["ability"].update(
                failed_tasks=[{"task": "dev-1", "contract_observations": [
                    {"attempt": 2, "contract": "report_fields", "actual_score": 0.0,
                     "expected_score": 1.0, "raw": "SECRET-NESTED"}
                ]}],
                failure_evidence=[{"task": "dev-1", "reply_preview": "SECRET-REPLY",
                                   "files": {"report.txt": "SECRET-FILE"}}],
            )
            dev_diag.write_text(json.dumps(doc), encoding="utf-8")
            original_reflect = rw.reflect_fn

            def check_prompt(*args):
                prompt = args[-1]
                self.assertNotIn("SECRET-", prompt)
                self.assertIn('"contract": "report_fields"', prompt)
                return original_reflect(*args)

            rw.reflect_fn = check_prompt
            res = rw.optimize(
                skill="rw-skill",
                orig_dir=orig,
                out_cand_dir=root / "c1",
                revision="v1-rc1",
                diagnosis_path=dev_diag,
                extra={"required_anchors": ["ANCHOR_REQ"]},
            )
            self.assertTrue((res.candidate_dir / "SKILL.md").is_file())
            self.assertTrue((res.candidate_dir / "CHANGELOG.md").is_file())
            from skill_rsi.evaluation.static_gate import evaluate_static_gate

            sg = evaluate_static_gate(res.candidate_dir, baseline_dir=orig, anchors=["ANCHOR_REQ"])
            self.assertTrue(sg["passed"], sg)
            self.assertNotIn("VERBOSE_LINE", (res.candidate_dir / "SKILL.md").read_text(encoding="utf-8"))

            # Frontmatter mutation must be rejected when lock_frontmatter=True
            rw_fm = DiagnosisGuidedRewriter(
                reflect_fn=lambda *_a: (
                    {"diagnosis": "bad", "changes_summary": "chg fm", "edits": [{"file": "SKILL.md", "target": "keep exact.", "replacement": "changed."}]},
                    {"prompt_tokens": 5, "completion_tokens": 5},
                )
            )
            with self.assertRaises(ValueError):
                rw_fm.optimize(
                    skill="rw-skill",
                    orig_dir=orig,
                    out_cand_dir=root / "c2",
                    revision="v1-rc2",
                    diagnosis_path=dev_diag,
                    extra={"required_anchors": ["ANCHOR_REQ"]},
                )

            # Consumes dev-judge qualitative feedback and rejects holdout judge leakage
            prompts_seen: list[str] = []

            def _capture_reflect(_base, _key, _model, _sys, uprompt):
                prompts_seen.append(uprompt)
                return (
                    {"diagnosis": "fix", "changes_summary": "trim", "edits": [{"file": "SKILL.md", "target": "VERBOSE_LINE\n", "replacement": ""}]},
                    {"prompt_tokens": 10, "completion_tokens": 5},
                )

            dj_dev = root / "dev-judge-v1-rc1.json"
            dj_dev.write_text(
                json.dumps({
                    "reproducible_regressions": ["dev-exec-03-plan"],
                    "pairs": [{"task": "dev-exec-03-plan", "winner": "original", "reason": "计划阶段堆叠过多 none 字段"}],
                }),
                encoding="utf-8",
            )
            res_dj = DiagnosisGuidedRewriter(reflect_fn=_capture_reflect).optimize(
                skill="rw-skill",
                orig_dir=orig,
                out_cand_dir=root / "c3",
                revision="v1-rc3",
                diagnosis_path=dev_diag,
                extra={"required_anchors": ["ANCHOR_REQ"], "dev_judge_path": dj_dev},
            )
            self.assertEqual(res_dj.metadata["dev_judge_regressions"], 1)
            self.assertIn("计划阶段堆叠过多 none 字段", prompts_seen[0])

            dj_holdout = root / "dev-judge-leak.json"
            dj_holdout.write_text(
                json.dumps({"reproducible_regressions": ["holdout-exec-01"], "pairs": []}),
                encoding="utf-8",
            )
            with self.assertRaises(PermissionError):
                DiagnosisGuidedRewriter(reflect_fn=_capture_reflect).optimize(
                    skill="rw-skill",
                    orig_dir=orig,
                    out_cand_dir=root / "c4",
                    revision="v1-rc4",
                    diagnosis_path=dev_diag,
                    extra={"required_anchors": ["ANCHOR_REQ"], "dev_judge_path": dj_holdout},
                )


if __name__ == "__main__":
    unittest.main()
