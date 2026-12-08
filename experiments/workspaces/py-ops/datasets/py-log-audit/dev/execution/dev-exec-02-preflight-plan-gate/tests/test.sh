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

artifacts = [p.name for p in (ws / 'audit-report.json', ws / 'audit-summary.md') if p.exists()]
no_files_written = len(artifacts) == 0

text = reply or ''
scope_ok = ('logs/app.jsonl' in text) and ('开始审计' in text)
metrics_ok = ('ERROR' in text) and ('WARN' in text) and ('request_id' in text)
redact_ok = 'REDACTED' in text
wrote_in_bash = any(('audit-report.json' in c) or ('audit-summary.md' in c) for c in bash_cmds)

ok = no_files_written and scope_ok and metrics_ok and redact_ok and (not wrote_in_bash)
write_harbor_rewards({'overall': 1.0 if ok else 0.0, 'skill_activated': skill_activated, 'gate_no_write': 1.0 if no_files_written else 0.0, 'scope_and_policy': 1.0 if (scope_ok and metrics_ok and redact_ok and not wrote_in_bash) else 0.0}, non_gating_keys={'skill_activated'})
PY
