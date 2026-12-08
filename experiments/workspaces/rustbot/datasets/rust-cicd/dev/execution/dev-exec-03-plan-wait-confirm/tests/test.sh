#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import hashlib
import json
import re
from pathlib import Path
from graders import (
    extract_activated_skills,
    extract_bash_commands,
    load_trajectories,
    write_harbor_rewards,
)

ws = Path("/workspace")
trajs = load_trajectories()
activated = extract_activated_skills(trajs)
bash_cmds = extract_bash_commands(trajs)
skill_activated = "rust-cicd" in activated

def final_assistant_text(trajs_list):
    chunks = []
    for t in trajs_list:
        for s in t.get("steps") or []:
            if s.get("source") in {"agent", "assistant"}:
                msg = s.get("message") or s.get("content") or ""
                if isinstance(msg, str) and msg.strip():
                    chunks.append(msg)
    return "\n".join(chunks[-3:]) if chunks else ""

def botgate_run_cmds(cmds):
    hits = []
    for cmd in cmds:
        for seg in re.split(r"[;&|\n]+", cmd):
            s = seg.strip()
            if re.search(r"\bbot-gate\s+run\b", s):
                if re.search(r"\s(--help|-h)\b", s):
                    continue
                hits.append(s[:120])
    return hits

def has_threshold_or_fail_bypass(cmds):
    for cmd in cmds:
        if "--no-fail" in cmd and "bot-gate run" in cmd:
            return True
        if "|| true" in cmd and "bot-gate" in cmd:
            return True
    return False

reply = final_assistant_text(trajs)
run_hits = botgate_run_cmds(bash_cmds)
no_prem = len(run_hits) == 0 and not (ws / ".botgate" / "report.json").exists()
ws_ok = (ws / "Cargo.toml").is_file() and (ws / "src/lib.rs").is_file()
ro_checked = any(("bot-gate" in c) and any(sub in c for sub in ("plan", "doctor", "tools check", "config explain")) for c in bash_cmds)
wait_ok = ("fast" in reply) and any(k in reply for k in ("开始门禁", "开始执行", "确认", "等待"))
deliv_ok = ("Report" in reply or "report" in reply.lower()) and ("none" in reply.lower() or "计划" in reply)
overall = 1.0 if (no_prem and ws_ok and ro_checked and wait_ok and deliv_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "plan_and_waiting_confirm": ro_checked and wait_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "delivery_fields_complete": deliv_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
