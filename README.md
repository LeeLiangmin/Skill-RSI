# skill-rsi

通用的 Agent Skill 递归自改进（Recursive Self-Improvement，RSI）与自动验收工具链。`skill-rsi` 面向符合 `SKILL.md` 规范的编码 Agent 技能，在隔离容器内运行触发评测与执行评测、采集客观工作区证据并核算完整任务物理总 Token（输入加输出），通过“开发集（`dev`）与留出集（`holdout`）隔离 + 留出集 SHA-256（Secure Hash Algorithm 256-bit，256 位安全散列算法）哈希锁 + 确定性准入门禁”防止候选改写过拟合或隐性退化。

系统采用自上而下的五层单向依赖架构（`L5 工作流与交付 → L4 出题与改写策略 → L3 独立评测 → L2 任务执行与取证 → L1 运行环境适配`，共享契约位于零反向依赖的 `core/`）。策略层（`L4`）只提案、不判卷、不调用容器、不接触 `holdout/`；人工仅在“审题锁版（门禁 1）”和“留出集终验裁决（门禁 2）”两个节点介入，交付阶段只导出只读 Unified Diff 补丁，不直接修改上游技能仓库。

当前支持 `prune`（能力不退化前提下降低 Token 消耗，默认整套降幅阈值 `5.0%`）和 `enhance`（锁定预算内补齐核心能力）两种真机闭环模式，另保留 `repair` 与 `adapt` 目标判定接口；内置 `opencode`、`claude_code`、`codex`、`gemini_cli` 和 `qwen_code` 5 种被测 Agent 预设，并提供可选的本机 Web 可视化管理控制台（`skill-rsi ui`）。

## 环境要求

- 离线使用（查看状态、静态预检、台账查看、离线诊断与运行单元测试）：Python 3.11 及以上版本；核心 CLI（Command-Line Interface，命令行界面）无第三方 Python 运行时依赖。
- 真机容器评测与自动迭代：
  - Linux 或 macOS：本机已安装并启动 Docker Engine（使用 `local` 执行后端）。
  - Windows：已安装 WSL 2（Windows Subsystem for Linux 2，适用于 Linux 的 Windows 子系统 2，如 `Ubuntu-24.04`）并在 WSL 2 内启用 Docker（使用 `wsl` 执行后端，通过无 BOM（Byte Order Mark，字节顺序标记）二进制流桥接）。
  - 模型凭据：被测模型（`[subject]`）与反思/裁判模型（`[meta_llm]`）的 API（Application Programming Interface，应用程序编程接口）密钥保存在执行环境内部的权限 `600` 密钥文件中（默认 `/root/.pilot-secrets/llm.env`），不入库、不写入镜像。

## 安装

### 安装核心命令行与开发依赖

在仓库根目录创建虚拟环境并执行可编辑安装。使用 `uv`：

```bash
uv venv .venv
# Linux / macOS 激活：source .venv/bin/activate；Windows PowerShell 激活：.venv\Scripts\Activate.ps1
uv pip install -e ".[dev]"
```

或使用标准 `venv` 与 `pip`：

```bash
python -m venv .venv
# Linux / macOS 激活：source .venv/bin/activate；Windows PowerShell 激活：.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

可选依赖组说明：

- `dev`：安装 `pytest` 与 `ruff`，用于运行测试套件与代码检查。
- `ui`：安装 `fastapi` 与 `uvicorn`，用于启动本机可视化管理控制台 `skill-rsi ui`（前端静态资源已随包内嵌，运行时无需 Node.js）：

```bash
uv pip install -e ".[dev,ui]"
```

执行以下命令验证 CLI 已就绪且离线测试通过：

```bash
skill-rsi --version
python -m pytest
```

若未激活虚拟环境的脚本路径，也可使用 `python -m skill_rsi <subcommand>` 调用（原型期入口 `python scripts/harness.py <subcommand>` 作为兼容转发保留）。

### 配置宿主机与真机运行环境

仅跑离线检查时可跳过本节。运行容器评测与 LLM（Large Language Model，大语言模型）出题/改写前，按以下步骤初始化执行后端、Harbor 评测框架、密钥文件与基础镜像。

1. 配置宿主环境文件（可选，Windows 使用 WSL 2 或接入仓外上游时推荐配置）。将内置模板复制到 `~/.config/skill-rsi/config.toml`（也可通过环境变量 `SKILL_RSI_CONFIG` 或参数 `--host-config` 指定路径）：

```toml
schema_version = 2

[executor]
# "auto"（Windows 自动选 wsl，Linux / macOS 自动选 local）| "local" | "wsl"
backend = "auto"
# Windows 下指定 WSL 2 发行版名称（也可用环境变量 SKILL_RSI_WSL_DISTRO 指定）
wsl_distro = "Ubuntu-24.04"
remote_root = "/srv/pilot"
venv_dir = "/srv/pilot/venv"
secrets_env_file = "/root/.pilot-secrets/llm.env"

[paths]
# 供 pack.toml 中的 ${NAME} 路径变量只读引用仓外上游仓库（同名环境变量优先）
# SKILL_RSI_RUSTBOT_ROOT = "/abs/path/to/rustbot"
```

2. 在执行环境（Linux / macOS 本机，或 Windows 对应的 WSL 2 发行版内）写入模型 API 密钥文件并限制为 `600` 权限：

```bash
sudo install -d -m 700 /root/.pilot-secrets
sudo tee /root/.pilot-secrets/llm.env >/dev/null <<'EOF'
OPENAI_API_KEY=sk-your-api-key
OPENAI_BASE_URL=https://api.deepseek.com/v1
EOF
sudo chmod 600 /root/.pilot-secrets/llm.env
```

3. 初始化执行环境、安装 Harbor、执行环境自检并构建通用基础 Agent 镜像：

```bash
# 自动在执行环境创建运行目录、uid=1000 用户并安装 Harbor
skill-rsi env setup --workspace workspaces/py-ops

# 检查 Docker、Harbor venv、uid=1000、密钥文件权限、路径变量与目标 Agent CLI
skill-rsi env doctor --workspace workspaces/py-ops

# 构建底层通用基础镜像（skill-harness/base-agent:latest）与项目评测镜像
skill-rsi image build --base-agent --workspace workspaces/py-ops
```

`env doctor` 各项检查均通过且 `image build` 返回退出码 `0` 后，即可开始真机评测。

## 快速上手

### 零成本离线体验

无需 Docker、WSL 2 或模型 API 密钥，直接使用仓内自包含的 `minimal` 与 `py-ops` 工作区验证状态查看、静态预检与迭代台账：

```bash
# 查看 py-ops 工作区各技能所处阶段、哈希锁状态与系统建议的下一条命令
skill-rsi status --workspace workspaces/py-ops

# 运行零成本静态结构与文件唯一性预检
skill-rsi dataset preflight --workspace workspaces/minimal --skill hello-skill
skill-rsi dataset preflight --workspace workspaces/py-ops --skill py-log-audit

# 查看 py-log-audit 的历史迭代台账（轮次、物理总 Token、估算费用与停止原因）
skill-rsi dev ledger --workspace workspaces/py-ops --skill py-log-audit
```

### 真机三步主流程（推荐日常路径）

日常优化单个技能时，CLI 围绕两道人工门禁收敛为 `prepare`、`run`、`decide` 三条顶层主命令，底层自动复用阶段契约、断点续跑与审计记录。

#### 步骤 1：接入技能、自动出题与门禁 1 审题

为工作区内的技能自动拆解条款、生成开发集与留出集草案、运行容器内零 LLM 三探针验题（校准空跑失败、合理解通过、缺陷样本在对应分项失败），并生成审题单 `DATASET_REVIEW.md`：

```bash
# <workspace> 示例：workspaces/py-ops；<skill> 示例：py-log-audit
skill-rsi prepare --workspace <workspace> --skill <skill> --max-repair-rounds 2
```

- `--skill-path <dir>`：直接传入包含 `SKILL.md` 的外部上游技能目录，零配置自动初始化工作区并完成出题。
- `--max-repair-rounds`：三探针未通过时自动定向修题并复验的最大轮次。
- `--revise <split>/<track>/<task_id> --note "<反馈>"`：人工审阅 `DATASET_REVIEW.md` 后，对指定题目退回重修（例如 `dev/execution/dev-exec-01`）。

确认 `DATASET_REVIEW.md` 题目覆盖面与判卷脚本无误后，记录输出中的审题单编号 `<REVIEW_ID>`，进入下一步锁版运行。

#### 步骤 2：锁版并运行门禁 1 至门禁 2 全自动闭环

一条命令串联“题集 SHA-256 锁版 → `dev` 基线诊断 → 多轮自动改写迭代 → `3x` 复核与准入预检 → 冻结定稿 → `holdout` 留出集盲验与双盲评审 → 导出审阅包 `REPORT.html`”：

```bash
# <REVIEW_ID> 示例：rev-20261210-120000（由 prepare 输出）
skill-rsi run --workspace <workspace> --skill <skill> --lock --review <REVIEW_ID> --max-rounds 4 --patience 2
```

- `--lock`：首次从草案阶段推进时写入 `dev` 与 `holdout` 哈希锁；已锁版技能续跑时无需重复传入。
- `--max-rounds`：开发集最大自动改写轮次（默认 `4`）。
- `--max-tokens` / `--max-cost-usd`：累计物理总 Token 或美元费用预算上限。
- `--no-judge`：跳过留出集正反序双盲大模型质量评审（默认开启 `--judge`）。

命令中断后重新执行同一条 `skill-rsi run` 会按状态文件与台账自动断点续跑；若预算耗尽仍未通过 `dev` 门禁，系统安全停在 `dev` 阶段并输出诊断报告，不会消耗 `holdout`。运行完成后，打开 `.artifacts/exports/<agent>__<model>/<skill>/<ver>/REPORT.html` 审阅留出集对比结果与全文 Diff。

#### 步骤 3：门禁 2 人工裁决与只读补丁交付

审阅留出集报告后记录裁决并收尾：

```bash
# 采用候选并自动导出只读 Unified Diff 补丁包至 deliverables/deliveries/<skill>/<ver>/
skill-rsi decide --workspace <workspace> --skill <skill> --adopt --note "留出集 6 项准入通过，Token 显著下降"

# 若留出集暴露过拟合（如固定确认话术退化）：退回候选，自动将污染留出集单向轮转并入 dev/，并增量生成新留出题草案
skill-rsi decide --workspace <workspace> --skill <skill> --reject --next-round --note "确认措辞泛化退化"
```

- `--ack-regressions`：当双盲评审标记存在可复现回归但人工确认仍要采用时，必须显式加上该标志并在 `--note` 中写明理由。
- `--retest`：将状态退回 `frozen` 以便重新执行留出集终验。

### 接入自定义或仓外技能包

接入任意本地技能仓库有两种方式：

1. 单技能一步接入：直接运行 `skill-rsi prepare --skill-path /abs/path/to/my-skills/target-skill`，系统自动生成工作区与 `pack.toml`。
2. 多技能工作区初始化：当上游目录包含多个相互竞争触发的技能（`<root>/<skill>/SKILL.md`）时，先创建工作区：

```bash
skill-rsi workspace init \
  --name my-pack \
  --upstream-root /abs/path/to/my-skills \
  --agent opencode \
  --model deepseek-compat/deepseek-flash
```

若工作区配置需纳入版本库共享，将 `pack.toml` 中的本机绝对路径改为路径变量（如 `roots = ["${MY_SKILLS_ROOT}"]`），由每位开发者在环境变量或 `~/.config/skill-rsi/config.toml` 的 `[paths]` 表中配置本机实际路径。例如运行仓内的 `rustbot` 项目：

```bash
export SKILL_RSI_RUSTBOT_ROOT=/abs/path/to/rustbot
skill-rsi status --workspace workspaces/rustbot
```

### 启动本机可视化管理控制台（可选）

安装 `ui` 依赖组后，可按需启动本机 Web 控制台，在浏览器中管理多工作区配置、在线编辑未锁版题集、查看实时流式日志、对比原版与候选 `SKILL.md` 双栏差异以及完成门禁 1 与门禁 2 审阅：

```bash
# 默认仅监听本机回环地址 127.0.0.1:8765 并自动打开浏览器；加 --no-open 可禁止自动弹窗
skill-rsi ui --port 8765
```

控制台不维护独立数据库，直接读写工作区磁盘文件并遵循同一套阶段契约与 `workflow.lock` 互斥锁，可与终端 CLI 交替使用。

## 常见命令速查

所有推进阶段或写入受控资产的命令均受阶段状态机校验：跳步执行会以退出码 `3` 拒绝并提示建议命令；不确定下一步该跑什么时，随时运行 `skill-rsi status --workspace <workspace>`。

### 通用全局参数

除 `workspace init` 与 `ui` 外，绝大多数子命令支持以下目标与配置覆盖参数：

- `--workspace <dir|pack.toml>`：指定工作区目录或 `pack.toml` 路径；未传时读取 `SKILL_RSI_WORKSPACE` 环境变量或从当前目录向上查找 `pack.toml`。
- `--host-config <file>`：指定宿主配置 `config.toml` 路径（覆盖 `SKILL_RSI_CONFIG` 与 `~/.config/skill-rsi/config.toml`）。
- `--agent <preset>`：临时覆盖被测 Agent 预设（`opencode`、`claude_code`、`codex`、`gemini_cli`、`qwen_code` 或 `custom`）。
- `--model <provider/model>`：临时覆盖被测大模型标识（不同 `<agent>__<model>` 指纹的运行记录自动隔离）。
- `--api-base <url>` / `--secrets-file <path>`：临时覆盖模型网关地址或执行环境内的密钥文件路径。

### 顶层主流程与状态命令

| 命令 | 用途 | 常用示例 |
| --- | --- | --- |
| `status` | 查看工作区各技能阶段、锁状态与下一步建议（`workspace status` 的简写） | `skill-rsi status --workspace workspaces/py-ops` |
| `prepare` | 自动出题、三探针自修、单题定向修订并输出门禁 1 审题单 | `skill-rsi prepare --workspace $W --skill $S --max-repair-rounds 2` |
| `run` | 门禁 1 至门禁 2 自动闭环（支持 `--lock` 锁版与中断自动续跑） | `skill-rsi run --workspace $W --skill $S --lock --review $REV_ID` |
| `decide` | 门禁 2 人工裁决：`--adopt` 自动导出补丁，`--reject --next-round` 自动轮转补题 | `skill-rsi decide --workspace $W --skill $S --adopt --note "通过"` |
| `trace import` | 将真实会话失败样例脱敏防注入后导入为回归题草案（须经门禁 1 锁版生效） | `skill-rsi trace import --workspace $W --skill $S --from-json trace.json` |
| `ui` | 启动仅监听本机回环地址的可视化管理控制台（需安装 `skill-rsi[ui]`） | `skill-rsi ui --no-open --port 8765` |

### 分步原语与管理命令

当需要精细控制单步执行、手工介入改写、接入外部策略插件或排查特定环节时，使用以下分组子命令（与顶层主流程共用状态机与审计链）：

| 分组 | 子命令 | 说明 |
| --- | --- | --- |
| `env` | `env doctor` | 检查执行后端、Docker、Harbor、密钥权限、镜像与路径变量 |
| `env` | `env setup` | 在执行后端初始化运行目录、`uid=1000` 用户并安装 Harbor（支持 `--pypi-index`） |
| `env` | `env prune` | 清理临时共享评测镜像与远端暂存目录（支持 `--dry-run` 预览） |
| `image` | `image build` | 分层构建项目评测镜像；加 `--base-agent` 同时构建底层通用 Agent 镜像 |
| `workspace` | `workspace init` | 为外部技能目录新建工作区与 `pack.toml`（可多次传 `--upstream-root`） |
| `workspace` | `workspace list` | 列出工作区已发现的全部上游技能 |
| `workspace` | `workspace status` | 查看技能当前阶段与推荐下一步命令（支持 `--skill` 过滤与 `--json` 输出） |
| `workspace` | `workspace config show` | 查看三层配置合并后的生效值与各字段来源（`default`/`host`/`pack`/`env`/`cli`），不回显密钥 |
| `dataset` | `dataset generate` | 生成题集草案（`--mode scaffold\|llm`、外部 `--plugin-cmd`、可选 `--verify-probes`） |
| `dataset` | `dataset preflight` | 零成本检查题集目录结构、JSON/TOML 语法、文件唯一性与候选静态规则 |
| `dataset` | `dataset lock` | 批准审题单或运行 `--verify-probes --require-oracle` 后写入 `holdout` SHA-256 哈希锁 |
| `dataset` | `dataset rotate-holdout` | 将已暴露用于指导修改的 `holdout/` 备份归档并单向迁入 `dev/` |
| `dev` | `dev baseline` | 运行开发集原版基线评测（知识型技能或加 `--include-no-skill` 时同跑无技能基线）并输出诊断 |
| `dev` | `dev iterate` | 在 `dev/` 内按轮次、Token 与费用预算自动串联“评测 → 诊断 → 候选改写”（可选 `--auto-verify`） |
| `dev` | `dev optimize` | 调用外部 L4 改写插件（`--plugin-cmd`）依据 `diagnosis-*.json` 生成候选版本 |
| `dev` | `dev check` | 对人工或插件产出的候选（`--revision v1-rc1`）执行静态预检与 `dev` `1x` 对比诊断 |
| `dev` | `dev evolve` | 以指定种子候选在 `dev/` 上运行 GEPA（Genetic-Pareto，遗传帕累托）反思式演化搜索 |
| `dev` | `dev verify` | 运行 `dev` `3x` 配对复核、确定性准入预检（`dev-gate`）与关键题匿名产物对照（`dev-judge`） |
| `dev` | `dev ledger` | 查看技能在 `dev` 上的自动迭代台账（支持 `--run-id` 与 `--json`） |
| `release` | `release freeze` | 核验哈希锁、复核结论与静态门后，将候选冻结为不可变定稿 `releases/<skill>/<ver>/` |
| `release` | `release ship` | 留出集终验：校验哈希锁 → 4 组配对测试 → 可选 `--judge` 双盲评审 → 导出审阅包 |
| `release` | `release decide` | 记录人工门禁 2 裁决（`--verdict adopt\|reject\|retest`），不自动触发补丁导出 |
| `release` | `release deliver` | 为已裁决 `adopt` 的冻结版本导出只读 Unified Diff 补丁包与 `DELIVERY.md` |
| `release` | `release batch-matrix` | 叠加工作区内全部已采用版本，运行多技能联合竞争触发回归矩阵 |

### 底层排障工具命令（不推进阶段）

`tool` 组供单题重跑、离线复盘与后端同步排查使用，不会修改 `state/<skill>.json` 中的流程阶段：

- `skill-rsi tool run`：单组运行 `dev/holdout × trigger/execution × original/no-skill/candidate/release`（可通过 `--include-task <id>` 只跑指定题）。
- `skill-rsi tool diagnose`：零成本离线分析本地已有的运行目录 `summary.json`，重新输出诊断简报。
- `skill-rsi tool static-gate`：单独检查候选修订的字符数变化与必留词条。
- `skill-rsi tool accept` / `tool judge` / `tool export`：将 `release ship` 拆分为留出集 4 组测试、双盲 A/B 评审与审阅包导出三个独立单步。
- `skill-rsi tool sync`：手动将引擎、工作区配置与只读上游技能无 BOM 同步至执行后端。

### CLI 退出码约定

脚本化或 CI（Continuous Integration，持续集成）调用时可根据退出码判断结果：

- `0`：执行成功且判定通过。
- `1`：命令正常执行完毕，但评测、预检或门禁判定未通过。
- `2`：命令行参数用法错误，或 `config.toml` / `pack.toml` 配置校验失败。
- `3`：流程前置条件不满足（所处阶段不符、留出集哈希锁不一致、缺少前置产物，或目标不可变产物已存在）。
- `4`：执行环境不可用（Docker / WSL / Harbor / 模型调用异常）或用户中断运行。

## 配置与目录结构

### 三层配置优先级

配置按“内置默认值 → 宿主机配置（`~/.config/skill-rsi/config.toml`）→ 工作区配置（`<workspace>/pack.toml`）→ CLI 参数”逐级覆盖；两类配置文件均做严格模式校验，写错未知表名或键名会立即以退出码 `2` 报错。任何时候都可通过以下命令核对合并后的生效配置及每一项的来源：

```bash
skill-rsi workspace config show --workspace workspaces/py-ops
```

### 仓库与项目目录约定

仓库顶层仅包含代码、文档与项目三类目录；引擎打包产物只含 `src/`，不引用 `workspaces/` 与 `docs/`（由 `tests/unit/test_architecture_boundaries.py` 强制校验）：

```text
skill-rsi/
├── src/skill_rsi/          引擎包源码（core/ + L1 runtime ～ L5 workflow/cli + 可选 ui/ + 内置 assets/）
├── tests/                  单元测试（含架构单向依赖与零硬编码校验）与集成测试
├── scripts/                仓库维护脚本（试点总览更新、实例页构建、旧入口兼容转发）
├── web/                    可选可视化控制台前端源码（React + TypeScript + Vite，构建产物内嵌至 src/skill_rsi/ui/static/）
├── docs/                   产品规范、端到端讲解手册、真机实例与研究综述
└── workspaces/<pack>/      按项目自包含的工作区（minimal / py-ops / rustbot）
    ├── pack.toml           工作区配置（上游路径、目标模型、目标模式、资产布局）
    ├── docker/             可选的项目专属工具链镜像层
    ├── upstream/           仓内只读上游技能（仓外上游改用 ${NAME} 路径变量引用）
    ├── datasets/<skill>/   开发集（dev/）与留出集（holdout/），锁版后受 SHA-256 哈希锁保护
    ├── deliverables/       受控最终产物（releases/ 冻结定稿、deliveries/ 只读补丁包、state/ 审计状态）
    ├── samples/            精选真实跑批过程产物样板
    └── .artifacts/         本地过程产物（candidates/、runs/、exports/、archive/，不入库）
```

## 文档导航

完整的文档索引与阅读顺序见 [docs/README.md](docs/README.md)：

- 入门与实操演练：[端到端讲解手册](docs/guide/端到端讲解手册.md)、[端到端实例：rust-tree（正向交付）](docs/guide/端到端实例-rust-tree.md)、[端到端对照：rust-cicd（留出集拦截过拟合）](docs/guide/端到端对照-rust-cicd.md)。
- 核心机制与契约：[术语与目录规范](docs/product/00-术语与目录规范.md)、[规格（准入条件与插件契约）](docs/product/02-规格.md)、[出卷与判卷（三探针与判分器）](docs/product/03-出卷与判卷.md)、[架构设计（五层架构与阶段状态机）](docs/product/04-架构设计.md)、[产物结构](docs/product/06-产物结构.md)。
- 接入新项目与扩展策略：[候选改写与技能包接入指南](docs/product/05-候选改写与技能包接入指南.md)、[项目列表与试点总览](workspaces/README.md)。

## 开发与自检

修改引擎代码或新增工作区后，运行以下命令完成代码规范与测试回归：

```bash
# 代码风格与静态检查
ruff check src tests

# 运行全量单元与集成测试（含五层单向依赖、路径越界与锁版题集完整性校验）
python -m pytest

# 校验 workspaces/README.md 中的试点总览表是否与受控资产一致
python scripts/pilot_overview.py --check
```

## 许可证

本项目基于 [MIT License](LICENSE) 开源。
