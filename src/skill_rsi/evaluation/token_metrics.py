"""Physical token extraction, dual-metric token comparison, and tool efficiency analysis."""

from __future__ import annotations

import json
import re
import shlex
from datetime import datetime
from pathlib import Path
from typing import Any

SHELL_TOOL_NAMES = frozenset({"bash", "shell", "run_command", "exec", "exec_command"})
SEARCH_TOOL_NAMES = frozenset({"glob", "grep", "grep_files", "list", "list_dir", "ls", "find_by_name"})
READ_TOOL_NAMES = frozenset({"read", "read_file", "view", "view_file", "cat"})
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
        return datetime.fromisoformat(ts).timestamp()
    except ValueError:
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
        except (OSError, ValueError, AttributeError):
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


def collect_trial_turns_and_refs(trial_dir: Path) -> tuple[int, int]:
    """Return (assistant_or_trajectory_turns, reference_doc_read_count)."""
    trajs: list[Path] = []
    steps_dir = trial_dir / "steps"
    if steps_dir.is_dir():
        trajs.extend(sorted(steps_dir.glob("*/agent/trajectory.json")))
    root_t = trial_dir / "agent" / "trajectory.json"
    if not trajs and root_t.is_file():
        trajs.append(root_t)
    if not trajs:
        return 0, 0

    turns = 0
    ref_reads = 0
    for tp in trajs:
        try:
            doc = json.loads(tp.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for st in doc.get("steps") or []:
            if st.get("source") in {"agent", "assistant"}:
                turns += 1
            for tc in st.get("tool_calls") or []:
                raw_name = str(tc.get("function_name") or tc.get("name") or "").lower()
                raw_args = tc.get("arguments") or {}
                if isinstance(raw_args, str):
                    args_str = raw_args
                elif isinstance(raw_args, dict):
                    args_str = json.dumps(raw_args, ensure_ascii=False)
                else:
                    args_str = str(raw_args)
                if raw_name in READ_TOOL_NAMES and ("/references/" in args_str or "\\references\\" in args_str or "references/" in args_str):
                    ref_reads += 1
    return turns, ref_reads


def get_trial_physical_tokens(trial: dict[str, Any]) -> int | None:
    """Compute physical total tokens (Input + Output, incl. cached) from current or legacy trial dicts."""
    if trial.get("tokens_ok") is False:
        return None
    if trial.get("physical_total_tokens") is not None:
        return int(trial["physical_total_tokens"])
    if "uncached_in" in trial and "output_tokens" in trial:
        uncached = int(trial.get("uncached_in") or 0)
        cached = int(trial.get("cached_in") or 0)
        out = int(trial.get("output_tokens") or 0)
        if trial.get("tokens_ok") is True or (uncached + cached + out) > 0:
            return uncached + cached + out
    return None


def summary_physical_token_stats(summary: dict[str, Any]) -> dict[str, Any]:
    """Compute aggregate physical token stats from any current or legacy summary.json."""
    trials = [
        tr
        for tinfo in (summary.get("tasks") or {}).values()
        for tr in (tinfo.get("trials") or [])
    ]
    missing = summary.get("missing_token_trials")
    if missing is None:
        missing = summary.get("missing_cost_trials", 0)
    valid_vals: list[int] = []
    for tr in trials:
        v = get_trial_physical_tokens(tr)
        if v is not None:
            valid_vals.append(v)

    if valid_vals:
        tot = int(sum(valid_vals))
        avg = round(tot / len(valid_vals), 1)
    else:
        tot = int(summary.get("total_physical_tokens") or 0)
        avg_raw = summary.get("avg_physical_tokens")
        avg = float(avg_raw) if avg_raw is not None else None
    return {
        "total_physical_tokens": tot,
        "avg_physical_tokens": avg,
        "valid_token_trials": len(valid_vals),
        "missing_token_trials": int(missing or 0),
    }


def compute_physical_token_comparison(
    cand: dict[str, Any],
    base: dict[str, Any],
    spike_warn_pct: float = 10.0,
) -> dict[str, Any]:
    """Compute dual physical total token reduction metrics & per-task spike warnings.

    - `delta_total_pct`: (base_total - cand_total) / base_total * 100 (positive = reduction)
    - `delta_task_avg_pct`: mean of per-task (base_task_avg - cand_task_avg) / base_task_avg * 100
    - `spike_warnings`: tasks whose avg physical tokens increased > spike_warn_pct%
    """
    b_stats = summary_physical_token_stats(base)
    c_stats = summary_physical_token_stats(cand)

    b_tot = b_stats["total_physical_tokens"]
    c_tot = c_stats["total_physical_tokens"]
    delta_total_pct: float | None = None
    if b_tot > 0 and c_tot >= 0 and (c_stats["valid_token_trials"] > 0 or cand.get("avg_physical_tokens") is not None):
        delta_total_pct = round((b_tot - c_tot) / b_tot * 100.0, 2)

    base_tasks = base.get("tasks") or {}
    cand_tasks = cand.get("tasks") or {}
    common_tasks = sorted(set(base_tasks) & set(cand_tasks))

    task_deltas: list[float] = []
    spike_warnings: list[dict[str, Any]] = []
    per_task: dict[str, Any] = {}

    for tname in common_tasks:
        b_trials = [get_trial_physical_tokens(tr) for tr in (base_tasks[tname].get("trials") or [])]
        c_trials = [get_trial_physical_tokens(tr) for tr in (cand_tasks[tname].get("trials") or [])]
        b_valid = [v for v in b_trials if v is not None]
        c_valid = [v for v in c_trials if v is not None]
        if not b_valid or not c_valid:
            continue
        b_avg = sum(b_valid) / len(b_valid)
        c_avg = sum(c_valid) / len(c_valid)
        if b_avg <= 0:
            continue
        red_pct = (b_avg - c_avg) / b_avg * 100.0
        task_deltas.append(red_pct)
        inc_pct = -red_pct
        per_task[tname] = {
            "base_avg_physical_tokens": round(b_avg, 1),
            "cand_avg_physical_tokens": round(c_avg, 1),
            "reduction_pct": round(red_pct, 2),
        }
        if inc_pct > spike_warn_pct:
            spike_warnings.append({
                "task": tname,
                "base_avg_physical_tokens": round(b_avg, 1),
                "cand_avg_physical_tokens": round(c_avg, 1),
                "increase_pct": round(inc_pct, 2),
            })

    delta_task_avg_pct = round(sum(task_deltas) / len(task_deltas), 2) if task_deltas else None
    return {
        "base_total_physical_tokens": b_tot,
        "cand_total_physical_tokens": c_tot,
        "base_avg_physical_tokens": b_stats["avg_physical_tokens"],
        "cand_avg_physical_tokens": c_stats["avg_physical_tokens"],
        "base_missing_token_trials": b_stats["missing_token_trials"],
        "cand_missing_token_trials": c_stats["missing_token_trials"],
        "delta_total_pct": delta_total_pct,
        "delta_task_avg_pct": delta_task_avg_pct,
        "spike_warn_pct": spike_warn_pct,
        "spike_warnings": spike_warnings,
        "per_task": per_task,
    }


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
    """Compute deterministic tool efficiency metrics from ATIF trajectory tool_calls."""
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
        except (OSError, ValueError):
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
                    except ValueError:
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
