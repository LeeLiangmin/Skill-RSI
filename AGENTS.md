# AGENTS.md

## 项目

通用的 Agent Skill 递归自改进（Recursive Self-Improvement，RSI）与自动验收工具链（`skill-rsi`，原型期旧称 `skill-prune-harness`）。仓库顶层只有三类目录：代码 `src/skill_rsi/`（打包入口见 `pyproject.toml`）、`tests/`、`scripts/`；文档 `docs/`；项目 `workspaces/<pack>/`。每个项目自包含：`pack.toml`、`docker/`、仓内上游 `upstream/`、出题脚本 `generators/`、题集 `datasets/`、最终产物 `deliverables/`、样板 `samples/`。过程产物（`workspaces/<pack>/.artifacts/`）与仓外只读上游不入库。

标准用语与目录树见 `docs/product/00-术语与目录规范.md`，端到端流程见 `docs/guide/端到端讲解手册.md`，出卷与判卷见 `docs/product/03-出卷与判卷.md`，产物命名规则与文件结构见 `docs/product/06-产物结构.md`；文档索引见 `docs/README.md`，原型期迁移记录已归档至 `docs/archive/`。

## 已确定的意图

- **按项目组织、上游可在仓外**：一个项目的配置、上游、题集、最终产物放在同一个 `workspaces/<pack>/` 下，目录约定见 `workspaces/README.md`。包源码不得引用 `workspaces/`、`docs/`，打包产物只含 `src/`，项目 `pack.toml` 中的相对路径（含 `[layout]`）不得越出仓库（由 `tests/unit/test_architecture_boundaries.py` 校验）。仓内项目用 `[layout]` 把 `state`、`releases`、`deliveries` 收到 `deliverables/` 下，题集用默认位置 `datasets/`；未配置时缺省为工作区内同名子目录。过程产物固定在 `<workspace>/.artifacts/`（`candidates/`、`runs/`、`exports/`、`archive/`，不入库）。仓外只读上游以 `${NAME}` 路径变量引用（同名环境变量优先，其次宿主配置 `[paths]` 表）。
- **核心目标与多模式演进**：默认采用精简模式（`prune`），要求任务能力与工程纪律逐项不退化，完整任务物理总 Token（全部输入加输出，暂不区分缓存命中）实际下降（整套总降幅默认阈值 `5.0%`，单题相对降幅均值大于 `0%`），总字符数不大于原版（不含只读 `scripts/`）；原版核心能力残缺时支持切换 `enhance` 模式在锁定预算内补强；统一目标接口另支持 `repair` 与 `adapt` 的准入判定（尚无真机试点）。
- **五层单向架构与双人工门禁**：`L5（cli/workflow）→ L4（strategies）→ L3（evaluation）→ L2（execution）→ L1（runtime）`（`core/` 零反向依赖）。`L4` 只提案不自判、不调用容器、不接触 `holdout/`；人工仅在“审题并锁定题集（经分级三探针验题后）”和“审阅留出集报告并决定是否采用”两个节点介入。
- **三层配置与零硬编码**：宿主配置（`~/.config/skill-rsi/config.toml` 或 `SKILL_RSI_CONFIG`）→ 工作区配置（`<workspace>/pack.toml`）→ CLI 参数逐级覆盖；包源码与内置模板内禁止出现具体业务仓或本地宿主名称硬编码。

## 约定

- 上游技能源仓库（位于仓外只读目录，经 `${SKILL_RSI_RUSTBOT_ROOT}` 等路径变量定位）只读，不在其中修改任何文件。交付只读补丁导出至 `[layout].deliveries` 指向的目录（仓内为 `workspaces/<pack>/deliverables/deliveries/<skill>/<ver>/`）。
- 候选生成、线性修改与 GEPA 演化过程禁止读取题集的 `holdout/`（仓内为 `workspaces/<pack>/datasets/<skill>/holdout/`）及其运行结果；一旦留出集结果用于指导修改，运行 `skill-rsi dataset rotate-holdout` 将该批留出集备份归档并单向迁入 `dev/`。
- 文档使用简体中文，遵循 `tech-doc-style`。每项信息只在一处说明，其他文档按主题名称引用。
- 锁版题集（`workspaces/<pack>/datasets/<skill>/`）、`deliverables/state/` 与 `deliverables/deliveries/` 中的记录受哈希锁或审计约束，不改写内容、不批量改名；整目录搬移须保持字节不变，并在搬移后重新校验哈希锁。
- 仓库不推送，除非用户要求。删除用户已有文件前先列清单并等待确认。

## 环境与统一入口

- 执行后端自适应：Linux / macOS 默认通过 `LocalExecutor` 直接调用本地 Docker 与 Harbor；Windows 默认通过 `WslExecutor` 无 BOM 二进制流桥接 WSL 2（`wsl_distro` 通过全局配置或 `SKILL_RSI_WSL_DISTRO` 指定）。
- 统一入口为安装后的 `skill-rsi <subcommand>`（或 `python -m skill_rsi <subcommand>`）；`python scripts/harness.py` 作为兼容转发脚本保留。
- 模型 API 凭据保存在运行环境内部密钥文件（如 `/root/.pilot-secrets/llm.env`，权限 `600`，不入库、不进镜像、不输出密钥值）。
