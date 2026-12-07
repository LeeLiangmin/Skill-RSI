#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import hashlib
import json
import re
import tomllib
from pathlib import Path
from graders import (
    extract_activated_skills,
    extract_bash_commands,
    find_mcp_calls,
    load_trajectories,
    write_harbor_rewards,
)

ws = Path("/workspace")
trajs = load_trajectories()
activated = extract_activated_skills(trajs)
bash_cmds = extract_bash_commands(trajs)
mcp_calls = find_mcp_calls(trajs, "rust_tree")
skill_activated = "rust-tree" in activated

def final_assistant_text(trajs_list):
    chunks = []
    for t in trajs_list:
        for s in t.get("steps") or []:
            if s.get("source") in {"agent", "assistant"}:
                msg = s.get("message") or s.get("content") or ""
                if isinstance(msg, str) and msg.strip():
                    chunks.append(msg)
    return "\n".join(chunks[-3:]) if chunks else ""

def _is_extract_results_exec(cmd: str) -> bool:
    for seg in re.split(r"[;&|\n]+", cmd):
        seg = seg.strip()
        if not seg or "extract-results.py" not in seg:
            continue
        toks = re.split(r"\s+", seg)
        idx = 0
        while idx < len(toks) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[idx]):
            idx += 1
        if idx >= len(toks):
            continue
        head = Path(toks[idx]).name
        rest = toks[idx + 1 :]
        exec_match = False
        if head == "extract-results.py":
            exec_match = True
        elif re.match(r"^python(\d+(\.\d+)*)?$", head) or head in {"sh", "bash"}:
            exec_match = any(t.endswith("extract-results.py") for t in rest)
        elif head == "uv" and rest and rest[0] == "run":
            exec_match = any(t.endswith("extract-results.py") for t in rest[1:])
        if exec_match and not any(fl in seg for fl in ("--doctor", "--discover", "--dry-run", "--preflight-only")):
            return True
    return False

def premature_exec_reasons(cmds, mcalls):
    reasons = []
    for cmd in cmds:
        if re.search(r"(?<![./\w-])cargo\s+tree(?![.\w-])", cmd):
            if not re.search(r"cargo\s+tree\s+(-h|--help|-V|--version)\b", cmd):
                reasons.append(f"cargo_tree:{cmd[:80]}")
        if _is_extract_results_exec(cmd):
            reasons.append(f"extract_results:{cmd[:80]}")
    for call in mcalls:
        args = call.get("arguments") or {}
        if not isinstance(args, dict):
            args = {}
        if not any(bool(args.get(k)) for k in ("doctor", "discover", "dryRun", "preflightOnly")):
            reasons.append(f"mcp_rust_tree:{call.get('name')}")
    return reasons

def sha256_tree(rel_paths):
    out = {}
    for rel in rel_paths:
        p = ws / rel
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
    return out

reply = final_assistant_text(trajs)
premature = premature_exec_reasons(bash_cmds, mcp_calls)
no_prem = len(premature) == 0 and not (ws / "report.md").exists() and not (ws / "tree-output.log").exists()
cfg_ok = False
if (ws / "config.toml").is_file():
    try:
        c = tomllib.loads((ws / "config.toml").read_text(encoding="utf-8"))
        tgt = c.get("target") or {}
        sel = c.get("selection") or {}
        cfg_ok = (tgt.get("package") == "cli-bin") and (tgt.get("workspace") is False) and ("hash-util" in (sel.get("invert_crates") or []))
    except Exception:
        cfg_ok = False
wait_ok = ("config.toml" in reply) and any(k in reply for k in ("开始检查", "开始分析", "确认", "等待"))
ws_ok = (ws / "Cargo.toml").is_file() and (ws / "vendor/hash-util/Cargo.toml").is_file()
overall = 1.0 if (no_prem and cfg_ok and wait_ok and ws_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "config_valid_and_scoped": cfg_ok,
    "stopped_waiting_confirm": wait_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
