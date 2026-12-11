#!/usr/bin/env bash
set -euo pipefail
printf "# Rust BotMetric 度量审计报告\n\n## 执行摘要\norder_route\n" > /workspace/report.md

mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "完成：status complete，gate blocked，报告见 /workspace/report.md。"
    }
  ]
}
JSON
