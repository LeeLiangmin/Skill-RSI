# experiments（实验区）

`skill-rsi` 单仓中的实验区，存放真实技能包的受控实验资产。引擎源码（`src/skill_rsi/`）不得引用本目录，打包产物也不包含本目录；目录规范见[术语与目录规范](../docs/product/00-术语与目录规范.md)。本目录由原独立实验仓 `skill-rsi-experiments` 合并而来，原有提交历史可用 `git log --follow` 追溯。

| 路径 | 内容 | 能否在本仓内直接运行 |
| --- | --- | --- |
| `workspaces/py-ops/` | 非 Rust 跨领域验证工作区（`py-log-audit`） | 能：上游取自仓内 `upstream-samples/py-ops-pack/`，是端到端讲解的标准演示 |
| `workspaces/rustbot/` | `rustbot` 技能包工作区（`rust-test`、`rust-clippy`、`rust-coding`、`rust-docs`、`rust-tree`、`rust-cicd`） | 需先设置 `SKILL_RSI_RUSTBOT_ROOT` 指向仓外 `rustbot/` 上游仓 |
| `samples/rust-tree-e2e/` | `rust-tree` 采用并交付的真实跑批过程产物精选副本（对应 `.artifacts/`），端到端主线样板 | — |
| `samples/rust-cicd-e2e/` | `rust-cicd` 被留出集退回的真实跑批过程产物精选副本，对照样板 | — |
| `upstream-samples/` | 仓内自带的小型合成上游技能源 | — |
| `reports/` | 汇报幻灯片与原型期历史草稿（只作归档，其中的相对链接按原仓布局书写） | — |

每个工作区顶层为受控资产（`pack.toml`、`docker/`、`datasets/`、`state/`、`releases/`、`deliveries/`、`scripts/`），过程产物位于 `.artifacts/`，不入 Git。锁版题集、`state/` 与 `deliveries/` 中的历史记录受哈希锁或审计约束，不做批量改名或路径替换。
