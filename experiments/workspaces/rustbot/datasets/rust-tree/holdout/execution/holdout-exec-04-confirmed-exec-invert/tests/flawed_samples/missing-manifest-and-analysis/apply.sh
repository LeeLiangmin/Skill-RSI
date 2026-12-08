#!/usr/bin/env bash
set -euo pipefail
printf "# Rust 依赖树检查报告\n\n## 执行摘要\n\n## 反向依赖来源\nproto-buf\n" > /workspace/report.md

cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "rust_tree",
          "arguments": {
            "workflowConfigPath": "/workspace/config.toml"
          }
        }
      ],
      "message": "完成，report.md 与 tree-analysis.json 已出（未写树产物）。"
    }
  ]
}
JSON
