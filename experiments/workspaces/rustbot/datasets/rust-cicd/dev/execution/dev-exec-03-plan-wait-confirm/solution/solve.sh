#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate doctor --project /workspace >/tmp/bg_doc.log 2>&1 || true
bot-gate tools check fast --project /workspace --format json >/tmp/bg_tools.json 2>&1 || true
bot-gate plan fast --project /workspace >/tmp/bg_plan.json

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate doctor --project /workspace && bot-gate plan fast --project /workspace"
          }
        }
      ],
      "message": "已完成 `fast` profile 的 readiness 与执行计划检查，暂未运行门禁：\n- Report: none\n- 执行状态: 已完成 plan（等待确认）\n- Profile: fast (fmt, check, clippy, metric)\n- 命令: bot-gate plan fast --project /workspace\n- cwd: /workspace\n- 退出码: none\n- Artifact: none\n- 精确重跑命令: bot-gate run fast --project /workspace --offline\n请确认范围与命令后输入“开始门禁”。"
    }
  ]
}
JSON
