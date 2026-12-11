"""Development split diagnostic briefing renderer and structured `diagnosis.json` builder."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from skill_rsi.core.evidence import SuiteEvidence

from .cost_pareto import ParetoPoint, compute_effective_cost_comparison, select_pareto_winner
from .stats import evaluate_layered_quality
from .token_metrics import compute_physical_token_comparison, summary_physical_token_stats


def summarize_task_failure_lines(summary: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for tname, tinfo in sorted((summary.get("tasks") or {}).items()):
        passed = int(tinfo.get("passed", 0))
        attempts = int(tinfo.get("attempts", 0))
        if passed >= attempts > 0:
            continue
        failed_contracts: set[str] = set()
        for tr in tinfo.get("trials") or []:
            if tr.get("passed"):
                continue
            for ck, cv in (tr.get("contracts") or {}).items():
                if ck == "skill_activated":
                    continue
                if float(cv) < 1.0:
                    failed_contracts.add(ck)
        cstr = ", ".join(sorted(failed_contracts)) if failed_contracts else "未返回详细检查项"
        lines.append(f"- `{tname}` (`{passed}/{attempts}`)：失败检查项 [{cstr}]")
    return lines


def _collect_failed_tasks(summary: dict[str, Any]) -> list[dict[str, Any]]:
    failed: list[dict[str, Any]] = []
    for tname, tinfo in sorted((summary.get("tasks") or {}).items()):
        passed = int(tinfo.get("passed", 0))
        attempts = int(tinfo.get("attempts", 0))
        if passed >= attempts > 0:
            continue
        failed_contracts: set[str] = set()
        for tr in tinfo.get("trials") or []:
            if tr.get("passed"):
                continue
            for ck, cv in (tr.get("contracts") or {}).items():
                if ck == "skill_activated":
                    continue
                if float(cv) < 1.0:
                    failed_contracts.add(ck)
        failed.append({
            "task": tname,
            "passed": passed,
            "attempts": attempts,
            "failed_contracts": sorted(failed_contracts),
        })
    return failed


def _pick_failing_attempt_dir(
    tdir: Path,
    task_summary: dict[str, Any] | None,
) -> Path | None:
    attempt_dirs = sorted(p for p in tdir.iterdir() if p.is_dir() and p.name.startswith("attempt-"))
    if not attempt_dirs:
        return None
    trials = (task_summary or {}).get("trials") or []
    if trials:
        def _fail_score(tr: dict[str, Any]) -> tuple[int, int]:
            contracts = tr.get("contracts") or {}
            failed_n = sum(1 for k, v in contracts.items() if k != "skill_activated" and float(v) < 1.0)
            return (0 if tr.get("passed") else 1, failed_n)

        worst = max(trials, key=_fail_score)
        att_num = int(worst.get("attempt") or 1)
        candidate = tdir / f"attempt-{att_num}"
        if candidate.is_dir():
            return candidate
    return attempt_dirs[0]


def collect_dev_failure_evidence(
    artifacts_dir: Path | None,
    failed_tasks: list[dict[str, Any]],
    *,
    tasks_summary: dict[str, Any] | None = None,
    max_tasks: int = 3,
    max_reply_chars: int = 450,
    max_file_chars: int = 450,
    max_files_per_task: int = 2,
) -> list[dict[str, Any]]:
    """Collect concise dev-only failure artifacts (reply + changed file previews) for L4 rewriter."""
    if artifacts_dir is None or not artifacts_dir.is_dir():
        return []
    import json

    evidence: list[dict[str, Any]] = []
    for ft in failed_tasks[:max_tasks]:
        tname = str(ft.get("task") or "")
        if not tname or tname.lower().startswith("holdout"):
            continue
        tdir = artifacts_dir / tname
        if not tdir.is_dir():
            continue
        chosen_dir = _pick_failing_attempt_dir(tdir, (tasks_summary or {}).get(tname))
        if chosen_dir is None:
            continue
        meta_p = chosen_dir / "meta.json"
        if not meta_p.is_file():
            continue
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        replies = [
            str(r.get("reply") or "").strip()
            for r in (meta.get("replies") or [])
            if isinstance(r, dict) and str(r.get("reply") or "").strip()
        ]
        reply_preview = ("\n".join(replies))[:max_reply_chars]
        file_previews: dict[str, str] = {}
        files_dir = chosen_dir / "files"
        if files_dir.is_dir():
            for fp in sorted(p for p in files_dir.rglob("*") if p.is_file())[:max_files_per_task]:
                try:
                    rel = fp.relative_to(files_dir).as_posix()
                    file_previews[rel] = fp.read_text(encoding="utf-8", errors="replace")[:max_file_chars]
                except OSError:
                    continue
        if reply_preview or file_previews:
            evidence.append(
                {
                    "task": tname,
                    "attempt": chosen_dir.name,
                    "failed_contracts": list(ft.get("failed_contracts") or []),
                    "reply_preview": reply_preview,
                    "files": file_previews,
                }
            )
    return evidence


def compute_routing_hint(
    cand_summary: dict[str, Any],
    base_summary: dict[str, Any] | None = None,
    *,
    no_skill_summary: dict[str, Any] | None = None,
    gate: dict[str, Any] | None = None,
    goal_mode: str = "prune",
    min_token_reduction_pct: float = 5.0,
    cand_chars: int | None = None,
    base_chars: int | None = None,
    is_baseline_run: bool = False,
) -> str:
    """Return one of 5 standard routing hints:
    ready_to_verify | linear_fix | run_gepa | switch_to_enhance | consider_deprecate
    """
    cand_rate = float(cand_summary.get("overall_pass_rate", 0.0))
    if no_skill_summary is not None:
        ns_rate = float(no_skill_summary.get("overall_pass_rate", 0.0))
        target_rate = float(base_summary.get("overall_pass_rate", cand_rate)) if base_summary else cand_rate
        if target_rate <= ns_rate:
            return "consider_deprecate"

    failed_tasks = _collect_failed_tasks(cand_summary)
    n_fail = len(failed_tasks)

    if goal_mode == "prune" and is_baseline_run and cand_rate < 0.5:
        return "switch_to_enhance"

    if (
        goal_mode == "prune"
        and n_fail >= 2
        and cand_rate < 0.5
        and cand_chars is not None
        and base_chars is not None
        and base_chars > 0
        and cand_chars >= int(base_chars * 0.9)
    ):
        return "switch_to_enhance"

    if n_fail == 0:
        if is_baseline_run:
            return "linear_fix"
        if gate is not None and gate.get("verdict_code") != "adopt":
            return "linear_fix"
        if goal_mode == "prune" and base_summary is not None:
            tok_cmp = compute_physical_token_comparison(cand_summary, base_summary)
            delta_tot = tok_cmp.get("delta_total_pct")
            delta_avg = tok_cmp.get("delta_task_avg_pct")
            if delta_tot is not None and float(delta_tot) + 1e-9 < float(min_token_reduction_pct):
                return "linear_fix"
            if delta_avg is not None and float(delta_avg) <= 0.0:
                return "linear_fix"
            if cand_chars is not None and base_chars is not None and cand_chars > base_chars:
                return "linear_fix"
        return "ready_to_verify"

    b_fail = len(_collect_failed_tasks(base_summary)) if base_summary is not None else n_fail
    if n_fail == 1 and n_fail <= b_fail + 1:
        return "linear_fix"
    return "run_gepa"


def build_dev_diagnosis_payload(
    *,
    pack: str,
    skill: str,
    revision: str,
    cand_summary: dict[str, Any],
    base_summary: dict[str, Any] | None = None,
    no_skill_summary: dict[str, Any] | None = None,
    trig_summary: dict[str, Any] | None = None,
    gate: dict[str, Any] | None = None,
    goal_mode: str = "prune",
    min_token_reduction_pct: float = 5.0,
    max_chars_budget: int | None = None,
    max_tokens_budget: int | None = None,
    cand_chars: int | None = None,
    base_chars: int | None = None,
    is_baseline_run: bool = False,
    artifacts_dir: Path | None = None,
) -> dict[str, Any]:
    """Build structured `diagnosis-<rev>.json` payload strictly bound to `split='dev'`."""
    failed_tasks = _collect_failed_tasks(cand_summary)
    failure_evidence = collect_dev_failure_evidence(
        artifacts_dir,
        failed_tasks,
        tasks_summary=cand_summary.get("tasks") or {},
    )
    if base_summary is not None:
        tok_block = compute_physical_token_comparison(cand_summary, base_summary)
    else:
        st = summary_physical_token_stats(cand_summary)
        tok_block = {
            "base_total_physical_tokens": None,
            "cand_total_physical_tokens": st["total_physical_tokens"],
            "base_avg_physical_tokens": None,
            "cand_avg_physical_tokens": st["avg_physical_tokens"],
            "base_missing_token_trials": None,
            "cand_missing_token_trials": st["missing_token_trials"],
            "delta_total_pct": None,
            "delta_task_avg_pct": None,
            "spike_warn_pct": 10.0,
            "spike_warnings": [],
            "per_task": {},
        }

    routing_hint = compute_routing_hint(
        cand_summary,
        base_summary=base_summary,
        no_skill_summary=no_skill_summary,
        gate=gate,
        goal_mode=goal_mode,
        min_token_reduction_pct=min_token_reduction_pct,
        cand_chars=cand_chars,
        base_chars=base_chars,
        is_baseline_run=is_baseline_run,
    )

    layered_quality: dict[str, Any] | None = None
    effective_cost: dict[str, Any] | None = None
    pareto: dict[str, Any] | None = None
    if base_summary is not None:
        cand_ev = SuiteEvidence.from_summary(cand_summary, split="dev", track="execution", arm="candidate")
        base_ev = SuiteEvidence.from_summary(base_summary, split="dev", track="execution", arm="original")
        layered_quality = evaluate_layered_quality(cand_ev, base_ev)
        effective_cost = compute_effective_cost_comparison(cand_ev, base_ev)
        c_eff = effective_cost.get("cand_avg_effective_cost")
        b_eff = effective_cost.get("base_avg_effective_cost")
        if c_eff is not None and b_eff is not None:
            pareto = select_pareto_winner(
                ParetoPoint(revision, cand_ev.overall_pass_rate, float(c_eff), float(effective_cost["cand_avg_turns"])),
                ParetoPoint("original", base_ev.overall_pass_rate, float(b_eff), float(effective_cost["base_avg_turns"])),
            )

    return {
        "schema_version": 1,
        "split": "dev",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "pack": pack,
        "skill": skill,
        "revision": revision,
        "goal": {
            "goal_mode": goal_mode,
            "min_token_reduction_pct": min_token_reduction_pct,
            "max_chars_budget": max_chars_budget,
            "max_tokens_budget": max_tokens_budget,
            "cand_chars": cand_chars,
            "base_chars": base_chars,
        },
        "ability": {
            "overall_pass_rate": float(cand_summary.get("overall_pass_rate", 0.0)),
            "total_passed": int(cand_summary.get("total_passed", 0)),
            "total_trials": int(cand_summary.get("total_trials", 0)),
            "activation_rate": cand_summary.get("activation_rate"),
            "baseline_pass_rate": float(base_summary.get("overall_pass_rate", 0.0)) if base_summary else None,
            "trigger_pass_rate": float(trig_summary.get("overall_pass_rate", 0.0)) if trig_summary else None,
            "failed_tasks": failed_tasks,
            "failure_evidence": failure_evidence,
            "contracts": cand_summary.get("contracts") or {},
        },
        "tokens": tok_block,
        "turns": {
            "base_avg_turns": effective_cost.get("base_avg_turns") if effective_cost else None,
            "cand_avg_turns": effective_cost.get("cand_avg_turns") if effective_cost else None,
            "delta_turns_pct": effective_cost.get("delta_turns_pct") if effective_cost else None,
        },
        "effective_cost": effective_cost,
        "layered_quality": layered_quality,
        "pareto": pareto,
        "tool_efficiency": cand_summary.get("tool_efficiency"),
        "gate": gate,
        "routing_hint": routing_hint,
    }


def render_dev_diagnosis(
    cand_summary: dict[str, Any],
    base_summary: dict[str, Any] | None = None,
    label: str = "candidate",
    base_label: str = "original",
) -> str:
    """Render concise diagnostic summary & routing recommendation from dev summary.json."""
    total_p = int(cand_summary.get("total_passed", 0))
    total_n = int(cand_summary.get("total_trials", 0))
    rate = float(cand_summary.get("overall_pass_rate", 0.0))
    act_rate = cand_summary.get("activation_rate")
    avg_cost = cand_summary.get("avg_cost_usd")
    te = cand_summary.get("tool_efficiency") or {}
    te_score = te.get("score")
    c_tok = summary_physical_token_stats(cand_summary)
    c_avg_tok = c_tok["avg_physical_tokens"]

    lines = [f"=== 开发集诊断简报 ({label}) ==="]
    act_s = f" | 技能激活 {act_rate:.1%}" if act_rate is not None else ""
    tok_s = f" | 物理总 Token 均值 {c_avg_tok:.0f}" if c_avg_tok is not None else ""
    cost_s = f" | 参考均价 ${avg_cost:.5f}" if avg_cost is not None else ""
    te_s = f" | 工具效率 {te_score:.1f}" if te_score is not None else ""
    lines.append(f"总体通过：{total_p}/{total_n} ({rate:.1%}){act_s}{tok_s}{cost_s}{te_s}")

    if base_summary is not None:
        b_rate = float(base_summary.get("overall_pass_rate", 0.0))
        b_te = (base_summary.get("tool_efficiency") or {}).get("score")
        pp = (rate - b_rate) * 100.0
        tok_cmp = compute_physical_token_comparison(cand_summary, base_summary)
        dt_s = f"{tok_cmp['delta_total_pct']:+.1f}%" if tok_cmp["delta_total_pct"] is not None else "N/A"
        dm_s = f"{tok_cmp['delta_task_avg_pct']:+.1f}%" if tok_cmp["delta_task_avg_pct"] is not None else "N/A"
        te_diff = f"{te_score - b_te:+.1f}" if (te_score is not None and b_te is not None) else "N/A"
        lines.append(
            f"对比 {base_label}：通过率 {pp:+.1f} pp | 物理 Token 净降幅 {dt_s}（单题降幅均值 {dm_s}）| 工具效率 {te_diff}"
        )
        for sw in tok_cmp["spike_warnings"]:
            lines.append(
                f"  [WARN] 单题 Token 上涨超 {tok_cmp['spike_warn_pct']:.0f}%: "
                f"{sw['task']} ({sw['base_avg_physical_tokens']:.0f} -> {sw['cand_avg_physical_tokens']:.0f}, +{sw['increase_pct']:.1f}%)"
            )

    fail_lines = summarize_task_failure_lines(cand_summary)
    if fail_lines:
        lines.append("未全过任务：")
        lines.extend(f"  {x}" for x in fail_lines)
    else:
        lines.append("未全过任务：无（全部任务通过）")

    tasks_items = list((cand_summary.get("tasks") or {}).items())
    if tasks_items:
        by_tok = sorted(
            tasks_items,
            key=lambda kv: float(kv[1].get("avg_physical_tokens") or 0.0),
            reverse=True,
        )[:3]
        by_time = sorted(
            tasks_items,
            key=lambda kv: float(kv[1].get("avg_elapsed_s") or 0.0),
            reverse=True,
        )[:3]
        lines.append(
            "Token 热点 Top-3：" + ", ".join(f"{k}({float(v.get('avg_physical_tokens') or 0):.0f})" for k, v in by_tok)
        )
        lines.append("耗时热点 Top-3：" + ", ".join(f"{k}({v.get('avg_elapsed_s') or 0}s)" for k, v in by_time))

    wasted_by_rule = te.get("wasted_by_rule") or {}
    if wasted_by_rule:
        lines.append("低效调用统计：" + ", ".join(f"{k}={v}" for k, v in sorted(wasted_by_rule.items())))
        for ex in (te.get("wasted_examples") or [])[:4]:
            lines.append(f"  - [{ex.get('task')} #{ex.get('attempt')}] {ex.get('rule')}: {ex.get('tool')} -> {ex.get('target')}")

    if base_summary is not None and label != base_label:
        hint = compute_routing_hint(cand_summary, base_summary=base_summary)
        hint_msg = {
            "ready_to_verify": "dev 执行全过 -> 可运行 `dev verify` 进行 3 次复核与双档准入预判。",
            "linear_fix": "仅 1 题未过或待继续精简 Token -> 建议做线性定点微调（`v1-rc2`）后重测 `dev check`。",
            "run_gepa": "存在 >=2 题冲突或较原版退化 -> 建议以当前修订为种子运行 `dev evolve` 启动 GEPA 攻坚。",
            "switch_to_enhance": "核心能力不足且精简空间受限 -> 建议切换为 `enhance` 补强模式。",
            "consider_deprecate": "原版相对无技能基线无增益 -> 建议考虑下线或合并该技能。",
        }[hint]
        lines.append(f"分流建议 [{hint}]：{hint_msg}")

    return "\n".join(lines)
