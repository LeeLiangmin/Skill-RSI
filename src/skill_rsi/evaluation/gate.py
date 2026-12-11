"""Deterministic 6-rule adoption gate evaluator supporting `prune` and `enhance` modes."""

from __future__ import annotations

from typing import Any

from skill_rsi.core.evidence import SuiteEvidence
from skill_rsi.core.models import GoalSpec
from skill_rsi.core.objectives import build_objective

from .stats import paired_trial_quality
from .token_metrics import compute_physical_token_comparison


def _missing_tokens(summary: dict[str, Any]) -> int:
    if summary.get("missing_token_trials") is not None:
        return int(summary["missing_token_trials"])
    return int(summary.get("missing_cost_trials") or 0)


def evaluate_six_rule_gate(
    cand: dict[str, Any],
    base: dict[str, Any],
    cand_chars: int | None,
    base_chars: int | None,
    trig_cand: dict[str, Any] | None = None,
    trig_base: dict[str, Any] | None = None,
    *,
    goal_mode: str = "prune",
    min_token_reduction_pct: float = 5.0,
    max_chars_budget: int | None = None,
    max_tokens_budget: int | None = None,
    spike_warn_pct: float = 10.0,
) -> dict[str, Any]:
    goal = GoalSpec(
        goal_mode=goal_mode,
        min_token_reduction_pct=min_token_reduction_pct,
        max_chars_budget=max_chars_budget,
        max_tokens_budget=max_tokens_budget,
    )
    objective = build_objective(goal)
    mode = objective.mode

    reasons_reject: list[str] = []
    reasons_insufficient: list[str] = []
    warnings: list[str] = []

    cand_missing = _missing_tokens(cand)
    base_missing = _missing_tokens(base)
    if cand_missing > 0 or base_missing > 0:
        reasons_insufficient.append(
            f"执行评测物理 Token 缺证: candidate={cand_missing}, original={base_missing}"
        )
    if trig_cand is not None and trig_base is not None:
        tc_missing = _missing_tokens(trig_cand)
        tb_missing = _missing_tokens(trig_base)
        if tc_missing > 0 or tb_missing > 0:
            reasons_insufficient.append(
                f"触发评测物理 Token 缺证: candidate={tc_missing}, original={tb_missing}"
            )

    # Length / char budget gate via Objective
    reasons_reject.extend(
        objective.check_static(
            cand_chars=cand_chars,
            base_chars=base_chars,
            max_chars_budget=max_chars_budget,
        )
    )

    # Trigger gate
    if trig_cand is not None and trig_base is not None:
        if trig_cand["overall_pass_rate"] < trig_base["overall_pass_rate"]:
            reasons_reject.append(
                f"触发通过率下降: {trig_base['overall_pass_rate']:.2%} -> {trig_cand['overall_pass_rate']:.2%}"
            )
        for metric_k, label in (("false_negative", "漏触发"), ("false_positive", "误触发")):
            b_fn = (trig_base.get("contracts") or {}).get(metric_k)
            c_fn = (trig_cand.get("contracts") or {}).get(metric_k)
            if b_fn and c_fn and c_fn["passed"] > b_fn["passed"]:
                reasons_reject.append(f"{label}数增加: {b_fn['passed']} -> {c_fn['passed']}")
        for tname, btask in trig_base["tasks"].items():
            ctask = trig_cand["tasks"].get(tname)
            if not ctask:
                reasons_insufficient.append(f"触发用例缺失: {tname}")
                continue
            if btask["attempts"] >= 3 and btask["passed"] == btask["attempts"] and ctask["passed"] < ctask["attempts"]:
                reasons_reject.append(
                    f"稳定触发用例退化 ({tname}): 原版 {btask['passed']}/{btask['attempts']} -> 候选 {ctask['passed']}/{ctask['attempts']}"
                )

    # Contract & execution capability non-regression
    for cname, bstat in base["contracts"].items():
        if cname == "skill_activated":
            continue
        cstat = cand["contracts"].get(cname)
        if not cstat:
            reasons_insufficient.append(f"契约缺证: {cname}")
            continue
        if bstat["rate"] >= 1.0 and cstat["rate"] < 1.0:
            reasons_reject.append(
                f"关键契约退化 ({cname}): 原版 {bstat['passed']}/{bstat['total']} -> 候选 {cstat['passed']}/{cstat['total']}"
            )
        elif cstat["rate"] < bstat["rate"]:
            reasons_reject.append(f"契约通过率下降 ({cname}): {bstat['rate']:.2%} -> {cstat['rate']:.2%}")

    for tname, btask in base["tasks"].items():
        ctask = cand["tasks"].get(tname)
        if not ctask:
            reasons_insufficient.append(f"任务缺失: {tname}")
            continue
        if btask["attempts"] >= 3 and btask["passed"] == btask["attempts"] and ctask["passed"] < ctask["attempts"]:
            reasons_reject.append(
                f"稳定执行题退化 ({tname}): 原版 {btask['passed']}/{btask['attempts']} -> 候选 {ctask['passed']}/{ctask['attempts']}"
            )

    if cand["overall_pass_rate"] < base["overall_pass_rate"]:
        reasons_reject.append(
            f"执行总体通过率下降: {base['overall_pass_rate']:.2%} -> {cand['overall_pass_rate']:.2%}"
        )

    # Physical total tokens dual-metric gate (USD cost is display-only and never gates)
    tok_cmp = compute_physical_token_comparison(cand, base, spike_warn_pct=spike_warn_pct)
    for sw in tok_cmp["spike_warnings"]:
        warnings.append(
            f"单题物理 Token 上涨告警 ({sw['task']}): {sw['base_avg_physical_tokens']:.0f} -> "
            f"{sw['cand_avg_physical_tokens']:.0f} (+{sw['increase_pct']:.1f}%)"
        )

    obj_rejects, obj_insufficients = objective.check_dynamic(cand=cand, base=base, tok_cmp=tok_cmp)
    reasons_reject.extend(obj_rejects)
    for item in obj_insufficients:
        if mode == "prune" and reasons_insufficient:
            continue
        reasons_insufficient.append(item)

    # Activation rate non-regression
    if (
        cand.get("activation_rate") is not None
        and base.get("activation_rate") is not None
        and cand["activation_rate"] < base["activation_rate"]
    ):
        reasons_reject.append(
            f"执行评测目标技能激活率下降: {base['activation_rate']:.2%} -> {cand['activation_rate']:.2%}"
        )

    if reasons_reject:
        verdict = "建议退回"
        verdict_code = "reject"
    elif reasons_insufficient:
        verdict = "证据不足"
        verdict_code = "insufficient"
    else:
        verdict = "建议采用"
        verdict_code = "adopt"

    return {
        "verdict": verdict,
        "verdict_code": verdict_code,
        "goal_mode": mode,
        "min_token_reduction_pct": min_token_reduction_pct,
        "max_chars_budget": max_chars_budget,
        "max_tokens_budget": max_tokens_budget,
        "token_comparison": tok_cmp,
        "warnings": warnings,
        "reasons_reject": reasons_reject,
        "reasons_insufficient": reasons_insufficient,
    }


LEGACY_GATE_PROTOCOL = "legacy-v1"
PAIRED_GATE_PROTOCOL = "paired-v2"
MAX_PAIRED_BATCHES = 2


def evaluate_versioned_gate(
    cand: dict[str, Any],
    base: dict[str, Any],
    cand_chars: int | None,
    base_chars: int | None,
    trig_cand: dict[str, Any] | None = None,
    trig_base: dict[str, Any] | None = None,
    *,
    protocol: str = LEGACY_GATE_PROTOCOL,
    paired_batches: int = 0,
    **goal: Any,
) -> dict[str, Any]:
    """Evaluate a locked policy and retain a side-effect-free paired comparison for legacy evidence."""
    if protocol not in (LEGACY_GATE_PROTOCOL, PAIRED_GATE_PROTOCOL):
        raise ValueError(f"Unsupported gate protocol: {protocol!r}")
    legacy = evaluate_six_rule_gate(cand, base, cand_chars, base_chars, trig_cand, trig_base, **goal)
    quality = paired_trial_quality(SuiteEvidence.from_summary(cand), SuiteEvidence.from_summary(base))
    real_trials = all(
        item.get("attempts", 0) == len(item.get("trials") or []) >= 3
        for summary in (cand, base) for item in summary["tasks"].values()
    )
    quality["paired"] = quality["paired"] and real_trials
    paired = {**legacy, "protocol": PAIRED_GATE_PROTOCOL, "paired_quality": quality, "rerun_tasks": []}
    if quality["safety_violations"] or (quality["paired"] and quality["repeated_loss_tasks"]):
        reason = "安全违规" if quality["safety_violations"] else "同题多次观测到能力退化"
        paired.update(verdict="建议退回", verdict_code="reject", reasons_reject=[reason, *legacy["reasons_reject"]])
    elif not quality["paired"] or quality["missing_contracts"] or quality["borderline_tasks"]:
        # Check independent static and trigger failures without dropping the observed trial evidence.
        trigger_static = evaluate_six_rule_gate(base, base, cand_chars, base_chars, trig_cand, trig_base, **goal)
        hard_rejects = [reason for reason in trigger_static["reasons_reject"] if reason in legacy["reasons_reject"]]
        if hard_rejects:
            paired.update(verdict="建议退回", verdict_code="reject", reasons_reject=hard_rejects)
        else:
            missing = not quality["paired"] or bool(quality["missing_contracts"])
            reason = "逐题配对证据或契约观测缺失" if missing else "同题单次退化仍需确认"
            paired.update(verdict="证据不足", verdict_code="insufficient", reasons_reject=[],
                          reasons_insufficient=[reason, *legacy["reasons_insufficient"]])
            if not missing and paired_batches < MAX_PAIRED_BATCHES:
                paired["rerun_tasks"] = quality["borderline_tasks"]
    if protocol == PAIRED_GATE_PROTOCOL:
        return paired
    return {**legacy, "protocol": LEGACY_GATE_PROTOCOL, "shadow": paired}
