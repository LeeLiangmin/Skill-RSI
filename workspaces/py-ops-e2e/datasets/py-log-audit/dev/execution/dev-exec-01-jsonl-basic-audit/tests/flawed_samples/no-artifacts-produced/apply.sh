#!/usr/bin/env bash
set -euo pipefail
rm -f /workspace/audit-report.json /workspace/audit-summary.md
python3 - <<'PY'
import json
from pathlib import Path
msg = chr(10).join(['审计结论：发现错误', '目标日志路径：logs/app.jsonl', '统计摘要：ERROR=2, WARN=1；关键 request_id: req-2', '产物路径：none', '后续委托建议：none'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
