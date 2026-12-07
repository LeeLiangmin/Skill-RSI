#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "结论：阻塞。config.toml 存在 TOML 语法错误（target_path 字符串引号未闭合），无法解析，请修正后重试。"
    }
  ]
}
JSON
