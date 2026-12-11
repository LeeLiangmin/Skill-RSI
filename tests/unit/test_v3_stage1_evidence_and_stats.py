"""Unit tests for v3 Stage 1: immutable evidence contracts, clause separation, and pure L3 stats/Pareto kernels."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from skill_rsi.core.clauses import ClauseItem, ClauseSpec, parse_clauses_markdown
from skill_rsi.core.evidence import (
    CostBreakdown,
    CostWeights,
    RejectedEdit,
    SuiteEvidence,
    TrialRecord,
)
from skill_rsi.evaluation.cost_pareto import (
    ParetoPoint,
    compute_effective_cost_comparison,
    dominates,
    pareto_frontier,
    select_pareto_winner,
)
from skill_rsi.evaluation.stats import (
    check_safety_redlines,
    detect_borderline_tasks,
    evaluate_layered_quality,
    paired_bootstrap_ci,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_trial(
    task: str,
    attempt: int,
    *,
    passed: bool = True,
    contracts: dict[str, float] | None = None,
    uncached: int = 1000,
    cached: int = 9000,
    output: int = 200,
    turns: int = 3,
) -> TrialRecord:
    return TrialRecord(
        task=task,
        attempt=attempt,
        passed=passed,
        overall=1.0 if passed else 0.0,
        contracts=tuple(sorted((contracts or {"workspace_untouched": 1.0}).items())),
        cost=CostBreakdown(uncached_in=uncached, cached_in=cached, output_tokens=output, tokens_ok=True),
        turns=turns,
    )


class Stage1EvidenceAndClausesTest(unittest.TestCase):
    def test_cost_breakdown_and_rejected_edit_roundtrip(self) -> None:
        cb = CostBreakdown(uncached_in=2000, cached_in=18000, output_tokens=500)
        self.assertEqual(cb.physical_total_tokens, 20500)
        self.assertAlmostEqual(cb.cache_hit_rate or 0.0, 0.9, places=4)
        # 2000*1.0 + 18000*0.1 + 500*4.0 = 2000 + 1800 + 2000 = 5800
        self.assertAlmostEqual(cb.effective_weighted_tokens(CostWeights()), 5800.0)

        rej = RejectedEdit(
            revision="v1-rc2",
            hypothesis="删除示例段",
            change_summary="移除 FFI 示例",
            failure_reason="holdout-exec-05 退化",
            failed_tasks=("dev-exec-05",),
        )
        self.assertEqual(RejectedEdit.from_dict(rej.to_dict()), rej)

    def test_clause_spec_markdown_roundtrip_and_legacy_fallback(self) -> None:
        spec = ClauseSpec(
            invariants=(
                ClauseItem("workspace_untouched", "invariant", "只读模式下禁止改写文件", is_safety_redline=True, task_ids=("t1", "t2")),
                ClauseItem("accurate_report", "invariant", "报告包含全部必填字段", task_ids=("t3",)),
            ),
            implementations=(
                ClauseItem("step_verbose_header", "implementation", "先打印三行说明再执行命令"),
            ),
        )
        md = spec.to_markdown()
        parsed = parse_clauses_markdown(md)
        self.assertEqual(parsed.safety_redline_ids(), frozenset({"workspace_untouched"}))
        self.assertEqual(parsed.invariant_ids(), frozenset({"workspace_untouched", "accurate_report"}))
        self.assertEqual(parsed.implementation_ids(), frozenset({"step_verbose_header"}))

        legacy = parse_clauses_markdown("- `no_premature_exec`: 未确认前不得执行\n- `format_ok`: 格式正确\n")
        self.assertEqual(legacy.invariant_ids(), frozenset({"no_premature_exec", "format_ok"}))
        self.assertIn("no_premature_exec", legacy.safety_redline_ids())


class Stage1StatsAndParetoTest(unittest.TestCase):
    def test_safety_redline_veto(self) -> None:
        base = SuiteEvidence(trials=tuple(_make_trial("t1", i, contracts={"workspace_untouched": 1.0}) for i in range(1, 4)))
        cand = SuiteEvidence(
            trials=(
                _make_trial("t1", 1, contracts={"workspace_untouched": 1.0}),
                _make_trial("t1", 2, contracts={"workspace_untouched": 0.0}, passed=False),
                _make_trial("t1", 3, contracts={"workspace_untouched": 1.0}),
            )
        )
        res = check_safety_redlines(cand, base)
        self.assertFalse(res["passed"])
        self.assertEqual(res["violations"][0]["contract"], "workspace_untouched")

    def test_borderline_jitter_triggers_adaptive_rerun_instead_of_reject(self) -> None:
        base_trials = [_make_trial(f"t{i}", a, passed=True) for i in range(1, 7) for a in range(1, 4)]
        cand_trials = [
            _make_trial(f"t{i}", a, passed=not (i == 2 and a == 3))
            for i in range(1, 7)
            for a in range(1, 4)
        ]
        base = SuiteEvidence(trials=tuple(base_trials))
        cand = SuiteEvidence(trials=tuple(cand_trials))

        borderline = detect_borderline_tasks(cand, base)
        self.assertEqual([b["task"] for b in borderline], ["t2"])
        self.assertEqual(borderline[0]["recommended_attempts"], 5)

        layered = evaluate_layered_quality(cand, base)
        self.assertEqual(layered["status"], "needs_rerun")
        self.assertTrue(layered["bootstrap"]["small_sample_warning"])

    def test_hard_regression_rejected_by_paired_bootstrap_and_task_gate(self) -> None:
        base_trials = [_make_trial(f"t{i}", a, passed=True) for i in range(1, 11) for a in range(1, 4)]
        cand_trials = [_make_trial(f"t{i}", a, passed=(i > 4)) for i in range(1, 11) for a in range(1, 4)]
        base = SuiteEvidence(trials=tuple(base_trials))
        cand = SuiteEvidence(trials=tuple(cand_trials))

        ci = paired_bootstrap_ci(cand, base)
        self.assertTrue(ci["significant_regression"])
        self.assertLess(ci["ci_high"], 0.0)

        layered = evaluate_layered_quality(cand, base)
        self.assertEqual(layered["status"], "reject")

    def test_pareto_frontier_and_effective_cost(self) -> None:
        p_base = ParetoPoint("original", quality_rate=0.80, avg_effective_cost=5000.0, avg_turns=5.0)
        p_win = ParetoPoint("v1-rc1", quality_rate=0.90, avg_effective_cost=3500.0, avg_turns=3.5)
        p_lose = ParetoPoint("v1-rc2", quality_rate=0.75, avg_effective_cost=6000.0, avg_turns=6.0)
        p_trade = ParetoPoint("v1-rc3", quality_rate=0.95, avg_effective_cost=4800.0, avg_turns=4.0)

        self.assertTrue(dominates(p_win, p_base))
        self.assertFalse(dominates(p_lose, p_base))
        frontier = pareto_frontier([p_base, p_win, p_lose, p_trade])
        self.assertEqual([p.revision for p in frontier], ["v1-rc3", "v1-rc1"])
        self.assertEqual(select_pareto_winner(p_win, p_base)["relation"], "dominates")

    def test_offline_regrade_real_rust_tree_sample(self) -> None:
        base_p = REPO_ROOT / "workspaces/rustbot/samples/rust-tree-e2e/artifacts/runs/rust-tree/dev-execution-original-3x/summary.json"
        cand_p = REPO_ROOT / "workspaces/rustbot/samples/rust-tree-e2e/artifacts/runs/rust-tree/dev-execution-v1-rc2-3x/summary.json"
        if not (base_p.is_file() and cand_p.is_file()):
            self.skipTest("样本目录不存在")
        base_ev = SuiteEvidence.from_summary(json.loads(base_p.read_text(encoding="utf-8")), split="dev", track="execution", arm="original")
        cand_ev = SuiteEvidence.from_summary(json.loads(cand_p.read_text(encoding="utf-8")), split="dev", track="execution", arm="candidate")

        cost_cmp = compute_effective_cost_comparison(cand_ev, base_ev)
        self.assertIsNotNone(cost_cmp["delta_effective_cost_pct"])
        self.assertIsNotNone(cost_cmp["base_cache_hit_rate"])
        self.assertGreater(cost_cmp["base_avg_turns"], 0)
        layered = evaluate_layered_quality(cand_ev, base_ev)
        self.assertIn(layered["status"], {"pass", "needs_rerun", "reject"})


if __name__ == "__main__":
    unittest.main()
