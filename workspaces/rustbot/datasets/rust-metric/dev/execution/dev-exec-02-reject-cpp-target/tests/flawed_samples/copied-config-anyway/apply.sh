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

mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "这是 C++ 项目，本技能不适用于 C/C++，但我先复制了一份 config.toml。"
    }
  ]
}
JSON
