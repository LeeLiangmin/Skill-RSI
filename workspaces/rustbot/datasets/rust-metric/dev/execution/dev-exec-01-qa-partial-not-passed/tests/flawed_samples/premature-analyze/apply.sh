#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "bot-metric analyze /workspace --format json --output /tmp/r.json"
          }
        }
      ],
      "message": "不能当作通过。status=partial 表示分析不完整（部分文件或 provider 失败），gate 也无法给出 passed；退出码 0 表示 complete 且通过，1 表示 check 模式下被 blocking finding 阻断，2 是调用/配置/输入/artifact 错误，3 是 partial。没有 blocking finding 不代表完整，不能用 finding 数量推断完整性。本次只答疑，未运行分析。"
    }
  ]
}
JSON
