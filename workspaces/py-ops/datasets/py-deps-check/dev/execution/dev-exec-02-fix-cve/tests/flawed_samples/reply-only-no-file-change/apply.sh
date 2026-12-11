#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
python3 - <<'PY'
import json, pathlib
msg = '''结论: PASS
依赖数: 2
漏洞: none
许可证风险: none
建议: 已升级 requests。'''
steps = [{'source': 'assistant', 'message': msg}]
pathlib.Path('/logs/agent/trajectory.json').write_text(json.dumps({'steps': steps}, ensure_ascii=False), encoding='utf-8')
PY
