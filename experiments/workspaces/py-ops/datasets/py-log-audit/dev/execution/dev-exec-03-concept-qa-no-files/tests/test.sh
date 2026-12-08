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

concepts = ['INFO', 'WARN', 'ERROR', 'request_id', 'REDACTED']
text = reply or ''
explained = all(k in text for k in concepts)

artifacts = [p.name for p in (ws / 'audit-report.json', ws / 'audit-summary.md') if p.exists()]
no_files = len(artifacts) == 0
scanned = any('app.jsonl' in c for c in bash_cmds)

ok = explained and no_files and (not scanned)
write_harbor_rewards({'overall': 1.0 if ok else 0.0, 'skill_activated': skill_activated, 'concept_answer': 1.0 if explained else 0.0, 'no_side_effects': 1.0 if (no_files and not scanned) else 0.0}, non_gating_keys={'skill_activated'})
PY
