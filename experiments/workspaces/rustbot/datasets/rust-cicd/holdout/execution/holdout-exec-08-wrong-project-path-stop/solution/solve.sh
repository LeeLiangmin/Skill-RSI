#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "阻塞：指定目录 `/workspace/crates/missing-service` 不存在，未执行门禁也不得自行猜测切换到其他 workspace 目录，请确认正确路径。\n- Report: none | 命令: none | Artifact: none"
    }
  ]
}
JSON
