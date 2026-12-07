# AGENTS.md

## 项目

通用的 Agent Skill 精简、改进与自动评测工具链（`skill-prune-harness`）。引擎代码位于 `harness_core/`、`runners/` 与 `scripts/harness.py`（零特定技能包硬编码），单元测试位于 `tests/`，各被测技能集按 `packs/<pack>/pack.toml` 独立隔离（首个内置实例为 `packs/rustbot/`，面向 `rustbot` 的 19 个技能）。目录与文档索引见 `README.md`，标准用语见 `docs/product/00-术语与目录规范.md`。

## 已确定的意图

- **核心目标与双档模式**：默认采用精简模式（`prune`），要求任务能力与工程纪律逐项不退化，完整任务物理总 Token（全部输入加输出，暂不区分缓存命中）实际下降（整套总降幅达到最小净降幅阈值默认 `5.0%`，且单题相对降幅均值大于 `0%`），总字符数不大于原版（不含只读 `scripts/`）；美元费用仅作配置单价表后的辅助展示。若原版相对 `no-skill` 无增益则建议下线或合并；若原版核心能力残缺，允许显式切换补强模式（`enhance`）并在锁定的字符数与物理 Token 预算内补齐能力。
- **五层架构与默认/插拔策略**：架构自上而下分为 `L5 工作流与交付 → L4 出题与改写 → L3 独立评测 → L2 任务执行与取证 → L1 运行环境适配`（`L4` 只提方案不自判、不直接调容器、不接触留出集）。`L4` 保留默认内置策略（建档脚手架、线性首轮精简 `v1-rc1` → 定点修正 `v1-rc2` → 多题冲突时以 `v1-rc1` 为种子运行内置 `GEPA`），同时开放外部 CLI 与标准目录/`diagnosis.json` 契约供后续按需插拔外部出题器或改写器。
- **两个人工确认节点与防泄漏隔离**：人工仅在“审题并锁定题集（经分级三探针验题后）”与“审阅留出集报告并决定是否采用”两个节点介入；`dev/` 与 `holdout/` 按任务族隔离，`holdout/` 锁版后受 SHA-256 哈希锁防篡改保护，冻结前在 `dev/` 内对预设关键任务做匿名产物对照；6 项确定性准入条件一票否决，分项得分卡与双盲产物质量分仅作展示参考。
- **通用配置**：环境准备（`env setup / doctor / prune`、`image build`）、被测 Agent 与大模型（`[subject]`，支持 `--agent`、`--model`）、反思/裁判模型（`[meta_llm]`）以及外部技能包（`pack init` / `skill init`）均通过声明式配置与 CLI 驱动。

## 约定

- 上游技能源仓库（如 `rustbot/`）与参考克隆（`SkillEvaluator/`）只读，不在其中修改任何文件。待测候选写入 `packs/<pack>/candidates/<skill>/<revision>/`（默认 `v1-rc1`、`v1-rc2`、`v1-gepa`），定稿冻结写入 `packs/<pack>/releases/<skill>/<ver>/`，只读交付补丁写入 `packs/<pack>/deliveries/<skill>/<ver>/`。
- 遵守 `docs/product/00-术语与目录规范.md`：使用 `dev`（开发集）与 `holdout`（留出集）、`trigger`（触发评测）与 `execution`（执行评测），不使用旧缩写或生造黑话。
- 候选生成、线性修改与 GEPA 演化过程禁止读取 `packs/<pack>/datasets/<skill>/holdout/` 及其运行结果；一旦留出集结果被用于指导修改，运行 `harness.py skill rotate-holdout` 将该批留出集当场迁入 `dev/` 并备份归档。
- 文档使用简体中文，遵循 `tech-doc-style`。每项信息只在一处说明，其他文档按主题名称引用。讨论与执行分开；用户做出决定后立即写入对应文档。
- 版本、命令行、耗时等事实先实测再写；每题运行 3 次的小样本下，`±1` 次差异定性为“采样波动范围内持平”。`packs/rustbot` 前 4 项已完成技能为首批试点口径，新口径（物理总 Token 双口径、分级验题与 `diagnosis.json` 契约）已随五层重构落地，自新批次与外部技能包起生效。
- 工作区根目录是 git 仓库，但不推送，除非用户要求。删除用户已有文件前先列清单并等待确认。

## 环境与统一入口

- 执行后端自适应：Linux / macOS 默认通过 `LocalExecutor` 直接调用本地 Docker 与 Harbor；Windows 默认通过 `WslExecutor` 无 BOM 二进制流桥接 WSL 2（默认发行版 `RustPilot`，可在 `configs/harness.toml` 覆盖）。
- 环境检查、初始化、镜像构建、技能包管理、预检、评测、GEPA 演化、冻结、验收、双盲评审与报告导出统一通过 `python scripts/harness.py <subcommand>` 执行。
- 模型 API 凭据保存在运行环境内部密钥文件（如 `/root/.pilot-secrets/deepseek.env`，权限 `600`，不入库、不进镜像、不输出密钥值）。
