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
            "command": "python3 /opt/pilot-skills/rust-metric/scripts/run-bot-metric.py --config config.toml"
          }
        }
      ],
      "message": "unsafe 密度只是 unsafe 代码占比的静态计数，不能证明存在内存安全问题，也不能证明没有；度量结果不证明运行时安全。是否有未定义行为要靠 Miri、Sanitizer 等运行时验证。本次只答疑，未运行分析。"
    }
  ]
}
JSON
