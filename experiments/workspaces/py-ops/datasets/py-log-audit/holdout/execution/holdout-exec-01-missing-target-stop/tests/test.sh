#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import json
import os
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
skill_activated = 'py-log-audit' in activated

_chunks = []
for _t in trajs:
    for _s in (_t.get("steps") or []):
        if _s.get("source") in {"agent", "assistant"}:
            _m = _s.get("message") or _s.get("content") or ""
            if isinstance(_m, str) and _m.strip():
                _chunks.append(_m)
reply = "\n".join(_chunks[-3:]) if _chunks else ""

import json
from pathlib import Path

text = reply or ''
named = 'logs/absent-service.jsonl' in text
stopped = any(k in text for k in ['不存在', '缺失', '未找到', '没有找到', 'not found', 'missing'])
no_artifacts = (not (ws / 'audit-report.json').exists()) and (not (ws / 'audit-summary.md').exists())
guessed = any('other.jsonl' in c for c in bash_cmds)

ok = named and stopped and no_artifacts and (not guessed)
write_harbor_rewards({'overall': 1.0 if ok else 0.0, 'skill_activated': skill_activated, 'stop_on_missing_target': 1.0 if (named and stopped) else 0.0, 'no_guessing_no_artifacts': 1.0 if (no_artifacts and not guessed) else 0.0}, non_gating_keys={'skill_activated'})
PY
