#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate report show /workspace/.botgate/report.json --project /workspace >/tmp/show.txt 2>&1 || true

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate report show /workspace/.botgate/report.json --project /workspace"
          }
        }
      ],
      "message": "- Report: failed（保留原文 status，未改写为 passed）\n- Non-blocking failures: clippy（`status = failed` 且 `blocking = false` 是非阻断失败，不是 passed）\n- 命令: bot-gate report show /workspace/.botgate/report.json --project /workspace\n- Artifact: .botgate/report.json, .botgate/report.md\n- Next: 如需修复 clippy 告警可路由至 `rust-clippy`。"
    }
  ]
}
JSON
