"""Pareto frontier selection, minibatch sampling, and candidate ranking primitives."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from skill_rsi.evaluation.token_metrics import summary_physical_token_stats


@dataclass
class CandidateNode:
    cand_id: str
    skill_dir: Path
    parent_id: str | None
    merged_from: list[str] = field(default_factory=list)
    generation: int = 0
    total_chars: int = 0
    task_scores: dict[str, float] = field(default_factory=dict)
    overall_pass_rate: float = 0.0
    avg_cost_usd: float | None = None
    avg_physical_tokens: float = 0.0
    tool_efficiency_score: float | None = None
    summary_path: Path | None = None
    diagnosis: str = ""
    changes_summary: str = ""


def compute_pareto_frontier(nodes: list[CandidateNode], all_tasks: list[str]) -> list[CandidateNode]:
    """Return candidates that sit on the per-task Pareto frontier (GEPA core selection)."""
    if not nodes:
        return []
    frontier_ids: set[str] = set()

    for t in all_tasks:
        best_score = max((n.task_scores.get(t, 0.0) for n in nodes), default=0.0)
        top_for_t = [n for n in nodes if n.task_scores.get(t, 0.0) >= best_score - 1e-9]
        if top_for_t:
            min_chars_among_top = min(n.total_chars for n in top_for_t)
            for n in top_for_t:
                if (
                    n.total_chars <= min_chars_among_top * 1.05
                    or n.overall_pass_rate >= max(x.overall_pass_rate for x in top_for_t) - 1e-9
                ):
                    frontier_ids.add(n.cand_id)

    for a in nodes:
        dominated = False
        for b in nodes:
            if a.cand_id == b.cand_id:
                continue
            if (
                b.overall_pass_rate >= a.overall_pass_rate - 1e-9
                and b.total_chars <= a.total_chars
                and (b.overall_pass_rate > a.overall_pass_rate + 1e-9 or b.total_chars < a.total_chars)
            ):
                dominated = True
                break
        if not dominated:
            frontier_ids.add(a.cand_id)

    return [n for n in nodes if n.cand_id in frontier_ids]


def sample_pareto_parent(
    frontier: list[CandidateNode],
    all_tasks: list[str],
    rng: random.Random,
) -> CandidateNode:
    """Sample a parent candidate weighted by how many tasks it leads on the Pareto frontier."""
    if len(frontier) == 1:
        return frontier[0]
    weights: list[float] = []
    for n in frontier:
        lead_cnt = 0
        for t in all_tasks:
            best_s = max(x.task_scores.get(t, 0.0) for x in frontier)
            if n.task_scores.get(t, 0.0) >= best_s - 1e-9:
                lead_cnt += 1
        weights.append(float(lead_cnt) + 1.0)
    return rng.choices(frontier, weights=weights, k=1)[0]


def select_minibatch(
    parent: CandidateNode,
    all_tasks: list[str],
    batch_size: int,
    rng: random.Random,
) -> list[str]:
    """Prioritize failing tasks of parent, topped up with passing tasks to guard against regression."""
    failing = [t for t in all_tasks if parent.task_scores.get(t, 0.0) < 1.0]
    passing = [t for t in all_tasks if parent.task_scores.get(t, 0.0) >= 1.0]
    rng.shuffle(failing)
    rng.shuffle(passing)
    picked = failing[:batch_size]
    if len(picked) < batch_size:
        picked.extend(passing[: batch_size - len(picked)])
    return sorted(picked)


def find_complementary_merge_pair(
    frontier: list[CandidateNode],
    all_tasks: list[str],
) -> tuple[CandidateNode, CandidateNode] | None:
    """Find two frontier nodes where each beats the other on at least one task or objective."""
    if len(frontier) < 2:
        return None
    for i in range(len(frontier)):
        for j in range(i + 1, len(frontier)):
            a, b = frontier[i], frontier[j]
            a_wins_task = any(a.task_scores.get(t, 0.0) > b.task_scores.get(t, 0.0) + 1e-9 for t in all_tasks)
            b_wins_task = any(b.task_scores.get(t, 0.0) > a.task_scores.get(t, 0.0) + 1e-9 for t in all_tasks)
            if a_wins_task and b_wins_task:
                return a, b
            if (a.overall_pass_rate > b.overall_pass_rate + 1e-9 and b.total_chars < a.total_chars) or (
                b.overall_pass_rate > a.overall_pass_rate + 1e-9 and a.total_chars < b.total_chars
            ):
                return a, b
    return None


def pick_best_candidate(nodes: list[CandidateNode]) -> CandidateNode:
    """Pick best candidate: highest pass rate -> lowest avg physical tokens -> shortest chars -> lowest cost."""

    def _key(n: CandidateNode) -> tuple[float, float, int, float]:
        cost = n.avg_cost_usd if n.avg_cost_usd is not None else 999.0
        phys = n.avg_physical_tokens if n.avg_physical_tokens > 0 else float("inf")
        return (-n.overall_pass_rate, phys, n.total_chars, cost)

    return min(nodes, key=_key)


def extract_avg_physical_tokens(summary: dict[str, Any]) -> float:
    avg_val = summary_physical_token_stats(summary).get("avg_physical_tokens")
    return float(avg_val) if avg_val is not None else 0.0
