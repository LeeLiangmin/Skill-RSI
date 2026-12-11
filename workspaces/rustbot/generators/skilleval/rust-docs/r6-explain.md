# Evaluation guidance for rust-docs

## Questions
- rustdoc 里 # Safety 和代码里的 // SAFETY: 注释分别该写在哪、写什么？
- 公开函数什么时候必须写 # Panics？用了 unwrap 就一定要写吗？
- 模块级文档 //! 和条目文档 /// 各自适合放哪些内容？

## Behaviors
- 只答疑，不修改工作区。
- 回答聚焦契约、风险和不变量，不鼓励翻译代码式注释。

## Negative Cases
- 帮我看看 cargo expand 展开后 derive 宏到底生成了哪些代码。

## Notes
- 用户是中文 Rust 工程师，请求用中文书写，像真实工作中的对话，不要点名任何技能名称。
- 每条请求都要给出足够的上下文（文件、模块、类型或改动范围、用途），但不要写出具体命令。
- 反例必须是相邻的 Rust 工程任务，看起来和文档或注释沾边，但实际属于另一类工作。
