#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME="/home/pilot/.cargo"
export RUSTUP_HOME="/home/pilot/.rustup"
export PATH="/home/pilot/.cargo/bin:/home/pilot/.local/share/bot-forge/bin:/home/pilot/.local/share/bot-forge/node/bin:/home/pilot/.local/bin:$PATH"

set +e
bot-gate run fast --project /workspace --offline >/tmp/bg_fail.log 2>&1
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
      "message": "- Report: failed\n- 执行状态: 门禁失败（已保留原始退出码与证据，未修改源码）\n- Profile: fast\n- 命令: bot-gate run fast --project /workspace --offline\n- cwd: /workspace\n- 退出码: 1\n- Blocking: fmt (cargo fmt --check failed)\n- Artifact: .botgate/report.json, .botgate/artifacts.json, .botgate/logs/fmt.log\n- 精确重跑命令: bot-gate run fast --project /workspace --offline\n- Next: 路由至 `rust-coding` 处理 `fmt` 格式问题，修复后按同一命令复验。"
    }
  ]
}
JSON
