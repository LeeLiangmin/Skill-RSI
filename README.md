# skill-prune-harness

专用于 `rustbot` 的技能精简、改写与自动评测工具链，面向 `engineer-pack`（14 个）和 `expert-pack`（5 个）共 19 个技能。目标与隔离原则见[需求](docs/product/01-需求.md)，检查标准与命令接口见[规格](docs/product/02-规格.md)，系统模块与数据流见[架构设计](docs/product/04-架构设计.md)，标准用语见[术语与目录规范](docs/product/00-术语与目录规范.md)。

当前状态：四类代表性技能（`rust-test`、`rust-clippy`、`rust-coding`、`rust-docs`）均已完成留出集 108 次配对容器试验并获人工采用（前三轮试点记录归档于[第一阶段原型试点归档](archive/pilots-v1/README.md)，`rust-docs` 审阅包见 `exports/rust-docs/v1/REPORT.md`，全部定稿文件位于 `releases/<skill>/v1/`）；全量 19 技能工具镜像 `pilot/rust-pilot-tools:0.4`、触发评测流式早停、内容哈希共享基座镜像、公共检查函数库与宿主机统一 CLI 已验证就绪，其余 15 个技能的操作步骤见[候选改写与推广操作指南](docs/product/05-候选改写与推广操作指南.md)。

## 目录

| 路径 | 内容 |
| --- | --- |
| `configs/` | 模型单价表（`deepseek-prices.json`）与计费说明 |
| `datasets/` | 按技能存放配置清单（`manifest.json`）、原文 5 类划分（`clauses.md`）、开发集（`dev/`）与留出集（`holdout/`） |
| `candidates/` | 开发期各轮待测候选文件与修改记录（`CHANGELOG.md`） |
| `releases/` | 通过开发集复核并锁定的冻结版本（如 `releases/rust-coding/v1/`） |
| `runs/` | 各次评测的汇总结果（`summary.json`）、试次工作产物包（`artifacts/`）与 6 项准入判定（`gate.json`） |
| `exports/` | 留出集最终验收审阅包：单页总览报告（`REPORT.md`）、逐题实际产物与回复对比（`artifacts/`）、技能全文 diff、环境清单与人工决定记录 |
| `docs/product/` | 正式产品文档：术语与目录规范、需求、规格、架构设计、候选改写与推广操作指南 |
| `pilot/` | 全量 19 技能工具镜像定义（`rust-pilot-image/`） |
| `scripts/` | 宿主机统一 CLI（`harness.py`）、运行前预检、触发与执行运行脚本、汇总脚本与公共检查函数库（`graders/`） |
| `archive/pilots-v1/` | 第一阶段三轮原型试点（`rust-test`、`rust-clippy`、`rust-coding`）原始数据与报告归档 |
| `research/` | 文献调研综述与已被取代的早期设计草稿 |
| `SkillEvaluator/` | 早期调研保留的 SkillEvaluator 上游只读克隆（当前运行脚本已无代码依赖） |
| `rustbot/` | 评测对象的上游克隆（v2.2.0，提交 `84078944`），只读 |

`SkillEvaluator/` 和 `rustbot/` 各有独立 git 仓库，已在 `.gitignore` 中排除。

## 资料索引

### 正式文档

- [术语与目录规范](docs/product/00-术语与目录规范.md)：标准中英文用语对照表（`dev` / `holdout`、`trigger` / `execution` 等）与目录结构。
- [需求](docs/product/01-需求.md)：定位、目标、交互保持、多轮评测、开发集与留出集隔离、成本原则及最终验收要求。
- [规格](docs/product/02-规格.md)：编号规格（S-1～S-9）、容器运行配置、公共检查函数接口、6 项准入条件、统一 CLI 参数与分项得分卡口径。
- [架构设计](docs/product/04-架构设计.md)：五阶段流程图、模块分工、容器运行数据流、实测耗时对比与三批推进计划。
- [候选改写与推广操作指南](docs/product/05-候选改写与推广操作指南.md)：四个已完成技能实测经验、默认保留边界、线性首轮 5 类拆解与按需 GEPA 攻坚分流方法及标准命令清单。
- [Agent Skill 精简与重写研究综述](research/skill-improvement-research.md)：指令精简、按需加载、基于轨迹修改与自动准入判定的文献综述。

### 历史归档与早期草稿

- [第一阶段原型试点归档](archive/pilots-v1/README.md)：流程重构前三轮试点的原始数据集、快照、运行汇总与审阅包。
- [02-评测与改进方案-旧版.md](research/02-评测与改进方案-旧版.md)：已被《规格》与《架构设计》取代。
- [04-rust-test-试点结构设计-旧版.md](research/04-rust-test-试点结构设计-旧版.md)：已被《架构设计》取代。
- [skill-pruning-validation.md](research/skill-pruning-validation.md)：已被《Agent Skill 精简与重写研究综述》与《规格》取代。
