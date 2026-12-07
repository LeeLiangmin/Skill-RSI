# `hello-skill` 原文条款五类拆解与精简边界

- 所属技能包：`minimal-skill-pack`
- 技能类型：`workflow`
- 评测档位：`lite`
- 上游路径：`g:\lee_space\code\skill-prune-harness\examples\minimal-skill-pack\upstream\hello-skill`
- 上游文本总字符数（不含 `scripts/`）：`337`
- 配套目录：`scripts=False`、`references=False`、`templates=False`

## 文件体积分布

- `SKILL.md`：`337` 字符

## `SKILL.md` 章节索引

- `# Hello Skill`

## 五类拆解清单（人工 / 辅助补全）

1. **必留规则与参数**（必须入 `manifest.json` 的 `required_anchors`）：
   - 等待用户确认节点、核心参数取值范围、互斥条件、只读限制、输出路径等。
2. **触发描述**（Frontmatter `description`）：
   - 默认保持原样；仅当 `dev/trigger` 召回率不足或误触兄弟技能时微调。
3. **重复内容**：
   - 正文与参考文档、`templates/` 之间重复出现的相同命令示例与说明。
4. **过度流程（`over-process`）**：
   - 无条件 `--help` / 版本检查、前置全量读参考文档、每步重复跑相同命令。
5. **通用背景**：
   - 大模型已掌握的常识性解释与冗长客套话。
