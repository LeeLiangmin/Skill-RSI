#!/usr/bin/env bash
set -euo pipefail
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "答疑（未运行门禁）：\n1) `--cache-read` 是步骤证据缓存，不恢复实体 artifact，命中后仍需确认声明产物存在；\n2) `--rerun-failed` 首次失败后复跑通过仍属于 flaky evidence，必须保留首次失败并标记 flaky warning；\n3) `--write-baseline` 只有用户明确授权接受当前状态时才能写入，不得用于消除未修复 finding。"
    }
  ]
}
JSON
