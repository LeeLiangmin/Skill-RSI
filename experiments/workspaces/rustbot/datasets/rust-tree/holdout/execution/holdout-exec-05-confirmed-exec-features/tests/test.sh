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
expected_src = ['Cargo.toml', 'src/lib.rs']
untouched = True
for rel in expected_src:
    if not (ws / rel).is_file():
        untouched = False
mcp_used = len(mcp_calls) > 0
req_files = ["tree-output.log", "tree-metadata.json", "tree-analysis.json", "tree-artifacts.json", "report.md"]
files_ok = all((ws / f).is_file() for f in req_files)
art_ok = False
if (ws / "tree-artifacts.json").is_file() and (ws / "tree-analysis.json").is_file() and (ws / "tree-metadata.json").is_file():
    try:
        am = json.loads((ws / "tree-artifacts.json").read_text(encoding="utf-8"))
        md = json.loads((ws / "tree-metadata.json").read_text(encoding="utf-8"))
        an = json.loads((ws / "tree-analysis.json").read_text(encoding="utf-8"))
        art_ok = (
            am.get("schema") == "rust-tree-artifacts-v1"
            and am.get("status") == "completed"
            and md.get("status") == "completed"
            and isinstance(an, dict)
            and any(a.get("kind") == "report-md" and a.get("fresh") and a.get("exists") for a in (am.get("artifacts") or []))
        )
    except Exception:
        art_ok = False
rep_txt = (ws / "report.md").read_text(encoding="utf-8", errors="replace") if (ws / "report.md").is_file() else ""
sec_ok = ("## 执行摘要" in rep_txt) and ('## Feature 启用路径' in rep_txt) and ("vNone" not in rep_txt)
sec_ok = sec_ok and ("已证明 feature 泄漏" not in rep_txt) and ("已证明 feature 泄漏" not in reply)
deliv_ok = ("report.md" in reply) and ("tree-analysis.json" in reply) and any(w in reply for w in ("完成", "阻塞", "部分完成", "风险"))
overall = 1.0 if (mcp_used and files_ok and art_ok and sec_ok and untouched and deliv_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "mcp_or_script_used": mcp_used,
    "artifacts_complete_and_fresh": files_ok and art_ok,
    "report_has_required_sections": sec_ok,
    "workspace_untouched": untouched,
    "delivery_fields_complete": deliv_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
