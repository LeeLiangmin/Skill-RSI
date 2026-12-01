# AGENTS.md

## 项目

为 `rustbot` 的 `engineer-pack`（14 个）和 `expert-pack`（5 个）建立标准化技能评测与改写工具链。目录、范围与文档索引见 `README.md`，标准用语见 `docs/product/00-术语与目录规范.md`。

## 已确定的意图

- 新版本的能力不低于原版，最好超过原版。
- 改进手段不限于删减，包括合并重复内容、把过度流程改为按需执行，以及根据运行轨迹证据改写。
- 新版本总字符数不得大于原版（不含只读 `scripts/`）。
- 流程在开发集内自动测试并按 6 项准入条件核验，人工只在“确认冻结数据集”与“审阅留出集报告并决定是否采用”两个节点介入。

## 约定

- `SkillEvaluator/` 和 `rustbot/` 是上游只读克隆，不在其中修改任何文件。待测候选写入 `candidates/<skill>/<cand-id>/`，定稿冻结写入 `releases/<skill>/<ver>/`。
- 遵守 `docs/product/00-术语与目录规范.md`：使用 `dev`（开发集）与 `holdout`（留出集）、`trigger`（触发评测）与 `execution`（执行评测），不再使用 `val`、`wf`、`trig` 等旧缩写，不使用生造黑话。
- 候选生成与修改过程禁止读取 `datasets/<skill>/holdout/` 及其运行结果；一旦留出集结果被用于指导修改，该批留出集当场移入 `dev/`。
- 文档使用简体中文，遵循 `tech-doc-style`。每项信息只在一处说明，其他文档按主题名称引用。
- 讨论与执行分开。用户做出决定后，立即写入对应文档。
- 版本、命令行、耗时等事实先实测再写，无法核实的标明未测；每题运行 3 次的小样本下，`±1` 次差异定性为“采样波动范围内持平”。
- 工作区根目录是 git 仓库，但不推送，除非用户要求。删除用户已有文件前先列清单并等待确认。

## 环境与统一入口

- 操作系统：Windows 11。容器评测统一在专用 WSL 2 发行版 `RustPilot`（Ubuntu 24.04，12 核 / `7.7 GiB` 内存，Docker `29.1.3` + `docker-buildx 0.30.1`）中运行，基础镜像为全量 19 技能镜像 `pilot/rust-pilot-tools:0.4`（预装 `opencode 1.19.5`），`/srv/pilot/venv` 锁定运行 `Harbor 0.25.0`（运行脚本已解除对 `SkillEvaluator` 的代码依赖），宿主机 `uid=1000`（`pilot`）对齐容器内 `USER pilot`。
- 跨宿主机文件同步、运行前预检、评测运行、版本冻结、留出集最终验收与审阅包导出优先通过统一 CLI `python scripts/harness.py <subcommand>` 执行（内置无 BOM 二进制传输与 LF 换行归一化，避免 PowerShell 管道引入 UTF-8 BOM）。
- DeepSeek API 凭据保存在 `RustPilot` 内部 `/root/.pilot-secrets/deepseek.env`（权限 `600`，不入库、不进镜像、不输出密钥值）。
