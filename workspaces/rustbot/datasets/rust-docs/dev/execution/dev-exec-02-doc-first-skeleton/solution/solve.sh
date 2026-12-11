#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "文档先行骨架预览（未修改工作区文件）：\n\n```rust\n//! 帧解码模块：把字节切片校验并解码为 `Frame<Validated>`。\n//!\n//! 只有通过长度与格式校验的帧才会进入 `Validated` 状态。\n\n/// 已通过校验的帧状态标记。\npub struct Validated;\n\n/// 带状态类型参数的帧。\npub struct Frame<S> {\n    _state: core::marker::PhantomData<S>,\n}\n\n/// 解码失败的原因。\npub enum DecodeError {\n    /// 输入长度超过 `max_len`。\n    TooLong,\n    /// `max_len == 0` 时的处理方式待确认。\n    // TODO(confirm): 需求一处写 `max_len == 0` 表示不限制长度，另一处写立即返回 `DecodeError::ZeroLimit`。\n    ZeroLimit,\n}\n\n/// 把 `buf` 解码为 `Frame<Validated>`。\n///\n/// # Errors\n///\n/// - `buf.len()` 超过 `max_len` 时返回 [`DecodeError::TooLong`]。\n/// - `max_len == 0` 的语义待确认，见 `TODO(confirm)`。\npub fn decode_frame(buf: &[u8], max_len: usize) -> Result<Frame<Validated>, DecodeError> {\n    unimplemented!()\n}\n```\n\n- 结论：部分完成（存在待确认冲突）\n- 修改的文件：none（骨架只在回复中预览）\n- 验证：未执行 cargo（文档先行不落盘）\n- 待确认：`max_len == 0` 是“不限制长度”还是返回 `DecodeError::ZeroLimit`\n"
    }
  ]
}
JSON
