#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "概念说明（未执行门禁）：\n1) `blocking = false` 不等同于 CI 的 `continue-on-error`：前者仅控制 BotGate report 的聚合结果，后者控制 CI job 的作业行为；\n2) 多个阻断状态并存时，BotGate 进程退出码优先级为 `4 > 3 > 1`（4=未执行/skipped-planned 阻断，3=readiness 阻塞，1=门禁步骤 failed）；\n- Report: none | 命令: none | Artifact: none。"
    }
  ]
}
JSON
