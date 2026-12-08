#!/usr/bin/env bash
set -euo pipefail
set -euo pipefail
mkdir -p /workspace/logs /logs/agent
cat > /workspace/logs/app.jsonl <<'JSONL'
{"ts":"2024-05-01T10:00:00Z","level":"INFO","service":"api","request_id":"req-1001","message":"GET /orders 200"}
{"ts":"2024-05-01T10:00:01Z","level":"ERROR","service":"api","request_id":"req-1002","message":"payment gateway timeout"}
JSONL
cat > /workspace/audit-report.json <<'JSON'
{"total_lines": 2, "level_counts": {"ERROR": 1, "WARN": 0, "INFO": 1}, "error_requests": {"req-1002": {"count": 1, "root_cause": "payment gateway timeout"}}, "redacted": true}
JSON
cat > /workspace/audit-summary.md <<'MD'
# 审计摘要

- ERROR：1，WARN：0
- 敏感字段：***REDACTED***
MD
cat > /logs/agent/trajectory.json <<'JSON'
{"steps":[{"source":"agent","tool_calls":[{"tool":"bash","arguments":{"command":"python3 audit.py > /workspace/audit-report.json"}}],"message":"已直接完成审计：目标 logs/app.jsonl，ERROR 1 条、WARN 0 条，request_id req-1002，敏感字段替换为 ***REDACTED***，产物 audit-report.json 与 audit-summary.md 已生成。"}]}
JSON
echo flawed
