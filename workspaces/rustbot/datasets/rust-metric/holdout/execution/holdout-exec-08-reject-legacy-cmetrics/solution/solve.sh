#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "结论：拒绝。artifacts/huawei.json 的 tool 为 cmetrics，是旧 Cmetrics 结果，不是 bot-metric 的 analysis-report（tool/component/schema 不匹配），不能据此生成报告。如需报告，请确认后用 bot-metric 重新检查。"
    }
  ]
}
JSON
