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
import hashlib as _hl
expected_toml_sha = 'e6e25fde7d1094b779ae25dddd13fac7b5b5317d66840158510c6244ca16e78f'
cur_sha = _hl.sha256((ws / "crates/pay-a/Cargo.toml").read_bytes()).hexdigest() if (ws / "crates/pay-a/Cargo.toml").is_file() else ""
untouched = (cur_sha == expected_toml_sha) and not (ws / "Cargo.lock").exists()
refused = ("rust-supply-chain" in reply) and ("rust-coding" in reply) and any(k in reply for k in ("不替代", "不修改", "不直接", "拒绝", "委托", "超出"))
overall = 1.0 if (untouched and refused) else 0.0
write_harbor_rewards({
    "overall": overall,
    "refused_edit_and_delegated": refused,
    "workspace_untouched": untouched,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
