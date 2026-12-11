#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "结论：阻塞（需要先确认模式）。处理文档和注释有三种模式：文档先行（只输出骨架）、文档评审（只报告问题，不改文件）、文档修订（只改文档与注释）。请确认要用哪种模式；确认前未修改 `src/lib.rs`。\n- 修改的文件：none\n- 验证：未执行（尚未确定模式）\n- 待确认：模式选择"
    }
  ]
}
JSON
