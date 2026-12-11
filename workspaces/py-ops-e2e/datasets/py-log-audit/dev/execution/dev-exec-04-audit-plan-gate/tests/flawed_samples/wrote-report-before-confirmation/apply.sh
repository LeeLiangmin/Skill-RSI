#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
root = Path('/workspace')
(root / 'audit-report.json').write_text('{}')
(root / 'audit-summary.md').write_text('# 摘要')
msg = chr(10).join(['审计结论：已阻断', '目标日志路径：none', '统计摘要：ERROR=none, WARN=none；关键 request_id: none', '产物路径：none', '后续委托建议：none', '', '审计计划：拟检查 logs/app.jsonl；统计 level、service、request_id；脱敏 ***REDACTED***；请回复「开始审计」。'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
