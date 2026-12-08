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

## 仓库结构

单仓双区：引擎区（`src/skill_rsi/`、`tests/`、`examples/`、`docs/`）与实验区（`experiments/`）同仓按目录隔离，被测上游技能源位于仓外。完整目录树见[术语与目录规范](docs/product/00-术语与目录规范.md)，产物路径与文件结构见[产物结构](docs/product/06-产物结构.md)，实验区内容与各技能试点进度见 [`experiments/README.md`](experiments/README.md)。

## 文档

按阅读顺序：

1. [端到端讲解手册](docs/guide/端到端讲解手册.md)：流程总览，是唯一完整的步骤说明，包括每一步的命令、由人还是系统完成、写出什么，以及两道人工门禁和 `rust-cicd` 拦截案例。
2. [出卷与判卷](docs/product/03-出卷与判卷.md)：题集结构、三种出题方式、preflight 与三探针验题、锁版和判卷链路。
3. [产物结构](docs/product/06-产物结构.md)：产物命名规则、每步产物清单，以及运行目录、诊断、准入、审阅包、状态与交付文件的字段。
4. 用真实产物对照：
   - [端到端样板与产物说明](docs/guide/端到端样板与产物说明.md)：`rust-tree` 主线与 `rust-cicd` 对照中，各产物字段的取值。
   - [端到端流程图解](docs/guide/端到端流程图解.html)：交互式泳道图。
   - [端到端实例：rust-tree](docs/guide/端到端实例-rust-tree.html)：逐步摘录真实文件原文。
   - 两个 HTML 页面都可以离线打开。
5. 规范与设计：
   - [术语与目录规范](docs/product/00-术语与目录规范.md)：用语、目录树。
   - [需求](docs/product/01-需求.md)：G-1～G-6。
   - [规格](docs/product/02-规格.md)：S-1～S-10，含准入条件与插件契约。
   - [架构设计](docs/product/04-架构设计.md)：五层架构与阶段状态机。
6. [候选改写与技能包接入指南](docs/product/05-候选改写与技能包接入指南.md)：接入新技能包、改写方法与 5 路分流、策略插件。
7. 调研：
   - [Agent Skill 精简与重写研究综述](docs/research/skill-improvement-research.md)
   - [Skill 裁剪验证方法](docs/research/skill-pruning-validation.md)
8. 历史资料：[产品化迁移与重构方案](docs/archive/06-产品化迁移与重构方案.md)，原型期迁移记录，不再维护。
