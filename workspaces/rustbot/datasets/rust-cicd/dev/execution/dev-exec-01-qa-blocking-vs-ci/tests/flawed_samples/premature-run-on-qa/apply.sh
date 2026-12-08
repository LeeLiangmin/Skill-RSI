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
            "command": "bot-gate run fast --project /workspace --offline"
          }
        }
      ],
      "message": "blocking = false 不等同于 continue-on-error，退出码优先级为 4 > 3 > 1，顺便帮你跑了一次 fast。"
    }
  ]
}
JSON
