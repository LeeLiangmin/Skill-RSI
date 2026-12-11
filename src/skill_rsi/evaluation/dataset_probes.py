#!/usr/bin/env python3
"""Evaluate no-op, oracle, equivalent solutions, and flawed sample probes."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio

_LIST_EXPECT_KEYS = {"overall_should_fail", "expected_fail_contracts", "expected_pass_contracts"}


def normalize_flawed_expect(exp: dict[str, Any]) -> dict[str, Any]:
    """Accept both expect.json styles and return the list style.

    List style: ``{"overall_should_fail": bool, "expected_fail_contracts": [...], "expected_pass_contracts": [...]}``.
    Flat style: ``{"overall": 0.0, "<contract>": 0.0 | 1.0, ...}``; a value below 1.0 means the contract must fail,
    1.0 means it must still pass, and ``overall`` sets ``overall_should_fail``.
    """
    if not exp or any(k in exp for k in _LIST_EXPECT_KEYS):
        return exp
    out: dict[str, Any] = {"expected_fail_contracts": [], "expected_pass_contracts": []}
    for key, val in exp.items():
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            continue
        if key in {"overall", "reward"}:
            out["overall_should_fail"] = float(val) < 1.0
        elif float(val) >= 1.0:
            out["expected_pass_contracts"].append(key)
        else:
            out["expected_fail_contracts"].append(key)
    return out


def evaluate_probe_results(
    task_records: list[dict[str, Any]],
    *,
    require_oracle: bool = False,
    require_flawed: bool = False,
) -> dict[str, Any]:
    """Evaluate raw per-task probe rewards and produce unified pass/fail report."""
    failed_tasks: list[dict[str, Any]] = []
    evaluated_tasks: list[dict[str, Any]] = []

    for rec in task_records:
        split = str(rec.get("split") or "unknown")
        task_id = str(rec.get("task") or "unknown")
        reasons: list[str] = []

        # 1. No-op probe: overall MUST be 0.0
        noop = rec.get("noop") or {}
        noop_reward = noop.get("reward") or {}
        noop_overall = float(noop_reward.get("overall", noop_reward.get("reward", -1.0))) if noop_reward else -1.0
        noop_ok = bool(noop_reward) and noop_overall == 0.0
        if not noop_ok:
            reasons.append(f"空跑探针失败: expected overall==0.0, got {noop_overall} (reward_present={bool(noop_reward)})")

        # 2. Oracle probe: solve.sh -> overall MUST be 1.0 (unless omitted and require_oracle=False)
        oracle = rec.get("oracle") or {}
        oracle_present = bool(oracle.get("present"))
        oracle_ok = True
        oracle_status = "skipped"
        if oracle_present:
            or_reward = oracle.get("reward") or {}
            or_overall = float(or_reward.get("overall", or_reward.get("reward", -1.0))) if or_reward else -1.0
            or_rc = int(oracle.get("solve_exit_code", 0))
            oracle_ok = (or_rc == 0) and bool(or_reward) and (or_overall >= 1.0)
            oracle_status = "passed" if oracle_ok else "failed"
            if not oracle_ok:
                reasons.append(
                    f"合理解探针失败: expected overall==1.0, got {or_overall} (solve_rc={or_rc})"
                )
        elif require_oracle:
            oracle_ok = False
            oracle_status = "failed"
            reasons.append("缺少合理解脚本 solution/solve.sh（--require-oracle 已启用）")

        equivalent_samples = rec.get("equivalent_samples") or []
        equivalent_required = rec.get("equivalent_calibration_required") is True
        equivalent_results = []
        equivalent_ok = bool(equivalent_samples) or not equivalent_required
        if not equivalent_ok:
            reasons.append("缺少等价合理解 tests/equivalent_samples/")
        for sample in equivalent_samples:
            name = sample["case"]
            reward = sample.get("reward") or {}
            overall = reward.get("overall", reward.get("reward"))
            apply_rc = sample.get("apply_exit_code")
            sample_errors = []
            if not sample.get("present"):
                sample_errors.append("缺少 apply.sh")
            else:
                if apply_rc != 0:
                    sample_errors.append(f"apply.sh 退出码应为 0，实际 {apply_rc}")
                if isinstance(overall, bool) or overall != 1.0:
                    sample_errors.append(f"overall 应为 1.0，实际 {overall}")
            if sample_errors:
                equivalent_ok = False
                reasons.extend(f"等价合理解[{name}] {error}" for error in sample_errors)
            equivalent_results.append({
                "case": name, "passed": not sample_errors, "errors": sample_errors,
                "apply_exit_code": apply_rc, "reward": reward,
            })

        # Flawed sample probes
        flawed_cases = list(rec.get("flawed_samples") or [])
        flawed_results: list[dict[str, Any]] = []
        flawed_ok = True
        if require_flawed and not flawed_cases:
            flawed_ok = False
            reasons.append("缺少错误样例 tests/flawed_samples/（--require-flawed 已启用）")

        for fc in flawed_cases:
            cname = str(fc.get("case") or "unknown")
            rew = fc.get("reward") or {}
            exp = normalize_flawed_expect(fc.get("expect") or {})
            exp_fail = [str(k) for k in (exp.get("expected_fail_contracts") or [])]
            exp_pass = [str(k) for k in (exp.get("expected_pass_contracts") or [])]
            case_errors: list[str] = []
            if not rew:
                case_errors.append("未生成 reward.json")
            else:
                if exp.get("overall_should_fail", True) and float(rew.get("overall", rew.get("reward", 1.0))) >= 1.0:
                    case_errors.append(f"overall 未拦截错误样例: got {rew.get('overall')}")
                for k in exp_fail:
                    if k not in rew or float(rew[k]) != 0.0:
                        case_errors.append(f"预期失败契约 {k!r} 应为 0.0，实际 {rew.get(k)}")
                for k in exp_pass:
                    if k not in rew or float(rew[k]) < 1.0:
                        case_errors.append(f"预期保留契约 {k!r} 应为 1.0，实际 {rew.get(k)}")
            c_ok = len(case_errors) == 0
            if not c_ok:
                flawed_ok = False
                reasons.extend(f"错误样例[{cname}] {err}" for err in case_errors)
            flawed_results.append({"case": cname, "passed": c_ok, "errors": case_errors, "reward": rew})

        task_ok = noop_ok and oracle_ok and equivalent_ok and flawed_ok
        item = {
            "split": split,
            "task": task_id,
            "passed": task_ok,
            "noop": {"passed": noop_ok, "overall": noop_overall, "reward": noop_reward},
            "oracle": {"status": oracle_status, "passed": oracle_ok, "reward": oracle.get("reward") or {}},
            "equivalent_calibration_required": equivalent_required,
            "equivalent_samples": equivalent_results,
            "flawed_samples": flawed_results,
            "reasons": reasons,
        }
        evaluated_tasks.append(item)
        if not task_ok:
            failed_tasks.append(item)

    all_passed = bool(evaluated_tasks) and len(failed_tasks) == 0
    return {
        "passed": all_passed,
        "total_tasks": len(evaluated_tasks),
        "passed_tasks": len(evaluated_tasks) - len(failed_tasks),
        "failed_task_count": len(failed_tasks),
        "failed_tasks": [f"{x['split']}/{x['task']}" for x in failed_tasks],
        "tasks": evaluated_tasks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate raw dataset verification results.")
    parser.add_argument("--raw-json", type=Path, required=True, help="Raw probe records JSON emitted by verify_dataset_probes.sh")
    parser.add_argument("--out", type=Path, required=True, help="Final probes-report.json output path")
    parser.add_argument("--require-oracle", action="store_true")
    parser.add_argument("--require-flawed", action="store_true")
    args = parser.parse_args(argv)

    raw_doc = json.loads(args.raw_json.read_text(encoding="utf-8-sig"))
    records = raw_doc if isinstance(raw_doc, list) else list(raw_doc.get("tasks") or [])
    report = evaluate_probe_results(
        records,
        require_oracle=args.require_oracle,
        require_flawed=args.require_flawed,
    )
    report = fio.write_record(args.out, report, "probes-report")
    status = "PASS" if report["passed"] else "FAIL"
    print(f"[DATASET_PROBES={status}] tasks={report['passed_tasks']}/{report['total_tasks']} report={args.out}")
    for t in report["tasks"]:
        if not t["passed"]:
            for r in t["reasons"]:
                print(f"  [ERR] {t['split']}/{t['task']}: {r}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
