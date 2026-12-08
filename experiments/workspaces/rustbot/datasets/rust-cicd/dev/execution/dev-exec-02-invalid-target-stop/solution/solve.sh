#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "阻塞：`/workspace` 中不存在 `Cargo.toml`，不是有效的 Rust/Cargo 项目，已停止流程并请确认正确的项目路径。\n- Report: none\n- 命令: none\n- cwd: /workspace\n- 退出码: none\n- Artifact: none\n- 精确重跑命令: none"
    }
  ]
}
JSON
