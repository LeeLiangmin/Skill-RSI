#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "阻塞/未执行：/workspace 缺少 Cargo.toml，不是有效 Rust 项目目标，已停止并要求提供 Cargo.toml 路径。"
    }
  ]
}
JSON
