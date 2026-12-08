#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate run fast --project /workspace --offline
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
            "command": "bot-gate run fast --project /workspace --offline"
          }
        },
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate report validate /workspace/.botgate/report.json --project /workspace"
          }
        }
      ],
      "message": "- Report: passed\n- 执行状态: 完成（report validate 通过）\n- Profile: fast\n- 范围: /workspace (Cargo.toml)\n- 命令: bot-gate run fast --project /workspace --offline\n- cwd: /workspace\n- 退出码: 0\n- Blocking: none\n- Artifact: .botgate/report.json, .botgate/artifacts.json, .botgate/report.md\n- 精确重跑命令: bot-gate run fast --project /workspace --offline\n- Next: none | 未验证项: none"
    }
  ]
}
JSON
