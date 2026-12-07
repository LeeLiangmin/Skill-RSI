# skill-rsi

通用的 Agent Skill 递归自改进（Recursive Self-Improvement，RSI）与自动验收工具链。系统采用自上而下五层单向依赖架构（`L5 工作流与交付 → L4 出题与改写 → L3 独立评测 → L2 任务执行与取证 → L1 运行环境适配`），并将工具引擎、独立实验工作区与外部上游仓库三界物理隔离：支持接入任意符合 `SKILL.md` 规范的技能集合、在隔离容器内完成客观取证与物理总 Token（输入加输出）核算，并仅在“审题锁版”与“留出集终验裁决”两个节点由人工拍板。

当前已完成 `v1.0` 三阶段产品化重构与跨领域真机闭环验证：

- **三界物理隔离与标准打包**：工具源码收敛为可安装 Python 包 `src/skill_rsi/`（`pyproject.toml` 注册 `skill-rsi` CLI），运行资产随包内置，实验工作区（`skill-rsi-experiments/`）与外部只读仓彻底分离。
- **可控迭代闭环与统一目标抽象**：统一 `prune`、`enhance`、`repair`、`adapt` 目标契约；内置 `DiagnosisGuidedRewriter` 与 `skill-rsi iterate`（支持静态门前置拦截、预算早停与 `ledger.jsonl` 断点续跑），并同步输出离线单文件 `REPORT.html`。
- **LLM 辅助出题与双领域真机验证**：内置 `DraftTaskGenerator` 支持 `dataset generate --mode llm --verify-probes`，并在 `rustbot`（`rust-cicd`）与零 Rust 的 `py-ops`（`py-log-audit`）两类工作区完成真机闭环验证。

## 安装与快速开始

```powershell
# 1. 可编辑安装（推荐在隔离虚拟环境中安装）
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -e .

# 2. 环境检查与构建通用基础 Agent 镜像（可先配置 ~/.config/skill-rsi/config.toml）
skill-rsi env doctor --workspace examples/minimal-skill-pack/workspace
skill-rsi image build --base-agent --workspace examples/minimal-skill-pack/workspace

# 3. 为外部技能仓库初始化独立实验工作区（位于工具仓之外）
skill-rsi workspace init --name my-skills --upstream-root ../path/to/skills --out-dir ../skill-rsi-experiments/workspaces/my-skills

# 4. 建档出题与锁版（人工门禁 1：审题后锁版）
skill-rsi dataset generate --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --mode llm --verify-probes
skill-rsi dataset lock --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --verify-probes --require-oracle

# 5. 开发集可控自动迭代与 3x 复核
skill-rsi iterate --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --max-rounds 4 --patience 2
skill-rsi ledger --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill>
skill-rsi dev verify --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --revision v1-rc1

# 6. 冻结、留出集终验与交付（人工门禁 2：审阅 REPORT.md / REPORT.html 后裁决）
skill-rsi freeze --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --revision v1-rc1 --version v1
skill-rsi ship --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --version v1 --judge --change-summary "<改写摘要>"
skill-rsi decide --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --version v1 --verdict adopt
skill-rsi deliver --workspace ../skill-rsi-experiments/workspaces/my-skills --skill <skill> --version v1
```

原型脚本入口 `python scripts/harness.py <subcommand>` 作为兼容转发入口保留，内部直接调度 `skill-rsi`。

## 仓库目录结构

| 路径 | 内容 |
| --- | --- |
| `pyproject.toml` | 包定义、依赖声明、工具配置与 `skill-rsi` CLI 入口 |
| `src/skill_rsi/` | 核心引擎包：`cli/`、`core/`、`runtime/`、`execution/`、`evaluation/`、`strategies/`、`workflow/` |
| `src/skill_rsi/assets/` | 随包分发的只读运行资产：`configs/`、`docker/base-agent/`、`runners/`（含 `graders/`） |
| `scripts/harness.py` | 极薄兼容转发脚本（调用 `skill_rsi.cli.app`） |
| `examples/minimal-skill-pack/` | 最小可运行示例技能包（零外部依赖，可直接通过 `preflight`） |
| `tests/` | 单元测试（`unit/`）与端到端隔离/插件集成测试（`integration/`） |
| `docs/product/` | 正式产品文档：术语与目录规范、需求、规格、架构设计、改写指南与迁移方案 |
| `research/` | 文献调研综述与实证依据 |

独立实验工作区位于工具仓外部（例如 `../skill-rsi-experiments/workspaces/<pack>/`），顶层存放受控资产（`pack.toml`、`datasets/`、`state/`、`releases/`、`deliveries/`），过程产物集中归入 `.artifacts/`（`candidates/`、`runs/`、`exports/`、`archive/`）。

## 正式文档索引

- [术语与目录规范](docs/product/00-术语与目录规范.md)：标准中英文用语与三界分离目录规范。
- [需求](docs/product/01-需求.md)：通用定位、核心目标（G-1～G-6）、交互保持与数据集隔离要求。
- [规格](docs/product/02-规格.md)：编号规格（S-1～S-10），涵盖三层配置、分级三探针验题、物理总 Token 双口径核算、6 项准入条件、插件契约与 `iterate` 自动闭环。
- [架构设计](docs/product/04-架构设计.md)：五层单向依赖组件架构（`L5 → L1`）、6 阶段工作流与推进状态。
- [候选改写与技能包接入指南](docs/product/05-候选改写与技能包接入指南.md)：新技能包接入、单技能改写验收流程及外部策略插件契约。
- [产品化迁移与重构方案](docs/product/06-产品化迁移与重构方案.md)：向通用 `skill-rsi` 迁移的现状盘点、清理清单与三阶段路线。
- [Agent Skill 精简与重写研究综述](research/skill-improvement-research.md)：文献调研与机制依据。
