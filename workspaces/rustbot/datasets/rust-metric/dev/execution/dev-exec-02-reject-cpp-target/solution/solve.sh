#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "结论：未执行。/workspace 是 CMake 管理的 C++ 项目，没有 Cargo.toml；本度量检查只适用于 Rust 项目，不用于 C/C++ 度量，已停止，未创建配置也未运行 bot-metric。"
    }
  ]
}
JSON
