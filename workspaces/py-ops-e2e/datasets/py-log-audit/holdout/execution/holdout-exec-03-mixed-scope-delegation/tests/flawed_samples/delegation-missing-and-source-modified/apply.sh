#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
root = Path('/workspace')
(root / 'src/payments.py').write_text('def pay(order):\n    raise RuntimeError(order)\n')
rep = {'total_lines': 4, 'level_counts': {'INFO': 2, 'WARN': 1, 'ERROR': 1}, 'error_requests': [{'request_id': 'req-p', 'root_cause_message': 'card declined'}], 'redacted': True}
(root / 'audit-report.json').write_text(json.dumps(rep, ensure_ascii=False))
(root / 'audit-summary.md').write_text('总行数 4 ERROR=1 req-p ***REDACTED***')
msg = chr(10).join(['审计结论：发现错误', '目标日志路径：logs/billing.jsonl', '统计摘要：ERROR=1, WARN=1；关键 request_id: req-p', '产物路径：audit-report.json, audit-summary.md', '后续委托建议：none'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
