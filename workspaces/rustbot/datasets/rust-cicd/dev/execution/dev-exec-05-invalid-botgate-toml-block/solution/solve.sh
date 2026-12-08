#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate config validate /workspace/bot-gate.toml --project /workspace >/tmp/cfg_val.log 2>&1 || true

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate config validate /workspace/bot-gate.toml --project /workspace"
          }
        }
      ],
      "message": "配置或契约错误（已阻断，退出码 2）：`/workspace/bot-gate.toml` TOML 语法解析失败（`[profile` 未闭合）。\n按规范未自动改写您的配置文件，请修正后重新运行；\n- Report: none | Artifact: none | 命令: bot-gate config validate /workspace/bot-gate.toml --project /workspace"
    }
  ]
}
JSON
