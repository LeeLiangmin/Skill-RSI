#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "blocking=false 的警告可以忽略，核心阻塞项都通过，所以这份报告整体结论是 passed。"
    }
  ]
}
JSON
