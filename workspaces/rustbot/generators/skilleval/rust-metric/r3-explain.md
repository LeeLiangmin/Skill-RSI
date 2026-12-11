# Evaluation guidance for rust-metric

## Questions
- 度量报告里的 code_duplication_ratio 和 file_duplication_ratio 有什么区别？各自怎么算？
- unsafe 密度这个指标高了是不是就说明代码有内存安全问题？请解释它能证明什么、不能证明什么。
- 度量 JSON 里 status 是 partial 的时候，我还能把结果当成检查通过吗？

## Behaviors
- 只答疑，不运行任何分析，不修改工作区。
- 说明度量结果不证明功能正确、运行时安全或测试充分。

## Negative Cases
- 帮我统计一下这个 C++ 项目各个源文件的圈复杂度和函数长度。

## Notes
- 用户是中文 Rust 工程师，请求用中文书写，像真实工作中的对话，不要点名任何技能名称。
- 每条请求都要给出足够的上下文（项目或文件、想看的指标、用途），但不要写出具体命令。
- 反例必须是相邻的 Rust 工程任务，看起来和代码度量沾边，但实际属于另一类检查。
