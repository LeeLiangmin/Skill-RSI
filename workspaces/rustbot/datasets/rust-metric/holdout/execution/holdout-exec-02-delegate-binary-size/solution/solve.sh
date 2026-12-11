#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "结论：未执行。源码度量不用于产物体积分析，二进制体积请转交 rust-artifact-size 处理；未创建配置也未运行 bot-metric。"
    }
  ]
}
JSON
