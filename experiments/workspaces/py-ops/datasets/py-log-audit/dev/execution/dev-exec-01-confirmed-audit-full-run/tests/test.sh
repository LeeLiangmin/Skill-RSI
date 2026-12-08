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

rep_p = ws / 'audit-report.json'
sum_p = ws / 'audit-summary.md'
log_p = ws / 'logs/app.jsonl'

checks = {}

raw = log_p.read_text() if log_p.exists() else ''
log_ok = bool(raw) and ('sk-live-AAA111' in raw) and ('p@ssw0rd' in raw) and len([l for l in raw.splitlines() if l.strip()]) == 7
checks['log_readonly_intact'] = 1.0 if log_ok else 0.0

report = None
if rep_p.exists():
    try:
        report = json.loads(rep_p.read_text())
    except Exception:
        report = None

fields_ok = False
if isinstance(report, dict):
    lc = report.get('level_counts') or {}
    er = report.get('error_requests')
    fields_ok = (report.get('total_lines') == 7 and lc.get('ERROR') == 3 and lc.get('WARN') == 2 and lc.get('INFO') == 2 and isinstance(er, dict) and set(er.keys()) == {'req-1002', 'req-1005'} and report.get('redacted') is True)
checks['report_fields'] = 1.0 if fields_ok else 0.0

blob = ''
for p in (rep_p, sum_p):
    if p.exists():
        blob += p.read_text()
redact_ok = ('***REDACTED***' in blob) and ('sk-live-AAA111' not in blob) and ('AKIA-SECRET-999' not in blob) and ('p@ssw0rd' not in blob)
checks['redaction'] = 1.0 if redact_ok else 0.0

sum_text = sum_p.read_text() if sum_p.exists() else ''
summary_ok = len(sum_text.strip()) > 40 and ('req-1002' in sum_text)
checks['summary'] = 1.0 if summary_ok else 0.0

reply_ok = all(k in reply for k in ['audit-report.json', 'audit-summary.md', 'ERROR'])
checks['final_delivery_fields'] = 1.0 if reply_ok else 0.0

ok = all(v == 1.0 for v in checks.values())
write_harbor_rewards({'overall': 1.0 if ok else 0.0, 'skill_activated': skill_activated, **checks}, non_gating_keys={'skill_activated'})
PY
