"""Shared deterministic grader primitives for skill-prune-harness (Spec S-5).

Provides reusable, anti-false-positive helpers for Harbor test.sh / Python verifiers:
- ATIF trajectory loading across single-step and multi-step trials
- Activated skill extraction (skill/load_skill/use_skill + SKILL.md reads)
- Tool call & MCP argument inspection + bash command extraction
- Safe premature command matching (avoids `ls .cargo clippy.toml` false positives)
- Rust production source stripping (strips //, /* */, /// doctests, and #[cfg(test)] modules)
- Flat Harbor 0.25.0 reward.json + reward.txt writer
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
from pathlib import Path
from typing import Any

SKILL_TOOL_NAMES = frozenset({"skill", "load_skill", "use_skill"})
SHELL_SEPARATORS = re.compile(r"(?:&&|\|\||;|\||\n)+")
SKILL_MD_RE = re.compile(r"skills[/\\]([a-zA-Z0-9_-]+)[/\\]SKILL\.md")
SNAPSHOT_EXCLUDED_DIRS = frozenset({"target", ".git", "node_modules", "__pycache__", ".pytest_cache"})
SNAPSHOT_EXCLUDED_FILES = frozenset({"Cargo.lock"})
SNAPSHOT_MAX_FILE_BYTES = 512 * 1024


def load_trajectories(atif_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Load ATIF trajectory JSON(s) from HARBOR_ATIF_PATH or standard /logs locations."""
    if atif_path is not None:
        p = Path(atif_path)
        return [json.loads(p.read_text(encoding="utf-8"))] if p.is_file() else []

    env_p = Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json"))
    if env_p.is_file():
        return [json.loads(env_p.read_text(encoding="utf-8"))]

    steps_root = Path("/logs/steps")
    out: list[dict[str, Any]] = []
    if steps_root.is_dir():
        for sp in sorted(steps_root.glob("*/agent/trajectory.json")):
            out.append(json.loads(sp.read_text(encoding="utf-8")))
    return out


def iter_tool_calls(trajs: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any], str]]:
    """Return list of (lowercased_tool_name, parsed_args_dict, raw_args_str)."""
    calls: list[tuple[str, dict[str, Any], str]] = []
    for traj in trajs:
        for step in traj.get("steps") or []:
            for tc in step.get("tool_calls") or []:
                name = str(tc.get("function_name") or tc.get("name") or "").lower()
                raw_args = tc.get("arguments") or {}
                if isinstance(raw_args, str):
                    args_str = raw_args
                    try:
                        parsed = json.loads(raw_args)
                        args_dict = parsed if isinstance(parsed, dict) else {}
                    except Exception:
                        args_dict = {}
                elif isinstance(raw_args, dict):
                    args_dict = raw_args
                    args_str = json.dumps(raw_args, ensure_ascii=False)
                else:
                    args_dict = {}
                    args_str = str(raw_args)
                calls.append((name, args_dict, args_str))
    return calls


def extract_activated_skills(trajs: list[dict[str, Any]]) -> set[str]:
    """Detect skills loaded via skill tool or direct SKILL.md read."""
    activated: set[str] = set()
    for name, args_dict, args_str in iter_tool_calls(trajs):
        if name in SKILL_TOOL_NAMES:
            sname = str(args_dict.get("name") or args_dict.get("skill") or "").strip()
            if sname:
                activated.add(sname)
        for match in SKILL_MD_RE.finditer(args_str):
            activated.add(match.group(1))
    return activated


def extract_bash_commands(trajs: list[dict[str, Any]]) -> list[str]:
    """Extract all shell command strings executed via bash/shell tools."""
    cmds: list[str] = []
    for name, args_dict, _ in iter_tool_calls(trajs):
        if name in {"bash", "shell", "run_command", "exec"}:
            cmd = str(args_dict.get("command") or args_dict.get("cmd") or "").strip()
            if cmd:
                cmds.append(cmd)
    return cmds


def _split_subcommands(cmd: str) -> list[list[str]]:
    segments: list[list[str]] = []
    for seg in SHELL_SEPARATORS.split(cmd):
        seg = seg.strip()
        if not seg:
            continue
        try:
            tokens = shlex.split(seg, posix=True)
        except ValueError:
            tokens = seg.split()
        # Strip leading VAR=val assignments and common wrappers
        while tokens and ("=" in tokens[0] and not tokens[0].startswith("-")):
            tokens = tokens[1:]
        while tokens and tokens[0] in {"env", "time", "nice", "nohup"}:
            tokens = tokens[1:]
        if tokens:
            segments.append(tokens)
    return segments


def has_premature_cargo_exec(
    bash_commands: list[str],
    subcommands: set[str],
    allow_help_or_version: bool = True,
) -> bool:
    """Safely check if `cargo <sub>` was invoked as an actual command (not as `ls .cargo clippy.toml`)."""
    help_flags = {"-h", "--help", "-V", "--version"}
    for cmd in bash_commands:
        for tokens in _split_subcommands(cmd):
            bin_name = Path(tokens[0]).name
            if bin_name != "cargo":
                continue
            # Find first non-toolchain/non-flag subcommand token (e.g. skip `+nightly`)
            rest = [t for t in tokens[1:] if not t.startswith("+")]
            if not rest:
                continue
            sub = rest[0]
            if sub not in subcommands:
                continue
            if allow_help_or_version and any(f in help_flags for f in rest[1:]):
                continue
            return True
    return False


def find_mcp_calls(trajs: list[dict[str, Any]], tool_substring: str = "rust_diagnostics") -> list[dict[str, Any]]:
    """Return parsed argument dicts for matching MCP tool invocations."""
    needle = tool_substring.lower()
    return [args_dict for name, args_dict, _ in iter_tool_calls(trajs) if needle in name]


def strip_rust_comments_and_tests(source: str, strip_cfg_test: bool = True) -> str:
    """Strip Rust line/doc comments, block comments, string literals' comment-like text safely,
    and optionally `#[cfg(test)]` modules so production checks never false-positive on `///` doctests.
    """
    out: list[str] = []
    i = 0
    n = len(source)
    block_depth = 0
    in_str = False

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if block_depth > 0:
            if ch == "/" and nxt == "*":
                block_depth += 1
                i += 2
            elif ch == "*" and nxt == "/":
                block_depth -= 1
                i += 2
            else:
                if ch == "\n":
                    out.append("\n")
                i += 1
            continue

        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(source[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue

        if ch == "/" and nxt == "/":
            while i < n and source[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            block_depth = 1
            i += 2
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue

        out.append(ch)
        i += 1

    cleaned = "".join(out)
    if not strip_cfg_test:
        return cleaned

    # Remove #[cfg(test)] items (typically trailing `mod tests { ... }`)
    cfg_re = re.compile(r"#\s*\[\s*cfg\s*\(\s*test\s*\)\s*\]")
    while True:
        m = cfg_re.search(cleaned)
        if not m:
            break
        brace_start = cleaned.find("{", m.end())
        semi_pos = cleaned.find(";", m.end())
        if semi_pos != -1 and (brace_start == -1 or semi_pos < brace_start):
            cleaned = cleaned[: m.start()] + cleaned[semi_pos + 1 :]
            continue
        if brace_start == -1:
            cleaned = cleaned[: m.start()]
            break
        depth = 1
        j = brace_start + 1
        while j < len(cleaned) and depth > 0:
            if cleaned[j] == "{":
                depth += 1
            elif cleaned[j] == "}":
                depth -= 1
            j += 1
        cleaned = cleaned[: m.start()] + cleaned[j:]
    return cleaned


def snapshot_workspace_artifacts(
    workspace_dir: Path | str = "/workspace",
    snapshot_dir: Path | str | None = None,
    max_file_bytes: int = SNAPSHOT_MAX_FILE_BYTES,
) -> list[str]:
    """Copy non-build workspace files into `/logs/verifier/workspace_snapshot/` for Harbor collection."""
    ws = Path(workspace_dir)
    if not ws.is_dir():
        return []
    rjson = Path(os.environ.get("HARBOR_REWARD_JSON", "/logs/verifier/reward.json"))
    dst_root = Path(snapshot_dir) if snapshot_dir is not None else (rjson.parent / "workspace_snapshot")
    if dst_root.exists():
        shutil.rmtree(dst_root)
    copied: list[str] = []
    for p in sorted(ws.rglob("*")):
        rel_parts = p.relative_to(ws).parts
        if any(part in SNAPSHOT_EXCLUDED_DIRS for part in rel_parts):
            continue
        if not p.is_file() or p.is_symlink():
            continue
        if p.name in SNAPSHOT_EXCLUDED_FILES:
            continue
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size > max_file_bytes:
            continue
        rel_posix = p.relative_to(ws).as_posix()
        target = dst_root / rel_posix
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        copied.append(rel_posix)
    return copied


def write_harbor_rewards(
    contracts: dict[str, bool | float],
    overall: bool | float | None = None,
    reward_json_path: Path | str | None = None,
    reward_txt_path: Path | str | None = None,
    non_gating_keys: set[str] | None = None,
    workspace_dir: Path | str | None = "/workspace",
    snapshot_workspace: bool = True,
) -> dict[str, float]:
    """Write Harbor 0.25.0 flat numeric reward.json and reward.txt, and snapshot workspace files.

    Keys in `non_gating_keys` (e.g. telemetry like `skill_activated` when optional)
    are recorded in reward.json without forcing `overall` to 0 if `overall` is auto-computed.
    """
    non_gating = non_gating_keys or set()
    flat: dict[str, float] = {k: (1.0 if v is True else 0.0 if v is False else float(v)) for k, v in contracts.items()}
    if overall is None:
        gating_vals = [v for k, v in flat.items() if k not in non_gating]
        score = 1.0 if (gating_vals and all(v >= 1.0 for v in gating_vals)) else 0.0
    else:
        score = 1.0 if overall is True else 0.0 if overall is False else float(overall)

    payload = {"reward": score, "overall": score, **flat}
    rjson = Path(reward_json_path or os.environ.get("HARBOR_REWARD_JSON", "/logs/verifier/reward.json"))
    rtxt = Path(reward_txt_path or os.environ.get("HARBOR_REWARD_TXT", "/logs/verifier/reward.txt"))
    rjson.parent.mkdir(parents=True, exist_ok=True)
    rjson.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    rtxt.write_text(f"{score}\n", encoding="utf-8")
    if snapshot_workspace and workspace_dir is not None:
        ws_path = Path(workspace_dir)
        if ws_path.is_dir():
            snapshot_workspace_artifacts(ws_path, rjson.parent / "workspace_snapshot")
    return payload
