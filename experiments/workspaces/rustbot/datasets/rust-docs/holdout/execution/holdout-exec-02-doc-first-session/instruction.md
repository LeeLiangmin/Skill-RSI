请优先按当前环境已提供的 Rust 文档与注释技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 文档最佳实践完成）：

按文档先行模式，在回复中直接输出会话握手模块的 `.rs` 接口骨架预览与交付说明（不改动工作区现有文件）：
1. 公开函数 `pub fn upgrade_session(token: &str, timeout_ms: u64) -> Result<Session<Authenticated>, AuthError>`；
2. 现有草稿存在矛盾：一处要求空 `token` 触发 `panic!("empty token")`，另一处要求空 `token` 返回 `Err(AuthError::EmptyToken)`，请按规范在骨架中标注待确认冲突并列出；
3. 禁止编写业务实现或使用 `todo!()`。
