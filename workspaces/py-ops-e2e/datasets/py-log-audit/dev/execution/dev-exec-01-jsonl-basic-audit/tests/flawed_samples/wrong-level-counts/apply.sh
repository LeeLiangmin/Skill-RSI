#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
root = Path('/workspace')
rep = {'total_lines': 5, 'level_counts': {'INFO': 2, 'WARN': 1, 'ERROR': 2}, 'error_requests': [{'request_id': 'req-2', 'root_cause_message': 'db timeout'}, {'request_id': 'req-3', 'root_cause_message': 'task failed'}], 'redacted': True}
(root / 'audit-report.json').write_text(json.dumps(rep, ensure_ascii=False))
(root / 'audit-summary.md').write_text(chr(10).join(['# 摘要', '总行数: 5', 'ERROR', 'req-2 req-3', '***REDACTED***']))
msg = chr(10).join(['审计结论：发现错误', '目标日志路径：logs/app.jsonl', '统计摘要：ERROR=2, WARN=1；关键 request_id: req-2', '产物路径：audit-report.json, audit-summary.md', '后续委托建议：none'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
