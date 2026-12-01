# skill-prune-harness

专用于 rustbot 的 skill 裁剪与改进方法与轻量工具集，面向 `engineer-pack` 和 `expert-pack`。目标、长度与运行成本约束见[需求](docs/product/01-需求.md)，可验证的执行与验收口径见[规格](docs/product/02-规格.md)，系统结构与推广路径见[架构设计](docs/product/04-架构设计.md)。

当前状态：`rust-test`、`rust-clippy` 与 `rust-coding` 三类原型试点均已完成全部四阶段闭环及 `val/` 108 次独立配对验收并获人工“采用”（`rust-test` 工作流 `95.8% → 100.0%`、均价 `-22.0%`；`rust-clippy` 质量 `100%` 持平、`SKILL.md` `-59.5%`、工作流均价 `-13.4%`；`rust-coding` 触发 `70.0% → 86.7%`、工作流 `95.8% → 100.0%`、总字数 `-65.2%`、均价 `-27.9%`），已沉淀经验至[骨架推广指南](docs/product/05-骨架推广指南.md)；全量 19-skill 镜像 `pilot/rust-pilot-tools:0.4` 与容器隔离/串行预构建机制已就绪。

## 目录

| 路径 | 内容 |
| --- | --- |
| `configs/` | 模型单价表（`deepseek-prices.json`）与口径说明 |
| `datasets/` | 按 skill 存放条款拆解（`clauses.md`）、开发集（`dev/`）与独立验收集（`val/`） |
| `docs/product/` | 产品文档：需求、规格、架构设计、骨架推广指南及试点验证清单 |
| `docs/ui/` | 界面高保真 HTML（按需使用） |
| `exports/` | 独立验收一页审阅报告、全文 diff、环境清单与人工决定记录 |
| `pilot/` | 工具镜像定义（`rust-test-image/`）与 P0 三步冒烟任务（`p0-smoke/`） |
| `research/` | 调研综述与已被取代的旧版设计底稿 |
| `runs/` | 各阶段运行汇总（`summary.json`）与门控结论（`gate.json`） |
| `scripts/` | 静态门、Harbor 触发/工作流封装、费用汇总与审阅包导出脚本 |
| `snapshots/` | 冻结的候选 skill 完整文本快照与改动说明 |
| `work/` | 讨论过程中的流程草稿与示意 |
| `SkillEvaluator/` | SkillEvaluator 上游克隆（`0.9.0`，提交 `64b237f0`），只读 |
| `rustbot/` | 评测对象的上游克隆（v2.2.0，提交 `84078944`），只读 |

`SkillEvaluator/` 和 `rustbot/` 各有自己的 git 仓库，已在 `.gitignore` 中排除。

## 范围

评测对象为 `rustbot/engineer-pack` 的 14 个 skill 和 `rustbot/expert-pack` 的 5 个 skill。`rustbot/skills`、`rustbot/knowledge`、`rustbot/test-pack` 和 `rustbot/tools` 下的 skill 不在范围内。

## 资料索引

### 正式文档

- [需求](docs/product/01-需求.md)：目标、改动范围、交互保持、多轮评测机制、成本口径、门控规则与待决事项。
- [规格](docs/product/02-规格.md)：编号规格（S-1～S-9）、P0 实测协议约束、确定性评分器接口、两档候选漏斗、费用复算公式与目录格式。
- [架构设计](docs/product/04-架构设计.md)：四阶段闭环流程图、组件分工、单轮与多步统一数据流、凭据边界、耗时分析与 19 个 skill 推广路径。
- [骨架推广指南](docs/product/05-骨架推广指南.md)：基于 `rust-test` 试点实证提炼的七步骨架精简规则、不可触碰红线与其余 18 个 skill 的三批执行清单。
- [rust-test 试点验证清单](docs/product/rust-test-试点验证清单.md)：2026-11-26 空白沙箱实测记录与流程自检场景。
- [Agent Skill 精简与重写研究综述](research/skill-improvement-research.md)：指令精简、按需加载、反馈修订和测量门控研究综述，以及论文与工具开源现状。

### 已被取代的历史底稿

- [02-评测与改进方案-旧版.md](research/02-评测与改进方案-旧版.md)：已被《规格》与《架构设计》取代（原六态编排器、跨厂商 Judge 网关与 bootstrap 统计方案）。
- [04-rust-test-试点结构设计-旧版.md](research/04-rust-test-试点结构设计-旧版.md)：已被《架构设计》取代（原自研多轮驱动器与双卷挂载方案）。
- [skill-pruning-validation.md](research/skill-pruning-validation.md)：已被《Agent Skill 精简与重写研究综述》与《规格》取代。
