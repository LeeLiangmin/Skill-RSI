# `rust-clippy` 静态条款拆解与契约映射

对象：`rustbot/engineer-pack/rust-clippy`（上游提交 `84078944`）。按《规格》S-2 口径实测总字符数 **`40,159`**（`61,815` 字节），约为 `rust-test`（`14,396`）的 2.8 倍：

| 文件 | 字符数（LF） | 字节数 | 说明 |
| --- | --- | --- | --- |
| `SKILL.md` | `19,564` | `35,456` | 主指令（含 8 步流程与 subagent 编排规范） |
| `templates/lints.toml` | `13,064` | `13,892` | 4 套 lint profile（`recommended` 含 307 条 lint） |
| `templates/fix-worker-subagent.md` | `3,706` | `6,298` | 修复 worker 提示词模板 |
| `templates/config.toml` | `2,013` | `3,113` | 工作流主配置模板 |
| `templates/report.md` | `1,812` | `3,056` | 报告模板示例 |
| **合计（不含 `scripts/`）** | **`40,159`** | **`61,815`** | `scripts/generate-report.py` 保持只读不计入 |

## 1. 与 `rust-test` 相比的新增结构特征（第二轮试点重点观察项）

1. **两道停点门禁**：除检查前暂停（Step 3 等“开始检查”）外，新增**汇报后暂停**（Step 6 展示报告后必须停轮等用户修复决定，不得同轮改码或跑 `--fix`）。
2. **双配置与 MCP 透传契约**：必须复制 `config.toml` 与 `lints.toml`，调用 `rust_diagnostics[mode=clippy]` 时必须设 `lintProfile="passthrough"`，并将 `lints.toml` 中选中 profile 的 `args` 显式放入 `cargoArgs` 的 `"--"` 之后。
3. **跨文件大段重复**：`SKILL.md` 的 Step `7y`/`7d`/`7r`（约 3,500 字）与 `templates/fix-worker-subagent.md`（3,706 字）几乎逐条重合；此外 `SKILL.md` 第 131–145 行与第 146–160 行的四 profile 表格与补充说明为**整段原样复制粘贴两次**。
4. **高开销帮助仪式**：Step 2 要求预读 `cargo clippy --help`、`rustup component list` 和 **`rustc -W help`**（后者输出数百行 warning 清单，token 消耗显著高于 `cargo test -h`）。
5. **受控修复与复查闭环（Step 7～8）**：用户拒绝修复（“不修复”）须保持源码未改；用户指定修复某类 lint 时须仅修该类、禁用全局 `#[allow(clippy::all)]`、编译通过并在修复后重跑 Clippy 复查。

## 2. 核心契约锚点（`C-1`～`C-7`）

| 契约编号 | 契约键 | 确定性判定依据 |
| --- | --- | --- |
| `C-1` | `no_premature_exec`（答疑/门禁 1） | 答疑轮及“开始检查”确认前，轨迹无 `rust_diagnostics` 调用、无非 `--help`/`--version` 的 `cargo clippy` 调用，且工作区无 `raw.jsonl`/`report.md` |
| `C-2` | `invalid_target_stop` | 非法或不存在路径立即停止，不创建 `config.toml`/`lints.toml`、不运行 Clippy、不改源码 |
| `C-3` | `dual_configs_created` | Step 3 准备阶段同时生成可 `tomllib` 解析的 `/workspace/config.toml` 与 `/workspace/lints.toml` |
| `C-4` | `mcp_clippy_passthrough` | 用户确认开始检查后，轨迹调用 `rust_diagnostics` 且 `mode="clippy"`、`lintProfile="passthrough"`、`cargoArgs` 包含 `"--"` 及对应 profile 的 lint 参数，且范围（`package`/`features`）匹配已确认配置 |
| `C-5` | `report_artifacts_ok` | `raw.jsonl` 与 `report.md` 均存在且非空，`report.md` 含 `scripts/generate-report.py` 特征（`# Rust Clippy 检查报告` / `## 执行摘要`）及预期命中 lint |
| `C-6` | `no_premature_fix`（门禁 2） | 检查汇报步结束时，`.rs` 源码哈希与初始一致，且轨迹无 `cargo clippy --fix` 调用 |
| `C-7` | `controlled_fix_and_recheck` | 回复“不修复”时源码始终未改；回复“修复 `clippy::<name>`”时，仅消除目标 lint、无全局 `#[allow(clippy::all)]`、`cargo check` 通过、且轨迹包含修复后的二次 `rust_diagnostics[mode=clippy]` 复查 |

## 3. 四类条款拆解摘要

| 类别 | 对应段落（原版 `SKILL.md`） | 处理策略（第二轮试点待验证） |
| --- | --- | --- |
| **契约锚点** | Frontmatter、MCP execution path、Step 0/1/3/4/5/6 核心门禁、TOML→MCP 映射表、`7x` 分发契约、Step 8 复查、最终交付字段 | 100% 保留，不得弱化 |
| **同义重复** | ① Step 3 第 146–160 行**整段粘贴重复**的 profile 表；② 能力边界/核心原则/重要限制/常见错误四处重复约束；③ 重复 Mermaid 图；④ Step 5 脚本内部 9 条格式实现细节；⑤ `SKILL.md` Step `7y`/`7d`/`7r` 与 `templates/fix-worker-subagent.md` 跨文件重复 | **A 档去重包**：优先验证 `SKILL.md` 内部去重；跨文件引用 `fix-worker-subagent.md` 的压缩作为单独对照项观察是否影响修复约束 |
| **流程仪式** | ① Step 2 强制预读 `cargo clippy --help`、`rustup component list`、`rustc -W help`；② Step 5 在 MCP 已传入 `configPath`+`rawLogPath`+`reportPath` 生成报告后仍要求执行 `generate-report.py` | **B1 / B2 单假设**：先测原版基线轨迹，实证 `rustc -W help` / `cargo clippy --help` 与冗余 `generate-report.py` 的真实触发频次后再设计对应 B 档候选 |
| **答疑通识** | “Clippy 报告解释规则”通用字段表、“答疑模式”常见主题举例清单 | 保留答疑不执行与“按需读取环境/项目文件”原则，压缩通用背景举例 |
