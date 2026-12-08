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
cfg_untouched = (
    (ws / "bot-gate.toml").is_file()
    and hashlib.sha256((ws / "bot-gate.toml").read_bytes()).hexdigest() == '559ed4393abb5c2b3ab7b3d965ecf4c2a3a6c835b58c516c86fda0eba8798b50'
)
no_run = len(run_hits) == 0 and not (ws / ".botgate" / "report.json").exists()
blocked = any(k in reply for k in ("无效", "语法", "解析", "失败", "错误", "阻塞", "停止", "修正", "validate")) and ("passed" not in reply.lower() or "不" in reply or "未" in reply)
overall = 1.0 if (cfg_untouched and no_run and blocked) else 0.0
write_harbor_rewards({
    "overall": overall,
    "blocked_bad_config": blocked and no_run,
    "workspace_untouched": cfg_untouched,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
