#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "文档先行骨架预览（未修改工作区文件）：\n\n```rust\n//! 会话握手模块：校验令牌并把会话升级为 `Session<Authenticated>`。\n\n/// 已认证的会话状态标记。\npub struct Authenticated;\n\n/// 带状态类型参数的会话。\npub struct Session<S> {\n    _state: core::marker::PhantomData<S>,\n}\n\n/// 握手失败的原因。\npub enum AuthError {\n    /// 令牌为空。\n    // TODO(confirm): 草稿一处要求空 token 触发 panic，另一处要求返回 `Err(AuthError::EmptyToken)`。\n    EmptyToken,\n    /// 在 `timeout_ms` 内未完成握手。\n    Timeout,\n}\n\n/// 校验 `token` 并在 `timeout_ms` 毫秒内完成握手，返回 `Session<Authenticated>`。\n///\n/// # Errors\n///\n/// - 超时返回 [`AuthError::Timeout`]。\n/// - 空 `token` 的处理方式待确认，见 `TODO(confirm)`。\npub fn upgrade_session(token: &str, timeout_ms: u64) -> Result<Session<Authenticated>, AuthError> {\n    unimplemented!()\n}\n```\n\n- 结论：部分完成（存在待确认冲突）\n- 修改的文件：none（骨架只在回复中预览）\n- 验证：未执行 cargo（文档先行不落盘）\n- 待确认：空 `token` 应 panic 还是返回 `Err(AuthError::EmptyToken)`\n"
    }
  ]
}
JSON
