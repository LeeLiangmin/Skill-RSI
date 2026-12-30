# 02 能力与策略

[实际请求](../native/authoring/analysis/call-20261229T153126Z-7f0136/request.json)中，`messages[0].content` 为系统提示，`messages[1].content` 为模型输入。[原始返回](../native/authoring/analysis/call-20261229T153126Z-7f0136/response.txt)保留模型生成的内容。[调用用量](../native/authoring/analysis/call-20261229T153126Z-7f0136/usage.json)只统计这一次请求。

| 字段 | 接收检查 |
|---|---|
| `behaviors[].id`、`quote` | 编号唯一，引用必须是原文中的连续片段 |
| `kind`、`rationale`、`evidence` | 区分业务能力与工程纪律，说明必要性和可观察证据 |
| `strategies[].ref`、`selected`、`reason` | 每种可用策略有且只有一次选择记录，至少选中一种 |
| `limitations` | 记录未验证的风险。未覆盖不代表用户已授权修改 |

平台将获选策略的指导正文、原文引用与行为编号交给评测规划，模型自行决定如何组合。
