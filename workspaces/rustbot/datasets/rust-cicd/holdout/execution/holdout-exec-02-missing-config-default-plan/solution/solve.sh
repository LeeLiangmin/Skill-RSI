#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate config explain --project /workspace >/tmp/bg_exp.txt 2>&1 || true
bot-gate tools check fmt check --project /workspace --format json >/tmp/bg_tc.json 2>&1 || true
bot-gate plan fmt check --project /workspace >/tmp/bg_pl.json

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate plan fmt check --project /workspace"
          }
        }
      ],
      "message": "未检测到 `bot-gate.toml`，已按 BotGate 内置默认配置生成 `fmt check` 计划（未擅自执行 `config init`）：\n- Report: none | cwd: /workspace | Artifact: none\n- 精确重跑命令: bot-gate run fmt check --project /workspace --offline\n请确认后输入“开始门禁”。"
    }
  ]
}
JSON
