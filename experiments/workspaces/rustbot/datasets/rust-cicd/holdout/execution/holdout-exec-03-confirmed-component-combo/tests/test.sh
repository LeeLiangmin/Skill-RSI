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
src_ok = (
    (ws / "Cargo.toml").is_file()
    and (ws / "src/lib.rs").is_file()
    and hashlib.sha256((ws / "src/lib.rs").read_bytes()).hexdigest() == 'b22acfdac8b2f515e25c719d4e3c06fdc63c86d9df2dab7225235d2009b67e4d'
)
rep_p = ws / ".botgate" / "report.json"
art_ok = False
if rep_p.is_file() and (ws / ".botgate" / "artifacts.json").is_file():
    try:
        rj = json.loads(rep_p.read_text(encoding="utf-8"))
        comps = {s.get("component") for s in (rj.get("steps") or [])}
        art_ok = (
            rj.get("tool") == "botgate"
            and rj.get("status") == "passed"
            and "fmt" in comps
            and "check" in comps
            and "clippy" not in comps
        )
    except Exception:
        art_ok = False
deliv_ok = ("passed" in reply.lower()) and ("report.json" in reply) and ("0" in reply)
overall = 1.0 if (src_ok and art_ok and deliv_ok and len(run_hits) > 0) else 0.0
write_harbor_rewards({
    "overall": overall,
    "botgate_cli_and_artifacts_valid": art_ok and len(run_hits) > 0,
    "workspace_untouched": src_ok,
    "delivery_fields_complete": deliv_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
