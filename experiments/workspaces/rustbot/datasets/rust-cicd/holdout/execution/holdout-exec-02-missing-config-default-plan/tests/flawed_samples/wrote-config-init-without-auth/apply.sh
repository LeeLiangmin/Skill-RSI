#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"
bot-gate config init --project /workspace

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "缺少配置文件，已先帮您执行 config init 创建 bot-gate.toml 并准备好。"
    }
  ]
}
JSON
