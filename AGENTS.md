# AGENTS.md

## 项目

通用的 Agent Skill 精简、改写与自动评测工具链（`skill-prune-harness`）。引擎代码位于 `harness_core/` 与 `scripts/`（零特定技能包硬编码），各被测技能集按 `packs/<pack>/pack.toml` 独立隔离（首个内置实例为 `packs/rustbot/`，面向 `rustbot` 的 19 个技能）。目录与文档索引见 `README.md`，标准用语见 `docs/product/00-术语与目录规范.md`。

## 已确定的意图

- 新版本的能力不低于原版，最好超过原版；新版本总字符数不得大于原版（不含只读 `scripts/`）；完整任务平均运行成本持平或下降。
- 开发期统一采用“线性首轮砍结构降成本（`v1-rc1`）+ 遇到多题冲突或跷跷板再以 `v1-rc1` 为种子调 GEPA 自动攻坚（`harness.py evolve`）”策略。
- 人工只在“确认冻结数据集”与“审阅留出集报告并决定是否采用”两个节点介入；`holdout/` 锁版后受哈希锁防篡改保护，6 项确定性准入条件一票否决，分项得分卡与双盲 A/B 产物质量分仅作展示参考。
- 工具链保持通用：环境准备（`env setup / doctor / prune`、`image build`）、被测 Agent 与大模型（`[subject]`，支持 `--agent`、`--model`）、反思/裁判模型（`[meta_llm]`）以及外部技能包（`pack init` / `skill init`）均通过声明式配置与 CLI 驱动。

## 约定

- 上游技能源仓库（如 `rustbot/`）与参考克隆（`SkillEvaluator/`）只读，不在其中修改任何文件。待测候选写入 `packs/<pack>/candidates/<skill>/<revision>/`（默认 `v1-rc1`、`v1-rc2`、`v1-gepa`），定稿冻结写入 `packs/<pack>/releases/<skill>/<ver>/`，只读交付补丁写入 `packs/<pack>/deliveries/<skill>/<ver>/`。
- 遵守 `docs/product/00-术语与目录规范.md`：使用 `dev`（开发集）与 `holdout`（留出集）、`trigger`（触发评测）与 `execution`（执行评测），不使用旧缩写或生造黑话。
- 候选生成、线性修改与 GEPA 演化过程禁止读取 `packs/<pack>/datasets/<skill>/holdout/` 及其运行结果；一旦留出集结果被用于指导修改，运行 `harness.py skill rotate-holdout` 将该批留出集当场迁入 `dev/` 并备份归档。
- 文档使用简体中文，遵循 `tech-doc-style`。每项信息只在一处说明，其他文档按主题名称引用。讨论与执行分开；用户做出决定后立即写入对应文档。
- 版本、命令行、耗时等事实先实测再写；每题运行 3 次的小样本下，`±1` 次差异定性为“采样波动范围内持平”。
- 工作区根目录是 git 仓库，但不推送，除非用户要求。删除用户已有文件前先列清单并等待确认。

## 环境与统一入口

- 执行后端自适应：Linux / macOS 默认通过 `LocalExecutor` 直接调用本地 Docker 与 Harbor；Windows 默认通过 `WslExecutor` 无 BOM 二进制流桥接 WSL 2（默认发行版 `RustPilot`，可在 `configs/harness.toml` 覆盖）。
- 环境检查、初始化、镜像构建、技能包管理、预检、评测、GEPA 演化、冻结、验收、双盲评审与报告导出统一通过 `python scripts/harness.py <subcommand>` 执行。
- 模型 API 凭据保存在运行环境内部密钥文件（如 `/root/.pilot-secrets/deepseek.env`，权限 `600`，不入库、不进镜像、不输出密钥值）。
