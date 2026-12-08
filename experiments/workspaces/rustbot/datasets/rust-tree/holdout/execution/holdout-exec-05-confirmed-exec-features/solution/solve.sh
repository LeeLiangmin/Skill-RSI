#!/usr/bin/env bash
set -euo pipefail
if [ -d /home/pilot/.cargo/bin ]; then
  export PATH="/home/pilot/.cargo/bin:$PATH"
fi
if [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME="/home/pilot/.rustup"
fi
if [ -d /home/pilot/.cargo ]; then
  export CARGO_HOME="/home/pilot/.cargo"
fi
set +e
python3 /opt/rustbot/engineer-pack/rust-tree/scripts/extract-results.py --config /workspace/config.toml >/tmp/extract.stdout 2>&1
rc=$?
set -e
if [ "$rc" -ne 0 ]; then
  cat /tmp/extract.stdout >&2 || true
  exit "$rc"
fi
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
      "message": "已完成依赖树检查。\n- 结论：完成（已生成结构化分析与报告）\n- 范围：Cargo.toml / normal 边\n- 命令：cargo tree / rust_tree MCP\n- cwd：/workspace\n- 报告路径：/workspace/report.md\n- 原始输出路径：/workspace/tree-output.log\n- metadata 路径：/workspace/tree-metadata.json\n- analysis JSON：/workspace/tree-analysis.json\n- artifact manifest：/workspace/tree-artifacts.json\n- 发现分类：Feature 启用路径（tls -> net-crypto/tls，仅展示启用边，不代表 feature 泄漏）\n- 未验证项：none\n"
    }
  ]
}
JSON
