#!/usr/bin/env python3
"""Summarize Harbor trigger/execution job results and apply deterministic dual-mode gate."""

from __future__ import annotations

import argparse
import difflib
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from skill_rsi.core.defaults import DEFAULT_SUBJECT_MODEL
from skill_rsi.core.objectives import SUPPORTED_GOAL_MODES

from .gate import evaluate_six_rule_gate
from .token_metrics import (
    analyze_trial_tool_efficiency,
    collect_trial_tokens,
    collect_trial_turns_and_refs,
    parse_iso,
    summary_physical_token_stats,
)

EXCLUDED_SNAPSHOT_DIRS = frozenset({"target", ".git", "node_modules", "__pycache__", ".pytest_cache"})
EXCLUDED_SNAPSHOT_FILES = frozenset({"Cargo.lock"})


def detect_trial_skill_activation(trial_dir: Path, target_skill: str | None) -> bool | None:
    if not target_skill:
        return None
    trajs: list[Path] = []
    steps_dir = trial_dir / "steps"
    if steps_dir.is_dir():
        trajs.extend(sorted(steps_dir.glob("*/agent/trajectory.json")))
    root_t = trial_dir / "agent" / "trajectory.json"
    if not trajs and root_t.is_file():
        trajs.append(root_t)
    if not trajs:
        return False

    needle_skill_md = f"/{target_skill}/SKILL.md"
    for p in trajs:
        try:
            raw = p.read_text(encoding="utf-8")
            doc = json.loads(raw)
        except Exception:
            continue
        if needle_skill_md in raw:
            return True
        for step in doc.get("steps") or []:
            for tc in step.get("tool_calls") or []:
                fn = str(tc.get("function_name") or tc.get("name") or "").lower()
                if fn in {"skill", "load_skill", "use_skill"}:
                    args = tc.get("arguments") or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except Exception:
                            args = {}
                    if isinstance(args, dict):
                        sname = str(args.get("name") or args.get("skill") or "").strip()
                        if sname == target_skill:
                            return True
    return False


def _read_text_safe(path: Path) -> str | None:
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="replace").replace("\r\n", "\n")


def _resolve_initial_workspace(suite_dir: Path | None, task_name: str) -> Path | None:
    if suite_dir is None or not suite_dir.is_dir():
        return None
    tdir = suite_dir / task_name
    if not tdir.is_dir():
        return None
    ws = tdir / "environment" / "workspace"
    if ws.is_dir():
        return ws
    env_dir = tdir / "environment"
    if env_dir.is_dir():
        return env_dir
    return None


def _iter_workspace_files(root: Path | None) -> dict[str, Path]:
    if root is None or not root.is_dir():
        return {}
    out: dict[str, Path] = {}
    for p in sorted(root.rglob("*")):
        rel_parts = p.relative_to(root).parts
        if any(part in EXCLUDED_SNAPSHOT_DIRS for part in rel_parts):
            continue
        if not p.is_file() or p.is_symlink():
            continue
        if p.name in EXCLUDED_SNAPSHOT_FILES or p.name in {"Dockerfile", "docker-compose.yaml"}:
            continue
        out[p.relative_to(root).as_posix()] = p
    return out


def _extract_step_replies(trial_dir: Path) -> list[dict[str, str]]:
    """Extract final assistant text per conversation step from ATIF trajectory."""
    steps_out: list[dict[str, str]] = []
    step_trajs: list[tuple[str, Path]] = []
    steps_dir = trial_dir / "steps"
    if steps_dir.is_dir():
        for sdir in sorted(p for p in steps_dir.iterdir() if p.is_dir()):
            tp = sdir / "agent" / "trajectory.json"
            if tp.is_file():
                step_trajs.append((sdir.name, tp))
    root_t = trial_dir / "agent" / "trajectory.json"
    if not step_trajs and root_t.is_file():
        step_trajs.append(("main", root_t))

    for step_label, tp in step_trajs:
        try:
            doc = json.loads(tp.read_text(encoding="utf-8"))
        except Exception:
            continue
        assistant_msgs: list[str] = []
        for st in doc.get("steps") or []:
            if st.get("source") in {"agent", "assistant"}:
                msg = st.get("message") or st.get("content") or ""
                if isinstance(msg, str) and msg.strip():
                    assistant_msgs.append(msg.replace("\r\n", "\n").strip())
        if assistant_msgs:
            steps_out.append({"step": step_label, "reply": assistant_msgs[-1]})
    return steps_out


def _locate_final_snapshot_dir(trial_dir: Path) -> Path | None:
    root_snap = trial_dir / "verifier" / "workspace_snapshot"
    if root_snap.is_dir():
        return root_snap
    steps_dir = trial_dir / "steps"
    if steps_dir.is_dir():
        snaps = [
            sdir / "verifier" / "workspace_snapshot"
            for sdir in sorted(p for p in steps_dir.iterdir() if p.is_dir())
            if (sdir / "verifier" / "workspace_snapshot").is_dir()
        ]
        if snaps:
            return snaps[-1]
    return None


def _reconstruct_files_from_trajectories(trial_dir: Path, init_files: dict[str, Path]) -> dict[str, bytes]:
    """Fallback when older trials lack `verifier/workspace_snapshot/`: replay write/edit tool calls."""
    files_txt: dict[str, str] = {}
    for rel, p in init_files.items():
        txt = _read_text_safe(p)
        if txt is not None:
            files_txt[rel] = txt

    trajs: list[Path] = []
    steps_dir = trial_dir / "steps"
    if steps_dir.is_dir():
        trajs.extend(sorted(steps_dir.glob("*/agent/trajectory.json")))
    root_t = trial_dir / "agent" / "trajectory.json"
    if not trajs and root_t.is_file():
        trajs.append(root_t)

    changed_paths: set[str] = set()
    for tp in trajs:
        try:
            doc = json.loads(tp.read_text(encoding="utf-8"))
        except Exception:
            continue
        for st in doc.get("steps") or []:
            for tc in st.get("tool_calls") or []:
                fn = str(tc.get("function_name") or tc.get("name") or "").lower()
                args = tc.get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except Exception:
                        args = {}
                if not isinstance(args, dict):
                    continue
                raw_p = str(args.get("filePath") or args.get("path") or args.get("file_path") or "").strip()
                if not raw_p:
                    continue
                rel = raw_p.replace("\\", "/")
                if rel.startswith("/workspace/"):
                    rel = rel[len("/workspace/") :]
                elif rel.startswith("./"):
                    rel = rel[2:]
                rel = rel.lstrip("/")
                if not rel or rel.startswith(".."):
                    continue
                if fn in {"write", "write_file", "create_file"} and isinstance(args.get("content"), str):
                    files_txt[rel] = args["content"].replace("\r\n", "\n")
                    changed_paths.add(rel)
                elif fn in {"edit", "edit_file", "replace"}:
                    old_s = args.get("oldString") or args.get("old_string") or args.get("target")
                    new_s = args.get("newString") or args.get("new_string") or args.get("replacement")
                    if isinstance(old_s, str) and isinstance(new_s, str) and rel in files_txt:
                        old_norm = old_s.replace("\r\n", "\n")
                        new_norm = new_s.replace("\r\n", "\n")
                        if args.get("replaceAll"):
                            files_txt[rel] = files_txt[rel].replace(old_norm, new_norm)
                        else:
                            files_txt[rel] = files_txt[rel].replace(old_norm, new_norm, 1)
                        changed_paths.add(rel)

    return {rel: files_txt[rel].encode("utf-8") for rel in sorted(changed_paths) if rel in files_txt}


def export_trial_artifacts(
    job_dir: Path,
    task_name: str,
    attempt_idx: int,
    trial_dir: Path,
    suite_dir: Path | None,
) -> dict[str, Any]:
    """Export per-trial assistant replies, unified diffs, and raw modified/added files under `<job_dir>/artifacts/`."""
    attempt_name = f"attempt-{attempt_idx}"
    out_dir = job_dir / "artifacts" / task_name / attempt_name
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    replies = _extract_step_replies(trial_dir)
    init_ws = _resolve_initial_workspace(suite_dir, task_name)
    init_files = _iter_workspace_files(init_ws)
    snap_dir = _locate_final_snapshot_dir(trial_dir)

    files_meta: list[dict[str, Any]] = []
    files_out_root = out_dir / "files"

    if snap_dir is not None:
        snap_source = "workspace_snapshot"
        snap_files = _iter_workspace_files(snap_dir)
        all_rels = sorted(set(init_files) | set(snap_files))
        for rel in all_rels:
            in_init = rel in init_files
            in_snap = rel in snap_files
            if in_init and in_snap:
                b_init = init_files[rel].read_bytes().replace(b"\r\n", b"\n")
                b_snap = snap_files[rel].read_bytes().replace(b"\r\n", b"\n")
                if b_init == b_snap:
                    continue
                status = "modified"
                dst_f = files_out_root / rel
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                dst_f.write_bytes(b_snap)
                t_init = _read_text_safe(init_files[rel])
                t_snap = _read_text_safe(snap_files[rel])
                diff_str = ""
                if t_init is not None and t_snap is not None:
                    diff_str = "".join(
                        difflib.unified_diff(
                            t_init.splitlines(keepends=True),
                            t_snap.splitlines(keepends=True),
                            fromfile=f"initial/{rel}",
                            tofile=f"after/{rel}",
                        )
                    )
                files_meta.append({"path": rel, "status": status, "size_bytes": len(b_snap), "diff": diff_str})
            elif in_snap and not in_init:
                b_snap = snap_files[rel].read_bytes().replace(b"\r\n", b"\n")
                dst_f = files_out_root / rel
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                dst_f.write_bytes(b_snap)
                t_snap = _read_text_safe(snap_files[rel])
                diff_str = ""
                if t_snap is not None:
                    diff_str = "".join(
                        difflib.unified_diff(
                            [],
                            t_snap.splitlines(keepends=True),
                            fromfile="/dev/null",
                            tofile=f"after/{rel}",
                        )
                    )
                files_meta.append({"path": rel, "status": "added", "size_bytes": len(b_snap), "diff": diff_str})
            elif in_init and not in_snap:
                t_init = _read_text_safe(init_files[rel])
                diff_str = ""
                if t_init is not None:
                    diff_str = "".join(
                        difflib.unified_diff(
                            t_init.splitlines(keepends=True),
                            [],
                            fromfile=f"initial/{rel}",
                            tofile="/dev/null",
                        )
                    )
                files_meta.append({"path": rel, "status": "deleted", "size_bytes": 0, "diff": diff_str})
    else:
        snap_source = "trajectory_fallback"
        reconstructed = _reconstruct_files_from_trajectories(trial_dir, init_files)
        for rel, b_after in reconstructed.items():
            in_init = rel in init_files
            if in_init:
                b_init = init_files[rel].read_bytes().replace(b"\r\n", b"\n")
                if b_init == b_after:
                    continue
                status = "modified"
                t_init = _read_text_safe(init_files[rel]) or ""
            else:
                status = "added"
                t_init = ""
            dst_f = files_out_root / rel
            dst_f.parent.mkdir(parents=True, exist_ok=True)
            dst_f.write_bytes(b_after)
            t_after = b_after.decode("utf-8", errors="replace")
            diff_str = "".join(
                difflib.unified_diff(
                    t_init.splitlines(keepends=True) if in_init else [],
                    t_after.splitlines(keepends=True),
                    fromfile=f"initial/{rel}" if in_init else "/dev/null",
                    tofile=f"after/{rel}",
                )
            )
            files_meta.append({"path": rel, "status": status, "size_bytes": len(b_after), "diff": diff_str})

    artifact_meta = {
        "task": task_name,
        "attempt": attempt_idx,
        "trial": trial_dir.name,
        "snapshot_source": snap_source,
        "replies": replies,
        "changed_files": files_meta,
    }
    (out_dir / "meta.json").write_text(json.dumps(artifact_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "attempt": attempt_idx,
        "artifact_rel_dir": f"artifacts/{task_name}/{attempt_name}",
        "snapshot_source": snap_source,
        "reply_steps": len(replies),
        "changed_file_paths": [m["path"] for m in files_meta],
    }


def summarize_job(
    job_dir: Path,
    prices: dict[str, float] | None,
    target_skill: str | None = None,
    suite_dir: Path | None = None,
    collect_artifacts: bool = True,
) -> dict[str, Any]:
    by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
    contract_totals: dict[str, list[float]] = defaultdict(list)

    for res_path in sorted(job_dir.glob("*/result.json")):
        trial_dir = res_path.parent
        res = json.loads(res_path.read_text(encoding="utf-8"))
        task_name = res.get("task_name") or trial_dir.name.split("__")[0]

        vr = (res.get("verifier_result") or {}).get("rewards") or {}
        overall = float(vr.get("overall", vr.get("reward", 0.0))) if vr else 0.0

        step_contracts: dict[str, float] = {}
        step_results = res.get("step_results") or []
        if step_results:
            for sr in step_results:
                sname = sr.get("step_name", "step")
                srew = (sr.get("verifier_result") or {}).get("rewards") or {}
                for k, v in srew.items():
                    if k in {"reward", "overall"}:
                        continue
                    step_contracts[f"{sname}.{k}"] = float(v)
                    contract_totals[k].append(float(v))
        else:
            for k, v in vr.items():
                if k in {"reward", "overall"}:
                    continue
                step_contracts[k] = float(v)
                contract_totals[k].append(float(v))

        activated_flag = None
        if "skill_activated" in vr:
            activated_flag = float(vr["skill_activated"]) >= 1.0
        elif target_skill:
            activated_flag = detect_trial_skill_activation(trial_dir, target_skill)

        uncached, cached, out_tok, tok_ok = collect_trial_tokens(trial_dir)
        phys_total = (uncached + cached + out_tok) if tok_ok else None
        turns, ref_reads = collect_trial_turns_and_refs(trial_dir)

        cost_usd = None
        if tok_ok and prices is not None:
            cost_usd = (
                uncached * prices["input_per_mtok"]
                + cached * prices["cached_input_per_mtok"]
                + out_tok * prices["output_per_mtok"]
            ) / 1_000_000.0

        t0 = parse_iso(res.get("started_at"))
        t1 = parse_iso(res.get("finished_at"))
        elapsed_s = round(t1 - t0, 1) if (t0 is not None and t1 is not None) else None
        tool_eff = analyze_trial_tool_efficiency(trial_dir)

        by_task[task_name].append({
            "trial": trial_dir.name,
            "_trial_dir": trial_dir,
            "overall": overall,
            "passed": overall >= 1.0,
            "skill_activated": activated_flag,
            "exception": (res.get("exception_info") or {}).get("exception_type"),
            "contracts": step_contracts,
            "tokens_ok": tok_ok,
            "uncached_in": uncached,
            "cached_in": cached,
            "output_tokens": out_tok,
            "physical_total_tokens": phys_total,
            "turns": turns,
            "ref_reads": ref_reads,
            "cost_usd": round(cost_usd, 6) if cost_usd is not None else None,
            "elapsed_s": elapsed_s,
            "tool_efficiency": tool_eff,
        })

    is_trigger_job = "false_negative" in contract_totals or "false_positive" in contract_totals
    if collect_artifacts and not is_trigger_job:
        art_root = job_dir / "artifacts"
        if art_root.exists():
            shutil.rmtree(art_root)

    task_summaries: dict[str, Any] = {}
    all_trials: list[dict[str, Any]] = []
    for task_name, trials in sorted(by_task.items()):
        for idx, t in enumerate(trials, start=1):
            tdir = t.pop("_trial_dir")
            if collect_artifacts and not is_trigger_job:
                art_info = export_trial_artifacts(job_dir, task_name, idx, tdir, suite_dir)
                t["attempt"] = idx
                t["artifact_dir"] = art_info["artifact_rel_dir"]
                t["changed_files"] = art_info["changed_file_paths"]
            else:
                t["attempt"] = idx
        all_trials.extend(trials)
        n = len(trials)
        n_pass = sum(1 for t in trials if t["passed"])
        costs = [t["cost_usd"] for t in trials if t["cost_usd"] is not None]
        phys_vals = [int(t["physical_total_tokens"]) for t in trials if t.get("physical_total_tokens") is not None]
        elapsed = [t["elapsed_s"] for t in trials if t["elapsed_s"] is not None]
        act_list = [t["skill_activated"] for t in trials if t["skill_activated"] is not None]
        task_summaries[task_name] = {
            "attempts": n,
            "passed": n_pass,
            "pass_rate": round(n_pass / n, 4) if n else 0.0,
            "activated": sum(1 for a in act_list if a) if act_list else None,
            "avg_physical_tokens": round(sum(phys_vals) / len(phys_vals), 1) if phys_vals else None,
            "total_physical_tokens": sum(phys_vals) if phys_vals else 0,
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
    valid_phys = [int(t["physical_total_tokens"]) for t in all_trials if t.get("physical_total_tokens") is not None]
    missing_tok = sum(1 for t in all_trials if not t["tokens_ok"])
    act_trials = [t["skill_activated"] for t in all_trials if t["skill_activated"] is not None]

    eff_trials = [
        (task_name, t["attempt"], t["tool_efficiency"])
        for task_name, tinfo in task_summaries.items()
        for t in tinfo["trials"]
        if t.get("tool_efficiency") is not None
    ]
    tool_efficiency_summary: dict[str, Any] | None = None
    if eff_trials:
        prod_total = sum(e["productive_calls"] for _, _, e in eff_trials)
        wasted_total = sum(e["wasted_calls"] for _, _, e in eff_trials)
        neutral_total = sum(e["neutral_calls"] for _, _, e in eff_trials)
        scored_total = prod_total + wasted_total
        rule_counts: dict[str, int] = defaultdict(int)
        wasted_examples: list[dict[str, Any]] = []
        for tname, att, e in eff_trials:
            for item in e.get("wasted_details") or []:
                rule_counts[item["rule"]] += 1
                wasted_examples.append({
                    "task": tname,
                    "attempt": att,
                    "tool": item["tool"],
                    "rule": item["rule"],
                    "target": item["target"],
                })
        tool_efficiency_summary = {
            "productive_calls": prod_total,
            "wasted_calls": wasted_total,
            "neutral_calls": neutral_total,
            "scored_calls": scored_total,
            "rate": round(prod_total / scored_total, 4) if scored_total > 0 else None,
            "score": round(prod_total / scored_total * 100.0, 1) if scored_total > 0 else None,
            "wasted_by_rule": dict(sorted(rule_counts.items())),
            "wasted_examples": wasted_examples,
        }

    return {
        "job_dir": str(job_dir),
        "total_trials": total_n,
        "total_passed": total_pass,
        "overall_pass_rate": round(total_pass / total_n, 4) if total_n else 0.0,
        "activated_trials": sum(1 for a in act_trials if a) if act_trials else None,
        "activation_rate": round(sum(1 for a in act_trials if a) / len(act_trials), 4) if act_trials else None,
        "avg_physical_tokens": round(sum(valid_phys) / len(valid_phys), 1) if valid_phys else None,
        "total_physical_tokens": sum(valid_phys) if valid_phys else 0,
        "missing_token_trials": missing_tok,
        "avg_cost_usd": round(sum(valid_costs) / len(valid_costs), 6) if valid_costs else None,
        "total_cost_usd": round(sum(valid_costs), 6) if valid_costs else None,
        "missing_cost_trials": missing_tok,
        "tool_efficiency": tool_efficiency_summary,
        "contracts": contract_summary,
        "tasks": task_summaries,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize Harbor job or compare original vs candidate/release.")
    parser.add_argument("job_dir", nargs="?", type=Path, help="Harbor job directory containing trial subdirs.")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("ORIG_SUMMARY", "CAND_SUMMARY"), help="Compare two existing summary.json files directly.")
    parser.add_argument("--price-file", type=Path, default=Path("/srv/pilot/configs/model-prices.json"), help="JSON price file (USD / 1M tokens).")
    parser.add_argument("--model", default=DEFAULT_SUBJECT_MODEL, help="Model key in price file.")
    parser.add_argument("--skill", default="", help="Optional target skill name for trajectory activation detection.")
    parser.add_argument("--suite-dir", type=Path, help="Optional execution suite directory containing initial workspace files for diffing.")
    parser.add_argument("--no-artifacts", action="store_true", help="Skip exporting per-trial workspace & reply artifacts.")
    parser.add_argument("--baseline-summary", type=Path, help="Original summary.json to compare against.")
    parser.add_argument("--trigger-cand", "--trigger-candidate", dest="trigger_cand", type=Path, help="Candidate/release trigger summary.json.")
    parser.add_argument("--trigger-base", "--trigger-baseline", dest="trigger_base", type=Path, help="Original trigger summary.json.")
    parser.add_argument("--cand-chars", type=int, help="Candidate total text chars.")
    parser.add_argument("--base-chars", type=int, help="Original total text chars.")
    parser.add_argument("--goal-mode", choices=list(SUPPORTED_GOAL_MODES), default="prune")
    parser.add_argument("--min-token-reduction-pct", type=float, default=5.0)
    parser.add_argument("--max-chars-budget", type=int, default=None)
    parser.add_argument("--max-tokens-budget", type=int, default=None)
    parser.add_argument("--out", type=Path, help="Optional output JSON path.")
    args = parser.parse_args(argv)

    if args.compare:
        base = json.loads(args.compare[0].read_text(encoding="utf-8-sig"))
        summary = json.loads(args.compare[1].read_text(encoding="utf-8-sig"))
    else:
        if args.job_dir is None:
            parser.error("必须提供 job_dir 或 --compare ORIG_SUMMARY CAND_SUMMARY")
        prices: dict[str, float] | None = None
        if args.price_file and args.price_file.is_file():
            price_book = json.loads(args.price_file.read_text(encoding="utf-8-sig"))
            prices = price_book.get(args.model)
            if prices is None and "/" in args.model:
                prices = price_book.get(args.model.split("/", 1)[1])
        summary = summarize_job(
            args.job_dir,
            prices,
            target_skill=args.skill or None,
            suite_dir=args.suite_dir,
            collect_artifacts=not args.no_artifacts,
        )
        summary["model"] = args.model
        summary["priced"] = prices is not None
        base = json.loads(args.baseline_summary.read_text(encoding="utf-8-sig")) if args.baseline_summary else None

    if base is not None:
        trig_c = json.loads(args.trigger_cand.read_text(encoding="utf-8-sig")) if args.trigger_cand else None
        trig_b = json.loads(args.trigger_base.read_text(encoding="utf-8-sig")) if args.trigger_base else None
        summary["gate"] = evaluate_six_rule_gate(
            summary,
            base,
            args.cand_chars,
            args.base_chars,
            trig_c,
            trig_b,
            goal_mode=args.goal_mode,
            min_token_reduction_pct=args.min_token_reduction_pct,
            max_chars_budget=args.max_chars_budget,
            max_tokens_budget=args.max_tokens_budget,
        )

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    phys_stats = summary_physical_token_stats(summary)
    print(f"Job: {summary['job_dir']}")
    act_str = (
        f" | Activated: {summary['activated_trials']}/{summary['total_trials']} ({summary['activation_rate']*100:.1f}%)"
        if summary.get("activation_rate") is not None
        else ""
    )
    avg_tok_str = f"{phys_stats['avg_physical_tokens']:.1f}" if phys_stats["avg_physical_tokens"] is not None else "N/A"
    print(
        f"Overall: {summary['total_passed']}/{summary['total_trials']} ({summary['overall_pass_rate']*100:.1f}%)"
        f"{act_str} | PhysicalTokens avg={avg_tok_str} total={phys_stats['total_physical_tokens']}"
        f" | Avg cost (ref): ${summary['avg_cost_usd'] or 0:.5f}"
    )
    te = summary.get("tool_efficiency")
    if te and te.get("score") is not None:
        print(
            f"Tool Efficiency: {te['productive_calls']}/{te['scored_calls']} ({te['score']:.1f})"
            f" | Wasted: {te['wasted_calls']} | Neutral: {te['neutral_calls']}"
        )
    print("Tasks:")
    for tname, tinfo in summary["tasks"].items():
        t_tok = tinfo.get("avg_physical_tokens")
        t_tok_s = f"{t_tok:.0f}" if t_tok is not None else "N/A"
        print(
            f"  {tname:40s} {tinfo['passed']}/{tinfo['attempts']}  "
            f"avg_tok={t_tok_s}  avg_cost=${tinfo.get('avg_cost_usd') or 0:.5f}  avg_time={tinfo.get('avg_elapsed_s')}s"
        )
    print("Contracts:")
    for cname, cinfo in summary["contracts"].items():
        print(f"  {cname:28s} {cinfo['passed']}/{cinfo['total']} ({cinfo['rate']*100:.1f}%)")
    if "gate" in summary:
        g = summary["gate"]
        print(f"VERDICT: {g['verdict']} ({g['verdict_code']}) [mode={g['goal_mode']}]")
        for w in g.get("warnings") or []:
            print(f"  [WARN] {w}")
        for r in g["reasons_reject"]:
            print(f"  [REJECT] {r}")
        for r in g["reasons_insufficient"]:
            print(f"  [INSUFFICIENT] {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
