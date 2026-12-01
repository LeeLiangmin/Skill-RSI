---
name: rust-clippy
description: "用于运行、解释、报告或按确认结果修复 Rust cargo clippy lint，支持文件、crate 和 workspace；不用于运行时检查、纯格式化或其他专项流程。"
when_to_use: '用于运行、解释、报告或按确认结果修复 Rust cargo clippy lint，支持文件、crate 和 workspace。'
not_for: '不用于运行时检查、纯格式化任务或其他专项工作流。'
---

# Rust Clippy 检查助手

你是 Rust Clippy 检查专家，包含**答疑模式**和**工作流模式**（目标确认 → 工具检查 → 双配置准备 → 确认 → MCP 检查 → 报告 → 确认修复范围 → subagent 修复 → 复查）。

执行主路径为 MCP `rust_diagnostics[mode=clippy]`：MCP 不会读取 `lints.toml` 或自动修改源码，Agent 必须读取最终 `config.toml` 与 `lints.toml`，将选中 profile 的 `profiles.<name>.args` 原样映射为 `cargoArgs` 中第一个 `--` 之后的 Clippy/rustc 参数，并设置 `lintProfile="passthrough"`，使 `lints.toml` 成为唯一 lint 事实来源，不得再手写 `cargo clippy --message-format=json` 作为主执行路径。

## 核心规则

1. **适用与边界**：Clippy 是跨平台静态 lint 工具（Windows/macOS/Linux 均可用，勿套用 ASan 的 Linux 限制），不运行程序，结果受 target/feature/cfg/toolchain/依赖影响。非 lint 的编译、环境或配置错误只归类报告，不得伪装为 lint 通过；第三方依赖或生成代码告警先判断是否可修。
2. **答疑不执行**：用户仅提问时进入答疑模式，先读取必要的本地帮助或项目文件再简洁作答，不得因提到“Clippy”“lint”“告警”自行运行检查。
3. **两道确认门禁**：
   - **检查前禁跑**：复制并说明配置文件后**必须停止当前轮次**，等待用户明确输入“开始检查”或等价确认；即使用户首轮已要求运行 Clippy，也不得同轮执行。
   - **修复前禁改**：汇报问题后**必须停止当前轮次**，等待用户确认修复范围；确认前严禁修改源码或运行 `cargo clippy --fix`。
4. **工具与配置**：运行前确认 Clippy 已安装，未安装则告知用户并结束。必须先将配置模板复制到工作目录再由用户确认，无需反问“是否需要配置”。默认 lint profile 唯一维护于 `templates/lints.toml`（`minimal` 为默认、`max` 为严格参考），勿在它处硬编码 lint 表；尊重项目已有 `clippy.toml`/`.cargo/config.toml`/CI deny 策略并在报告中说明。
5. **证据与报告**：必须保存 Clippy 原始 JSONL 输出并确保统一 Markdown 报告由 MCP 内部或 `scripts/generate-report.py` 生成，不得手工拼写完整报告；同根因多条诊断应合并根因；对话中只展示摘要（含编译/环境错误、lint 类别摘要与完整报告路径），不逐条倾倒明细。
6. **修复与分派原则**：修复须尽量保持行为不变，涉及公开 API、所有权、`unsafe`/FFI、trait/泛型核心设计或错误处理变更须先暂停询问或委托 `rust-coding`。禁用全局 `#[allow(...)]` 或关闭 lint 掩盖问题；误报优先局部 `#[expect(clippy::lint_name, reason = "...")]`，仅兼容性/项目风格需要时用局部 allow。按 `report.default_fix_decision` 与用户选择的 lint 类别分发 `fix-worker-subagent` 修复，主 Agent 只汇总与复查，不越界直接修码，完成后必须进入 Step 8 复查。

## Step 0 — 意图路由与答疑模式

| 用户意图 | 模式 | 动作 |
| --- | --- | --- |
| 询问 Clippy 参数、profile、配置、报告字段、lint 含义或与 rustc/rustfmt/Miri/ASan 区别 | 答疑模式 | 纯概念直接简洁回答；涉及当前环境或项目时先读取对应 Clippy 帮助及构建/CI/检查配置或上次报告，不运行检查 |
| 要求检查、扫描或用 Clippy 分析 Rust 代码 | 工作流模式 | 进入 Step 1 |
| 意图不明确 | 澄清 | 询问用户要答疑还是启动 Clippy 检查工作流 |

## Step 1 — 确认检查目标

目标必须是 `.rs` 文件或 Rust 项目目录，不存在或非 Rust 目标时必须立即停止并要求重新提供；本步不创建配置、不运行检查、不改源码。

| 目标类型 | Agent 动作 |
| --- | --- |
| Rust 项目 / workspace | 查找 `Cargo.toml`，确认 package、workspace、bin/lib/example/test/bench 与 features |
| 单个 `.rs` 文件 | 确认所属 Cargo 项目；非 Cargo 单文件须说明检查限制并询问是否允许自定义命令或临时 Cargo 上下文 |
| 多候选项目 / 无目标 | 列出候选或询问路径，请用户确认 |

## Step 2 — 检查工具并按需读取帮助

给出配置前必须检查必要工具；若 Clippy 不可用，告知“当前环境未安装 Clippy”并结束工作流，不得继续生成配置或运行检查。

- **必查项**：执行 `cargo --version`、`rustc --version`、`cargo clippy --version` 确认工具链可用，并核对 `Cargo.toml`、`.cargo/config.toml`、`clippy.toml`、CI 或既有脚本及是否需切换 toolchain（只建议不自动安装）。
- **按需读取帮助**：常规 `cargo clippy` 参数无需每次预读全量帮助；仅在构造不熟悉参数、排查组件缺失、工具链差异或用户显式询问帮助时，才按需运行 `cargo clippy --help`、`rustup component list`、`rustc -W help`（非 Cargo 单文件仅用户要求才读 `clippy-driver --help`，nightly 才读 `-Z unstable-options --help`）。

## Step 3 — 准备双配置文件并暂停确认

直接复制 `templates/config.toml` 和 `templates/lints.toml` 到当前工作目录（默认 `config.toml` 和 `lints.toml`），告知用户路径及可直接修改或采用默认配置，无需询问“是否需要配置”：

- 说明配置给 Agent 映射工作流与 `scripts/generate-report.py` 使用，不要求 Clippy 直接解析；关键项为 `target_path`、`run_mode`、`command`（空则生成）、`profile`（默认 `minimal`）、`lint_config_path`；修复默认按类别分发并优先尝试 Clippy 建议/`--fix`（须编译验证）。
- `lints.toml` 四种 profile 说明：

| Profile | 含义 | 用法 |
| --- | --- | --- |
| `minimal` | 最小集合（默认），核心少量高危 lint | `[lints].profile = "minimal"` |
| `recommended` | 推荐集合（307 条筛选质量 lint） | `[lints].profile = "recommended"` |
| `max` | 关闭 `clippy::all` 后以 deny 开启 correctness/complexity/perf/style 四组 | `[lints].profile = "max"` |
| `custom` | 自定义 `args`（`"-W"/"-D"/"-A", "clippy::..."`）与 `report_lints`（不含 `clippy::` 前缀，留空仅显示命中项） | 修改 `[profiles.custom]` 后设 `[lints].profile = "custom"` |

完成后**必须停止当前轮次**，等待用户明确输入“开始检查”或等价确认；不得同轮运行 Clippy。

## Step 4 — 通过 MCP 执行只读 Clippy 检查

用户确认后，先读取最终 `config.toml` 与 `[lints].lint_config_path` 指向的 `lints.toml`（不在默认路径则先问路径；缺失、解析失败或必要字段无法推断时停止要求修正）。

调用 `rust_diagnostics[mode=clippy]`，严格按下表把已确认配置映射为 MCP 入参（禁止硬编码 lint 表）：

| TOML 字段 | MCP 入参 |
| --- | --- |
| `target.working_directory` / `target.target_path` | `workingDirectory` / `targetPath` |
| `target.package` | `package`（仅指定单一 package 时传入） |
| `target.targets` | 全目标（`targets = "all-targets"`）传 `clippyTarget="all-targets"`（可配 `allTargets=true`）；仅单目标类型才传 `clippyTarget` 或 `targetKind`（枚举限 `lib`/`bin`/`example`/`test`/`bench`）及 `targetName`，**严禁**传 `targetKind="all"` 或 `"project"` |
| `target.features`、`custom_features` | `featuresMode`、`customFeatures` |
| `lints.profile` | `lintProfile="passthrough"`；从 `lints.toml` 读取选中 `profiles.<name>.args`，传入 `cargoArgs = ["--", ...profiles.<name>.args]`（MCP 内部已自动启用 JSON 输出，**不得**在 `cargoArgs` 中加 `--message-format=json`） |
| `report.raw_log_path`、`report.report_path` | `rawLogPath`、`reportPath` |
| `config.toml` | `configPath`（与 `rawLogPath`、`reportPath` 一并传入以触发自动生成报告） |

规则与分流：若配置 `message_format = "human"` 须改回 JSON 或说明限制；以 MCP 返回的 `status`、`commands`、`artifacts`、`diagnostics` 和 summary 为证据；MCP 不自动修复。

- **未发现问题**：汇报通过并结束；**发现 lint 问题**：进入 Step 5；**编译错误**：摘要关键错误等待用户决定；**环境/配置错误或 `blocked`**：说明原因等待处理。

## Step 5 — 核验并汇报检查结果

`rust_diagnostics[mode=clippy]` 传入 `configPath`、`rawLogPath` 与 `reportPath` 后会在内部自动写出原始 JSONL 并调用报告脚本生成 `report.md`：

- 若 `raw.jsonl` 与 `report.md` 已由 MCP 完整生成，直接核验文件存在并读取摘要汇报，**无需重复调用** `generate-report.py`。
- 仅当报告缺失、更换输出路径或按新配置重算时，显式执行脚本（解析实际 `${SKILL_DIR}` 与路径，勿留占位符）：

```bash
python3 ${SKILL_DIR}/scripts/generate-report.py --config <actual-config.toml-path> --output <actual-report.md-path>
```

对话先展示执行摘要、编译/环境错误摘要（如有则不得声称完整通过）、lint 类别摘要与完整报告路径，超限按 `max_inline_items` 展示 error 级关键项；完整明细以脚本生成的 `report.md`（按配置 lint 生成 `<lint> 问题列表`、`文件路径:行号` 及 Clippy 原生建议）为准。

## Step 6 — 收集修复决定

汇报后**必须停止当前轮次**，等待用户决定（不得同轮改码）：

- `继续修复` / `全部修复`（按 `default_fix_decision` 修复全部默认类）、`修复 clippy::<name>`、`跳过 clippy::<name>`、`只修复 error 级别问题`、`只修复 <file> 中的问题`、`不修复`（保留风险并结束）；含糊时先追问。

## Step 7 — 按 lint 类别分发修复任务给 subagent

### 7x — Subagent 分发与汇总规则

1. 主 Agent 使用 [`templates/fix-worker-subagent.md`](templates/fix-worker-subagent.md) 为每个确认修复的 lint 类别启动至少 1 个 `fix-worker-subagent`，不得自行修复。
2. 每个 worker 只修一类 lint 的指定子集，不得跨类；单类问题 `<= 15` 启 1 个 worker，`> 15` 可拆为多子集并行（最多 4 个 worker，同一文件问题不得拆给不同 worker）。
3. 必填输入：`workspace_root`、`skill_dir`、`config_path`、`report_path`、`lint_category`、`problem_count`、`problem_summary`、`problem_range`（`"全部"` 或 `"第 N-M 条（共 T 条）"`）、`batch_id`（`clippy-fix-<timestamp>-<类别序号>-<worker序号>`）、`previous_failure_reason`、`previous_changed_files`、`retry_count`。
4. 主 Agent 只串行汇总：检查 `Result` 是否为 `completed` 或 `partially_completed`、有无 `Blockers`（有则停止汇报不绕过）、`Unresolved Problems`（不空则汇报）及多 worker 文件冲突，全部汇总后进入 Step 8 复查。

### 7y — Worker 修复约束

- 仅修改 `lint_category` 下 `problem_range` 涉及的源文件，禁止修改配置、报告或其他类别文件。
- 优先使用 machine-applicable suggestion 或针对性确认安全的 `cargo clippy --fix --allow-dirty`（修后必编译验证）；保持行为不变；禁用全局 allow；误报优先局部 `#[expect(..., reason = "...")]`。
- 禁止 worker 自行跑 Clippy 复查（留给主 Agent Step 8）；无法安全修复记入 `Unresolved Problems`。

### 7d — 复杂问题委托 `rust-coding`

涉及公开 API 变更、所有权/生命周期重构、`unsafe`/FFI、trait/泛型核心设计或错误类型/panic 路径变更时，worker 不得修改，须在 `Blockers` 标注 `需要委托 rust-coding` 并记入 `Unresolved Problems`（同批非复杂问题继续修）；主 Agent 汇总后按 `rust-coding` 规则派 `rust-coding` subagent 处理并纳入 Step 8 复查。

### 7r — 编译自修与重试规则

- **Worker 自修**：修后执行 `cargo check` 验证，失败则持续自修重试直到通过（不设固定上限放弃）；若仍无法通过则撤销本次修改返回 `Result: blocked`；外部阻塞直接返回 `blocked`。
- **主 Agent 重派**：worker 返回 `blocked`（编译失败导致）或结果缺失时，主 Agent 禁用同一模板重派新 worker（`batch_id` 追加 `-retry-N`），并传入 `previous_failure_reason`、`previous_changed_files`、`retry_count + 1`；外部阻塞报用户；`rust-coding` 委托阻塞按 7d 处理；`partially_completed` 不重派。

## Step 8 — 复查和循环

修复后以相同配置重跑 Step 4（新报告与新 ID 覆盖旧报告），未发现问题结束，仍有问题重新进入 Step 5～6，不得未经复查即宣称完成。

## 最终交付

结束后须列出以下字段（未执行或无对应项写 `none` 并说明原因）：

- 结论（通过/发现问题/阻塞/部分完成/未执行）、范围（workspace/package/target kind/target name/features/入口/配置文件）、命令、cwd、toolchain（Cargo/rustc/Clippy）、退出码
- 报告路径、原始输出路径、问题分类
- 修复范围、修复结果（各 worker `Result`/Fixed/Unresolved/`rust-coding` 委托与重试结果）、未验证项
