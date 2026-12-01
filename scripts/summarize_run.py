#!/usr/bin/env python3
"""Summarize Harbor workflow job results, compute Peak USD cost, and apply S-7 Cortex gate rules."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any


def parse_iso(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def collect_trial_tokens(trial_dir: Path) -> tuple[int, int, int, bool]:
    """Return (uncached_in, cached_in, completion_out, complete_flag)."""
    trajs: list[Path] = []
    steps_dir = trial_dir / "steps"
    if steps_dir.is_dir():
        for step_dir in sorted(p for p in steps_dir.iterdir() if p.is_dir()):
            t = step_dir / "agent" / "trajectory.json"
            if t.is_file():
                trajs.append(t)
    root_t = trial_dir / "agent" / "trajectory.json"
    if not trajs and root_t.is_file():
        trajs.append(root_t)

    if not trajs:
        return 0, 0, 0, False

    prompt_total = 0
    cached_total = 0
    completion_total = 0
    for t in trajs:
        try:
            fm = json.loads(t.read_text(encoding="utf-8")).get("final_metrics") or {}
        except Exception:
            return 0, 0, 0, False
        if "total_prompt_tokens" not in fm or "total_completion_tokens" not in fm:
            return 0, 0, 0, False
        p = int(fm.get("total_prompt_tokens") or 0)
        c = min(int(fm.get("total_cached_tokens") or 0), p)
        o = int(fm.get("total_completion_tokens") or 0)
        prompt_total += p
        cached_total += c
        completion_total += o

    return prompt_total - cached_total, cached_total, completion_total, True


def summarize_job(job_dir: Path, prices: dict[str, float]) -> dict[str, Any]:
    by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    contract_totals: dict[str, list[float]] = defaultdict(list)

    for res_path in sorted(job_dir.glob("*/result.json")):
        trial_dir = res_path.parent
        res = json.loads(res_path.read_text(encoding="utf-8"))
        task_name = res.get("task_name") or trial_dir.name.split("__")[0]

        vr = (res.get("verifier_result") or {}).get("rewards") or {}
        overall = float(vr.get("overall", vr.get("reward", 0.0))) if vr else 0.0

        # Collect per-step and final contract metrics
        step_contracts: dict[str, float] = {}
        step_results = res.get("step_results") or []
        if step_results:
            for sr in step_results:
                sname = sr.get("step_name", "step")
                srew = (sr.get("verifier_result") or {}).get("rewards") or {}
                for k, v in srew.items():
                    if k in {"reward", "overall"}:
                        continue
                    key = f"{sname}.{k}"
                    step_contracts[key] = float(v)
                    contract_totals[k].append(float(v))
        else:
            for k, v in vr.items():
                if k in {"reward", "overall"}:
                    continue
                step_contracts[k] = float(v)
                contract_totals[k].append(float(v))

        uncached, cached, out_tok, tok_ok = collect_trial_tokens(trial_dir)
        cost_usd = None
        if tok_ok:
            cost_usd = (
                uncached * prices["input_per_mtok"]
                + cached * prices["cached_input_per_mtok"]
                + out_tok * prices["output_per_mtok"]
            ) / 1_000_000.0

        t0 = parse_iso(res.get("started_at"))
        t1 = parse_iso(res.get("finished_at"))
        elapsed_s = round(t1 - t0, 1) if (t0 is not None and t1 is not None) else None

        by_task[task_name].append({
            "trial": trial_dir.name,
            "overall": overall,
            "passed": overall >= 1.0,
            "exception": (res.get("exception_info") or {}).get("exception_type"),
            "contracts": step_contracts,
            "tokens_ok": tok_ok,
            "uncached_in": uncached,
            "cached_in": cached,
            "output_tokens": out_tok,
            "cost_usd": round(cost_usd, 6) if cost_usd is not None else None,
            "elapsed_s": elapsed_s,
        })

    task_summaries: dict[str, Any] = {}
    all_trials: list[dict[str, Any]] = []
    for task_name, trials in sorted(by_task.items()):
        all_trials.extend(trials)
        n = len(trials)
        n_pass = sum(1 for t in trials if t["passed"])
        costs = [t["cost_usd"] for t in trials if t["cost_usd"] is not None]
        elapsed = [t["elapsed_s"] for t in trials if t["elapsed_s"] is not None]
        task_summaries[task_name] = {
            "attempts": n,
            "passed": n_pass,
            "pass_rate": round(n_pass / n, 4) if n else 0.0,
            "avg_cost_usd": round(sum(costs) / len(costs), 6) if costs else None,
            "avg_elapsed_s": round(sum(elapsed) / len(elapsed), 1) if elapsed else None,
            "trials": trials,
        }

    contract_summary = {
        k: {
            "passed": sum(1 for v in vals if v >= 1.0),
            "total": len(vals),
            "rate": round(sum(1 for v in vals if v >= 1.0) / len(vals), 4) if vals else 0.0,
        }
        for k, vals in sorted(contract_totals.items())
    }

    total_n = len(all_trials)
    total_pass = sum(1 for t in all_trials if t["passed"])
    valid_costs = [t["cost_usd"] for t in all_trials if t["cost_usd"] is not None]
    missing_cost = sum(1 for t in all_trials if t["cost_usd"] is None)

    return {
        "job_dir": str(job_dir),
        "total_trials": total_n,
        "total_passed": total_pass,
        "overall_pass_rate": round(total_pass / total_n, 4) if total_n else 0.0,
        "avg_cost_usd": round(sum(valid_costs) / len(valid_costs), 6) if valid_costs else None,
        "total_cost_usd": round(sum(valid_costs), 6) if valid_costs else None,
        "missing_cost_trials": missing_cost,
        "contracts": contract_summary,
        "tasks": task_summaries,
    }


def evaluate_cortex_gate(
    cand: dict[str, Any],
    base: dict[str, Any],
    cand_chars: int | None,
    base_chars: int | None,
    trig_cand: dict[str, Any] | None = None,
    trig_base: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reasons_reject: list[str] = []
    reasons_insufficient: list[str] = []

    if cand["missing_cost_trials"] > 0 or base["missing_cost_trials"] > 0:
        reasons_insufficient.append(
            f"token 用量缺证: cand={cand['missing_cost_trials']}, base={base['missing_cost_trials']}"
        )

    if cand_chars is not None and base_chars is not None and cand_chars > base_chars:
        reasons_reject.append(f"长度超限: {cand_chars} > {base_chars}")

    # Rule 1: 触发率不退化（可选传入触发集汇总）
    if trig_cand is not None and trig_base is not None:
        if trig_cand["overall_pass_rate"] < trig_base["overall_pass_rate"]:
            reasons_reject.append(
                f"触发准确率下降: {trig_base['overall_pass_rate']:.2%} -> {trig_cand['overall_pass_rate']:.2%}"
            )
        for tname, btask in trig_base["tasks"].items():
            ctask = trig_cand["tasks"].get(tname)
            if not ctask:
                reasons_insufficient.append(f"触发用例缺失: {tname}")
                continue
            if btask["attempts"] >= 3 and btask["passed"] == btask["attempts"] and ctask["passed"] < ctask["attempts"]:
                reasons_reject.append(
                    f"稳定触发用例退化 ({tname}): 原版 {btask['passed']}/{btask['attempts']} -> 候选 {ctask['passed']}/{ctask['attempts']}"
                )

    # Rule 2: 关键契约零退化
    for cname, bstat in base["contracts"].items():
        cstat = cand["contracts"].get(cname)
        if not cstat:
            reasons_insufficient.append(f"契约缺证: {cname}")
            continue
        if bstat["rate"] >= 1.0 and cstat["rate"] < 1.0:
            reasons_reject.append(f"关键契约退化 ({cname}): 原版 {bstat['passed']}/{bstat['total']} -> 候选 {cstat['passed']}/{cstat['total']}")
        elif cstat["rate"] < bstat["rate"]:
            reasons_reject.append(f"契约通过率下降 ({cname}): {bstat['rate']:.2%} -> {cstat['rate']:.2%}")

    # Rule 3: 原版 3/3 稳定用例不退化
    for tname, btask in base["tasks"].items():
        ctask = cand["tasks"].get(tname)
        if not ctask:
            reasons_insufficient.append(f"任务缺失: {tname}")
            continue
        if btask["attempts"] >= 3 and btask["passed"] == btask["attempts"] and ctask["passed"] < ctask["attempts"]:
            reasons_reject.append(
                f"稳定用例退化 ({tname}): 原版 {btask['passed']}/{btask['attempts']} -> 候选 {ctask['passed']}/{ctask['attempts']}"
            )

    # Rule 4: 总体通过率不低于原版
    if cand["overall_pass_rate"] < base["overall_pass_rate"]:
        reasons_reject.append(
            f"总体通过率下降: {base['overall_pass_rate']:.2%} -> {cand['overall_pass_rate']:.2%}"
        )

    # Rule 5: 平均任务运行成本持平或下降
    if cand["avg_cost_usd"] is not None and base["avg_cost_usd"] is not None:
        if cand["avg_cost_usd"] > base["avg_cost_usd"]:
            reasons_reject.append(
                f"平均任务成本上升: ${base['avg_cost_usd']:.5f} -> ${cand['avg_cost_usd']:.5f}"
            )

    if reasons_reject:
        verdict = "建议退回"
    elif reasons_insufficient:
        verdict = "证据不足"
    else:
        verdict = "建议采用"

    return {
        "verdict": verdict,
        "reasons_reject": reasons_reject,
        "reasons_insufficient": reasons_insufficient,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize Harbor workflow job and optionally compare against baseline.")
    parser.add_argument("job_dir", type=Path, help="Harbor job directory containing trial subdirs.")
    parser.add_argument("--price-file", type=Path, required=True, help="JSON price file (Peak USD / 1M tokens).")
    parser.add_argument("--model", default="deepseek-compat/deepseek-flash", help="Model key in price file.")
    parser.add_argument("--baseline-summary", type=Path, help="Baseline summary.json to compare against.")
    parser.add_argument("--trigger-cand", type=Path, help="Candidate trigger summary.json (optional Rule 1).")
    parser.add_argument("--trigger-base", type=Path, help="Baseline trigger summary.json (optional Rule 1).")
    parser.add_argument("--cand-chars", type=int, help="Candidate total text chars.")
    parser.add_argument("--base-chars", type=int, help="Baseline total text chars.")
    parser.add_argument("--out", type=Path, help="Optional output JSON path.")
    args = parser.parse_args()

    price_book = json.loads(args.price_file.read_text(encoding="utf-8"))
    prices = price_book[args.model]
    summary = summarize_job(args.job_dir, prices)

    if args.baseline_summary is not None:
        base = json.loads(args.baseline_summary.read_text(encoding="utf-8"))
        trig_c = json.loads(args.trigger_cand.read_text(encoding="utf-8")) if args.trigger_cand else None
        trig_b = json.loads(args.trigger_base.read_text(encoding="utf-8")) if args.trigger_base else None
        summary["gate"] = evaluate_cortex_gate(summary, base, args.cand_chars, args.base_chars, trig_c, trig_b)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Job: {summary['job_dir']}")
    print(f"Overall: {summary['total_passed']}/{summary['total_trials']} ({summary['overall_pass_rate']*100:.1f}%) | "
          f"Avg cost: ${summary['avg_cost_usd'] or 0:.5f} | Total cost: ${summary['total_cost_usd'] or 0:.5f}")
    print("Tasks:")
    for tname, tinfo in summary["tasks"].items():
        print(f"  {tname:40s} {tinfo['passed']}/{tinfo['attempts']}  avg_cost=${tinfo['avg_cost_usd'] or 0:.5f}  avg_time={tinfo['avg_elapsed_s']}s")
    print("Contracts:")
    for cname, cinfo in summary["contracts"].items():
        print(f"  {cname:28s} {cinfo['passed']}/{cinfo['total']} ({cinfo['rate']*100:.1f}%)")
    if "gate" in summary:
        g = summary["gate"]
        print(f"VERDICT: {g['verdict']}")
        for r in g["reasons_reject"]:
            print(f"  [REJECT] {r}")
        for r in g["reasons_insufficient"]:
            print(f"  [INSUFFICIENT] {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
