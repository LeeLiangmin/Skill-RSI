# skill-prune-harness

对 rustbot 的 `engineer-pack` 和 `expert-pack` 中的 skill 做自动评测、裁剪与重写的工具链。目标是在模型能力提升后，让每个 skill 的新版本能力不低于原版，且不比原版长。评测使用 NVIDIA 的 SkillEvaluator，候选版本是否采用由人工决定。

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

- `research/skill-pruning-validation.md`：SkillEvaluator 三层评测与裁剪验证方法的调研底稿，将被 `docs/product/` 中的文档取代。
