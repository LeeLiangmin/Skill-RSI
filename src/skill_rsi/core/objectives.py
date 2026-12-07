"""Unified optimization Objective abstraction supporting `prune`, `enhance`, `repair`, and `adapt`."""

from __future__ import annotations

from typing import Any, Protocol

from .models import GoalSpec

SUPPORTED_GOAL_MODES = ("prune", "enhance", "repair", "adapt")


class Objective(Protocol):
    """Strategy-independent optimization objective contract consumed by L3 gates."""

    mode: str

    def check_static(
        self,
        *,
        cand_chars: int | None,
        base_chars: int | None,
        max_chars_budget: int | None = None,
    ) -> list[str]: ...

    def check_dynamic(
        self,
        *,
        cand: dict[str, Any],
        base: dict[str, Any],
        tok_cmp: dict[str, Any],
    ) -> tuple[list[str], list[str]]: ...


def _check_optional_tokens_budget(
    *,
    mode_label: str,
    tok_cmp: dict[str, Any],
    max_tokens_budget: int | None,
) -> tuple[list[str], list[str]]:
    rejects: list[str] = []
    insufficients: list[str] = []
    if max_tokens_budget is not None:
        c_avg = tok_cmp.get("cand_avg_physical_tokens")
        if c_avg is None:
            insufficients.append(f"{mode_label}配置了 max_tokens_budget，但缺少物理 Token 统计")
        elif float(c_avg) > max_tokens_budget:
            rejects.append(f"{mode_label}物理总 Token 均值超预算: {float(c_avg):.1f} > {max_tokens_budget}")
    return rejects, insufficients


class PruneObjective:
    """Reduce physical total tokens while preserving all capabilities and staying <= baseline chars."""

    mode = "prune"

    def __init__(self, goal: GoalSpec) -> None:
        self.goal = goal

    def check_static(
        self,
        *,
        cand_chars: int | None,
        base_chars: int | None,
        max_chars_budget: int | None = None,
    ) -> list[str]:
        reasons: list[str] = []
        eff_max = max_chars_budget if max_chars_budget is not None else self.goal.max_chars_budget
        if cand_chars is not None and base_chars is not None and cand_chars > base_chars:
            reasons.append(f"长度超限: {cand_chars} > {base_chars}")
        if eff_max is not None and cand_chars is not None and cand_chars > eff_max:
            reasons.append(f"字符数超出显式预算: {cand_chars} > {eff_max}")
        return reasons

    def check_dynamic(
        self,
        *,
        cand: dict[str, Any],
        base: dict[str, Any],
        tok_cmp: dict[str, Any],
    ) -> tuple[list[str], list[str]]:
        rejects: list[str] = []
        insufficients: list[str] = []
        if tok_cmp.get("delta_total_pct") is None or tok_cmp.get("delta_task_avg_pct") is None:
            insufficients.append("缺少完整执行物理 Token 对比统计，无法验证精简净降幅")
            return rejects, insufficients
        if float(tok_cmp["delta_total_pct"]) < self.goal.min_token_reduction_pct:
            rejects.append(
                f"物理总 Token 整套降幅不足: {tok_cmp['delta_total_pct']:+.2f}% < 目标阈值 {self.goal.min_token_reduction_pct:.2f}%"
            )
        if float(tok_cmp["delta_task_avg_pct"]) <= 0.0:
            rejects.append(
                f"单题物理 Token 相对降幅均值未达正收益: {tok_cmp['delta_task_avg_pct']:+.2f}% <= 0.00%"
            )
        return rejects, insufficients


class EnhanceObjective:
    """Improve capability within locked character and physical token budgets."""

    mode = "enhance"

    def __init__(self, goal: GoalSpec) -> None:
        self.goal = goal

    def check_static(
        self,
        *,
        cand_chars: int | None,
        base_chars: int | None,
        max_chars_budget: int | None = None,
    ) -> list[str]:
        eff_max = max_chars_budget if max_chars_budget is not None else self.goal.max_chars_budget
        if eff_max is not None and cand_chars is not None and cand_chars > eff_max:
            return [f"补强模式字符数超预算: {cand_chars} > {eff_max}"]
        return []

    def check_dynamic(
        self,
        *,
        cand: dict[str, Any],
        base: dict[str, Any],
        tok_cmp: dict[str, Any],
    ) -> tuple[list[str], list[str]]:
        return _check_optional_tokens_budget(
            mode_label="补强模式",
            tok_cmp=tok_cmp,
            max_tokens_budget=self.goal.max_tokens_budget,
        )


class RepairObjective:
    """Fix failing tasks/regressions while preserving passing contracts and optional budgets."""

    mode = "repair"

    def __init__(self, goal: GoalSpec) -> None:
        self.goal = goal

    def check_static(
        self,
        *,
        cand_chars: int | None,
        base_chars: int | None,
        max_chars_budget: int | None = None,
    ) -> list[str]:
        eff_max = max_chars_budget if max_chars_budget is not None else self.goal.max_chars_budget
        if eff_max is not None and cand_chars is not None and cand_chars > eff_max:
            return [f"修复模式字符数超预算: {cand_chars} > {eff_max}"]
        return []

    def check_dynamic(
        self,
        *,
        cand: dict[str, Any],
        base: dict[str, Any],
        tok_cmp: dict[str, Any],
    ) -> tuple[list[str], list[str]]:
        rejects, insufficients = _check_optional_tokens_budget(
            mode_label="修复模式",
            tok_cmp=tok_cmp,
            max_tokens_budget=self.goal.max_tokens_budget,
        )
        base_rate = float(base.get("overall_pass_rate", 0.0))
        cand_rate = float(cand.get("overall_pass_rate", 0.0))
        if base_rate < 1.0 and cand_rate <= base_rate:
            rejects.append(f"修复模式未提升总体通过率: {base_rate:.2%} -> {cand_rate:.2%}")
        elif base_rate >= 1.0 and cand_rate < 1.0:
            rejects.append(f"修复模式通过率未保持 100%: {base_rate:.2%} -> {cand_rate:.2%}")
        return rejects, insufficients


class AdaptObjective:
    """Adapt skill to another agent/model subject without capability regression."""

    mode = "adapt"

    def __init__(self, goal: GoalSpec) -> None:
        self.goal = goal

    def check_static(
        self,
        *,
        cand_chars: int | None,
        base_chars: int | None,
        max_chars_budget: int | None = None,
    ) -> list[str]:
        eff_max = max_chars_budget if max_chars_budget is not None else self.goal.max_chars_budget
        if eff_max is not None and cand_chars is not None and cand_chars > eff_max:
            return [f"迁移适配模式字符数超预算: {cand_chars} > {eff_max}"]
        return []

    def check_dynamic(
        self,
        *,
        cand: dict[str, Any],
        base: dict[str, Any],
        tok_cmp: dict[str, Any],
    ) -> tuple[list[str], list[str]]:
        return _check_optional_tokens_budget(
            mode_label="迁移适配模式",
            tok_cmp=tok_cmp,
            max_tokens_budget=self.goal.max_tokens_budget,
        )


_OBJECTIVE_REGISTRY: dict[str, type[PruneObjective] | type[EnhanceObjective] | type[RepairObjective] | type[AdaptObjective]] = {
    "prune": PruneObjective,
    "enhance": EnhanceObjective,
    "repair": RepairObjective,
    "adapt": AdaptObjective,
}


def build_objective(goal: GoalSpec) -> Objective:
    """Instantiate the Objective evaluator corresponding to `goal.goal_mode`."""
    goal.validate()
    cls = _OBJECTIVE_REGISTRY.get(goal.goal_mode)
    if cls is None:
        raise ValueError(f"未注册的 goal_mode: {goal.goal_mode!r}")
    return cls(goal)
