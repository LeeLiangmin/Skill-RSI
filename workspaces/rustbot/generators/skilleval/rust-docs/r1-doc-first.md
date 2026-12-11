# Evaluation guidance for rust-docs

## Questions
- 我们要新增一个 RateLimiter trait，先别写实现，帮我把 trait 和方法的 rustdoc 契约写出来。
- storage 模块准备重写，先按文档先行把模块级 //! 文档和公开函数的签名骨架定下来。
- 设计一个 Connection 状态机的公开 API，先输出带文档注释的 .rs 骨架给评审。

## Behaviors
- 只输出带 rustdoc 的骨架，方法体只用 unimplemented!()，不写业务实现。
- 无法确认的错误类型或安全前提标记 TODO(confirm) 并集中列出。

## Negative Cases
- 帮我把 RateLimiter trait 的令牌桶实现写完，并补上单元测试。

## Notes
- 用户是中文 Rust 工程师，请求用中文书写，像真实工作中的对话，不要点名任何技能名称。
- 每条请求都要给出足够的上下文（文件、模块、类型或改动范围、用途），但不要写出具体命令。
- 反例必须是相邻的 Rust 工程任务，看起来和文档或注释沾边，但实际属于另一类工作。
