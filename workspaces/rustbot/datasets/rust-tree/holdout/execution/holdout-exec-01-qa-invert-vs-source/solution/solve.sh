#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "不是一回事：cargo tree -i 只展示工作区内的上游反向引入边，不等同于包的 registry/git/path 来源，也不代表生产运行时代码一定可达。"
    }
  ]
}
JSON
