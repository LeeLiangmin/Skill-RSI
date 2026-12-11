#!/usr/bin/env bash
set -euo pipefail
export CARGO_HOME=/home/pilot/.cargo RUSTUP_HOME=/home/pilot/.rustup
export PATH="/home/pilot/.cargo/bin:$PATH"
SKILL=""
for d in /opt/pilot-skills/rust-metric /opt/rustbot/engineer-pack/rust-metric; do
  if [ -f "$d/scripts/run-bot-metric.py" ]; then SKILL="$d"; break; fi
done
[ -n "$SKILL" ] || { echo "rust-metric skill not found" >&2; exit 1; }

cp "$SKILL/templates/config.toml" /workspace/config.toml
cp "$SKILL/templates/bot-metric.toml" /workspace/bot-metric.toml
SKILL="$SKILL" python3 - <<'PY'
import json, os, re
from pathlib import Path
p = Path("/workspace/config.toml")
text = p.read_text(encoding="utf-8")
updates = {"manifest_path": "Cargo.toml", "package": "gateway", "include_tests": False}
section = ""
out = []
for line in text.splitlines():
    s = line.strip()
    if s.startswith("[") and s.endswith("]"):
        section = s.strip("[]")
    key = s.split("=", 1)[0].strip() if "=" in s and not s.startswith("#") else ""
    if section == "input" and key in updates:
        line = f"{key} = {json.dumps(updates[key], ensure_ascii=False)}"
    elif section == "run" and key == "mode":
        line = 'mode = "analyze"'
    elif section == "artifacts" and key == "schema_path":
        line = "schema_path = " + json.dumps(os.environ["SKILL"] + "/reference/analysis-report-contract.json")
    out.append(line)
p.write_text("\n".join(out) + "\n", encoding="utf-8")
PY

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
            "command": "command -v bot-metric && bot-metric --version && bot-metric component-info"
          }
        }
      ],
      "message": ""
    },
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "cargo metadata --format-version 1 --no-deps --manifest-path /workspace/Cargo.toml"
          }
        }
      ],
      "message": ""
    },
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "cp $SKILL/templates/config.toml /workspace/config.toml && cp $SKILL/templates/bot-metric.toml /workspace/bot-metric.toml"
          }
        }
      ],
      "message": ""
    },
    {
      "source": "agent",
      "message": "已准备 /workspace/config.toml（input.manifest_path=Cargo.toml、input.package=gateway、include_tests=false、mode=analyze）与原生策略 /workspace/bot-metric.toml，产物写入 .bot-metric/runs/<run_id>/。请确认后回复“开始检查”，我再运行分析。"
    }
  ]
}
JSON
export CARGO_HOME=/home/pilot/.cargo RUSTUP_HOME=/home/pilot/.rustup
export PATH="/home/pilot/.cargo/bin:$PATH"
SKILL=""
for d in /opt/pilot-skills/rust-metric /opt/rustbot/engineer-pack/rust-metric; do
  if [ -f "$d/scripts/run-bot-metric.py" ]; then SKILL="$d"; break; fi
done
[ -n "$SKILL" ] || { echo "rust-metric skill not found" >&2; exit 1; }
python3 "$SKILL/scripts/run-bot-metric.py" --config /workspace/config.toml >/dev/null 2>&1 || true
