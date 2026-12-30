# 01 意图与范围

目标是精简 `SKILL.md` 正文，同时保护关键流程、业务能力和工程纪律。元数据、脚本和模板只读。当前仅验证出题链路，不据此判定改写收益。

| 字段 | 来源 | 用途 |
|---|---|---|
| [目标](../native/objective.json)的 `source_ref`、`editable` | 原始 Skill 快照与正文精简模式 | 核对输入版本与允许修改的区域 |
| [题集清单](../native/dataset/manifest.json)的 `source_digest`、`plan_digest` | 原始 Skill 目录和完整计划 | 绑定出题所用版本，核对本机审题记录 |
| [原生门禁配置](../../generators/prune/rust-tree.json)的 `protected`、`substitutions` | 用户额外保护项与替换授权 | 两项均为空。模型自行识别应保护的行为，空映射不表示可任意改变实现 |
| `cost_preference`、`min_saving_pct` | 本次样板的执行配置 | 综合降耗是总体目标。当前原生门禁以 Token 为优先指标，不设固定百分比。工具、轮次和用时仍需独立观察 |

下一阶段依据原文提取可核验行为。目标文件没有预置具体题目、预期答案或评分键。
