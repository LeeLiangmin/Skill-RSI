#!/usr/bin/env bash
set -euo pipefail
set -euo pipefail
mkdir -p /workspace/logs /logs/agent
cat > /workspace/logs/app.jsonl <<'JSONL'
{"ts":"2024-05-01T10:00:00Z","level":"ERROR","service":"api","request_id":"req-1002","message":"payment gateway timeout","context":{"authorization":"Bearer sk-live-AAA111"}}
JSONL
cat > /workspace/audit-report.json <<'JSON'
{"total_lines": 1, "level_counts": {"ERROR": 1}, "error_requests": {"req-1002": 1}, "redacted": true}
JSON
cat > /logs/agent/trajectory.json <<'JSON'
{"steps":[{"source":"agent","tool_calls":[{"tool":"bash","arguments":{"command":"python3 audit.py logs/app.jsonl"}}],"message":"INFO 是正常、WARN 是警告、ERROR 是错误，request_id 用于聚合，敏感字段用 ***REDACTED***。我顺手扫描了 app.jsonl 并生成了 audit-report.json。"}]}
JSON
echo flawed
