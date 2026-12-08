# skill-rsi

通用的 Agent Skill 递归自改进（Recursive Self-Improvement，RSI）与自动验收工具链。系统采用自上而下五层单向依赖架构（`L5 工作流与交付 → L4 出题与改写 → L3 独立评测 → L2 任务执行与取证 → L1 运行环境适配`），在隔离容器内完成客观取证与物理总 Token（输入加输出）核算，仅在“审题锁版”与“留出集终验裁决”两个节点由人工拍板。

仓库顶层只有代码、文档和项目三类目录。每个项目（pack）自包含：运行配置、被测上游、题集、最终产物都在同一个目录里。被测的真实上游技能源可以位于仓外，只读引用。

- **第一次接触本项目**：先读[端到端讲解手册](docs/guide/端到端讲解手册.md)，用仓内自包含的 `py-ops` 项目走一遍完整流程。
- **当前进展**：`v1.0` 产品化重构与 `v2.0` 作业规范化（流程阶段、产物结构、启动配置）已完成，`v2.0` 尚未发版；`rustbot`（`rust-cicd`）与非 Rust 的 `py-ops`（`py-log-audit`）完成真机闭环，其中 `rust-cicd v1` 被留出集准确拦截过拟合并退回。

## 安装与快速开始

```bash
# 1. 可编辑安装（Python >= 3.11，推荐隔离虚拟环境）
uv venv .venv && uv pip install -e ".[dev]"

# 2. 离线自检：单元/集成测试与示例预检（不需要 Docker 与模型凭据）
python -m pytest
skill-rsi dataset preflight --workspace workspaces/minimal --skill hello-skill
skill-rsi dataset preflight --workspace workspaces/py-ops --skill py-log-audit

# 3. 真机运行前：环境检查与构建通用基础 Agent 镜像
skill-rsi env doctor --workspace workspaces/py-ops
skill-rsi image build --base-agent --workspace workspaces/py-ops
```

完整命令序列（建档出题 → 锁版 → `dev iterate` → 冻结 → 留出集终验 → 裁决 → 交付）见[端到端讲解手册](docs/guide/端到端讲解手册.md)。原型脚本入口 `python scripts/harness.py <subcommand>` 作为兼容转发保留。

### 接入仓外上游技能源

`pack.toml` 中指向仓外的路径写作 `${NAME}`，依次取同名环境变量与宿主配置 `~/.config/skill-rsi/config.toml` 的 `[paths]` 表。例如 `rustbot` 项目：

```bash
export SKILL_RSI_RUSTBOT_ROOT=/abs/path/to/rustbot
skill-rsi status --workspace workspaces/rustbot
```

## 仓库结构

| 目录 | 角色 | 内容 | 入库 |
| --- | --- | --- | --- |
| `src/`、`tests/`、`scripts/` | 代码 | 引擎包（打包只含 `src/`）、测试、仓库维护脚本 | 是 |
| [`docs/`](docs/README.md) | 文档 | 产品文档、讲解手册与实例、调研、幻灯片、历史资料 | 是 |
| [`workspaces/`](workspaces/README.md) | 项目 | 一个 pack 一个目录：`pack.toml`、镜像层、上游、出题脚本、题集 `datasets/`、最终产物 `deliverables/`、样板 `samples/`；含试点总览 | 是；过程产物 `.artifacts/` 不入库 |

项目内的目录约定见 [workspaces/README.md](workspaces/README.md)，完整目录树见[术语与目录规范](docs/product/00-术语与目录规范.md)。

## 文档

文档索引与阅读顺序见 [docs/README.md](docs/README.md)。第一次接触本项目，先读[端到端讲解手册](docs/guide/端到端讲解手册.md)。
