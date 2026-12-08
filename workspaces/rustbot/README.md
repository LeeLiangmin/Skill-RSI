# rustbot

`rustbot` 的 engineer-pack 与 expert-pack，共 19 个 Rust 工程技能。上游位于仓外且只读，经路径变量 `SKILL_RSI_RUSTBOT_ROOT` 定位（环境变量优先，其次宿主配置 `[paths]` 表）。评测镜像为 `pilot/rust-pilot-tools:0.4`，由 `docker/Dockerfile` 构建。

## 内容

| 路径 | 内容 | 说明 |
| --- | --- | --- |
| `datasets/` | `rust-tree`、`rust-cicd`、`rust-docs` 的题集 | 前两个已锁版，`rust-docs` 未锁版 |
| `generators/` | 上面三套题集的出题脚本 | 见 [generators/README.md](generators/README.md) |
| `deliverables/releases/` | 6 个技能的冻结版本 | `rust-test`、`rust-clippy`、`rust-coding`、`rust-docs`、`rust-tree`、`rust-cicd` |
| `deliverables/deliveries/` | `rust-tree` `v1` 的交付补丁包 | — |
| `deliverables/state/` | 上述 6 个技能的审计记录 | — |
| `samples/rust-tree-e2e/` | `rust-tree` 采用并交付的一轮跑批 | 讲解见[端到端实例：rust-tree](../../docs/guide/端到端实例-rust-tree.md) |
| `samples/rust-cicd-e2e/` | `rust-cicd` 被留出集退回的一轮跑批 | 讲解见[端到端对照：rust-cicd](../../docs/guide/端到端对照-rust-cicd.md) |

各技能的锁版、裁决与交付状态见[试点总览](../README.md#试点总览)。

## 推进计划

三批共 19 个技能：
- 第一批：直接复用 `pilot/rust-pilot-tools:0.4`，共 9 个。除试点总览中的 6 个外，还有 `rust-metric`、`rust-expand`、`rust-supply-chain` 待推进。
- 第二批：需要覆盖率、基准或体积类 Cargo 子命令，共 5 个：`rust-cover-boost`、`rust-coverage`、`rust-bench`、`rust-artifact-size`、`rust-performance`。
- 第三批：需要 nightly 工具链或系统动态检测库，共 5 个：`rust-panic-scan`、`rust-miri`、`rust-sanitizer`、`rust-valgrind`、`rust-fuzz`。

## 耗时基准

实测环境为 WSL 2，12 核 / 7.7 GiB 内存，`opencode 1.19.5` + `deepseek-compat/deepseek-flash`：
- 执行评测共享基座镜像：首次冷构建约 57 s，同内容跨任务复用 0～1 s；8 题单次执行（4 并发）约 266 s。
- 触发评测流式早停：单版本 30 次（8 并发）约 434 s，单次均价 $0.00059。
- 完整留出集 `tool accept`：108 次配对容器试验，单命令无人值守约 37～40 min。
