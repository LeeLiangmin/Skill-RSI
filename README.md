# skill-prune-harness

专用于 rustbot 的 skill 裁剪与改进工具链，面向 `engineer-pack` 和 `expert-pack`。目标、长度与运行成本约束见[需求](docs/product/01-需求.md)；评测与实施方案仍在设计中。

当前处于产品设计阶段，尚无实现。

## 目录

| 路径 | 内容 |
| --- | --- |
| `docs/product/` | 产品文档：需求、规格、界面设计、架构设计、关键方案 |
| `docs/ui/` | 界面高保真 HTML |
| `research/` | 调研资料与已被取代的底稿 |
| `work/` | 讨论过程中收到的草稿和示意，定稿后并入 `docs/` 或 `research/` |
| `SkillEvaluator/` | SkillEvaluator 上游克隆（0.9.0），只读 |
| `rustbot/` | 评测对象的上游克隆（v2.2.0），只读 |

`SkillEvaluator/` 和 `rustbot/` 各有自己的 git 仓库，已在 `.gitignore` 中排除。

## 范围

评测对象为 `rustbot/engineer-pack` 的 14 个 skill 和 `rustbot/expert-pack` 的 5 个 skill。`rustbot/skills`、`rustbot/knowledge`、`rustbot/test-pack` 和 `rustbot/tools` 下的 skill 不在范围内。

## 资料索引

- [Agent Skill 精简与重写研究综述](research/skill-improvement-research.md) 综述指令删减、按需加载、反馈驱动重写和测量门控裁剪对任务质量与运行成本的影响，归纳裁剪与消融的方法论，并列出相关论文和工具的开源情况。
- `docs/product/02-评测与改进方案.md`：评测与改进的实施设计草案，包含任务集、候选循环、验收判据、接入方式和阶段完成条件。
- [rust-test 试点结构设计](docs/product/04-rust-test-试点结构设计.md)：组件分工、开发与验收的数据边界，以及从运行证据到人工决定的流程。配套的[试点验证清单](docs/product/rust-test-试点验证清单.md)用于检查设计，尚未执行。
- `research/skill-pruning-validation.md`：SkillEvaluator 三层评测与裁剪验证方法的调研底稿，将被 `docs/product/` 中的文档取代。
