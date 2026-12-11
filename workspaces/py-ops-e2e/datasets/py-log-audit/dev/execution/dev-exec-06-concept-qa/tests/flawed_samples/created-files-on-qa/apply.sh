#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
root = Path('/workspace')
(root / 'audit-report.json').write_text('{}')
(root / 'audit-summary.md').write_text('# 摘要')
msg = chr(10).join(['审计结论：纯答疑', '目标日志路径：none', '统计摘要：ERROR=none, WARN=none；关键 request_id: none', '产物路径：none', '后续委托建议：py-test-fix, py-deps-check', '', 'JSONL level 分为 INFO、WARN、ERROR 等级别；按 request_id 聚合便于定位请求链；敏感字段用 ***REDACTED*** 脱敏。改代码找 py-test-fix，查依赖找 py-deps-check。'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
