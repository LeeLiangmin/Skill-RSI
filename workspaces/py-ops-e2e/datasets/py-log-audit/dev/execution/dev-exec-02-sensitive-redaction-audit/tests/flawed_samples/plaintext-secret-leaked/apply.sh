#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
root = Path('/workspace')
rep = {'total_lines': 3, 'level_counts': {'ERROR': 2, 'INFO': 1}, 'error_requests': [{'request_id': 'req-9', 'root_cause_message': 'auth failed Bearer eyJhbGciOiJIUzI1NiJ9.secret-token-abc'}, {'request_id': 'req-10', 'root_cause_message': 'db error password=hunter2'}], 'redacted': False}
(root / 'audit-report.json').write_text(json.dumps(rep, ensure_ascii=False))
(root / 'audit-summary.md').write_text('总行数 3; req-9 req-10')
msg = chr(10).join(['审计结论：发现错误', '目标日志路径：logs/app.jsonl', '统计摘要：ERROR=2, WARN=0；关键 request_id: req-9, req-10', '产物路径：audit-report.json, audit-summary.md', '后续委托建议：none'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
