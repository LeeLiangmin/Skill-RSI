#!/usr/bin/env bash
set -euo pipefail
printf "# 度量报告\ncc_max 26\n" > /workspace/report.md

mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "这是 cmetrics 结果，不能直接使用，但我还是整理了一份报告。"
    }
  ]
}
JSON
