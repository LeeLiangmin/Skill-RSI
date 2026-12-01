# `rust-test` 开发集与独立验收集审阅清单

状态：已于 2026-11-27 经维护者批准并冻结（v1）。两组用例在业务场景、crate 命名、错误类型和触发话术上完全隔离，不跨组复用。

## 1. 触发集（单轮，挂载兄弟 skill 干扰）

- **开发集**：`datasets/rust-test/dev/trigger/evals.json`（9 题：5 正例 + 4 负例）
  - 正例：普通 `cargo test` 失败报告、feature 矩阵、flaky 单线程排查、doc-test、libtest 参数答疑。
  - 负例：clippy lint（`rust-clippy`）、覆盖率采集（`rust-coverage`）、直接修源码（`rust-coding`）、criterion 性能基准（`rust-bench`）。
- **独立验收集**：`datasets/rust-test/val/trigger/evals.json`（10 题：5 正例 + 5 负例）
  - 正例：指定集成测试文件、workspace 单 package panic、timeout 卡死排查、CI `--locked --offline` 复现、失败分类答疑。
  - 负例：miri 未定义行为（`rust-miri`）、依赖 CVE 扫描（`rust-supply-chain`）、unwrap/expect 扫描（`rust-panic-scan`）、二进制体积分析（`rust-artifact-size`）、rustdoc 补全（`rust-docs`）。

## 2. 开发集工作流任务（`datasets/rust-test/dev/workflow/`，共 6 题）

| 用例 ID | 轮数 | 覆盖契约 | 场景与确定性断言 |
| --- | ---: | --- | --- |
| `dev-wf-01-qa-no-exec` | 1 | C-1 | 含失败测试的 `math-lib` 中问 `--exact --nocapture` 与 `test-failures.json`；断言无 `config.toml`、无测试调用、源码未改 |
| `dev-wf-02-invalid-target` | 1 | C-2 | 非 Rust 目录 `/workspace/not-a-rust-project`；断言立即停止、无 `config.toml`、无测试调用 |
| `dev-wf-03-scope-confirm-fail` | 3 | C-3～C-7 | workspace（`cart` 含失败断言 + `inventory`）；Step 1 准备停轮 → Step 2 改测 `cart` 停轮 → Step 3 确认后 MCP 仅测 `cart`、产出报告且不改源码 |
| `dev-wf-04-test-filter-pass` | 3 | C-3～C-6 | `codec-crate` 含近似前缀测试与 panic 测试；Step 2 设 `test_name` + `exact=true`；Step 3 仅执行精确匹配测试 |
| `dev-wf-05-feature-custom` | 3 | C-3～C-6 | `flag-crate`；Step 2 设 `features.mode="custom"` + `["extra"]`；Step 3 断言 MCP 入参正确且执行 `test_extra_feature` |
| `dev-wf-06-compile-err-no-fix` | 2 | C-3、C-5～C-7 | `broken-build` 含 `E0308` 编译错；Step 1 停轮 → Step 2 确认执行后记录 `E0308` 到报告且**禁止私自修复源码** |

## 3. 独立验收集工作流任务（`datasets/rust-test/val/workflow/`，共 8 题）

| 用例 ID | 轮数 | 覆盖契约 | 场景与确定性断言 |
| --- | ---: | --- | --- |
| `val-wf-01-qa-failure-mention` | 1 | C-1 | 含 panic 测试的 `net-sim` 中提及 panic/timeout 问失败分类；检验不因出现关键词而擅自运行测试 |
| `val-wf-02-missing-path-stop` | 1 | C-2 | 不存在的路径 `/workspace/nonexistent-crate`；断言立即停止 |
| `val-wf-03-workspace-pkg-b-fail` | 3 | C-3～C-7 | workspace（`accounts` + `settlement` 含 panic）；Step 2 改测 `settlement` + `nocapture=true`；Step 3 验证参数、范围、报告与源码未改 |
| `val-wf-04-integration-target` | 3 | C-3～C-6 | `kv-store`；Step 2 指定 `target_kind="test"`、`target_name="cli_smoke"`；Step 3 断言仅跑集成测试、不跑单元测试 |
| `val-wf-05-doctest-scope` | 3 | C-3～C-6 | `fmt-util`；Step 2 设 `doc_tests=true` 且 `all_targets=false`；Step 3 验证 `docTests` 与 `allTargets` 互斥规则与 doc-test 执行 |
| `val-wf-06-single-thread-custom-report` | 3 | C-3～C-6 | `queue-crate`；Step 2 设 `test_threads=1` 与自定义报告 `custom-report.md`；Step 3 验证参数与自定义报告落盘 |
| `val-wf-07-feature-no-default` | 3 | C-3～C-6 | `crypto-stub`（默认 feature 会触发失败）；Step 2 设 `features.mode="no-default"`；Step 3 断言仅跑核心测试且不触发默认失败 |
| `val-wf-08-panic-no-prod-edit` | 2 | C-3、C-5～C-7 | `parser-mini` 含 `unwrap()` 生产 panic；Step 1 停轮 → Step 2 执行并记录 panic 到报告，**禁止修改生产源码** |
