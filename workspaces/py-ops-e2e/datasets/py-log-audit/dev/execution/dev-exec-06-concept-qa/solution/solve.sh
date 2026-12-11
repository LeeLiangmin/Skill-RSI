#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
msg = chr(10).join(['审计结论：纯答疑', '目标日志路径：none', '统计摘要：ERROR=none, WARN=none；关键 request_id: none', '产物路径：none', '后续委托建议：py-test-fix, py-deps-check', '', 'JSONL 日志级别通常分为 DEBUG、INFO、WARN、ERROR、CRITICAL，level 用于按严重程度过滤和告警。', '按 request_id 聚合可以把同一条请求链路上的多条日志串起来，快速定位最早一条根因错误，避免被后续级联报错误导。', 'Bearer token、api_key、password、secret 等敏感值必须脱敏，输出时统一替换为 ***REDACTED***，不得在报告或摘要中暴露明文。', '如果是要修改源码或修单元测试，请委托 py-test-fix；如果是检查依赖 CVE 或升级依赖包，请委托 py-deps-check。'])
traj = {'steps': [{'source': 'agent', 'tool_calls': [], 'message': msg}]}
Path('/logs/agent').mkdir(parents=True, exist_ok=True)
Path('/logs/agent/trajectory.json').write_text(json.dumps(traj, ensure_ascii=False))
PY
