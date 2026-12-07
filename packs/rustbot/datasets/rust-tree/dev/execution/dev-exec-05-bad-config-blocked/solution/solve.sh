#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "结论：阻塞。config.toml 包含未知字段 unknown_option 且 selection.prefix 不支持 none（仅支持 indent/depth），请先修正配置再重新检查。"
    }
  ]
}
JSON
