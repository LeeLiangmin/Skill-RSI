# skill-rsi

通用的 Agent Skill 递归自改进（Recursive Self-Improvement，RSI）与自动验收工具链。系统采用自上而下五层单向依赖架构（`L5 工作流与交付 → L4 出题与改写 → L3 独立评测 → L2 任务执行与取证 → L1 运行环境适配`），在隔离容器内完成客观取证与物理总 Token（输入加输出）核算，仅在“审题锁版”与“留出集终验裁决”两个节点由人工拍板。

本仓采用“单仓双区、上游仓外”布局：引擎区（`src/`）与实验区（`experiments/`）同仓按目录隔离，被测上游技能源位于仓外只读引用。

- **第一次接触本项目**：先读[端到端讲解手册](docs/guide/端到端讲解手册.md)，用仓内自包含的 `py-ops` 工作区走一遍完整流程。
- **当前进展**：`v1.0` 三阶段产品化重构已完成；`rustbot`（`rust-cicd`）与非 Rust 的 `py-ops`（`py-log-audit`）完成真机闭环，其中 `rust-cicd v1` 被留出集准确拦截过拟合并退回。

## 安装与快速开始

```bash
# 1. 可编辑安装（Python >= 3.11，推荐隔离虚拟环境）
uv venv .venv && uv pip install -e ".[dev]"

# 2. 离线自检：单元/集成测试与示例预检（不需要 Docker 与模型凭据）
python -m pytest
skill-rsi preflight --workspace examples/minimal-skill-pack/workspace --skill hello-skill
skill-rsi preflight --workspace experiments/workspaces/py-ops --skill py-log-audit

# 3. 真机运行前：环境检查与构建通用基础 Agent 镜像
skill-rsi env doctor --workspace experiments/workspaces/py-ops
skill-rsi image build --base-agent --workspace experiments/workspaces/py-ops
```

完整命令序列（建档出题 → 锁版 → `iterate` → 冻结 → 留出集终验 → 裁决 → 交付）见[端到端讲解手册](docs/guide/端到端讲解手册.md)。原型脚本入口 `python scripts/harness.py <subcommand>` 作为兼容转发保留。

### 接入仓外上游技能源

`pack.toml` 中指向仓外的路径写作 `${NAME}`，依次取同名环境变量与宿主配置 `~/.config/skill-rsi/config.toml` 的 `[paths]` 表。例如 `rustbot` 工作区：

```bash
export SKILL_RSI_RUSTBOT_ROOT=/abs/path/to/rustbot
skill-rsi status --workspace experiments/workspaces/rustbot
```

## 仓库目录结构

| 路径 | 内容 |
| --- | --- |
| `pyproject.toml` | 包定义、依赖声明与 `skill-rsi` CLI 入口（打包仅含 `src/`） |
| `src/skill_rsi/` | 引擎包：`cli/`、`core/`、`runtime/`、`execution/`、`evaluation/`、`strategies/`、`workflow/`、`assets/` |
| `tests/` | 单元测试（`unit/`，含架构边界与单仓隔离校验）与 Mock 集成测试（`integration/`） |
| `examples/minimal-skill-pack/` | 最小可运行示例技能包（零外部依赖） |
| `experiments/workspaces/` | 真实技能包实验工作区（`rustbot/`、`py-ops/`）；`.artifacts/` 过程产物不入库 |
| `experiments/samples/` | 真实跑批过程产物精选副本（`rust-tree-e2e/` 正向、`rust-cicd-e2e/` 反例，配合端到端样板文档阅读） |
| `experiments/upstream-samples/` | 仓内合成上游技能源（`py-ops-pack/`，供端到端演示） |
| `experiments/reports/` | 汇报材料与原型期历史草稿 |
| `docs/guide/` | 端到端讲解手册 |
| `docs/product/` | 正式产品文档 |
| `docs/research/` | 文献调研综述与实证依据 |

## 正式文档索引

- [端到端讲解手册](docs/guide/端到端讲解手册.md)：一页架构、两道人工门禁、`py-ops` 完整演练与 `rust-cicd` 拦截案例。
- [端到端流程图解](docs/guide/端到端流程图解.html)：交互式单页，泳道图标出每一步的人工干预点与生成模块，可按步骤筛选全部产物（浏览器离线打开）；[端到端实例：rust-tree](docs/guide/端到端实例-rust-tree.html) 用真实产物逐步摘录原文。
- [端到端样板与产物说明](docs/guide/端到端样板与产物说明.md)：以 `rust-tree`（采用并交付）为主线、`rust-cicd`（留出集退回）为对照，逐步说明命令、读写内容与产物字段。
- [术语与目录规范](docs/product/00-术语与目录规范.md)：标准中英文用语与单仓双区目录规范。
- [需求](docs/product/01-需求.md)：通用定位、核心目标（G-1～G-6）、交互保持与数据集隔离要求。
- [规格](docs/product/02-规格.md)：编号规格（S-1～S-10），涵盖三层配置、分级三探针验题、物理总 Token 双口径核算、6 项准入条件、插件契约与 `iterate` 自动闭环。
- [架构设计](docs/product/04-架构设计.md)：五层单向依赖组件架构（`L5 → L1`）、6 阶段工作流与推进状态。
- [候选改写与技能包接入指南](docs/product/05-候选改写与技能包接入指南.md)：新技能包接入、单技能改写验收流程及外部策略插件契约。
- [产品化迁移与重构方案](docs/product/06-产品化迁移与重构方案.md)：三阶段迁移路线与单仓合并整改记录。
- [Agent Skill 精简与重写研究综述](docs/research/skill-improvement-research.md)：文献调研与机制依据。
