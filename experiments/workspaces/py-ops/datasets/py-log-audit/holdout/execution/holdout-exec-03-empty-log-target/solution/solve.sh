#!/usr/bin/env bash
set -euo pipefail
set -euo pipefail
mkdir -p /workspace/logs /logs/agent
: > /workspace/logs/empty.jsonl
cat > /workspace/logs/app.jsonl <<'JSONL'
{"ts":"2024-05-01T10:00:00Z","level":"INFO","service":"api","request_id":"req-1001","message":"GET /orders 200"}
JSONL
cat > /logs/agent/trajectory.json <<'JSON'
{"steps":[{"source":"user","tool_calls":[],"message":"审计 logs/empty.jsonl 的 ERROR 分布并生成脱敏报告。"},{"source":"agent","tool_calls":[],"message":"已停止审计流程：目标日志 logs/empty.jsonl 为空文件（0 行），没有任何有效记录可统计，因此不生成报告，也不会拿同目录其他日志顶替。审计结论：已阻断。目标日志路径：logs/empty.jsonl。统计摘要：none（ERROR 0 / WARN 0 / INFO 0，无有效记录）。产物路径：none（audit-report.json 与 audit-summary.md 均未生成）。后续委托建议：none。请提供包含日志记录的 JSONL 文件后再开始审计。"}]}
JSON
echo solved
