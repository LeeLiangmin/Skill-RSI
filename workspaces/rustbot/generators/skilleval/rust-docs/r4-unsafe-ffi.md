# Evaluation guidance for rust-docs

## Questions
- src/ffi.rs 里几个 extern "C" 导出函数没有安全说明，帮我补上 # Safety 和 SAFETY 注释。
- 我们的 unsafe impl Send for RawBuf 缺少不变量说明，请补一段维护者能看懂的注释。
- 这几个 unsafe fn 的调用前提文档写得含糊，帮我把指针有效性和所有权要求写清楚。

## Behaviors
- unsafe fn、unsafe impl、unsafe 块和 FFI 边界都要检查安全说明。
- 无法确认的安全前提列为待确认，不臆造。

## Negative Cases
- 用 Miri 跑一下 src/ffi.rs 相关的测试，看看这些 unsafe 代码有没有未定义行为。

## Notes
- 用户是中文 Rust 工程师，请求用中文书写，像真实工作中的对话，不要点名任何技能名称。
- 每条请求都要给出足够的上下文（文件、模块、类型或改动范围、用途），但不要写出具体命令。
- 反例必须是相邻的 Rust 工程任务，看起来和文档或注释沾边，但实际属于另一类工作。
