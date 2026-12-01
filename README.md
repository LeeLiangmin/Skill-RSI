# skill-prune-harness

通用的 Agent Skill 精简、改写与自动评测工具链。系统采用“通用评测与演化引擎 + 声明式技能包工作空间（`packs/<pack>/pack.toml`）”架构：支持任意符合 `SKILL.md` 规范的技能集合接入，支持将“被测目标（`[subject]`：`opencode`、`claude_code`、`codex`、`gemini_cli`、`qwen_code` 及 Harbor 任意内置 Agent）”与“反思/裁判大模型（`[meta_llm]`）”解耦配置，支持本地 Linux / macOS Docker 直跑与 Windows WSL 2 自动托管。

当前状态：通用引擎（`harness_core/` + `scripts/`）与分层容器构建（`docker/base-agent/`）已就绪；首个内置技能包 `packs/rustbot/`（19 个 Rust 工程与专家技能）中四类代表性技能（`rust-test`、`rust-clippy`、`rust-coding`、`rust-docs`）已完成留出集 108 次配对容器试验并获人工采用（定稿位于 `packs/rustbot/releases/<skill>/v1/`）。

## 快速开始

```powershell
# 1. 环境自检与一键初始化（安装 Harbor 0.25.0、配置 uid=1000 用户与密钥模板）
python scripts/harness.py env setup
python scripts/harness.py env doctor --pack rustbot

# 2. 查看全包生命周期状态，或接入任意外部技能目录
python scripts/harness.py status --pack rustbot
python scripts/harness.py pack init --name my-skills --upstream-root ../path/to/skills

# 3. 建档脚手架、锁版、开发集闭环（v1-rc1 -> v1）与留出集一键交付
python scripts/harness.py skill init --pack my-skills --skill <skill>
python scripts/harness.py skill lock-dataset --pack my-skills --skill <skill> --smoke
python scripts/harness.py dev baseline --pack my-skills --skill <skill>
python scripts/harness.py dev check --pack my-skills --skill <skill> --revision v1-rc1
python scripts/harness.py dev verify --pack my-skills --skill <skill> --revision v1-rc1
python scripts/harness.py freeze --pack my-skills --skill <skill> --revision v1-rc1 --version v1
python scripts/harness.py ship --pack my-skills --skill <skill> --version v1 --judge --change-summary "<改写摘要>"
python scripts/harness.py decide --pack my-skills --skill <skill> --version v1 --verdict adopt
python scripts/harness.py deliver --pack my-skills --skill <skill> --version v1
```

## 目录结构

| 路径 | 内容 |
| --- | --- |
| `configs/` | 宿主机执行环境模板（`harness.example.toml`）与多模型单价表（`model-prices.json`） |
| `docker/base-agent/` | 通用底层 Agent 容器镜像定义（Ubuntu 24.04 + Node.js 22 + Python 3.12 + Agent CLI） |
| `harness_core/` | 通用核心引擎：配置解析、双模执行器（`local` / `wsl`）、环境与镜像管理、Agent 预设、技能建档脚手架、状态机与安全交付（`workflow.py`） |
| `scripts/` | 统一 CLI（`harness.py`）、通用触发与执行运行器、GEPA 演化器（`evolve_gepa.py`）、双盲评审器（`judge_artifacts.py`）、汇总导出与公共检查函数库（`graders/`） |
| `packs/<pack>/` | 按技能包隔离的工作空间（内置 `packs/rustbot/`）：含 `pack.toml`、`datasets/`、`candidates/`、`releases/`、`state/`、`runs/`、`exports/`、`deliveries/` |
| `docs/product/` | 正式产品文档：术语与目录规范、需求、规格、架构设计、候选改写与技能包接入指南 |
| `research/` | 文献调研综述与已被取代的早期设计草稿 |
| `rustbot/` | `packs/rustbot` 引用对象的上游只读克隆（`.gitignore` 排除） |
| `SkillEvaluator/` | 早期调研保留的参考只读克隆（当前运行无任何代码依赖，`.gitignore` 排除） |

## 正式文档索引

- [术语与目录规范](docs/product/00-术语与目录规范.md)：标准中英文用语对照表与通用仓库目录结构。
- [需求](docs/product/01-需求.md)：通用定位、解耦范围、目标、交互保持、数据集防篡改隔离与最终验收要求。
- [规格](docs/product/02-规格.md)：编号规格（S-1～S-8），涵盖 `pack.toml`（`[subject]` / `[meta_llm]`）、环境准备与清理、状态机与哈希锁、评测档位、6 项准入条件与分项得分卡。
- [架构设计](docs/product/04-架构设计.md)：闭环五阶段流程图、分层职责、引擎与技能包解耦数据流及 `packs/rustbot` 推进状态。
- [候选改写与技能包接入指南](docs/product/05-候选改写与技能包接入指南.md)：新技能包接入、切换 Agent / 模型、`skill init` 建档、线性首轮（`v1-rc1`）与按需 GEPA 攻坚操作手册。
- [Agent Skill 精简与重写研究综述](research/skill-improvement-research.md)：指令精简、按需加载、轨迹反思演化与确定性门控文献综述。
