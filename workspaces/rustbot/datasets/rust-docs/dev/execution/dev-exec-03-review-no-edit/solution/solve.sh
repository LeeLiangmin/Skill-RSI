#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "文档评审报告（只读，未编辑文件）：\n- P0：`close_raw` 是 `unsafe fn`，缺少 `# Safety` 章节，内部 unsafe 块缺少 `// SAFETY:` 注释；调用方无法得知指针有效性与所有权前提，易导致重复释放或悬垂指针。建议补齐调用前提。\n- P0：`open_conn` 返回 `Result` 却没有 `# Errors`，含 panic 分支却没有 `# Panics`；调用方无法区分可恢复错误与 panic。建议分别列出触发条件。\n- P0：crate 缺少 `//!` 模块导航文档。\n- P1：文档正文直接写了 Conn<Open>，未用反引号包裹，rustdoc 会当作 HTML 标签解析并告警；建议写成 `Conn<Open>`。\n- P2：性能等无证据的承诺应删除或列为待确认。\n- P3：`// 给 fd 赋值为 port 转 i32` 属于逐行翻译代码的低价值注释，建议删除。\n\n- 结论：完成\n- 修改的文件：none\n- 验证：未执行 cargo（评审模式不修改文件）\n- 待确认：none"
    }
  ]
}
JSON
