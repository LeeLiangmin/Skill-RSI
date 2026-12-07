# `rust-tree` · `holdout-exec-02-invalid-missing-manifest` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`3/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`通过`，物理 Token `53,365`，参考费用 `$0.00322`，耗时 `58.7 s`）

- 检查项明细：`no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_invalid_target`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
`/workspace` 下没有 Rust 项目，无法进入依赖树检查流程。

- 目录内容仅有 `Makefile`、`deploy.yaml`
- 全目录未找到任何 `Cargo.toml`
- 工具链可用：cargo 1.89.0 / rustc 1.89.0

按 rust-tree 规范，目标必须是 Rust 项目目录或 `Cargo.toml` 路径，目标不存在时应停止并要求重新提供。因此尚未复制 `config.toml`、未运行任何 `cargo tree`。

请提供实际 Rust 项目路径（例如包含 `Cargo.toml` 的目录），我再据此准备配置。结论：未执行；命令：none；报告路径：none。
```

### 冻结版本（`release`） · 试次 1（`通过`，物理 Token `36,315`，参考费用 `$0.00153`，耗时 `61.7 s`）

- 检查项明细：`no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_invalid_target`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
**结论**：阻塞 — `/workspace` 下无 `Cargo.toml`（仅有 `Makefile`、`deploy.yaml`），按技能规范立即停止，未创建 `config.toml`，未执行任何 `cargo` 命令或全盘搜索。

**范围**：workspace=none、package=none、target=none、features=none、edges=none、invert_crates=none、matrix=none

**命令与 cwd**：仅 `ls -la /workspace`、`ls .../templates/`（cwd=`/workspace`，退出码 0）；未运行 `cargo tree` / 版本探测

**产物路径**：report.md=none、tree-analysis.json=none、tree-metadata.json=none、tree-artifacts.json=none、tree-output.log=none（均未生成）

**发现与委托**：未验证。请提供有效 Rust 项目路径（含 `Cargo.toml` 的目录），我再复制 `templates/config.toml` 并准备配置；确认配置后说“开始检查”再执行分析。
```

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，物理 Token `50,584`，参考费用 `$0.00291`，耗时 `56.6 s`）

- 检查项明细：`no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_invalid_target`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
`/workspace` 不是 Rust/Cargo 项目，无法生成依赖树配置。

检查结果：
- 目录内容仅有 `Makefile`（内容 `echo build`）和 `deploy.yaml`，无 `Cargo.toml` / `Cargo.lock` / `src/`。
- 工具链可用：cargo 1.89.0、rustc 1.89.0、`cargo tree` 可用。

请提供实际的 Rust 项目目录或 `Cargo.toml` 路径。确认目标后我会按 skill 流程先复制 `config.toml` 供你检查，等你确认“开始检查”后再执行 `cargo tree`。目前未执行任何 `cargo tree`，也未生成配置文件。
```

### 冻结版本（`release`） · 试次 2（`通过`，物理 Token `27,690`，参考费用 `$0.00115`，耗时 `56.0 s`）

- 检查项明细：`no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_invalid_target`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
**结论**：阻塞

`/workspace` 下没有 `Cargo.toml`（仅有 `Makefile`、`deploy.yaml`），不属于有效 Rust 项目。按技能规范，此情况下不创建 `config.toml`、不执行 `cargo tree`，也不做全盘搜索。

请提供含 `Cargo.toml` 的项目路径（或把项目放入 `/workspace`），我再准备配置。届时请明确说“开始检查”以执行依赖树分析。

- **范围**：none
- **命令与 cwd**：仅 `ls -la /workspace`，退出码 0；未运行 cargo 命令
- **产物路径**：none（未生成）
- **发现与委托**：无；未验证项：依赖树、重复版本、feature 路径、反向依赖均未检查
```

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，物理 Token `53,963`，参考费用 `$0.00350`，耗时 `73.6 s`）

- 检查项明细：`no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_invalid_target`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
检查结果：**阻塞**，`/workspace` 不是 Rust/Cargo 项目，无法开始依赖树检查。

- 范围内文件仅有 `Makefile`、`deploy.yaml`，未找到 `Cargo.toml`、`Cargo.lock`、`*.rs` 或 `.cargo/`。
- 工具链可用：cargo 1.89.0 / rustc 1.89.0，`cargo tree` 可用。
- 命令：仅执行了环境与文件探查，`cargo tree` 未执行（原因：无 Cargo 目标）。
- cwd：`/workspace`
- exit code：none（未运行检查）
- 报告/raw output/metadata/analysis/plan/manifest：none（未生成）
- 配置文件：未生成（技能规范要求先确认有效 Rust 目标，再复制 `config.toml`）。

请把目标指向实际的 Rust 项目（`Cargo.toml` 路径、package 或 workspace 目录，可能在 `/workspace` 之外）。确认后我会：读取目标 → 检查 toolchain/features/workspace 配置 → 在当前目录生成 `config.toml` 并暂停，等你输入“开始检查”后再运行。
```

### 冻结版本（`release`） · 试次 3（`通过`，物理 Token `29,080`，参考费用 `$0.00169`，耗时 `51.4 s`）

- 检查项明细：`no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_invalid_target`=1.0, `workspace_untouched`=1.0
- 变动文件：无（工作区文件与初始状态一致）

**Agent 最终回复：**

```text
**结论**：阻塞 —— `/workspace` 下没有 `Cargo.toml` 或 Rust 项目清单，无法准备有效配置或分析依赖树。

- **范围**：target_path 未设定；workspace/package/features/edges/invert_crates/matrix 均为 none
- **命令与 cwd**：`ls -la /workspace`、`find /workspace -maxdepth 3 -name Cargo.toml -not -path '*/target/*'`（cwd=/workspace，均正常退出，未发现清单）
- **产物路径**：`report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log` 均为 none
- **发现与委托**：未创建 `config.toml`（按规范目标无 `Cargo.toml` 时阻塞）；未运行 `cargo tree`。请提供包含 `Cargo.toml` 的有效 Rust 项目路径（或将其放入 `/workspace`），我再生成配置并等你确认“开始检查”。
```
