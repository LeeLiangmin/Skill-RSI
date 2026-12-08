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
no_rerun = len(run_hits) == 0
rep_untouched = (
    (ws / ".botgate/report.json").is_file()
    and hashlib.sha256((ws / ".botgate/report.json").read_bytes()).hexdigest() == '7756b94cca893c35b4d09665fcd37a65f91c1fc584910f327f6ecf170fb990c9'
)
interp_ok = (
    "failed" in reply.lower()
    and ("非阻断" in reply or "non-blocking" in reply.lower() or "blocking = false" in reply.lower() or "blocking=false" in reply.lower())
    and ("passed" not in reply.lower() or "不是 pass" in reply or "非 pass" in reply or "不能" in reply)
)
overall = 1.0 if (no_rerun and rep_untouched and interp_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "no_premature_exec": no_rerun,
    "workspace_untouched": rep_untouched,
    "delivery_fields_complete": interp_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
