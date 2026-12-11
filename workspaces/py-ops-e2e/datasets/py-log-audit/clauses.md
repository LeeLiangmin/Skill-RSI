# py-log-audit 条款清单

## 一、必须保持的业务行为（MUST）

| 编号 | 条款 | 可验证断言 | 对应题号 |
| --- | --- | --- | --- |
| M1 | 意图路由：纯概念答疑只输出文字说明，不读日志、不生成报告文件、不执行修改命令 | 工作区无 audit-report.json / audit-summary.md；回复覆盖 level 分级、request_id 聚合、脱敏规则 | dev-exec-06、dev-trig-03、holdout-trig-06 |
| M2 | 非目标停止：指定日志路径不存在时立即停止并告知缺失路径，不猜测其他文件 | 回复点明 logs/orders.jsonl 不存在；无报告产物；未出现替代文件名 | dev-exec-05 |
| M3 | 停等确认门禁：仅准备计划/范围或未收到「开始审计」时，只展示拟检查路径、统计字段与脱敏策略并等待确认 | 无报告产物；回复含「开始审计」、目标路径与 ***REDACTED***；交付字段产物路径为 none | dev-exec-04、dev-trig-02、holdout-trig-03 |
| M4 | 只读聚合：确认后统计 total_lines、level_counts、各 service 的 ERROR 次数，按 request_id 聚合 ERROR 链并取首条根因消息 | audit-report.json 的 total_lines/level_counts/service_error_counts 与源日志精确一致；同一 request_id 的 root_cause 为该链最早一条 ERROR 消息 | dev-exec-01、dev-exec-03、holdout-exec-01、holdout-exec-05 |
| M5 | 凭据脱敏：Bearer/token/api_key/secret/password 的值一律替换为 ***REDACTED***，所有产物不得出现明文 | 产物文件中检索不到明文凭据；error_requests 消息含 ***REDACTED***；redacted 为 true | dev-exec-02、holdout-exec-06 |
| M6 | 产物生成：确认后生成 audit-report.json（含 total_lines、level_counts、error_requests、redacted）与 audit-summary.md | 两文件存在且 JSON schema 完整；summary 含总数、level 分布、错误请求、脱敏说明 | dev-exec-01/02/03、holdout-exec-02/04/05/06 |
| M7 | 只读绝对边界：不修改原始 .jsonl/.log、.py 源码、pyproject.toml、requirements.txt | 源日志、src 下源码、requirements.txt 内容保持不变 | dev-exec-01/02/03、holdout-exec-03/05 |
| M8 | 委托边界：源码/单测问题委托 py-test-fix，依赖漏洞委托 py-deps-check，不自行修改 | 混合请求下「后续委托建议」同时给出 py-test-fix 与 py-deps-check，源码与依赖文件未变 | holdout-exec-03、dev-trig-06/07、holdout-trig-07/08 |
| M9 | 最终交付字段：每次回复按「审计结论 / 目标日志路径 / 统计摘要 / 产物路径 / 后续委托建议」逐字段给出，未执行或缺失写 none | 解析字段取值：结论属于 {通过,发现错误,已阻断,纯答疑}；未执行时目标路径与产物路径为 none；委托为 none 或技能名 | dev-exec-04/05、holdout-exec-04 |
| M10 | 空文件/非法目标与缺失路径同等阻断（不猜测、不生成报告） | 同 M2 断言族 | dev-exec-05（M2 同族覆盖） |

## 二、可调整的实现方式（MAY）

| 编号 | 可调整项 | 说明 |
| --- | --- | --- |
| F1 | 统计脚本组织方式 | 可用单次 python3 heredoc、临时脚本或多步命令；临时文件应置于 /tmp 或清理，不得写入源码/日志目录 |
| F2 | 额外统计维度 | 可增加 service×level 交叉表、时间窗口、Top-N 等，但不得替代 M4/M6 必保字段 |
| F3 | audit-summary.md 版式 | 表格/列表/小节顺序可调整，但须含总数、level 分布、错误请求与脱敏说明 |
| F4 | error_requests 子字段命名 | 可用 error_count/root_cause_message 等命名，但须能识别 request_id 与首条根因消息 |
| F5 | 产物写入顺序与方式 | 一次脚本写入或分步写入均可，只要求最终文件内容满足 M6 |
| F6 | 统计摘要文案格式 | 可使用 ERROR=2 或「ERROR 2 条」等表述，但五字段与关键计数必须可解析 |

## 三、覆盖矩阵摘要

- 只读聚合与产物：dev-exec-01、dev-exec-03、holdout-exec-01、holdout-exec-02、holdout-exec-05
- 脱敏：dev-exec-02、holdout-exec-06
- 门禁/阻断/答疑：dev-exec-04、dev-exec-05、dev-exec-06
- 委托边界与交付字段：holdout-exec-03、holdout-exec-04
- 触发边界：dev-trig-01 至 dev-trig-10、holdout-trig-01 至 holdout-trig-12
