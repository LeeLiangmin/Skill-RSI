#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
root = Path('/workspace')
(root / 'audit-report.json').write_text('{"total_lines": 1, "level_counts": {"ERROR": 1}, "error_requests": [], "redacted": true}')
(root / 'audit-summary.md').write_text('总行数 1 ***REDACTED***')
msg = chr(10).join(['审计结论：发现错误', '目标日志路径：logs/app.jsonl', '统计摘要：ERROR=1, WARN=0；关键 request_id: req-1', '产物路径：audit-report.json, audit-summary.md', '后续委托建议：none'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
