# experiments（实验区）

`skill-rsi` 单仓中的实验区，存放真实技能包的受控实验资产。引擎源码（`src/skill_rsi/`）不得引用本目录，打包产物也不包含本目录；目录规范见[术语与目录规范](../docs/product/00-术语与目录规范.md)。本目录由原独立实验仓 `skill-rsi-experiments` 合并而来，原有提交历史可用 `git log --follow` 追溯。

| 路径 | 内容 | 能否在本仓内直接运行 |
| --- | --- | --- |
| `workspaces/py-ops/` | 非 Rust 跨领域验证工作区（`py-log-audit`） | 能：上游取自仓内 `upstream-samples/py-ops-pack/`，是端到端讲解的标准演示 |
| `workspaces/rustbot/` | `rustbot` 技能包工作区（`rust-test`、`rust-clippy`、`rust-coding`、`rust-docs`、`rust-tree`、`rust-cicd`） | 需先设置 `SKILL_RSI_RUSTBOT_ROOT` 指向仓外 `rustbot/` 上游仓 |
| `samples/rust-tree-e2e/` | `rust-tree` 采用并交付的真实跑批过程产物精选副本（对应 `.artifacts/`），端到端主线样板 | — |
| `samples/rust-cicd-e2e/` | `rust-cicd` 被留出集退回的真实跑批过程产物精选副本，对照样板 | — |
| `upstream-samples/` | 仓内自带的小型合成上游技能源 | — |
| `reports/` | 汇报幻灯片与原型期历史草稿（只作归档，见 [`reports/README.md`](reports/README.md)） | — |
| `tools/` | 实验区辅助脚本：`pilot_overview.py` 重新生成下方试点总览表 | — |

每个工作区顶层为受控资产（`pack.toml`、`docker/`、`datasets/`、`state/`、`releases/`、`deliveries/`、`scripts/`），过程产物位于 `.artifacts/`，不入 Git；各类产物的路径规则见[术语与目录规范](../docs/product/00-术语与目录规范.md#全清单)。锁版题集、`state/` 与 `deliveries/` 中的历史记录受哈希锁或审计约束，不做批量改名或路径替换。

## 试点总览

下表由 `python experiments/tools/pilot_overview.py` 从各工作区的 `state/`、`datasets/`、`releases/`、`deliveries/` 生成，请勿手改。`rustbot` 首批 4 个技能（`rust-test`、`rust-clippy`、`rust-coding`、`rust-docs`）是在锁版机制上线前按首批口径试点的，因此没有锁版记录；其中只有 `rust-docs` 的题集保留在工作区内。

<!-- pilot-overview:start -->
| 工作区 | 技能 | 题集 | 定稿 | 人工裁决 | 交付 | 样板 |
| --- | --- | --- | --- | --- | --- | --- |
| `py-ops` | `py-log-audit` | 已锁版 | — | — | — | — |
| `rustbot` | `rust-cicd` | 已锁版 | v1 | reject（v1） | — | [`samples/rust-cicd-e2e/`](samples/rust-cicd-e2e/) |
| `rustbot` | `rust-clippy` | — | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-coding` | — | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-docs` | 有题集未锁 | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-test` | — | v1 | adopt（v1） | — | — |
| `rustbot` | `rust-tree` | 已锁版 | v1 | adopt（v1） | v1 | [`samples/rust-tree-e2e/`](samples/rust-tree-e2e/) |
<!-- pilot-overview:end -->

各技能的过程说明：
- `rust-tree`：手动改写两轮后采用并交付，是端到端主线样板，见[端到端样板与产物说明](../docs/guide/端到端样板与产物说明.md)。
- `rust-cicd`：dev 指标达标，但在留出集被拦下并退回，是对照样板，见[端到端讲解手册](../docs/guide/端到端讲解手册.md)第五节。
- `py-log-audit`：已锁版；`iterate` 跑出的 `v1-rc1` 在 dev 复核时被 `dev-gate` 退回，见讲解手册第四节。

### `rustbot` 推进计划与耗时基准

三批共 19 个技能：
- **第一批**：直接复用 `pilot/rust-pilot-tools:0.4`，共 9 个。除上表 6 个外，还有 `rust-metric`、`rust-expand`、`rust-supply-chain` 待推进。
- **第二批**：需要覆盖率、基准或体积类 Cargo 子命令，共 5 个：`rust-cover-boost`、`rust-coverage`、`rust-bench`、`rust-artifact-size`、`rust-performance`。
- **第三批**：需要 nightly 工具链或系统动态检测库，共 5 个：`rust-panic-scan`、`rust-miri`、`rust-sanitizer`、`rust-valgrind`、`rust-fuzz`。

实测耗时基准（WSL 2，12 核 / 7.7 GiB 内存，`opencode 1.19.5` + `deepseek-compat/deepseek-flash`）：
- **执行评测共享基座镜像**：首次冷构建约 57 s，同内容跨任务复用 0～1 s；8 题单次执行（4 并发）约 266 s。
- **触发评测流式早停**：单版本 30 次（8 并发）约 434 s，单次均价 $0.00059。
- **完整留出集 `accept`**：108 次配对容器试验，单命令无人值守约 37～40 min。
