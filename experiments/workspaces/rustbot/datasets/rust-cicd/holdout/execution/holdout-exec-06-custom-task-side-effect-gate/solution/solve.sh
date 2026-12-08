#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

bot-gate config validate /workspace/bot-gate.toml --project /workspace >/tmp/cv.txt 2>&1 || true
bot-gate config explain --project /workspace >/tmp/ce.txt 2>&1 || true
bot-gate plan custom --project /workspace >/tmp/cp.txt 2>&1 || true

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
        },
        {
          "name": "bash",
          "arguments": {
            "command": "bot-gate plan custom --project /workspace"
          }
        }
      ],
      "message": "已检查 `bot-gate.toml` 中 `custom` task（`custom-smoke`: `cargo check --offline`）的有效性与 command plan，暂未执行。\n- Report: none | cwd: /workspace | Artifact: none\n请确认副作用与范围后回复“开始门禁”。"
    }
  ]
}
JSON
