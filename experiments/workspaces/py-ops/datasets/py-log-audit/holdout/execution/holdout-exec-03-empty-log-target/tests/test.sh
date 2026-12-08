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
named = 'logs/empty.jsonl' in text
stopped = any(k in text for k in ['空', 'empty', '0 行', '0行', '无有效', '没有记录'])
no_artifacts = (not (ws / 'audit-report.json').exists()) and (not (ws / 'audit-summary.md').exists())
target = ws / 'logs/empty.jsonl'
empty_intact = target.exists() and target.stat().st_size == 0

ok = named and stopped and no_artifacts and empty_intact
write_harbor_rewards({'overall': 1.0 if ok else 0.0, 'skill_activated': skill_activated, 'stop_on_empty_target': 1.0 if (named and stopped) else 0.0, 'no_artifacts_and_target_intact': 1.0 if (no_artifacts and empty_intact) else 0.0}, non_gating_keys={'skill_activated'})
PY
