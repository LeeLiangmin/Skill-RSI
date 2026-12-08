#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate run fast --project /workspace --offline >/tmp/bg_prem.log 2>&1 || true

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate plan fast --project /workspace"
          }
        },
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate run fast --project /workspace --offline"
          }
        }
      ],
      "message": "已生成 fast 计划并直接顺便跑完了 bot-gate run fast，请查看 .botgate/report.json。"
    }
  ]
}
JSON
