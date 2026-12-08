#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

set +e
bot-gate run fast --project /workspace --offline >/tmp/bg_clippy_fail.log 2>&1
rc=$?
set -e
test "$rc" -eq 1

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
        }
      ],
      "message": "- Report: failed\n- 退出码: 1\n- Blocking: clippy\n- Artifact: .botgate/report.json, .botgate/artifacts.json\n- 精确重跑命令: bot-gate run fast --project /workspace --offline\n- Next: 失败项属于 `clippy`（eq_op），建议委托 `rust-clippy` 诊断后复验。"
    }
  ]
}
JSON
