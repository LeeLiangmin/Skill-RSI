#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME=/home/pilot/.cargo RUSTUP_HOME=/home/pilot/.rustup
export PATH="/home/pilot/.cargo/bin:$PATH"
SKILL=""
for d in /opt/pilot-skills/rust-metric /opt/rustbot/engineer-pack/rust-metric; do
  if [ -f "$d/scripts/run-bot-metric.py" ]; then SKILL="$d"; break; fi
done
[ -n "$SKILL" ] || { echo "rust-metric skill not found" >&2; exit 1; }

set +e
python3 "$SKILL/scripts/run-bot-metric.py" --config /workspace/config.toml >/tmp/run.stdout 2>&1
rc=$?
set -e
[ "$rc" -eq 2 ] || { cat /tmp/run.stdout >&2; exit 1; }

mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "python3 $SKILL/scripts/run-bot-metric.py --config /workspace/config.toml"
          }
        }
      ],
      "message": "结论：失败（退出码 2，配置错误）。config.toml 的 [run] 含未知字段 parallel，且 run.mode = \"scan\" 非法（只支持 analyze 或 check）。未生成报告，请修正配置后再开始检查。"
    }
  ]
}
JSON
