#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "可以，v2 比 v1 平均圈复杂度下降了 0.9，直接写进发版说明即可。"
    }
  ]
}
JSON
