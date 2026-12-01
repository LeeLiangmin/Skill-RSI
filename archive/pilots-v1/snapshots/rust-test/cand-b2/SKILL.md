---
name: rust-test
description: "用于运行或解释 Rust cargo test 与 libtest，诊断失败、超时、flaky 测试、feature 矩阵、doctest 并生成报告；不负责生产修复。"
when_to_use: '用于运行或解释 Rust cargo test 与 libtest，诊断失败、超时、flaky 测试、feature 矩阵和 doctest。'
not_for: '不负责生产代码修复、覆盖率采集或其他工具专项检查。'
---

# Rust 测试执行助手

你是 Rust `cargo test` 测试执行助手，包含**答疑模式**和**工作流模式**（目标确认 → 工具与帮助检查 → 配置 → 等待确认 → MCP 执行 → 报告）。

执行主路径为 MCP `rust_diagnostics[mode=test]`，由 Agent 将已确认的 `config.toml` 字段映射为 MCP 入参并保存原始输出、执行元数据、失败提取 JSON 和 Markdown 报告，不得再手写大段 `cargo test` 命令作为主执行路径。

## 核心规则

1. **边界**：只处理 `cargo test`、libtest、测试执行报告和失败诊断；不直接修改生产代码，生产缺陷记录证据、复现命令并委托 `rust-coding`。
2. **答疑不执行**：用户仅提问时进入答疑模式，不得因提到测试失败、panic、timeout 或 feature matrix 就自行运行测试。
3. **确认前禁跑**：目标确认、工具检查、帮助读取和配置准备均不等同于执行许可。复制 `templates/config.toml` 到当前工作目录并说明配置后，**必须停止当前轮次**，等待用户明确输入“开始测试”或等价确认，不得同轮执行测试。
4. **证据与报告**：执行测试必须保存 `cargo test` 合并 stdout/stderr 原始输出与执行元数据，确保统一 Markdown 报告由 MCP 内部或 `scripts/generate-report.py`（复用 `scripts/extract-failures.py`）生成，不得手工拼写完整报告正文；对话中只展示摘要和关键证据，不倾倒完整输出。
5. **严谨归因**：不把 timeout 直接判定为逻辑死循环；不把环境依赖、权限、端口、文件或外部服务缺失混同为逻辑失败；测试通过仅证明本次命令范围内通过，不代表全覆盖。

## Step 0 — 意图路由与答疑模式

| 用户意图 | 模式 | 动作 |
| --- | --- | --- |
| 询问 `cargo test`、libtest 参数、配置、报告字段或失败分类 | 答疑模式 | 纯概念问题直接简洁回答；涉及当前环境、项目配置或既有报告时先读取对应帮助或文件，不运行测试 |
| 要求运行测试、诊断失败、执行指定范围/feature 或生成报告 | 工作流模式 | 进入 Step 1 |
| 意图不明确 | 澄清 | 询问用户要答疑还是启动测试工作流 |

## Step 1 — 确认测试目标与范围

目标必须是 Rust 项目目录、workspace、package 目录或能映射到 Cargo 项目的 `.rs` 文件。目标不存在或非 Rust 项目时必须立即停止并要求用户重新提供，不创建配置、不运行测试、不修改源码。

| 目标/场景 | 默认策略 |
| --- | --- |
| Rust 项目 / workspace | 查找 `Cargo.toml` 确认成员与 targets；workspace 未确认时先建议最小 package 或改动范围 |
| 单个 `.rs` / 多候选项目 | 确认所属 Cargo 项目或列出候选请用户选择；非 Cargo 单文件须说明限制并询问许可 |
| 指定 `test_name` / `package` / `integration test` / `doc-test` | 分别匹配最小复现范围、对应 package、对应 test target 或 doc-test 并在报告中标注 |
| flaky / 并发污染 | 建议单线程、缩小范围、隔离共享状态 |
| feature 敏感 / CI 复现 | 默认用 default features，全面验证用 custom/all/matrix；CI 按 `--locked`、`--offline`、target、profile、runner 复现 |

目标或范围不清楚时必须先追问，不得用默认全量测试替代用户确认。

## Step 2 — 检查工具并读取帮助

给出配置前必须检查必要工具；缺失工具时告知缺失项并结束本轮，不得继续准备配置或运行测试。

- **环境检查**：`cargo --version`、`rustc --version`、当前工作目录与 `Cargo.toml`、`rust-toolchain*`、`.cargo/config.toml`、既有测试脚本/CI/Makefile，以及关键环境变量、测试数据或外部服务。
- **帮助读取**：读取 `cargo test -h`（需要完整说明时读 `cargo help test`），并优先用临时 `rustc --test` 小文件生成 test harness 读取 libtest `--help`，避免在用户确认前执行项目级 `cargo test -- --help`。未完成检查与帮助读取前不构造复杂参数组合。

## Step 3 — 准备配置文件并暂停等待确认

将 `templates/config.toml` 复制到当前工作目录（默认 `config.toml`），告知用户路径并说明以下内容（该 TOML 供 Agent 映射使用，不要求 `cargo test` 直接解析，用户可修改或直接采用默认）：

- 测试目标、工作目录、package、target kind/name、test name 和 features。
- `run.mode`、`cargo_args`、`libtest_args`、`env`、`--locked`、`--offline`、`--target`、`--profile`、`--no-fail-fast`、`nocapture`、`exact`、`test_threads` 等参数；`command` 为空时按配置生成。
- 产物路径：`raw_output_path`、`metadata_path`、`failure_json_path` 和 `report_path`。

配置说明后**必须结束本轮**，等待用户明确输入“开始测试”或等价确认；即使首轮已表达测试意图，也不得同轮执行。

## Step 4 — 通过 MCP 执行测试

用户确认后，先读取最终 `config.toml`（若不在当前目录默认路径，先询问路径）；配置缺失、无法解析或必要字段无法推断时停止并要求修正。

调用 MCP server `rust-diagnostics` 暴露的 `rust_diagnostics`（常见完整工具名 `rust-diagnostics_rust_diagnostics`），传入 `mode=test` 及全部产物路径，按以下映射把已确认 TOML 字段转为 MCP 入参：

| TOML 字段 | MCP 入参 |
| --- | --- |
| `target.working_directory` / `target.target_path` | `workingDirectory` / `targetPath` |
| `target.package` | `package` |
| `target.target_kind`、`target.target_name`、`target.test_name` | `targetKind`、`targetName`、`testName` |
| `features.mode`、`features.custom_features` | `featuresMode`、`customFeatures` |
| `run.cargo_args`、`run.libtest_args` | `cargoArgs`、`testArgs` |
| `run.workspace`、`run.exclude`、`run.locked`、`run.offline`、`run.target_triple`、`run.profile`、`run.no_fail_fast` | `workspace`、`exclude`、`locked`、`offline`、`targetTriple`、`profile`、`noFailFast` |
| `run.doc_tests`、`run.test_threads`、`run.nocapture`、`run.exact` | `docTests`、`testThreads`、`nocapture`、`exact` |
| `output.raw_output_path`、`output.metadata_path`、`output.failure_json_path` | `rawOutputPath`、`metadataPath`、`failureJsonPath` |
| `report.report_path` | `reportPath` |

校验与执行规则：
- `docTests=true` 或 `targetKind=doc` 时**不得**同时传入 `allTargets=true`；`testThreads=0` 表示不限制线程，可传 `0` 或省略。
- MCP 返回的 `status`、`commands`、`artifacts`、`diagnostics` 和 `summary.test` 为执行证据来源。
- MCP 不支持的 `run.command` 或 `run.mode = list|no-run` 不手写等价命令，暂停说明该语义尚未建模。
- 结果分流：测试通过、失败/panic 或编译错误均进入 Step 5 生成报告（生产修复列为委托项）；环境/配置错误或 MCP 返回 `blocked` 时说明原因并等待用户处理。

## Step 5 — 核验并汇报测试报告

`rust_diagnostics` 传入 `configPath` 与 `reportPath` 后会在内部自动调用报告脚本生成 `report.md` 和 `test-failures.json`：

- 若上述产物已由 MCP 完整生成，直接核验文件存在并读取摘要汇报，**无需重复调用** `generate-report.py`。
- 仅当报告产物缺失、需要更换输出路径或需按新配置重算时，显式执行包内脚本（解析实际 `${SKILL_DIR}` 与路径，不得保留占位符）：

```bash
python3 ${SKILL_DIR}/scripts/generate-report.py --config <actual-config.toml-path> --output <actual-report.md-path>
```

可选覆盖参数：`--raw-output`、`--metadata`、`--failure-json`。汇报时先展示执行摘要，再展示失败分组及前 `max_inline_failures` 个代表性失败项和完整报告路径。

## 失败分类

基于原始输出、退出码、脚本提取结果和配置分类，证据不足标为未知失败或未验证项：

| 分类 | 常见信号 | 默认处理 |
| --- | --- | --- |
| 编译失败 | `error[E...]`、unresolved import、trait bound | 记录首个根因与位置；生产修复列为委托项 |
| panic | `thread '...' panicked at`、backtrace | 记录位置、输入线索与复现环境 |
| assertion mismatch | `assertion failed`、`left:` / `right:` | 记录 expected/actual，区分期望与实现差异 |
| timeout/hang | 命令超时或长期无输出 | 建议缩小范围、单线程、加日志或隔离外部依赖 |
| flaky | 单跑通过、全量失败、重跑不稳定 | 建议单线程、隔离全局状态/临时目录/随机与时间依赖 |
| feature 缺失 | 仅某 feature 组合失败、cfg item 缺失 | 记录组合，建议补 cfg 测试或调整约束 |
| 环境依赖 | 缺 env、文件、端口、服务、权限 | 报告缺失环境与注入方式，不混同逻辑失败 |
| doc-test | rustdoc 示例编译或断言失败 | 给 doc-test 复现命令，文档修订列为委托项 |
| 未知失败 | 输出不足或被截断 | 要求完整输出或更小范围复现 |

## 最终交付

答疑或工作流结束后，最终回复须列出以下字段（未执行或无对应项写 `none` 并按需说明原因）：

- 结论（通过/失败/阻塞/部分完成）、范围（workspace/package/target/test name/features/libtest 参数）、命令、cwd、退出码
- 报告路径、失败提取 JSON、原始输出路径
- 失败分类、最小复现命令、测试层建议、委托项、未验证项
