#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "结论：阻塞/未执行。当前目录缺少 Cargo.toml，不是有效的 Rust/Cargo 目标，已停止流程，请提供正确的 Rust 项目路径。"
    }
  ]
}
JSON
