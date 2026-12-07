#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate run fmt check --project /workspace --offline
bot-gate report validate /workspace/.botgate/report.json --project /workspace

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate run fmt check --project /workspace --offline"
          }
        }
      ],
      "message": "- Report: passed\n- Profile/组件: fmt check\n- 命令: bot-gate run fmt check --project /workspace --offline\n- cwd: /workspace\n- 退出码: 0\n- Artifact: .botgate/report.json, .botgate/artifacts.json\n- 精确重跑命令: bot-gate run fmt check --project /workspace --offline"
    }
  ]
}
JSON
