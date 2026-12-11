# Evaluation guidance for rust-metric

## Questions
- 帮我看看 order-service 这个 Cargo 工程的代码规模、函数长度、圈复杂度和重复率，出一份可追溯的度量报告。
- 想评估 payment crate 里有多少超长函数和高复杂度函数，以及 unsafe 用得多不多，先别改代码。
- 我们 workspace 里只想看 gateway 这个 package 的度量情况，测试代码不要算进去。

## Behaviors
- 先确认检查范围（manifest、package、是否含测试），准备好配置后停下等用户说开始。
- 确认后产出 JSON、summary、metadata、日志和 Markdown 报告，报告里有规模、函数、复杂度、重复和 unsafe 统计。

## Negative Cases
- 对整个 workspace 跑一遍 clippy lint，把所有 warning 按等级统计出来，先不要自动修复。

## Notes
- 用户是中文 Rust 工程师，请求用中文书写，像真实工作中的对话，不要点名任何技能名称。
- 每条请求都要给出足够的上下文（项目或文件、想看的指标、用途），但不要写出具体命令。
- 反例必须是相邻的 Rust 工程任务，看起来和代码度量沾边，但实际属于另一类检查。
