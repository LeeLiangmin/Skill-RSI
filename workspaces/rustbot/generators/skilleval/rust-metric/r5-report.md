# Evaluation guidance for rust-metric

## Questions
- 我这里已经有一份度量工具输出的 JSON，帮我根据它生成 Markdown 报告，不要重新跑分析。
- 需要把度量结果转成 SARIF 上传到代码扫描平台，同时保留原始 JSON。
- 上周跑的度量 JSON 还在，帮我核对一下它的工具身份和 schema 对不对，再出一份中文报告。

## Behaviors
- 先校验 JSON 的 tool、component、schema 和版本字段，再由脚本派生报告，不手工拼报告正文。
- SARIF 只是可选的平台投影，JSON 才是机器事实来源。

## Negative Cases
- 扫描一下项目依赖里有没有已披露的 RustSec 漏洞和不合规的许可证。

## Notes
- 用户是中文 Rust 工程师，请求用中文书写，像真实工作中的对话，不要点名任何技能名称。
- 每条请求都要给出足够的上下文（项目或文件、想看的指标、用途），但不要写出具体命令。
- 反例必须是相邻的 Rust 工程任务，看起来和代码度量沾边，但实际属于另一类检查。
