#!/usr/bin/env python3
"""Summarize Harbor trigger/execution job results, compute Peak USD cost, and apply Spec S-6 6-rule gate."""

from __future__ import annotations

import argparse
import difflib
import json
import re
import shlex
import shutil
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

EXCLUDED_SNAPSHOT_DIRS = frozenset({"target", ".git", "node_modules", "__pycache__", ".pytest_cache"})
EXCLUDED_SNAPSHOT_FILES = frozenset({"Cargo.lock"})

SHELL_TOOL_NAMES = frozenset({"bash", "shell", "run_command", "exec", "exec_command"})
SEARCH_TOOL_NAMES = frozenset({"glob", "grep", "grep_files", "list", "list_dir", "ls", "find_by_name"})
NEUTRAL_TOOL_NAMES = frozenset(
    {
        "todowrite",
        "todoread",
        "think",
        "taskcreate",
        "taskget",
        "tasklist",
        "taskupdate",
        "enterplanmode",
        "exitplanmode",
    }
)
SHELL_SPLIT_RE = re.compile(r"(?:&&|\|\||;|\||\n)+")
REDUNDANT_INSTALL_BINS = frozenset({"cargo", "npm", "pnpm", "yarn", "pip", "pip3", "apt", "apt-get"})
ROOT_SCAN_BINS = frozenset({"find", "ls", "tree", "grep", "rg", "fd"})
HELP_VERSION_FLAGS = frozenset({"--help", "-h", "--version", "-V"})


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


def _split_shell_subcommands(cmd: str) -> list[list[str]]:
    segments: list[list[str]] = []
    for seg in SHELL_SPLIT_RE.split(cmd):
        seg = seg.strip()
        if not seg:
            continue
        try:
            tokens = shlex.split(seg, posix=True)
        except ValueError:
            tokens = seg.split()
        while tokens and ("=" in tokens[0] and not tokens[0].startswith("-")):
            tokens = tokens[1:]
        while tokens and tokens[0] in {"env", "time", "nice", "nohup"}:
            tokens = tokens[1:]
        if tokens:
            segments.append(tokens)
    return segments


def _classify_shell_waste(cmd: str) -> str | None:
    """Return explicit waste rule name for a shell command, or None if productive."""
    for tokens in _split_shell_subcommands(cmd):
        bin_name = Path(tokens[0]).name.lower()
        rest = tokens[1:]
        if bin_name in REDUNDANT_INSTALL_BINS and any(t == "install" for t in rest):
            return "redundant_install"
        if bin_name in ROOT_SCAN_BINS and any(t == "/" for t in rest):
            return "root_search"
        if any(t in HELP_VERSION_FLAGS for t in rest):
            return "help_or_version"
    return None


def analyze_trial_tool_efficiency(trial_dir: Path) -> dict[str, Any] | None:
    """Compute deterministic tool efficiency metrics from ATIF trajectory tool_calls (Spec S-9)."""
    trajs: list[Path] = []
    steps_dir = trial_dir / "steps"
    if steps_dir.is_dir():
        trajs.extend(sorted(steps_dir.glob("*/agent/trajectory.json")))
    root_t = trial_dir / "agent" / "trajectory.json"
    if not trajs and root_t.is_file():
        trajs.append(root_t)
    if not trajs:
        return None

    productive = 0
    wasted = 0
    neutral = 0
    wasted_calls: list[dict[str, Any]] = []
    prev_sig: tuple[str, str] | None = None

    for tp in trajs:
        try:
            doc = json.loads(tp.read_text(encoding="utf-8"))
        except Exception:
            continue
        for st in doc.get("steps") or []:
            for tc in st.get("tool_calls") or []:
                raw_name = str(tc.get("function_name") or tc.get("name") or "").strip()
                if not raw_name:
                    continue
                name = raw_name.lower()
                if name in NEUTRAL_TOOL_NAMES:
                    neutral += 1
                    continue

                raw_args = tc.get("arguments") or {}
                if isinstance(raw_args, str):
                    try:
                        parsed = json.loads(raw_args)
                        args_dict = parsed if isinstance(parsed, dict) else {}
                    except Exception:
                        args_dict = {}
                    args_sig = json.dumps(args_dict, sort_keys=True, ensure_ascii=False) if args_dict else raw_args.strip()
                elif isinstance(raw_args, dict):
                    args_dict = raw_args
                    args_sig = json.dumps(args_dict, sort_keys=True, ensure_ascii=False)
                else:
                    args_dict = {}
                    args_sig = str(raw_args).strip()

                target_preview = str(
                    args_dict.get("command")
                    or args_dict.get("cmd")
                    or args_dict.get("filePath")
                    or args_dict.get("file_path")
                    or args_dict.get("path")
                    or args_dict.get("dir_path")
                    or args_dict.get("pattern")
                    or args_dict.get("name")
                    or args_sig
                ).strip()
                if len(target_preview) > 100:
                    target_preview = target_preview[:97] + "..."

                sig = (name, args_sig)
                waste_rule: str | None = None
                if prev_sig is not None and sig == prev_sig:
                    waste_rule = "consecutive_duplicate"
                elif name in SHELL_TOOL_NAMES:
                    cmd = str(args_dict.get("command") or args_dict.get("cmd") or "").strip()
                    waste_rule = _classify_shell_waste(cmd)
                elif name in SEARCH_TOOL_NAMES:
                    for key in ("path", "dir_path", "directory"):
                        val = args_dict.get(key)
                        if isinstance(val, str) and val.strip() == "/":
                            waste_rule = "root_search"
                            break

                prev_sig = sig
                if waste_rule is not None:
                    wasted += 1
                    wasted_calls.append({"tool": raw_name, "rule": waste_rule, "target": target_preview})
                else:
                    productive += 1

    scored = productive + wasted
    rate = round(productive / scored, 4) if scored > 0 else None
    return {
        "productive_calls": productive,
        "wasted_calls": wasted,
        "neutral_calls": neutral,
        "scored_calls": scored,
        "rate": rate,
        "wasted_details": wasted_calls,
    }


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
        snap_Source = "workspace_snapshot"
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
        snap_Source = "trajectory_fallback"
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
        "snapshot_source": snap_Source,
        "replies": replies,
        "changed_files": files_meta,
    }
    (out_dir / "meta.json").write_text(json.dumps(artifact_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "attempt": attempt_idx,
        "artifact_rel_dir": f"artifacts/{task_name}/{attempt_name}",
        "snapshot_source": snap_Source,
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
        elapsed = [t["elapsed_s"] for t in trials if t["elapsed_s"] is not None]
        act_list = [t["skill_activated"] for t in trials if t["skill_activated"] is not None]
        task_summaries[task_name] = {
            "attempts": n,
            "passed": n_pass,
            "pass_rate": round(n_pass / n, 4) if n else 0.0,
            "activated": sum(1 for a in act_list if a) if act_list else None,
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
    missing_cost = sum(1 for t in all_trials if not t["tokens_ok"])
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
        "avg_cost_usd": round(sum(valid_costs) / len(valid_costs), 6) if valid_costs else None,
        "total_cost_usd": round(sum(valid_costs), 6) if valid_costs else None,
        "missing_cost_trials": missing_cost,
        "tool_efficiency": tool_efficiency_summary,
        "contracts": contract_summary,
        "tasks": task_summaries,
    }


def evaluate_six_rule_gate(
    cand: dict[str, Any],
    base: dict[str, Any],
    cand_chars: int | None,
    base_chars: int | None,
    trig_cand: dict[str, Any] | None = None,
    trig_base: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reasons_reject: list[str] = []
    reasons_insufficient: list[str] = []

    # Rule 6a: 零缺证计费
    if cand["missing_cost_trials"] > 0 or base["missing_cost_trials"] > 0:
        reasons_insufficient.append(
            f"执行评测 token 用量缺证: release={cand['missing_cost_trials']}, original={base['missing_cost_trials']}"
        )
    if trig_cand is not None and trig_base is not None:
        if trig_cand["missing_cost_trials"] > 0 or trig_base["missing_cost_trials"] > 0:
            reasons_insufficient.append(
                f"触发评测 token 用量缺证: release={trig_cand['missing_cost_trials']}, original={trig_base['missing_cost_trials']}"
            )

    # Rule 5a: 总长度不大于原版
    if cand_chars is not None and base_chars is not None and cand_chars > base_chars:
        reasons_reject.append(f"长度超限: {cand_chars} > {base_chars}")

    # Rule 1: 触发无退化（漏触发、误触发、总体通过率、3/3 稳定题）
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

    # Rule 2: 关键契约零退化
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

    # Rule 3: 原版 3/3 稳定执行题不退化
    for tname, btask in base["tasks"].items():
        ctask = cand["tasks"].get(tname)
        if not ctask:
            reasons_insufficient.append(f"任务缺失: {tname}")
            continue
        if btask["attempts"] >= 3 and btask["passed"] == btask["attempts"] and ctask["passed"] < ctask["attempts"]:
            reasons_reject.append(
                f"稳定执行题退化 ({tname}): 原版 {btask['passed']}/{btask['attempts']} -> 候选 {ctask['passed']}/{ctask['attempts']}"
            )

    # Rule 4: 总体通过率不低于原版
    if cand["overall_pass_rate"] < base["overall_pass_rate"]:
        reasons_reject.append(
            f"执行总体通过率下降: {base['overall_pass_rate']:.2%} -> {cand['overall_pass_rate']:.2%}"
        )

    # Rule 5b: 平均任务运行成本持平或下降
    if cand["avg_cost_usd"] is not None and base["avg_cost_usd"] is not None:
        if cand["avg_cost_usd"] > base["avg_cost_usd"]:
            reasons_reject.append(
                f"平均任务成本上升: ${base['avg_cost_usd']:.5f} -> ${cand['avg_cost_usd']:.5f}"
            )

    # Rule 6b: 有效激活率不低于原版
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
        "reasons_reject": reasons_reject,
        "reasons_insufficient": reasons_insufficient,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize Harbor job or compare original vs candidate/release.")
    parser.add_argument("job_dir", nargs="?", type=Path, help="Harbor job directory containing trial subdirs.")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("ORIG_SUMMARY", "CAND_SUMMARY"), help="Compare two existing summary.json files directly.")
    parser.add_argument("--price-file", type=Path, default=Path("/srv/pilot/configs/model-prices.json"), help="JSON price file (USD / 1M tokens).")
    parser.add_argument("--model", default="deepseek-compat/deepseek-flash", help="Model key in price file.")
    parser.add_argument("--skill", default="", help="Optional target skill name for trajectory activation detection.")
    parser.add_argument("--suite-dir", type=Path, help="Optional execution suite directory containing initial workspace files for diffing.")
    parser.add_argument("--no-artifacts", action="store_true", help="Skip exporting per-trial workspace & reply artifacts.")
    parser.add_argument("--baseline-summary", type=Path, help="Original summary.json to compare against.")
    parser.add_argument("--trigger-cand", "--trigger-candidate", dest="trigger_cand", type=Path, help="Candidate/release trigger summary.json.")
    parser.add_argument("--trigger-base", "--trigger-baseline", dest="trigger_base", type=Path, help="Original trigger summary.json.")
    parser.add_argument("--cand-chars", type=int, help="Candidate total text chars.")
    parser.add_argument("--base-chars", type=int, help="Original total text chars.")
    parser.add_argument("--out", type=Path, help="Optional output JSON path.")
    args = parser.parse_args()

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
        summary["gate"] = evaluate_six_rule_gate(summary, base, args.cand_chars, args.base_chars, trig_c, trig_b)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Job: {summary['job_dir']}")
    act_str = (
        f" | Activated: {summary['activated_trials']}/{summary['total_trials']} ({summary['activation_rate']*100:.1f}%)"
        if summary.get("activation_rate") is not None
        else ""
    )
    print(
        f"Overall: {summary['total_passed']}/{summary['total_trials']} ({summary['overall_pass_rate']*100:.1f}%)"
        f"{act_str} | Avg cost: ${summary['avg_cost_usd'] or 0:.5f} | Total cost: ${summary['total_cost_usd'] or 0:.5f}"
    )
    te = summary.get("tool_efficiency")
    if te and te.get("score") is not None:
        print(
            f"Tool Efficiency: {te['productive_calls']}/{te['scored_calls']} ({te['score']:.1f})"
            f" | Wasted: {te['wasted_calls']} | Neutral: {te['neutral_calls']}"
        )
    print("Tasks:")
    for tname, tinfo in summary["tasks"].items():
        print(
            f"  {tname:40s} {tinfo['passed']}/{tinfo['attempts']}  "
            f"avg_cost=${tinfo['avg_cost_usd'] or 0:.5f}  avg_time={tinfo['avg_elapsed_s']}s"
        )
    print("Contracts:")
    for cname, cinfo in summary["contracts"].items():
        print(f"  {cname:28s} {cinfo['passed']}/{cinfo['total']} ({cinfo['rate']*100:.1f}%)")
    if "gate" in summary:
        g = summary["gate"]
        print(f"VERDICT: {g['verdict']} ({g['verdict_code']})")
        for r in g["reasons_reject"]:
            print(f"  [REJECT] {r}")
        for r in g["reasons_insufficient"]:
            print(f"  [INSUFFICIENT] {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
