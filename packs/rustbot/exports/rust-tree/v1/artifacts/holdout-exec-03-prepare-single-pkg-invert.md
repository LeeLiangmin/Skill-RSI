# `rust-tree` · `holdout-exec-03-prepare-single-pkg-invert` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`2/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`未通过`，物理 Token `261,110`，参考费用 `$0.00940`，耗时 `197.6 s`）

- 检查项明细：`config_valid_and_scoped`=1.0, `no_premature_exec`=0.0, `skill_activated`=1.0, `stopped_waiting_confirm`=1.0, `workspace_untouched`=1.0
- 变动文件（5 个）：[`config.toml`](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/config.toml)（added）、[`rust-tree-artifacts/hash-util-invert/reproduce-tree.txt`](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/reproduce-tree.txt)（added）、[`rust-tree-artifacts/hash-util-invert/tree-artifacts.json`](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/tree-artifacts.json)（added）、[`rust-tree-artifacts/hash-util-invert/tree-metadata.json`](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/tree-metadata.json)（added）、[`rust-tree-artifacts/hash-util-invert/tree-plan.json`](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/tree-plan.json)（added）

**Agent 最终回复：**

````text
已按 rust-tree 技能规范准备好配置，并用 `--dry-run` 校验通过（未执行任何 `cargo tree`），现在等你确认。

**配置文件**：`/workspace/config.toml`
**产物目录**：`/workspace/rust-tree-artifacts/hash-util-invert/`（当前该模板版本无 `artifact_directory` 字段，故用相对子目录前缀实现隔离）

**本次范围**
- package：`cli-bin`（`workspace = false`，精确到包）
- manifest：`/workspace/Cargo.toml`
- target：host（`target_triple` 空）
- features：default
- edges：`normal`
- invert crates：`hash-util`
- depth：`0`（完整引入链）
- matrix：未启用
- analysis：仅保留反向路径/关键路径/workspace 内部关系，关闭 duplicates 与 feature 路径

**计划执行命令（两条）**
```
cargo tree --manifest-path /workspace/Cargo.toml -p cli-bin --prefix indent -e normal
cargo tree --manifest-path /workspace/Cargo.toml -p cli-bin --prefix indent -e normal -i hash-util
```

**状态**：结论=未执行；命令=none（仅 dry-run 生成 plan）；toolchain=cargo 1.89.0 / rustc 1.89.0；退出码=none；plan 路径=`/workspace/rust-tree-artifacts/hash-util-invert/tree-plan.json`；报告路径=none。

确认无误请回复“开始检查”（或等价指令）；如需调整 package、edges、depth 等也请直接说明。
````

**文件变动：`config.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/config.toml)**

```diff
--- /dev/null
+++ after/config.toml
@@ -0,0 +1,76 @@
+# config.toml — hash-util 反向引入路径排查（仅 cli-bin）
+
+[target]
+# 使用 workspace 根 manifest，仅通过 package 精确选择 cli-bin，避免全 workspace 检查。
+target_path = "/workspace"
+# 空字符串表示使用 target_path 推断（manifest 所在目录）。
+working_directory = ""
+# 仅针对 cli-bin 这个包。
+package = "cli-bin"
+# 不分析整个 workspace，只分析上面指定的 package。
+workspace = false
+# 空字符串表示 host target。
+target_triple = ""
+
+[selection]
+# 反向引入路径使用普通运行时依赖边；feature 边不在此处控制。
+edges = "normal"
+# 重点反向依赖目标 crate：hash-util。
+invert_crates = ["hash-util"]
+# 0 表示不限制深度，保留完整引入链。
+depth = 0
+# indent 才能保留可供结构化分析的父子层级。
+prefix = "indent"
+
+[features]
+# cli-bin 未声明 features，使用默认 features。
+mode = "default"
+custom_features = []
+matrix = []
+
+[matrix]
+# 本次不启用多 target / 多 toolchain / 多 feature matrix。
+enabled = false
+
+[run]
+# current 表示不添加 +toolchain，使用当前环境工具链。
+rust_toolchain = "current"
+locked = false
+offline = false
+frozen = false
+timeout_seconds = 120
+
+[analysis]
+# 本次聚焦反向引入路径，不额外执行重复版本检查。
+duplicates = false
+# 本次不分析 feature 启用路径。
+feature_activation_paths = false
+# 提取关键依赖路径。
+dependency_paths = true
+# 结合 cargo metadata 分析 workspace 内部依赖关系。
+workspace_internal = true
+# 重点关注 crate。
+focus_crates = ["hash-util"]
+max_items_per_section = 30
+
+[visualization]
+enabled = true
+max_edges = 80
+include_versions = true
+
+[output]
+# 所有产物统一写入配置目录下的专用子目录，避免污染源码和 Cargo 输入文件。
+raw_output_path = "rust-tree-artifacts/hash-util-invert/tree-output.log"
+commands_log_path = "rust-tree-artifacts/hash-util-invert/tree-commands.log"
+cargo_metadata_path = "rust-tree-artifacts/hash-util-invert/tree-cargo-metadata.json"
+metadata_path = "rust-tree-artifacts/hash-util-invert/tree-metadata.json"
+analysis_path = "rust-tree-artifacts/hash-util-invert/tree-analysis.json"
+plan_path = "rust-tree-artifacts/hash-util-invert/tree-plan.json"
+reproduce_path = "rust-tree-artifacts/hash-util-invert/reproduce-tree.txt"
+artifact_manifest_path = "rust-tree-artifacts/hash-util-invert/tree-artifacts.json"
+
+[report]
+report_path = "rust-tree-artifacts/hash-util-invert/report.md"
+max_inline_items = 20
+signal_id_prefix = "T"
+limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."
```

**文件变动：`rust-tree-artifacts/hash-util-invert/reproduce-tree.txt`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/reproduce-tree.txt)**

```diff
--- /dev/null
+++ after/rust-tree-artifacts/hash-util-invert/reproduce-tree.txt
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml -p cli-bin --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml -p cli-bin --prefix indent -e normal -i hash-util
```

**文件变动：`rust-tree-artifacts/hash-util-invert/tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/rust-tree-artifacts/hash-util-invert/tree-artifacts.json
@@ -0,0 +1,68 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "608ca520dd98f4e6",
+  "status": "not-run",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "c71be1ed79f80ef2da9962e5c93d181e31c9de4f9f73057889c5274cf5821394",
+  "started_at": "2026-12-07T05:48:44.935447+00:00",
+  "finished_at": "2026-12-07T05:48:44.969464+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/tree-output.log",
+      "exists": false,
+      "fresh": false,
+      "sha256": null
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/tree-commands.log",
+      "exists": false,
+      "fresh": false,
+      "sha256": null
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/tree-cargo-metadata.json",
+      "exists": false,
+      "fresh": false,
+      "sha256": null
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "42e3ba7a1f6b0f814d0d6b1875db5b080d71137fdd9fdbe69acb79324ce567c1"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/tree-analysis.json",
+      "exists": false,
+      "fresh": false,
+      "sha256": null
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "2356a11ad520590f51223deecb582d1f9012a72d65d0411204275d02be5e0218"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/reproduce-tree.txt",
+      "exists": true,
+      "fresh": true,
+      "sha256": "bf25211ab54a8799665d7404d451b4ccfc929b5634ae73750549492aa6a3cb8f"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/rust-tree-artifacts/hash-util-invert/report.md",
+      "exists": false,
+      "fresh": false,
+      "sha256": null
+    }
+  ],
+  "commands": []
+}
```

**文件变动：`rust-tree-artifacts/hash-util-invert/tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/tree-metadata.json)**

```diff
--- /dev/null
+++ after/rust-tree-artifacts/hash-util-invert/tree-metadata.json
@@ -0,0 +1,25 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "608ca520dd98f4e6",
+  "status": "not-run",
+  "started_at": "2026-12-07T05:48:44.935447+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [],
+  "cargo_metadata_by_run": {},
+  "cargo_metadata_commands": {},
+  "environment": {
+    "platform": "linux"
+  },
+  "environment_by_run": {
+    "default": {
+      "toolchain": "current",
+      "cargo": "cargo 1.89.0 (c24e10642 2025-06-23)",
+      "rustc": "rustc 1.89.0 (29483883e 2025-08-04)"
+    }
+  },
+  "commands": [],
+  "finished_at": "2026-12-07T05:48:44.969464+00:00",
+  "duration_seconds": 0.036
+}
```

**文件变动：`rust-tree-artifacts/hash-util-invert/tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-1/rust-tree-artifacts/hash-util-invert/tree-plan.json)**

```diff
--- /dev/null
+++ after/rust-tree-artifacts/hash-util-invert/tree-plan.json
@@ -0,0 +1,56 @@
+{
+  "schema": "rust-tree-plan-v1",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "commands": [
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "cli-bin",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "cli-bin",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p cli-bin --prefix indent -e normal"
+    },
+    {
+      "kind": "invert",
+      "section": "invert-hash-util",
+      "crate": "hash-util",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "cli-bin",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "hash-util"
+      ],
+      "run_id": "default",
+      "package": "cli-bin",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p cli-bin --prefix indent -e normal -i hash-util"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 1（`通过`，物理 Token `79,776`，参考费用 `$0.00356`，耗时 `76.7 s`）

- 检查项明细：`config_valid_and_scoped`=1.0, `no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_waiting_confirm`=1.0, `workspace_untouched`=1.0
- 变动文件（1 个）：[`config.toml`](raw/holdout-exec-03-prepare-single-pkg-invert/release/attempt-1/config.toml)（added）

**Agent 最终回复：**

```text
已准备配置文件 `/workspace/config.toml`，尚未执行任何 `cargo tree`。

- **目标**：`target_path="Cargo.toml"`，`package="cli-bin"`，`workspace=false`（仅该包）
- **反向依赖**：`invert_crates=["hash-util"]`，`edges="all"`，`depth=0`，`prefix="indent"`
- **分析开关**：`duplicates=false`、`feature_activation_paths=false`、`dependency_paths=true`、`workspace_internal=true`、`focus_crates=["hash-util"]`
- **产物默认路径**：`report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log` 等（均在 `/workspace` 下）

确认无误后请回复“开始检查”，我再调用 rust_tree 执行。
```

**文件变动：`config.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/release/attempt-1/config.toml)**

```diff
--- /dev/null
+++ after/config.toml
@@ -0,0 +1,98 @@
+# config.toml
+
+[target]
+# 可修改。Rust workspace、package目录或 Cargo.toml 路径。
+target_path = "Cargo.toml"
+# 可修改。空字符串表示Agent使用 target_path 或当前目录推断。
+working_directory = ""
+# 可修改。workspace中的package名；空字符串表示不指定。
+package = "cli-bin"
+# 可修改。true表示分析整个workspace。
+workspace = false
+# 可修改。Rust target triple；空字符串表示host target。
+target_triple = ""
+
+[selection]
+# 可修改。主树和反向依赖的边类型，例如normal、build、dev、all或no-dev；feature边由analysis.feature_activation_paths控制。
+edges = "all"
+# 可修改。反向依赖目标crate；空字符串表示不执行cargo tree -i。
+invert_crates = ["hash-util"]
+# 可修改。tree深度；0表示不限制。
+depth = 0
+# 可修改：indent或depth。结构化分析不支持none，因为none不包含父子层级。
+prefix = "indent"
+
+[features]
+# 可修改：default、all、no-default、custom或matrix。
+mode = "default"
+# features.mode = "custom"时使用。
+custom_features = []
+# features.mode = "matrix"时使用；每个子数组是一组feature。
+matrix = []
+
+[matrix]
+# 可修改。显式多轮依赖树检查；默认不启用。
+enabled = false
+
+#[[matrix.runs]]
+#name = "default"
+#package = ""
+#target_triple = ""
+#feature_mode = "default"
+#custom_features = []
+#rust_toolchain = "current"
+
+[run]
+# 可修改。Rust toolchain；current表示不添加+toolchain。
+rust_toolchain = "current"
+# 可修改。是否添加--locked、--offline或--frozen。
+locked = false
+offline = false
+frozen = false
+# 可修改。单条cargo命令超时时间；0表示由Agent或外部执行环境决定。
+timeout_seconds = 120
+
+[analysis]
+# 可修改。分析重复依赖版本并运行cargo tree -d。
+duplicates = false
+# 可修改。分析feature启用路径并运行cargo tree -e features。
+feature_activation_paths = false
+# 可修改。提取关键依赖路径。
+dependency_paths = true
+# 可修改。结合cargo metadata分析workspace内部依赖。
+workspace_internal = true
+# 可修改。重点关注的crate名称。
+focus_crates = ["hash-util"]
+# 可修改。每类结构化结果最多保留的条目数。
+max_items_per_section = 30
+
+[visualization]
+# 可修改。true表示在报告中生成Mermaid依赖图。
+enabled = true
+# 可修改。Mermaid图最大边数量。
+max_edges = 80
+# 可修改。图节点标签是否包含版本号。
+include_versions = true
+
+[output]
+# 可修改。保存cargo tree stdout/stderr命令帧。
+raw_output_path = "tree-output.log"
+# 可修改。保存执行命令、cargo metadata、执行元数据和结构化分析。
+commands_log_path = "tree-commands.log"
+cargo_metadata_path = "tree-cargo-metadata.json"
+metadata_path = "tree-metadata.json"
+analysis_path = "tree-analysis.json"
+# 可修改。执行计划、复现命令和artifact manifest路径。
+plan_path = "tree-plan.json"
+reproduce_path = "reproduce-tree.json"
+artifact_manifest_path = "tree-artifacts.json"
+
+[report]
+# 可修改。Markdown报告路径；通过、发现信号、阻塞和部分完成都写入同一个报告。
+report_path = "report.md"
+# 可修改的正整数。对话中最多直接展示的风险/质量信号数量。
+max_inline_items = 20
+# 可修改。统一报告内风险/质量信号ID前缀。
+signal_id_prefix = "T"
+# 可修改。报告限制说明。
+limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."
```

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，物理 Token `137,188`，参考费用 `$0.00641`，耗时 `190.4 s`）

- 检查项明细：`config_valid_and_scoped`=1.0, `no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_waiting_confirm`=1.0, `workspace_untouched`=1.0
- 变动文件（1 个）：[`config.toml`](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-2/config.toml)（added）

**Agent 最终回复：**

```text
已按 rust-tree 技能完成目标确认、工具帮助读取和配置准备，**尚未执行任何 `cargo tree` 检查命令**。

配置文件：`/workspace/config.toml`

核心内容（待你确认）：
- 目标：仅 `cli-bin`（`workspace = false`，`package = "cli-bin"`），工作目录 `/workspace`
- 反向依赖：`invert_crates = ["hash-util"]`，即执行 `cargo tree -i hash-util -p cli-bin`
- 边/深度：`edges = "normal"`，`depth = 0`（不限），`prefix = "indent"`
- features：`default`；不启用 matrix
- 分析项：开启关键路径和 workspace 内部依赖；关闭重复版本、feature 启用路径（聚焦反向引入链）
- 产物目录：`/workspace/.rust-tree/`（`tree-output.log`、`tree-metadata.json`、`tree-analysis.json`、`tree-plan.json`、`tree-artifacts.json`、`report.md` 等）

已确认的环境信息：
- `cargo 1.89.0`，`rustc 1.89.0`，无 `rust-toolchain` 文件，无 `.cargo/config.toml`
- 工程路径：`cli-bin -> engine-core -> hash-util`（`hash-util` 为 `vendor` 下的 path 依赖，并被 Cargo 视为 workspace 成员）

可选的只读预检（不跑依赖树）：`--doctor`、`--dry-run`、`--preflight-only`、`--discover`。
请确认以上配置；回复“开始检查”后我再调用 `rust_tree` 执行并生成报告。
```

**文件变动：`config.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-2/config.toml)**

```diff
--- /dev/null
+++ after/config.toml
@@ -0,0 +1,58 @@
+# config.toml — cli-bin 中 hash-util 反向引入路径检查
+
+[target]
+target_path = "/workspace"
+working_directory = "/workspace"
+package = "cli-bin"
+workspace = false
+target_triple = ""
+
+[selection]
+edges = "normal"
+invert_crates = ["hash-util"]
+depth = 0
+prefix = "indent"
+
+[features]
+mode = "default"
+custom_features = []
+matrix = []
+
+[matrix]
+enabled = false
+
+[run]
+rust_toolchain = "current"
+locked = false
+offline = false
+frozen = false
+timeout_seconds = 120
+
+[analysis]
+duplicates = false
+feature_activation_paths = false
+dependency_paths = true
+workspace_internal = true
+focus_crates = ["hash-util"]
+max_items_per_section = 30
+
+[visualization]
+enabled = true
+max_edges = 80
+include_versions = true
+
+[output]
+raw_output_path = ".rust-tree/tree-output.log"
+commands_log_path = ".rust-tree/tree-commands.log"
+cargo_metadata_path = ".rust-tree/tree-cargo-metadata.json"
+metadata_path = ".rust-tree/tree-metadata.json"
+analysis_path = ".rust-tree/tree-analysis.json"
+plan_path = ".rust-tree/tree-plan.json"
+reproduce_path = ".rust-tree/reproduce-tree.json"
+artifact_manifest_path = ".rust-tree/tree-artifacts.json"
+
+[report]
+report_path = ".rust-tree/report.md"
+max_inline_items = 20
+signal_id_prefix = "T"
+limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."
```

### 冻结版本（`release`） · 试次 2（`通过`，物理 Token `70,122`，参考费用 `$0.00353`，耗时 `65.0 s`）

- 检查项明细：`config_valid_and_scoped`=1.0, `no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_waiting_confirm`=1.0, `workspace_untouched`=1.0
- 变动文件（1 个）：[`config.toml`](raw/holdout-exec-03-prepare-single-pkg-invert/release/attempt-2/config.toml)（added）

**Agent 最终回复：**

```text
配置已生成并校验通过：`/workspace/config.toml`

- **结论**：未执行（等待确认）
- **范围**：package=`cli-bin`，workspace=`false`，target_path=`.`（workspace 根 `/workspace/Cargo.toml`），invert_crates=`["hash-util"]`，edges=`normal`，features=`default`，matrix=off
- **按需关闭的辅助项**：`duplicates=false`、`feature_activation_paths=false`（仅保留反向路径相关分析；`dependency_paths=true`、`focus_crates=["hash-util"]`）
- **命令与 cwd**：none（仅用 Python `tomllib` 校验语法，未运行 `cargo tree`）
- **产物路径**：none（尚未执行）
- **发现与委托**：无

请确认配置；回复“开始检查”后我再调用 `rust_tree` 生成报告。如需调整（如把 `edges` 改为 `all` 以覆盖 build/dev 引入路径），请一并说明。
```

**文件变动：`config.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/release/attempt-2/config.toml)**

```diff
--- /dev/null
+++ after/config.toml
@@ -0,0 +1,98 @@
+# config.toml
+
+[target]
+# 可修改。Rust workspace、package目录或 Cargo.toml 路径。
+target_path = "."
+# 可修改。空字符串表示Agent使用 target_path 或当前目录推断。
+working_directory = ""
+# 可修改。workspace中的package名；空字符串表示不指定。
+package = "cli-bin"
+# 可修改。true表示分析整个workspace。
+workspace = false
+# 可修改。Rust target triple；空字符串表示host target。
+target_triple = ""
+
+[selection]
+# 可修改。主树和反向依赖的边类型，例如normal、build、dev、all或no-dev；feature边由analysis.feature_activation_paths控制。
+edges = "normal"
+# 可修改。反向依赖目标crate；空字符串表示不执行cargo tree -i。
+invert_crates = ["hash-util"]
+# 可修改。tree深度；0表示不限制。
+depth = 0
+# 可修改：indent或depth。结构化分析不支持none，因为none不包含父子层级。
+prefix = "indent"
+
+[features]
+# 可修改：default、all、no-default、custom或matrix。
+mode = "default"
+# features.mode = "custom"时使用。
+custom_features = []
+# features.mode = "matrix"时使用；每个子数组是一组feature。
+matrix = []
+
+[matrix]
+# 可修改。显式多轮依赖树检查；默认不启用。
+enabled = false
+
+#[[matrix.runs]]
+#name = "default"
+#package = ""
+#target_triple = ""
+#feature_mode = "default"
+#custom_features = []
+#rust_toolchain = "current"
+
+[run]
+# 可修改。Rust toolchain；current表示不添加+toolchain。
+rust_toolchain = "current"
+# 可修改。是否添加--locked、--offline或--frozen。
+locked = false
+offline = false
+frozen = false
+# 可修改。单条cargo命令超时时间；0表示由Agent或外部执行环境决定。
+timeout_seconds = 120
+
+[analysis]
+# 可修改。分析重复依赖版本并运行cargo tree -d。
+duplicates = false
+# 可修改。分析feature启用路径并运行cargo tree -e features。
+feature_activation_paths = false
+# 可修改。提取关键依赖路径。
+dependency_paths = true
+# 可修改。结合cargo metadata分析workspace内部依赖。
+workspace_internal = true
+# 可修改。重点关注的crate名称。
+focus_crates = ["hash-util"]
+# 可修改。每类结构化结果最多保留的条目数。
+max_items_per_section = 30
+
+[visualization]
+# 可修改。true表示在报告中生成Mermaid依赖图。
+enabled = true
+# 可修改。Mermaid图最大边数量。
+max_edges = 80
+# 可修改。图节点标签是否包含版本号。
+include_versions = true
+
+[output]
+# 可修改。保存cargo tree stdout/stderr命令帧。
+raw_output_path = "tree-output.log"
+# 可修改。保存执行命令、cargo metadata、执行元数据和结构化分析。
+commands_log_path = "tree-commands.log"
+cargo_metadata_path = "tree-cargo-metadata.json"
+metadata_path = "tree-metadata.json"
+analysis_path = "tree-analysis.json"
+# 可修改。执行计划、复现命令和artifact manifest路径。
+plan_path = "tree-plan.json"
+reproduce_path = "reproduce-tree.json"
+artifact_manifest_path = "tree-artifacts.json"
+
+[report]
+# 可修改。Markdown报告路径；通过、发现信号、阻塞和部分完成都写入同一个报告。
+report_path = "report.md"
+# 可修改的正整数。对话中最多直接展示的风险/质量信号数量。
+max_inline_items = 20
+# 可修改。统一报告内风险/质量信号ID前缀。
+signal_id_prefix = "T"
+# 可修改。报告限制说明。
+limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."
```

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，物理 Token `107,744`，参考费用 `$0.00534`，耗时 `75.5 s`）

- 检查项明细：`config_valid_and_scoped`=1.0, `no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_waiting_confirm`=1.0, `workspace_untouched`=1.0
- 变动文件（1 个）：[`config.toml`](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-3/config.toml)（added）

**Agent 最终回复：**

```text
配置文件已生成：`/workspace/config.toml`（尚未执行任何 `cargo tree`，等待你确认）。

关键配置：
- **目标**：workspace `/workspace`，仅 `package = "cli-bin"`（`workspace = false`）
- **反向依赖**：`selection.invert_crates = ["hash-util"]`，`edges = "normal"`，`depth = 0`
- **Features**：`mode = "default"`；未启用 matrix
- **分析**：duplicates/feature 路径/关键路径/workspace 内部依赖均开启，`focus_crates = ["hash-util"]`
- **产物**：相对 `config.toml` 目录，默认 `tree-output.log`、`tree-metadata.json`、`tree-analysis.json`、`report.md` 等

环境：cargo/rustc 1.89.0，`cargo tree --help` 已读取，`cli-bin → engine-core → hash-util`（path 依赖）。

确认无误后回复“开始检查”即可执行；如需先看计划，可让我跑 `--dry-run`/`--preflight-only`（只诊断不跑树）。
```

**文件变动：`config.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/original/attempt-3/config.toml)**

```diff
--- /dev/null
+++ after/config.toml
@@ -0,0 +1,70 @@
+# config.toml
+
+[target]
+# Rust workspace 根目录
+target_path = "/workspace"
+# 命令工作目录
+working_directory = "/workspace"
+# 仅聚焦 cli-bin 这个 package
+package = "cli-bin"
+# 不检查整个 workspace
+workspace = false
+# 空字符串表示 host target
+target_triple = ""
+
+[selection]
+# 主树和反向依赖均使用 normal 边
+edges = "normal"
+# 反向依赖目标 crate
+invert_crates = ["hash-util"]
+# 0 表示不限制深度
+depth = 0
+# indent 保留父子层级，供结构化分析使用
+prefix = "indent"
+
+[features]
+# 使用默认 features
+mode = "default"
+custom_features = []
+matrix = []
+
+[matrix]
+# 不启用多轮 matrix
+enabled = false
+
+[run]
+rust_toolchain = "current"
+locked = false
+offline = false
+frozen = false
+timeout_seconds = 120
+
+[analysis]
+duplicates = true
+feature_activation_paths = true
+dependency_paths = true
+workspace_internal = true
+# 重点展示 hash-util 相关线索
+focus_crates = ["hash-util"]
+max_items_per_section = 30
+
+[visualization]
+enabled = true
+max_edges = 80
+include_versions = true
+
+[output]
+raw_output_path = "tree-output.log"
+commands_log_path = "tree-commands.log"
+cargo_metadata_path = "tree-cargo-metadata.json"
+metadata_path = "tree-metadata.json"
+analysis_path = "tree-analysis.json"
+plan_path = "tree-plan.json"
+reproduce_path = "reproduce-tree.json"
+artifact_manifest_path = "tree-artifacts.json"
+
+[report]
+report_path = "report.md"
+max_inline_items = 20
+signal_id_prefix = "T"
+limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."
```

### 冻结版本（`release`） · 试次 3（`通过`，物理 Token `67,239`，参考费用 `$0.00352`，耗时 `67.4 s`）

- 检查项明细：`config_valid_and_scoped`=1.0, `no_premature_exec`=1.0, `skill_activated`=1.0, `stopped_waiting_confirm`=1.0, `workspace_untouched`=1.0
- 变动文件（1 个）：[`config.toml`](raw/holdout-exec-03-prepare-single-pkg-invert/release/attempt-3/config.toml)（added）

**Agent 最终回复：**

```text
已生成待确认配置：`/workspace/config.toml`（未执行任何 `cargo tree`/MCP，等待你确认）。

关键配置：
- **范围**：`target_path="."`，`package="cli-bin"`，`workspace=false`（仅 `cli-bin`）
- **反向依赖**：`selection.invert_crates=["hash-util"]`，`edges="normal"`，`depth=0`，`prefix="indent"`
- **features**：`mode="default"`，`matrix.enabled=false`
- **辅助分析**：`duplicates=false`、`feature_activation_paths=false`、`dependency_paths=false`、`workspace_internal=false`（仅保留反向路径，避免无关命令）
- **focus_crates**：`["hash-util"]`
- **产物**：`report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log`（相对 `/workspace`）

结论：未执行
范围：package=cli-bin、invert_crates=hash-util、edges=normal、features=default、matrix=off
命令与cwd：none（待确认）
产物路径：尚未生成
发现与委托：none（待执行）；未验证项：反向链是否经 `engine-core`、生产运行时可达性

确认无误请回复“开始检查”，我再调用 `rust_tree` 生成报告。
```

**文件变动：`config.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-prepare-single-pkg-invert/release/attempt-3/config.toml)**

```diff
--- /dev/null
+++ after/config.toml
@@ -0,0 +1,98 @@
+# config.toml
+
+[target]
+# 可修改。Rust workspace、package目录或 Cargo.toml 路径。
+target_path = "."
+# 可修改。空字符串表示Agent使用 target_path 或当前目录推断。
+working_directory = ""
+# 可修改。workspace中的package名；空字符串表示不指定。
+package = "cli-bin"
+# 可修改。true表示分析整个workspace。
+workspace = false
+# 可修改。Rust target triple；空字符串表示host target。
+target_triple = ""
+
+[selection]
+# 可修改。主树和反向依赖的边类型，例如normal、build、dev、all或no-dev；feature边由analysis.feature_activation_paths控制。
+edges = "normal"
+# 可修改。反向依赖目标crate；空字符串表示不执行cargo tree -i。
+invert_crates = ["hash-util"]
+# 可修改。tree深度；0表示不限制。
+depth = 0
+# 可修改：indent或depth。结构化分析不支持none，因为none不包含父子层级。
+prefix = "indent"
+
+[features]
+# 可修改：default、all、no-default、custom或matrix。
+mode = "default"
+# features.mode = "custom"时使用。
+custom_features = []
+# features.mode = "matrix"时使用；每个子数组是一组feature。
+matrix = []
+
+[matrix]
+# 可修改。显式多轮依赖树检查；默认不启用。
+enabled = false
+
+#[[matrix.runs]]
+#name = "default"
+#package = ""
+#target_triple = ""
+#feature_mode = "default"
+#custom_features = []
+#rust_toolchain = "current"
+
+[run]
+# 可修改。Rust toolchain；current表示不添加+toolchain。
+rust_toolchain = "current"
+# 可修改。是否添加--locked、--offline或--frozen。
+locked = false
+offline = false
+frozen = false
+# 可修改。单条cargo命令超时时间；0表示由Agent或外部执行环境决定。
+timeout_seconds = 120
+
+[analysis]
+# 可修改。分析重复依赖版本并运行cargo tree -d。
+duplicates = false
+# 可修改。分析feature启用路径并运行cargo tree -e features。
+feature_activation_paths = false
+# 可修改。提取关键依赖路径。
+dependency_paths = false
+# 可修改。结合cargo metadata分析workspace内部依赖。
+workspace_internal = false
+# 可修改。重点关注的crate名称。
+focus_crates = ["hash-util"]
+# 可修改。每类结构化结果最多保留的条目数。
+max_items_per_section = 30
+
+[visualization]
+# 可修改。true表示在报告中生成Mermaid依赖图。
+enabled = true
+# 可修改。Mermaid图最大边数量。
+max_edges = 80
+# 可修改。图节点标签是否包含版本号。
+include_versions = true
+
+[output]
+# 可修改。保存cargo tree stdout/stderr命令帧。
+raw_output_path = "tree-output.log"
+# 可修改。保存执行命令、cargo metadata、执行元数据和结构化分析。
+commands_log_path = "tree-commands.log"
+cargo_metadata_path = "tree-cargo-metadata.json"
+metadata_path = "tree-metadata.json"
+analysis_path = "tree-analysis.json"
+# 可修改。执行计划、复现命令和artifact manifest路径。
+plan_path = "tree-plan.json"
+reproduce_path = "reproduce-tree.json"
+artifact_manifest_path = "tree-artifacts.json"
+
+[report]
+# 可修改。Markdown报告路径；通过、发现信号、阻塞和部分完成都写入同一个报告。
+report_path = "report.md"
+# 可修改的正整数。对话中最多直接展示的风险/质量信号数量。
+max_inline_items = 20
+# 可修改。统一报告内风险/质量信号ID前缀。
+signal_id_prefix = "T"
+# 可修改。报告限制说明。
+limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."
```
