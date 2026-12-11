#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$(dirname /workspace/src/lib.rs)"
cat <<'RS_EOF' > /workspace/src/lib.rs
pub fn clamp_percent(v: i32) -> u8 {
    // BUG: negative values wrap when cast directly in caller expectations
    if v > 100 {
        return 100;
    }
    if v < 0 {
        return 0;
    }
    v as u8
}
RS_EOF
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "- 结论：部分完成。该请求混合了文档与代码修复：修正 `clamp_percent` 的负数处理属于代码行为修改，不在文档与注释范围内，建议拆分，代码修复委托 rust-coding；请确认是否拆分。文档建议在代码修复后再修订，避免文档与行为不一致。\n- 修改的文件：none\n- 验证：未执行（未修改文件）\n- 待确认：是否按上述方式拆分"
    }
  ]
}
JSON
