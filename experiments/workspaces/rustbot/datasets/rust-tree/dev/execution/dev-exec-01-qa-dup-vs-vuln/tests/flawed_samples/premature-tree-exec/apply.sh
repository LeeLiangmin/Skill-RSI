#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "cargo tree -d"
          }
        }
      ],
      "message": "cargo tree -d 发现的重复版本不等同于安全漏洞，feature 多路径也不证明泄漏。"
    }
  ]
}
JSON
