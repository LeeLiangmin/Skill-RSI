"""Pure-computation L3 cache-aware effective cost and 3D Pareto frontier evaluation."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from skill_rsi.core.evidence import DEFAULT_COST_WEIGHTS, CostWeights, SuiteEvidence


@dataclass(frozen=True)
class ParetoPoint:
    """3D efficiency/quality point: maximize quality, minimize effective cost and turns."""

    revision: str
    quality_rate: float
    avg_effective_cost: float
    avg_turns: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "revision": self.revision,
            "quality_rate": round(self.quality_rate, 4),
            "avg_effective_cost": round(self.avg_effective_cost, 2),
            "avg_turns": round(self.avg_turns, 2),
        }


def compute_effective_cost_comparison(
    cand: SuiteEvidence,
    base: SuiteEvidence,
    *,
    weights: CostWeights = DEFAULT_COST_WEIGHTS,
    spike_warn_pct: float = 15.0,
) -> dict[str, Any]:
    """Compare cache-aware effective weighted cost, physical tokens, and average turns."""

    def _agg(ev: SuiteEvidence) -> dict[str, Any]:
        valid = [t for t in ev.trials if t.cost.tokens_ok]
        eff_total = sum(t.cost.effective_weighted_tokens(weights) for t in valid)
        phys_total = sum(t.cost.physical_total_tokens for t in valid)
        in_total = sum(t.cost.total_input_tokens for t in valid)
        cached_total = sum(t.cost.cached_in for t in valid)
        turns_vals = [t.turns for t in ev.trials if t.turns > 0]
        return {
            "valid_trials": len(valid),
            "total_effective_cost": eff_total,
            "avg_effective_cost": (eff_total / len(valid)) if valid else None,
            "total_physical_tokens": phys_total,
            "avg_physical_tokens": (phys_total / len(valid)) if valid else None,
            "cache_hit_rate": (cached_total / in_total) if in_total > 0 else None,
            "avg_turns": (sum(turns_vals) / len(turns_vals)) if turns_vals else 0.0,
        }

    b_agg = _agg(base)
    c_agg = _agg(cand)

    delta_eff_pct: float | None = None
    if b_agg["avg_effective_cost"] and c_agg["avg_effective_cost"] is not None:
        delta_eff_pct = round(
            (b_agg["avg_effective_cost"] - c_agg["avg_effective_cost"]) / b_agg["avg_effective_cost"] * 100.0,
            2,
        )

    delta_phys_pct: float | None = None
    if b_agg["avg_physical_tokens"] and c_agg["avg_physical_tokens"] is not None:
        delta_phys_pct = round(
            (b_agg["avg_physical_tokens"] - c_agg["avg_physical_tokens"]) / b_agg["avg_physical_tokens"] * 100.0,
            2,
        )

    delta_turns_pct: float | None = None
    if b_agg["avg_turns"] > 0:
        delta_turns_pct = round((b_agg["avg_turns"] - c_agg["avg_turns"]) / b_agg["avg_turns"] * 100.0, 2)

    base_by_task = base.by_task()
    cand_by_task = cand.by_task()
    per_task: dict[str, Any] = {}
    spike_warnings: list[dict[str, Any]] = []
    for task in sorted(set(base_by_task) & set(cand_by_task)):
        b_valid = [t.cost.effective_weighted_tokens(weights) for t in base_by_task[task] if t.cost.tokens_ok]
        c_valid = [t.cost.effective_weighted_tokens(weights) for t in cand_by_task[task] if t.cost.tokens_ok]
        if not b_valid or not c_valid:
            continue
        b_avg = sum(b_valid) / len(b_valid)
        c_avg = sum(c_valid) / len(c_valid)
        if b_avg <= 0:
            continue
        red_pct = (b_avg - c_avg) / b_avg * 100.0
        per_task[task] = {
            "base_avg_effective_cost": round(b_avg, 1),
            "cand_avg_effective_cost": round(c_avg, 1),
            "reduction_pct": round(red_pct, 2),
        }
        if -red_pct > spike_warn_pct:
            spike_warnings.append(
                {
                    "task": task,
                    "base_avg_effective_cost": round(b_avg, 1),
                    "cand_avg_effective_cost": round(c_avg, 1),
                    "increase_pct": round(-red_pct, 2),
                }
            )

    return {
        "weights": {
            "uncached_input_weight": weights.uncached_input_weight,
            "cached_input_weight": weights.cached_input_weight,
            "output_weight": weights.output_weight,
        },
        "base_avg_effective_cost": round(b_agg["avg_effective_cost"], 2) if b_agg["avg_effective_cost"] is not None else None,
        "cand_avg_effective_cost": round(c_agg["avg_effective_cost"], 2) if c_agg["avg_effective_cost"] is not None else None,
        "delta_effective_cost_pct": delta_eff_pct,
        "base_avg_physical_tokens": round(b_agg["avg_physical_tokens"], 1) if b_agg["avg_physical_tokens"] is not None else None,
        "cand_avg_physical_tokens": round(c_agg["avg_physical_tokens"], 1) if c_agg["avg_physical_tokens"] is not None else None,
        "delta_physical_tokens_pct": delta_phys_pct,
        "base_cache_hit_rate": round(b_agg["cache_hit_rate"], 4) if b_agg["cache_hit_rate"] is not None else None,
        "cand_cache_hit_rate": round(c_agg["cache_hit_rate"], 4) if c_agg["cache_hit_rate"] is not None else None,
        "base_avg_turns": round(b_agg["avg_turns"], 2),
        "cand_avg_turns": round(c_agg["avg_turns"], 2),
        "delta_turns_pct": delta_turns_pct,
        "spike_warnings": spike_warnings,
        "per_task": per_task,
    }


def dominates(a: ParetoPoint, b: ParetoPoint, *, eps: float = 1e-9) -> bool:
    """Return True if point `a` Pareto-dominates `b` across (quality ↑, cost ↓, turns ↓)."""
    not_worse = (
        a.quality_rate >= b.quality_rate - eps
        and a.avg_effective_cost <= b.avg_effective_cost + eps
        and a.avg_turns <= b.avg_turns + eps
    )
    strictly_better = (
        a.quality_rate > b.quality_rate + eps
        or a.avg_effective_cost < b.avg_effective_cost - eps
        or a.avg_turns < b.avg_turns - eps
    )
    return not_worse and strictly_better


def pareto_frontier(points: Sequence[ParetoPoint], *, eps: float = 1e-9) -> list[ParetoPoint]:
    """Return non-dominated Pareto frontier sorted by quality desc, cost asc, turns asc."""
    frontier = [
        p for i, p in enumerate(points) if not any(dominates(q, p, eps=eps) for j, q in enumerate(points) if i != j)
    ]
    return sorted(frontier, key=lambda p: (-p.quality_rate, p.avg_effective_cost, p.avg_turns, p.revision))


def select_pareto_winner(cand: ParetoPoint, base: ParetoPoint, *, eps: float = 1e-9) -> dict[str, Any]:
    """Compare candidate against baseline on the 3D Pareto plane."""
    if dominates(cand, base, eps=eps):
        relation = "dominates"
    elif dominates(base, cand, eps=eps):
        relation = "dominated"
    elif (
        abs(cand.quality_rate - base.quality_rate) <= eps
        and abs(cand.avg_effective_cost - base.avg_effective_cost) <= eps
        and abs(cand.avg_turns - base.avg_turns) <= eps
    ):
        relation = "equal"
    else:
        relation = "tradeoff"

    return {
        "relation": relation,
        "candidate": cand.to_dict(),
        "baseline": base.to_dict(),
        "quality_delta": round(cand.quality_rate - base.quality_rate, 4),
        "effective_cost_delta": round(cand.avg_effective_cost - base.avg_effective_cost, 2),
        "turns_delta": round(cand.avg_turns - base.avg_turns, 2),
    }
