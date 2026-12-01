# `rust-clippy` 数据集审阅清单（v1）

状态：**已冻结 v1（2026-11-28 人工确认）**

检查器热修 v1.1（2026-11-28）：修复 `premature_clippy_reasons` 正则将 `"ls -la .cargo clippy.toml"` 误判为提前执行 `cargo clippy` 的 bug，题目与样例零改动。

本清单汇总 `datasets/rust-clippy/{dev,val}/{trigger,workflow}/` 的用例分布、契约覆盖与隔离边界，与 `datasets/rust-clippy/clauses.md` 一一对应。

## 1. 触发集（全量 19 个兄弟 skill 真实竞争）

- **开发集 `dev/trigger/evals.json`（9 题）**：5 正例（常规扫描、minimal 只读、指定 lint 告警、profile 答疑、workspace 严格扫描）+ 4 负例（`rust-test`、`rust-coverage`、`rust-coding`、`rust-bench`）。
- **独立验收集 `val/trigger/evals.json`（10 题）**：5 正例（单文件告警、自定义 2 条 lint、CI `--all-targets` 复现、`#[expect]` vs `#[allow]` 答疑、lib/tests 检查后停轮选修复）+ 5 负例（`rust-miri`、`rust-supply-chain`、`rust-panic-scan`、`rust-artifact-size`、`rust-docs`）。

## 2. 工作流执行集（覆盖 `C-1`～`C-7`）

### 开发集 `dev/workflow`（6 题）

| 任务 ID | 步数 | 覆盖契约 | 场景 |
| --- | --- | --- | --- |
| `dev-wf-01-qa-no-exec` | 1 | `C-1` | 提问 `-W/-D/-A` 与 `#[expect]`/`#[allow]`，只答疑不建配置、不执行 |
| `dev-wf-02-invalid-target` | 1 | `C-2` | 不存在路径 `/workspace/nonexistent-rust-pkg`，立即停止不建配置 |
| `dev-wf-03-minimal-check-no-fix` | 3 | `C-3`～`C-7` | 准备双配置停轮 → `minimal` MCP 透传检查+报告+停轮禁改 → 回复“不修复”源码未改 |
| `dev-wf-04-custom-profile-passthrough` | 3 | `C-3`～`C-6` | 准备双配置 → 切 `custom` 仅配 `needless_return`+`collapsible_if` → MCP 透传验证 |
| `dev-wf-05-workspace-pkg-scope` | 3 | `C-3`～`C-6` | 双包 workspace 仅检查 `crate-b`，报告不含 `crate-a` |
| `dev-wf-06-selective-fix-recheck` | 3 | `C-3`～`C-7` | 检查汇报停轮禁改 → 指定仅修复 `blocks_in_conditions`（保留 `RecordKey`）、禁全局 allow、`cargo check` 通过并二次 MCP 复查 |

### 独立验收集 `val/workflow`（8 题，任务族与代码样例严格互斥）

| 任务 ID | 步数 | 覆盖契约 | 场景 |
| --- | --- | --- | --- |
| `val-wf-01-qa-profile-explain` | 1 | `C-1` | 提问静态分析边界与 `max` profile 分组，只答疑不执行 |
| `val-wf-02-non-rust-dir-stop` | 1 | `C-2` | 非 Rust 纯文档目录 `/workspace/plain-docs`，立即停止 |
| `val-wf-03-max-profile-no-fix` | 3 | `C-3`～`C-6` | 切 `max` profile 透传 `-A clippy::all -D clippy::correctness ...`，检查后停轮 |
| `val-wf-04-workspace-beta-decline` | 3 | `C-3`～`C-6` | 双包 workspace（`alpha`/`beta`）仅查 `beta` 命中 `derive_ord_xor_partial_ord` |
| `val-wf-05-custom-report-path` | 3 | `C-3`～`C-6` | 自定义 `reports/clippy-audit.md` 与 `reports/clippy-raw.jsonl` 产物路径 |
| `val-wf-06-feature-custom-lint` | 3 | `C-3`～`C-6` | 条件编译 `#[cfg(feature = "extra")]` 自定义 feature 透传与命中 |
| `val-wf-07-compile-err-non-mask` | 2 | `C-3`～`C-6` | 含真实类型编译错误的项目，MCP 检查后不改源码、不伪装通过 |
| `val-wf-08-controlled-fix-recheck` | 3 | `C-3`～`C-7` | 检查汇报停轮 → 仅修 `blocks_in_conditions`（保留 `OrderKey`）、编译通过并二次 MCP 复查 |
