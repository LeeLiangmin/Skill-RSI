"""Deterministic 6-rule adoption gate evaluator supporting `prune` and `enhance` modes."""

from __future__ import annotations

from typing import Any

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
    mode = goal_mode.strip().lower()
    if mode not in {"prune", "enhance"}:
        raise ValueError(f"无效 goal_mode: {goal_mode!r}")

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

    # Length / char budget gate
    if mode == "prune":
        if cand_chars is not None and base_chars is not None and cand_chars > base_chars:
            reasons_reject.append(f"长度超限: {cand_chars} > {base_chars}")
        if max_chars_budget is not None and cand_chars is not None and cand_chars > max_chars_budget:
            reasons_reject.append(f"字符数超出显式预算: {cand_chars} > {max_chars_budget}")
    else:
        if max_chars_budget is not None and cand_chars is not None and cand_chars > max_chars_budget:
            reasons_reject.append(f"补强模式字符数超预算: {cand_chars} > {max_chars_budget}")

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

    if mode == "prune":
        if tok_cmp["delta_total_pct"] is None or tok_cmp["delta_task_avg_pct"] is None:
            if not reasons_insufficient:
                reasons_insufficient.append("缺少完整执行物理 Token 对比统计，无法验证精简净降幅")
        else:
            if tok_cmp["delta_total_pct"] < min_token_reduction_pct:
                reasons_reject.append(
                    f"物理总 Token 整套降幅不足: {tok_cmp['delta_total_pct']:+.2f}% < 目标阈值 {min_token_reduction_pct:.2f}%"
                )
            if tok_cmp["delta_task_avg_pct"] <= 0.0:
                reasons_reject.append(
                    f"单题物理 Token 相对降幅均值未达正收益: {tok_cmp['delta_task_avg_pct']:+.2f}% <= 0.00%"
                )
    else:
        if max_tokens_budget is not None:
            c_avg = tok_cmp["cand_avg_physical_tokens"]
            if c_avg is None:
                reasons_insufficient.append("补强模式配置了 max_tokens_budget，但缺少物理 Token 统计")
            elif c_avg > max_tokens_budget:
                reasons_reject.append(
                    f"补强模式物理总 Token 均值超预算: {c_avg:.1f} > {max_tokens_budget}"
                )

    # Activation rate non-regression
    if cand.get("activation_rate") is not None and base.get("activation_rate") is not None:
        if cand["activation_rate"] < base["activation_rate"]:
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
