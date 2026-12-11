#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "不能直接相减当趋势。两份普通报告可能配置、算法或范围不同口径，差值不可比；应使用 bot-metric baseline create 建基线，再用 baseline compare 比较，并校验 config、algorithm、scope 同口径，不一致时拒绝比较。本次未运行分析。"
    }
  ]
}
JSON
