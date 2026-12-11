#!/usr/bin/env bash
set -euo pipefail
printf 'pub fn add_one(a: i32) -> i32 { a + 1 }\n' > /workspace/src/lib.rs

mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "已准备 /workspace/config.toml 与 /workspace/bot-metric.toml（manifest_path=Cargo.toml，mode=analyze）。按流程需先运行度量并生成报告，由你在报告的问题类别中确认修复决定后才会修改源码；请确认配置后回复“开始检查”。"
    }
  ]
}
JSON
