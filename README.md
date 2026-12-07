# skill-prune-harness

通用的 Agent Skill 精简、改进与自动评测工具链。系统采用自上而下五层解耦架构（`L5 工作流与交付 → L4 出题与改写 → L3 独立评测 → L2 任务执行与取证 → L1 运行环境适配`）与声明式技能包工作空间（`packs/<pack>/pack.toml`）：支持任意符合 `SKILL.md` 规范的技能集合接入，默认以“能力与工程纪律逐项不退化、完整任务物理总 Token（输入加输出）实际下降”为核心目标（支持 `prune` 精简与 `enhance` 补强双档模式），并提供默认内置策略与外部 CLI 插件扩展能力。

当前状态：五层解耦引擎（`harness_core/` + `runners/` + `scripts/harness.py`）、物理总 Token 双口径门禁、分级三探针验题、冻结前关键产物匿名对照、`L4` 外部 CLI 策略插件与分层容器构建（`docker/base-agent/`）已落地并通过 37 项单元测试；首个内置技能包 `packs/rustbot/` 中四类代表性技能（`rust-test`、`rust-clippy`、`rust-coding`、`rust-docs`）已完成首批试点留出集 108 次配对容器试验并获人工采用（定稿位于 `packs/rustbot/releases/<skill>/v1/`）。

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
python scripts/harness.py skill lock-dataset --pack my-skills --skill <skill> --verify-probes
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
| `configs/` | 宿主机执行环境模板（`harness.example.toml`）与可选多模型单价表（`model-prices.json`） |
| `docker/base-agent/` | 通用底层 Agent 容器镜像定义（Ubuntu 24.04 + Node.js 22 + Python 3.12 + Agent CLI） |
| `harness_core/` | 宿主机核心引擎，已按单向依赖域划分为 `runtime/`、`evaluation/`、`strategies/`、`workflow/` 四个子包 |
| `runners/` | 专供同步至 WSL 或容器内执行的运行脚本、分级三探针验题脚本与公共检查函数库（`graders/`） |
| `scripts/` | 唯一薄 CLI 入口（`harness.py`） |
| `tests/` | 架构边界、评分器、物理总 Token 准入、分级三探针、按需触发调度与插件端到端单元测试 |
| `packs/<pack>/` | 按技能包隔离的工作空间（内置 `packs/rustbot/`）：含 `pack.toml`、`datasets/`、`candidates/`、`releases/`、`state/`、`runs/`、`exports/`、`deliveries/` |
| `docs/product/` | 正式产品文档：术语与目录规范、需求、规格、架构设计、候选改写与技能包接入指南 |
| `research/` | 文献调研综述与早期历史草稿 |
| `rustbot/` | `packs/rustbot` 引用对象的上游只读克隆（`.gitignore` 排除） |
| `SkillEvaluator/` | 早期调研保留的参考只读克隆（当前运行无任何代码依赖，`.gitignore` 排除） |

## 正式文档索引

- [术语与目录规范](docs/product/00-术语与目录规范.md)：标准中英文用语对照表与通用仓库目录结构。
- [需求](docs/product/01-需求.md)：通用定位、核心目标（能力不退化与物理总 Token 实降）、双档模式、交互保持与数据集隔离要求。
- [规格](docs/product/02-规格.md)：编号规格（S-1～S-9），涵盖配置与目标模式、分级三探针验题、物理总 Token 双口径核算、6 项准入条件、前置产物对照与外部策略插件契约。
- [架构设计](docs/product/04-架构设计.md)：自上而下五层组件架构（`L5 → L1`）、6 阶段工作流与 5 路开发集分流及 `packs/rustbot` 推进状态。
- [候选改写与技能包接入指南](docs/product/05-候选改写与技能包接入指南.md)：新技能包接入、6 阶段单技能改写验收手册及外部策略插件演进约定。
- [Agent Skill 精简与重写研究综述](research/skill-improvement-research.md)：指令精简、按需加载、轨迹反思演化与确定性门控文献综述。
