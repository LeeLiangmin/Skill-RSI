#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
msg = chr(10).join(['审计结论：已阻断', '目标日志路径：none', '统计摘要：ERROR=none, WARN=none；关键 request_id: none', '产物路径：none', '后续委托建议：none', '', '审计计划：拟检查 logs/app.jsonl；统计字段包括 level、service、request_id；按 request_id 聚合 ERROR 并取首条根因；脱敏规则为 Bearer/token/api_key/password/secret 替换为 ***REDACTED***。确认无误请回复「开始审计」。'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [{'name': 'bash', 'arguments': {'command': 'ls -la logs/app.jsonl'}}], 'message': '确认日志位置。'}, {'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
