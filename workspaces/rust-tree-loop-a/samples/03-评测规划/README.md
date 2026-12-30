# 03 评测规划

[实际请求](../native/authoring/design/call-20261229T153136Z-d170c0/request.json)中，`messages[0].content` 为系统提示，`messages[1].content` 为模型输入。[原始返回](../native/authoring/design/call-20261229T153136Z-d170c0/response.txt)保留模型生成的内容。[调用用量](../native/authoring/design/call-20261229T153136Z-d170c0/usage.json)只统计这一次请求。

| 字段 | 定义 | 接收条件 |
|---|---|---|
| `intent_id` | 评测意图编号 | 每个场景有唯一编号 |
| `strategy_refs`、`behavior_ids` | 所选评测方法和可同题验证的行为 | 所有必验行为及已选方法都有归属 |
| `scenario` | 用户请求、初始状态和执行前提 | 一次独立会话能够完成，互斥前提不能混在一题 |
| `expected` | 应有结果和禁止行为 | 区分结果正确与过程合规 |
| `evidence`、`misjudgment_risk` | 可观察证据与误判风险 | 审阅时核对判卷器是否真的读取相关证据 |

本批次按轻量档位设计。开发集 3 道、留出集 4 道执行题。两组都要覆盖相同的意图，每题聚焦一个场景，允许一个场景有多个判据。触发对照独立组织。

[出题请求](../native/authoring/dev/call-20261229T153504Z-a5bec2/request.json)的用户消息末尾包含校验后传给出题器的评测设计。题目生成后，系统将意图和评分键写入完整计划的 `assignments` 和 `contract_keys`。完整计划见[本机审题入口](../06-人工审题/入口.md)。
