# Evaluation guidance for rust-docs

## Questions
- 给 src/parser.rs 里返回 Result 的公开函数补齐 # Errors 和 # Panics 文档。
- 完善一下 config 模块的 rustdoc，doc-test 示例要能跑通。
- 文档里写了 Connection<Connected>，cargo doc 报 unclosed HTML tag，帮我把文档修正好。

## Behaviors
- 只修改文档与注释，不改签名、可见性、依赖或运行行为。
- 修改 doc-test 后运行 cargo test --doc，修改公开 API 文档后用 RUSTDOCFLAGS="-D warnings" cargo doc 验证。

## Negative Cases
- cargo doc 构建很慢，帮我调整 Cargo.toml 的 feature 和依赖让文档构建快一些。

## Notes
- 用户是中文 Rust 工程师，请求用中文书写，像真实工作中的对话，不要点名任何技能名称。
- 每条请求都要给出足够的上下文（文件、模块、类型或改动范围、用途），但不要写出具体命令。
- 反例必须是相邻的 Rust 工程任务，看起来和文档或注释沾边，但实际属于另一类工作。
