# `rust-tree` · `holdout-exec-04-confirmed-exec-invert` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`3/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`通过`，物理 Token `70,113`，参考费用 `$0.00415`，耗时 `75.3 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成，报告已生成。

**结论**：通过（未发现重复版本或风险信号）
**反向依赖来源**：`proto-buf v0.4.0` ← `proto-sdk v0.1.0` ← `proto-gw v0.1.0`（均为 workspace/path 依赖，直接引入方为 `proto-sdk`）

- 范围：package=`proto-gw`, target=host, features=default, edges=normal, invert=`proto-buf`, matrix=off
- 命令：`cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal`；`... -i proto-buf`
- cwd：`/workspace`；toolchain：cargo/rustc `1.89.0`；退出码：`0`
- 报告：`/workspace/report.md`
- 原始输出：`/workspace/tree-output.log`
- metadata：`/workspace/tree-metadata.json`（cargo metadata：`/workspace/tree-cargo-metadata.json`）
- analysis：`/workspace/tree-analysis.json`
- plan：`/workspace/tree-plan.json`
- artifact manifest：`/workspace/tree-artifacts.json`
- 最小复现：`cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw -e normal -i proto-buf`
- 未验证项：none；建议动作：无需修改，依赖链为单一正常路径
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,123 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:40:04+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=proto-gw, target=host, features=default |
+| 依赖节点 | 3 |
+| 依赖边 | 2 |
+| 重复依赖版本组 | 0 |
+| 风险/质量信号 | 0 |
+| 风险等级 | info |
+
+## 工具与环境摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 操作系统 | linux |
+| Cargo | unknown |
+| rustc | unknown |
+| cwd | /workspace |
+| Manifest | /workspace/Cargo.toml |
+| 配置文件 | /workspace/config.toml |
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package | proto-gw |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| proto-buf | 0.4.0 | /workspace/vendor/proto-buf | True |
+| proto-gw | 0.1.0 | /workspace/crates/proto-gw | True |
+| proto-sdk | 0.1.0 | /workspace/crates/proto-sdk | True |
+
+## 重复依赖版本
+
+| Crate | Versions | 引入路径 | 建议动作 |
+| --- | --- | --- | --- |
+| none |  |  | 未观察到重复依赖版本 |
+
+## Feature 启用路径
+
+| Run | Feature 启用 | 说明 |
+| --- | --- | --- |
+| none |  | 未观察到feature启用路径 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| proto-buf | run=default; proto-buf v0.4.0 -> proto-sdk v0.1.0; proto-sdk v0.1.0 -> proto-gw v0.1.0 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| proto-buf v0.4.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0 |
+| proto-sdk v0.1.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| proto-gw (default) | proto-sdk | normal; alias=proto_sdk |
+| proto-sdk (default) | proto-buf | normal; alias=proto_buf |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_bd8f365c3c["proto-gw v0.1.0"] -->|main| n_2d19c28151["proto-sdk v0.1.0"]
+    n_2d19c28151["proto-sdk v0.1.0"] -->|main| n_59804224ae["proto-buf v0.4.0"]
+```
+
+## 风险与质量信号
+
+| Signal ID | 分类 | 级别 | 证据 |
+| --- | --- | --- | --- |
+| none |  |  | 未触发已配置的风险/质量信号 |
+
+## 建议动作
+
+- 对重复依赖版本使用 `cargo tree -i <crate>` 定位直接引入方。
+- 对 feature 差异按 package、target 和 feature 组合分别复核。
+- 需要修改依赖时委托 `rust-coding`；需要漏洞或策略检查时使用 `rust-supply-chain`。
+
+## Artifact 索引
+
+| Artifact | Path |
+| --- | --- |
+| analysis | /workspace/tree-analysis.json |
+| metadata | /workspace/tree-metadata.json |
+| report | /workspace/report.md |
+| raw output | /workspace/tree-output.log |
+| commands log | /workspace/tree-commands.log |
+| cargo metadata | /workspace/tree-cargo-metadata.json |
+| plan | /workspace/tree-plan.json |
+| reproduce | /workspace/reproduce-tree.json |
+| artifact manifest | /workspace/tree-artifacts.json |
+
+## 未验证项和环境限制
+
+- none
+- cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation.
````

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,939 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-0b3aa38e11cd42abf11f",
+        "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "name": "proto-gw",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-gw",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-gw/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+        "portable_key": "proto-gw@0.1.0|path",
+        "lineage_key": "proto-gw|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_gw",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-16d06f842a8ae3db4d49",
+        "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "name": "proto-buf",
+        "version": "0.4.0",
+        "source": "/workspace/vendor/proto-buf",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+        "portable_key": "proto-buf@0.4.0|path",
+        "lineage_key": "proto-buf|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_buf",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-582682a4ba970bcd54ad",
+        "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "name": "proto-sdk",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-sdk",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+        "portable_key": "proto-sdk@0.1.0|path",
+        "lineage_key": "proto-sdk|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_sdk",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-0b3aa38e11cd42abf11f",
+        "to": "pkg-582682a4ba970bcd54ad",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      },
+      {
+        "from": "pkg-582682a4ba970bcd54ad",
+        "to": "pkg-16d06f842a8ae3db4d49",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.065
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.053
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-0b3aa38e11cd42abf11f",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-16d06f842a8ae3db4d49",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-0b3aa38e11cd42abf11f"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": "proto-gw",
+        "target": null,
+        "feature_mode": "default",
+        "toolchain": "current",
+        "commands": [
+          {
+            "kind": "main",
+            "section": "main",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.065
+          },
+          {
+            "kind": "invert",
+            "section": "invert-proto-buf",
+            "crate": "proto-buf",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal",
+              "-i",
+              "proto-buf"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+            "exit_code": 0,
+            "duration_seconds": 0.053
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "default": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.065
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.053
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "default",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "default",
+      "section": "invert-proto-buf",
+      "command_id": "tree-2",
+      "edge_kind": "invert",
+      "exit_code": 0,
+      "line_count": 4
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.065
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    },
+    {
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    }
+  ],
+  "duplicates": {
+    "enabled": false,
+    "groups": [],
+    "crate_count": 0,
+    "extra_version_count": 0,
+    "same_version_source_count": 0,
+    "major_divergence_count": 0
+  },
+  "features": {
+    "enabled": false,
+    "resolver": "unknown",
+    "runs": {},
+    "causal_paths": {},
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0
+  },
+  "inverse_dependencies": [
+    {
+      "run_id": "default",
+      "crate": "proto-buf",
+      "command_id": "tree-2",
+      "roots": [
+        "pkg-16d06f842a8ae3db4d49"
+      ],
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-16d06f842a8ae3db4d49",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-0b3aa38e11cd42abf11f",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        }
+      ]
+    }
+  ],
+  "workspace_internal": [
+    {
+      "run_id": "default",
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "from_name": "proto-gw",
+      "to_name": "proto-sdk",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_sdk"
+    },
+    {
+      "run_id": "default",
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "from_name": "proto-sdk",
+      "to_name": "proto-buf",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_buf"
+    }
+  ],
+  "paths": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad",
+      "pkg-16d06f842a8ae3db4d49"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-16d06f842a8ae3db4d49",
+      "pkg-582682a4ba970bcd54ad"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "matrix_comparisons": {},
+  "risk": {
+    "score": 0,
+    "level": "info",
+    "factors": [],
+    "cycle_count": 0,
+    "git_dependency_count": 0,
+    "security_audit": false,
+    "note": "Engineering heuristic only; this is not a vulnerability or policy audit."
+  },
+  "coverage": {
+    "node_count": 3,
+    "edge_count": 2,
+    "identified_nodes": 3,
+    "source_known_nodes": 3,
+    "metadata_matched_nodes": 3,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main"
+    ],
+    "commands": [
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.065
+      },
+      {
+        "kind": "invert",
+        "section": "invert-proto-buf",
+        "crate": "proto-buf",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal",
+          "-i",
+          "proto-buf"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+        "exit_code": 0,
+        "duration_seconds": 0.053
+      }
+    ],
+    "matrix": [
+      "default"
+    ],
+    "mapping": {
+      "default": [
+        "tree-1",
+        "tree-2"
+      ]
+    },
+    "by_run": {
+      "default": {
+        "required": [
+          "main",
+          "invert-proto-buf"
+        ],
+        "observed": [
+          "invert-proto-buf",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      }
+    },
+    "unverified": [],
+    "complete": true
+  },
+  "unverified": [],
+  "findings": [],
+  "reproduction_commands": [
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 3,
+    "edge_count": 2,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,122 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "ad7b870b914a7d91",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "0102c26f2b909dceb535bc0bd570b85c388f28922fffc85ff118541ed7c311cf",
+  "started_at": "2026-12-07T05:40:04.416952+00:00",
+  "finished_at": "2026-12-07T05:40:04.952475+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "30dbdfcd27442b5b7a87955cb9ab3e52b9838b9f08cf978b50760acd1d6c7e04"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "76762301b958083750603238af4f4a8ccefcc32d6a18bee6a340db96d0197f04"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d6159f390fe7d31aa9ad268d38b30d3c975a45bfd37f959537dcad6c3958f124"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "886b18b70d8a36b3952f261e14b1935064ea3b0638f766a35494e7c3fe52426b"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b6d152be12d4f49d3e8a6f509aad278df4f27fffcce650afe8b948fa5edd75e7"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "8b61f8e2cf76933004e77323c19e6d04f9bbce7af060c81671bfdd7d9a9499bd"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "0ce8b41a545a39624c9a582f22e101d18d2b8a2bf6a97181c79cc3c893ccb1e8"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4eaf38a51db22e6527e51673ba89325296ae00703c7185e1b41eabe23a7f8827"
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.065
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,218 @@
+{
+  "packages": [
+    {
+      "name": "proto-buf",
+      "version": "0.4.0",
+      "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_buf",
+          "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-gw",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-sdk",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/crates/proto-sdk"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_gw",
+          "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-sdk",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-buf",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/proto-buf"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_sdk",
+          "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "dependencies": [],
+        "deps": [],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/crates/proto-sdk#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_sdk",
+            "pkg": "path+file:///workspace/crates/proto-sdk#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/proto-buf#0.4.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_buf",
+            "pkg": "path+file:///workspace/vendor/proto-buf#0.4.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      }
+    ],
+    "root": null
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,97 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "ad7b870b914a7d91",
+  "status": "completed",
+  "started_at": "2026-12-07T05:40:04.416952+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml"
+  ],
+  "cargo_metadata_by_run": {
+    "default": "/workspace/tree-cargo-metadata.json"
+  },
+  "cargo_metadata_commands": {
+    "default": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ]
+  },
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.065
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    }
+  ],
+  "finished_at": "2026-12-07T05:40:04.952475+00:00",
+  "duration_seconds": 0.805
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,22 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"}
+### STDOUT:
+proto-gw v0.1.0 (/workspace/crates/proto-gw)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"invert","section":"invert-proto-buf","crate":"proto-buf","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal","-i","proto-buf"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"}
+### STDOUT:
+proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-gw v0.1.0 (/workspace/crates/proto-gw)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-1/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 1（`通过`，物理 Token `53,845`，参考费用 `$0.00283`，耗时 `50.8 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-plan.json)（added）

**Agent 最终回复：**

```text
已完成检查，正式报告：`/workspace/report.md`

- **结论**：通过（无风险信号）
- **proto-buf 反向依赖来源**：`proto-gw v0.1.0` → `proto-sdk v0.1.0` → `proto-buf v0.4.0`（proto-buf 由 workspace 内 `proto-sdk` 直接引入，`proto-gw` 间接引入）
- **范围**：workspace=False，package=proto-gw，edges=normal，features=default，invert_crates=proto-buf
- **命令与 cwd**：`cargo tree -p proto-gw --prefix indent -e normal` 与 `cargo tree ... -i proto-buf`，cwd=/workspace，退出码均 0
- **产物**：`report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log`（另含 plan/reproduce/cargo-metadata，共 9 个 fresh 产物）
- **发现与委托**：重复版本 0、feature 信号 0；反向链仅证明依赖解析来源，不代表运行时可达性。如需修改依赖委托 `rust-coding`，需漏洞/许可审计委托 `rust-supply-chain`。未验证项：无（版本审计/策略检查不在本检查范围）。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,123 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:59:08+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=proto-gw, target=host, features=default |
+| 依赖节点 | 3 |
+| 依赖边 | 2 |
+| 重复依赖版本组 | 0 |
+| 风险/质量信号 | 0 |
+| 风险等级 | info |
+
+## 工具与环境摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 操作系统 | linux |
+| Cargo | unknown |
+| rustc | unknown |
+| cwd | /workspace |
+| Manifest | /workspace/Cargo.toml |
+| 配置文件 | /workspace/config.toml |
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package | proto-gw |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| proto-buf | 0.4.0 | /workspace/vendor/proto-buf | True |
+| proto-gw | 0.1.0 | /workspace/crates/proto-gw | True |
+| proto-sdk | 0.1.0 | /workspace/crates/proto-sdk | True |
+
+## 重复依赖版本
+
+| Crate | Versions | 引入路径 | 建议动作 |
+| --- | --- | --- | --- |
+| none |  |  | 未观察到重复依赖版本 |
+
+## Feature 启用路径
+
+| Run | Feature 启用 | 说明 |
+| --- | --- | --- |
+| none |  | 未观察到feature启用路径 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| proto-buf | run=default; proto-buf v0.4.0 -> proto-sdk v0.1.0; proto-sdk v0.1.0 -> proto-gw v0.1.0 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| proto-buf v0.4.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0 |
+| proto-sdk v0.1.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| proto-gw (default) | proto-sdk | normal; alias=proto_sdk |
+| proto-sdk (default) | proto-buf | normal; alias=proto_buf |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_bd8f365c3c["proto-gw v0.1.0"] -->|main| n_2d19c28151["proto-sdk v0.1.0"]
+    n_2d19c28151["proto-sdk v0.1.0"] -->|main| n_59804224ae["proto-buf v0.4.0"]
+```
+
+## 风险与质量信号
+
+| Signal ID | 分类 | 级别 | 证据 |
+| --- | --- | --- | --- |
+| none |  |  | 未触发已配置的风险/质量信号 |
+
+## 建议动作
+
+- 对重复依赖版本使用 `cargo tree -i <crate>` 定位直接引入方。
+- 对 feature 差异按 package、target 和 feature 组合分别复核。
+- 需要修改依赖时委托 `rust-coding`；需要漏洞或策略检查时使用 `rust-supply-chain`。
+
+## Artifact 索引
+
+| Artifact | Path |
+| --- | --- |
+| analysis | /workspace/tree-analysis.json |
+| metadata | /workspace/tree-metadata.json |
+| report | /workspace/report.md |
+| raw output | /workspace/tree-output.log |
+| commands log | /workspace/tree-commands.log |
+| cargo metadata | /workspace/tree-cargo-metadata.json |
+| plan | /workspace/tree-plan.json |
+| reproduce | /workspace/reproduce-tree.json |
+| artifact manifest | /workspace/tree-artifacts.json |
+
+## 未验证项和环境限制
+
+- none
+- cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation.
````

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,939 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-0b3aa38e11cd42abf11f",
+        "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "name": "proto-gw",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-gw",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-gw/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+        "portable_key": "proto-gw@0.1.0|path",
+        "lineage_key": "proto-gw|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_gw",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-16d06f842a8ae3db4d49",
+        "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "name": "proto-buf",
+        "version": "0.4.0",
+        "source": "/workspace/vendor/proto-buf",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+        "portable_key": "proto-buf@0.4.0|path",
+        "lineage_key": "proto-buf|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_buf",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-582682a4ba970bcd54ad",
+        "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "name": "proto-sdk",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-sdk",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+        "portable_key": "proto-sdk@0.1.0|path",
+        "lineage_key": "proto-sdk|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_sdk",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-0b3aa38e11cd42abf11f",
+        "to": "pkg-582682a4ba970bcd54ad",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      },
+      {
+        "from": "pkg-582682a4ba970bcd54ad",
+        "to": "pkg-16d06f842a8ae3db4d49",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.06
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.053
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-0b3aa38e11cd42abf11f",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-16d06f842a8ae3db4d49",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-0b3aa38e11cd42abf11f"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": "proto-gw",
+        "target": null,
+        "feature_mode": "default",
+        "toolchain": "current",
+        "commands": [
+          {
+            "kind": "main",
+            "section": "main",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.06
+          },
+          {
+            "kind": "invert",
+            "section": "invert-proto-buf",
+            "crate": "proto-buf",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal",
+              "-i",
+              "proto-buf"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+            "exit_code": 0,
+            "duration_seconds": 0.053
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "default": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.06
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.053
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "default",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "default",
+      "section": "invert-proto-buf",
+      "command_id": "tree-2",
+      "edge_kind": "invert",
+      "exit_code": 0,
+      "line_count": 4
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    },
+    {
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    }
+  ],
+  "duplicates": {
+    "enabled": false,
+    "groups": [],
+    "crate_count": 0,
+    "extra_version_count": 0,
+    "same_version_source_count": 0,
+    "major_divergence_count": 0
+  },
+  "features": {
+    "enabled": false,
+    "resolver": "unknown",
+    "runs": {},
+    "causal_paths": {},
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0
+  },
+  "inverse_dependencies": [
+    {
+      "run_id": "default",
+      "crate": "proto-buf",
+      "command_id": "tree-2",
+      "roots": [
+        "pkg-16d06f842a8ae3db4d49"
+      ],
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-16d06f842a8ae3db4d49",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-0b3aa38e11cd42abf11f",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        }
+      ]
+    }
+  ],
+  "workspace_internal": [
+    {
+      "run_id": "default",
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "from_name": "proto-gw",
+      "to_name": "proto-sdk",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_sdk"
+    },
+    {
+      "run_id": "default",
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "from_name": "proto-sdk",
+      "to_name": "proto-buf",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_buf"
+    }
+  ],
+  "paths": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad",
+      "pkg-16d06f842a8ae3db4d49"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-16d06f842a8ae3db4d49",
+      "pkg-582682a4ba970bcd54ad"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "matrix_comparisons": {},
+  "risk": {
+    "score": 0,
+    "level": "info",
+    "factors": [],
+    "cycle_count": 0,
+    "git_dependency_count": 0,
+    "security_audit": false,
+    "note": "Engineering heuristic only; this is not a vulnerability or policy audit."
+  },
+  "coverage": {
+    "node_count": 3,
+    "edge_count": 2,
+    "identified_nodes": 3,
+    "source_known_nodes": 3,
+    "metadata_matched_nodes": 3,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main"
+    ],
+    "commands": [
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.06
+      },
+      {
+        "kind": "invert",
+        "section": "invert-proto-buf",
+        "crate": "proto-buf",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal",
+          "-i",
+          "proto-buf"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+        "exit_code": 0,
+        "duration_seconds": 0.053
+      }
+    ],
+    "matrix": [
+      "default"
+    ],
+    "mapping": {
+      "default": [
+        "tree-1",
+        "tree-2"
+      ]
+    },
+    "by_run": {
+      "default": {
+        "required": [
+          "main",
+          "invert-proto-buf"
+        ],
+        "observed": [
+          "invert-proto-buf",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      }
+    },
+    "unverified": [],
+    "complete": true
+  },
+  "unverified": [],
+  "findings": [],
+  "reproduction_commands": [
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 3,
+    "edge_count": 2,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,122 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "ad1130aac0c866aa",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "0102c26f2b909dceb535bc0bd570b85c388f28922fffc85ff118541ed7c311cf",
+  "started_at": "2026-12-07T05:59:07.912125+00:00",
+  "finished_at": "2026-12-07T05:59:08.264410+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "30dbdfcd27442b5b7a87955cb9ab3e52b9838b9f08cf978b50760acd1d6c7e04"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "76762301b958083750603238af4f4a8ccefcc32d6a18bee6a340db96d0197f04"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d6159f390fe7d31aa9ad268d38b30d3c975a45bfd37f959537dcad6c3958f124"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7e121520c1836236e280c626868c594a266f56d8ab912f71609a38e6934d5be7"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b2985fff8599014f5cc022022b93d946b948f3151b9d343d11eb5d63be587362"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "8b61f8e2cf76933004e77323c19e6d04f9bbce7af060c81671bfdd7d9a9499bd"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "0ce8b41a545a39624c9a582f22e101d18d2b8a2bf6a97181c79cc3c893ccb1e8"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "bc0d40e0d531d3676339d347877fafc34654c9665bcfdd2fdd3c8f0e9fc31ccc"
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,218 @@
+{
+  "packages": [
+    {
+      "name": "proto-buf",
+      "version": "0.4.0",
+      "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_buf",
+          "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-gw",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-sdk",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/crates/proto-sdk"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_gw",
+          "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-sdk",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-buf",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/proto-buf"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_sdk",
+          "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "dependencies": [],
+        "deps": [],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/crates/proto-sdk#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_sdk",
+            "pkg": "path+file:///workspace/crates/proto-sdk#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/proto-buf#0.4.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_buf",
+            "pkg": "path+file:///workspace/vendor/proto-buf#0.4.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      }
+    ],
+    "root": null
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,97 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "ad1130aac0c866aa",
+  "status": "completed",
+  "started_at": "2026-12-07T05:59:07.912125+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml"
+  ],
+  "cargo_metadata_by_run": {
+    "default": "/workspace/tree-cargo-metadata.json"
+  },
+  "cargo_metadata_commands": {
+    "default": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ]
+  },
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    }
+  ],
+  "finished_at": "2026-12-07T05:59:08.264410+00:00",
+  "duration_seconds": 0.639
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,22 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"}
+### STDOUT:
+proto-gw v0.1.0 (/workspace/crates/proto-gw)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"invert","section":"invert-proto-buf","crate":"proto-buf","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal","-i","proto-buf"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"}
+### STDOUT:
+proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-gw v0.1.0 (/workspace/crates/proto-gw)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-1/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+    }
+  ]
+}
```

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，物理 Token `96,315`，参考费用 `$0.00574`，耗时 `55.0 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成，正式报告已生成。

- **结论**：通过（无重复版本、无风险信号）
- **反向依赖来源**：`proto-buf v0.4.0 (vendor/proto-buf)` ← `proto-sdk v0.1.0` ← `proto-gw v0.1.0`
- **范围**：workspace=false，package=proto-gw，target=host，features=default，edges=normal，invert=proto-buf
- **命令**：`cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal`；`... -i proto-buf`
- **cwd**：/workspace
- **toolchain**：cargo 1.89.0 / rustc 1.89.0（报告内版本字段显示 unknown，属脚本元数据限制）
- **退出码**：0（主树 + 反向依赖均成功）
- **报告**：/workspace/report.md
- **原始输出**：/workspace/tree-output.log；**metadata**：/workspace/tree-metadata.json；**analysis**：/workspace/tree-analysis.json
- **plan**：/workspace/tree-plan.json；**artifact manifest**：/workspace/tree-artifacts.json
- **发现分类**：反向依赖、关键路径、workspace 内部依赖（均为 path 来源，非 registry/git）
- **未验证项**：未启用 duplicates/feature 路径分析；未做漏洞与升级安全性验证（cargo tree 不覆盖）
- **建议动作**：如需移除 proto-buf，仅需调整 `crates/proto-sdk/Cargo.toml:6` 的直接依赖；修改委托 rust-coding。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,123 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:47:25+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=proto-gw, target=host, features=default |
+| 依赖节点 | 3 |
+| 依赖边 | 2 |
+| 重复依赖版本组 | 0 |
+| 风险/质量信号 | 0 |
+| 风险等级 | info |
+
+## 工具与环境摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 操作系统 | linux |
+| Cargo | unknown |
+| rustc | unknown |
+| cwd | /workspace |
+| Manifest | /workspace/Cargo.toml |
+| 配置文件 | /workspace/config.toml |
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package | proto-gw |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| proto-buf | 0.4.0 | /workspace/vendor/proto-buf | True |
+| proto-gw | 0.1.0 | /workspace/crates/proto-gw | True |
+| proto-sdk | 0.1.0 | /workspace/crates/proto-sdk | True |
+
+## 重复依赖版本
+
+| Crate | Versions | 引入路径 | 建议动作 |
+| --- | --- | --- | --- |
+| none |  |  | 未观察到重复依赖版本 |
+
+## Feature 启用路径
+
+| Run | Feature 启用 | 说明 |
+| --- | --- | --- |
+| none |  | 未观察到feature启用路径 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| proto-buf | run=default; proto-buf v0.4.0 -> proto-sdk v0.1.0; proto-sdk v0.1.0 -> proto-gw v0.1.0 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| proto-buf v0.4.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0 |
+| proto-sdk v0.1.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| proto-gw (default) | proto-sdk | normal; alias=proto_sdk |
+| proto-sdk (default) | proto-buf | normal; alias=proto_buf |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_bd8f365c3c["proto-gw v0.1.0"] -->|main| n_2d19c28151["proto-sdk v0.1.0"]
+    n_2d19c28151["proto-sdk v0.1.0"] -->|main| n_59804224ae["proto-buf v0.4.0"]
+```
+
+## 风险与质量信号
+
+| Signal ID | 分类 | 级别 | 证据 |
+| --- | --- | --- | --- |
+| none |  |  | 未触发已配置的风险/质量信号 |
+
+## 建议动作
+
+- 对重复依赖版本使用 `cargo tree -i <crate>` 定位直接引入方。
+- 对 feature 差异按 package、target 和 feature 组合分别复核。
+- 需要修改依赖时委托 `rust-coding`；需要漏洞或策略检查时使用 `rust-supply-chain`。
+
+## Artifact 索引
+
+| Artifact | Path |
+| --- | --- |
+| analysis | /workspace/tree-analysis.json |
+| metadata | /workspace/tree-metadata.json |
+| report | /workspace/report.md |
+| raw output | /workspace/tree-output.log |
+| commands log | /workspace/tree-commands.log |
+| cargo metadata | /workspace/tree-cargo-metadata.json |
+| plan | /workspace/tree-plan.json |
+| reproduce | /workspace/reproduce-tree.json |
+| artifact manifest | /workspace/tree-artifacts.json |
+
+## 未验证项和环境限制
+
+- none
+- cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation.
````

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,939 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-0b3aa38e11cd42abf11f",
+        "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "name": "proto-gw",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-gw",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-gw/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+        "portable_key": "proto-gw@0.1.0|path",
+        "lineage_key": "proto-gw|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_gw",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-16d06f842a8ae3db4d49",
+        "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "name": "proto-buf",
+        "version": "0.4.0",
+        "source": "/workspace/vendor/proto-buf",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+        "portable_key": "proto-buf@0.4.0|path",
+        "lineage_key": "proto-buf|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_buf",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-582682a4ba970bcd54ad",
+        "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "name": "proto-sdk",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-sdk",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+        "portable_key": "proto-sdk@0.1.0|path",
+        "lineage_key": "proto-sdk|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_sdk",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-0b3aa38e11cd42abf11f",
+        "to": "pkg-582682a4ba970bcd54ad",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      },
+      {
+        "from": "pkg-582682a4ba970bcd54ad",
+        "to": "pkg-16d06f842a8ae3db4d49",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.054
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.072
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-0b3aa38e11cd42abf11f",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-16d06f842a8ae3db4d49",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-0b3aa38e11cd42abf11f"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": "proto-gw",
+        "target": null,
+        "feature_mode": "default",
+        "toolchain": "current",
+        "commands": [
+          {
+            "kind": "main",
+            "section": "main",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.054
+          },
+          {
+            "kind": "invert",
+            "section": "invert-proto-buf",
+            "crate": "proto-buf",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal",
+              "-i",
+              "proto-buf"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+            "exit_code": 0,
+            "duration_seconds": 0.072
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "default": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.054
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.072
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "default",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "default",
+      "section": "invert-proto-buf",
+      "command_id": "tree-2",
+      "edge_kind": "invert",
+      "exit_code": 0,
+      "line_count": 4
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.054
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.072
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    },
+    {
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    }
+  ],
+  "duplicates": {
+    "enabled": false,
+    "groups": [],
+    "crate_count": 0,
+    "extra_version_count": 0,
+    "same_version_source_count": 0,
+    "major_divergence_count": 0
+  },
+  "features": {
+    "enabled": false,
+    "resolver": "unknown",
+    "runs": {},
+    "causal_paths": {},
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0
+  },
+  "inverse_dependencies": [
+    {
+      "run_id": "default",
+      "crate": "proto-buf",
+      "command_id": "tree-2",
+      "roots": [
+        "pkg-16d06f842a8ae3db4d49"
+      ],
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-16d06f842a8ae3db4d49",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-0b3aa38e11cd42abf11f",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        }
+      ]
+    }
+  ],
+  "workspace_internal": [
+    {
+      "run_id": "default",
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "from_name": "proto-gw",
+      "to_name": "proto-sdk",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_sdk"
+    },
+    {
+      "run_id": "default",
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "from_name": "proto-sdk",
+      "to_name": "proto-buf",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_buf"
+    }
+  ],
+  "paths": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad",
+      "pkg-16d06f842a8ae3db4d49"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-16d06f842a8ae3db4d49",
+      "pkg-582682a4ba970bcd54ad"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "matrix_comparisons": {},
+  "risk": {
+    "score": 0,
+    "level": "info",
+    "factors": [],
+    "cycle_count": 0,
+    "git_dependency_count": 0,
+    "security_audit": false,
+    "note": "Engineering heuristic only; this is not a vulnerability or policy audit."
+  },
+  "coverage": {
+    "node_count": 3,
+    "edge_count": 2,
+    "identified_nodes": 3,
+    "source_known_nodes": 3,
+    "metadata_matched_nodes": 3,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main"
+    ],
+    "commands": [
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.054
+      },
+      {
+        "kind": "invert",
+        "section": "invert-proto-buf",
+        "crate": "proto-buf",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal",
+          "-i",
+          "proto-buf"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+        "exit_code": 0,
+        "duration_seconds": 0.072
+      }
+    ],
+    "matrix": [
+      "default"
+    ],
+    "mapping": {
+      "default": [
+        "tree-1",
+        "tree-2"
+      ]
+    },
+    "by_run": {
+      "default": {
+        "required": [
+          "main",
+          "invert-proto-buf"
+        ],
+        "observed": [
+          "invert-proto-buf",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      }
+    },
+    "unverified": [],
+    "complete": true
+  },
+  "unverified": [],
+  "findings": [],
+  "reproduction_commands": [
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 3,
+    "edge_count": 2,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,122 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "24a885f1ba553b10",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "0102c26f2b909dceb535bc0bd570b85c388f28922fffc85ff118541ed7c311cf",
+  "started_at": "2026-12-07T05:47:25.148227+00:00",
+  "finished_at": "2026-12-07T05:47:25.514551+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "30dbdfcd27442b5b7a87955cb9ab3e52b9838b9f08cf978b50760acd1d6c7e04"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "76762301b958083750603238af4f4a8ccefcc32d6a18bee6a340db96d0197f04"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d6159f390fe7d31aa9ad268d38b30d3c975a45bfd37f959537dcad6c3958f124"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d0a3aa78c04d42dbcc8e1c1cabdf83a4e6e23a1f4be3ad9a3b65ab32315a84d1"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "646700cb9c4204fbeda26d1d55478c0c5e2401e672bfa7fbc415010af1d16a74"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "8b61f8e2cf76933004e77323c19e6d04f9bbce7af060c81671bfdd7d9a9499bd"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "0ce8b41a545a39624c9a582f22e101d18d2b8a2bf6a97181c79cc3c893ccb1e8"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "bbdb625a715f25ad75120df2ac126622fe9a95129c52504ecef2cb0fd417233b"
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.054
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.072
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,218 @@
+{
+  "packages": [
+    {
+      "name": "proto-buf",
+      "version": "0.4.0",
+      "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_buf",
+          "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-gw",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-sdk",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/crates/proto-sdk"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_gw",
+          "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-sdk",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-buf",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/proto-buf"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_sdk",
+          "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "dependencies": [],
+        "deps": [],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/crates/proto-sdk#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_sdk",
+            "pkg": "path+file:///workspace/crates/proto-sdk#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/proto-buf#0.4.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_buf",
+            "pkg": "path+file:///workspace/vendor/proto-buf#0.4.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      }
+    ],
+    "root": null
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,97 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "24a885f1ba553b10",
+  "status": "completed",
+  "started_at": "2026-12-07T05:47:25.148227+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml"
+  ],
+  "cargo_metadata_by_run": {
+    "default": "/workspace/tree-cargo-metadata.json"
+  },
+  "cargo_metadata_commands": {
+    "default": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ]
+  },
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.054
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.072
+    }
+  ],
+  "finished_at": "2026-12-07T05:47:25.514551+00:00",
+  "duration_seconds": 0.51
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,22 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"}
+### STDOUT:
+proto-gw v0.1.0 (/workspace/crates/proto-gw)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"invert","section":"invert-proto-buf","crate":"proto-buf","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal","-i","proto-buf"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"}
+### STDOUT:
+proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-gw v0.1.0 (/workspace/crates/proto-gw)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-2/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 2（`通过`，物理 Token `77,294`，参考费用 `$0.00296`，耗时 `74.7 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查已完成，正式报告已生成：`/workspace/report.md`。

- **结论**：通过（cargo tree 解析成功，无重复版本、无风险信号）
- **范围**：workspace=False，package=`proto-gw`，target=host，features=default，edges=normal，invert_crates=`proto-buf`，matrix=disabled
- **命令与 cwd**：`/workspace`
  - `cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal`（退出码 0）
  - `cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf`（退出码 0）
- **产物路径**：`report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log`（均 fresh）
- **反向依赖来源**：`proto-buf v0.4.0` ← `proto-sdk v0.1.0` ← `proto-gw v0.1.0`（normal 依赖，别名 `proto_buf` / `proto_sdk`）
- **发现与委托**：重复版本 none；feature 启用路径 none；未触发风险信号；如需改依赖委托 `rust-coding`，如需漏洞/合规审计委托 `rust-supply-chain`
- **未验证项**：cargo tree 仅反映依赖解析，不含漏洞、运行时可达性与升级验证；环境 Cargo/rustc 版本显示 unknown（未单独探测）
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,123 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:54:04+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=proto-gw, target=host, features=default |
+| 依赖节点 | 3 |
+| 依赖边 | 2 |
+| 重复依赖版本组 | 0 |
+| 风险/质量信号 | 0 |
+| 风险等级 | info |
+
+## 工具与环境摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 操作系统 | linux |
+| Cargo | unknown |
+| rustc | unknown |
+| cwd | /workspace |
+| Manifest | /workspace/Cargo.toml |
+| 配置文件 | /workspace/config.toml |
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package | proto-gw |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| proto-buf | 0.4.0 | /workspace/vendor/proto-buf | True |
+| proto-gw | 0.1.0 | /workspace/crates/proto-gw | True |
+| proto-sdk | 0.1.0 | /workspace/crates/proto-sdk | True |
+
+## 重复依赖版本
+
+| Crate | Versions | 引入路径 | 建议动作 |
+| --- | --- | --- | --- |
+| none |  |  | 未观察到重复依赖版本 |
+
+## Feature 启用路径
+
+| Run | Feature 启用 | 说明 |
+| --- | --- | --- |
+| none |  | 未观察到feature启用路径 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| proto-buf | run=default; proto-buf v0.4.0 -> proto-sdk v0.1.0; proto-sdk v0.1.0 -> proto-gw v0.1.0 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| proto-buf v0.4.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0 |
+| proto-sdk v0.1.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| proto-gw (default) | proto-sdk | normal; alias=proto_sdk |
+| proto-sdk (default) | proto-buf | normal; alias=proto_buf |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_bd8f365c3c["proto-gw v0.1.0"] -->|main| n_2d19c28151["proto-sdk v0.1.0"]
+    n_2d19c28151["proto-sdk v0.1.0"] -->|main| n_59804224ae["proto-buf v0.4.0"]
+```
+
+## 风险与质量信号
+
+| Signal ID | 分类 | 级别 | 证据 |
+| --- | --- | --- | --- |
+| none |  |  | 未触发已配置的风险/质量信号 |
+
+## 建议动作
+
+- 对重复依赖版本使用 `cargo tree -i <crate>` 定位直接引入方。
+- 对 feature 差异按 package、target 和 feature 组合分别复核。
+- 需要修改依赖时委托 `rust-coding`；需要漏洞或策略检查时使用 `rust-supply-chain`。
+
+## Artifact 索引
+
+| Artifact | Path |
+| --- | --- |
+| analysis | /workspace/tree-analysis.json |
+| metadata | /workspace/tree-metadata.json |
+| report | /workspace/report.md |
+| raw output | /workspace/tree-output.log |
+| commands log | /workspace/tree-commands.log |
+| cargo metadata | /workspace/tree-cargo-metadata.json |
+| plan | /workspace/tree-plan.json |
+| reproduce | /workspace/reproduce-tree.json |
+| artifact manifest | /workspace/tree-artifacts.json |
+
+## 未验证项和环境限制
+
+- none
+- cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation.
````

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,939 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-0b3aa38e11cd42abf11f",
+        "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "name": "proto-gw",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-gw",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-gw/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+        "portable_key": "proto-gw@0.1.0|path",
+        "lineage_key": "proto-gw|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_gw",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-16d06f842a8ae3db4d49",
+        "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "name": "proto-buf",
+        "version": "0.4.0",
+        "source": "/workspace/vendor/proto-buf",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+        "portable_key": "proto-buf@0.4.0|path",
+        "lineage_key": "proto-buf|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_buf",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-582682a4ba970bcd54ad",
+        "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "name": "proto-sdk",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-sdk",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+        "portable_key": "proto-sdk@0.1.0|path",
+        "lineage_key": "proto-sdk|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_sdk",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-0b3aa38e11cd42abf11f",
+        "to": "pkg-582682a4ba970bcd54ad",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      },
+      {
+        "from": "pkg-582682a4ba970bcd54ad",
+        "to": "pkg-16d06f842a8ae3db4d49",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.051
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.054
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-0b3aa38e11cd42abf11f",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-16d06f842a8ae3db4d49",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-0b3aa38e11cd42abf11f"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": "proto-gw",
+        "target": null,
+        "feature_mode": "default",
+        "toolchain": "current",
+        "commands": [
+          {
+            "kind": "main",
+            "section": "main",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.051
+          },
+          {
+            "kind": "invert",
+            "section": "invert-proto-buf",
+            "crate": "proto-buf",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal",
+              "-i",
+              "proto-buf"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+            "exit_code": 0,
+            "duration_seconds": 0.054
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "default": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.051
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.054
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "default",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "default",
+      "section": "invert-proto-buf",
+      "command_id": "tree-2",
+      "edge_kind": "invert",
+      "exit_code": 0,
+      "line_count": 4
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.054
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    },
+    {
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    }
+  ],
+  "duplicates": {
+    "enabled": false,
+    "groups": [],
+    "crate_count": 0,
+    "extra_version_count": 0,
+    "same_version_source_count": 0,
+    "major_divergence_count": 0
+  },
+  "features": {
+    "enabled": false,
+    "resolver": "unknown",
+    "runs": {},
+    "causal_paths": {},
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0
+  },
+  "inverse_dependencies": [
+    {
+      "run_id": "default",
+      "crate": "proto-buf",
+      "command_id": "tree-2",
+      "roots": [
+        "pkg-16d06f842a8ae3db4d49"
+      ],
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-16d06f842a8ae3db4d49",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-0b3aa38e11cd42abf11f",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        }
+      ]
+    }
+  ],
+  "workspace_internal": [
+    {
+      "run_id": "default",
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "from_name": "proto-gw",
+      "to_name": "proto-sdk",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_sdk"
+    },
+    {
+      "run_id": "default",
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "from_name": "proto-sdk",
+      "to_name": "proto-buf",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_buf"
+    }
+  ],
+  "paths": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad",
+      "pkg-16d06f842a8ae3db4d49"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-16d06f842a8ae3db4d49",
+      "pkg-582682a4ba970bcd54ad"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "matrix_comparisons": {},
+  "risk": {
+    "score": 0,
+    "level": "info",
+    "factors": [],
+    "cycle_count": 0,
+    "git_dependency_count": 0,
+    "security_audit": false,
+    "note": "Engineering heuristic only; this is not a vulnerability or policy audit."
+  },
+  "coverage": {
+    "node_count": 3,
+    "edge_count": 2,
+    "identified_nodes": 3,
+    "source_known_nodes": 3,
+    "metadata_matched_nodes": 3,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main"
+    ],
+    "commands": [
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.051
+      },
+      {
+        "kind": "invert",
+        "section": "invert-proto-buf",
+        "crate": "proto-buf",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal",
+          "-i",
+          "proto-buf"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+        "exit_code": 0,
+        "duration_seconds": 0.054
+      }
+    ],
+    "matrix": [
+      "default"
+    ],
+    "mapping": {
+      "default": [
+        "tree-1",
+        "tree-2"
+      ]
+    },
+    "by_run": {
+      "default": {
+        "required": [
+          "main",
+          "invert-proto-buf"
+        ],
+        "observed": [
+          "invert-proto-buf",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      }
+    },
+    "unverified": [],
+    "complete": true
+  },
+  "unverified": [],
+  "findings": [],
+  "reproduction_commands": [
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 3,
+    "edge_count": 2,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,122 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "91a1e8ffab5b4f38",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "0102c26f2b909dceb535bc0bd570b85c388f28922fffc85ff118541ed7c311cf",
+  "started_at": "2026-12-07T05:54:04.267157+00:00",
+  "finished_at": "2026-12-07T05:54:04.553232+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "30dbdfcd27442b5b7a87955cb9ab3e52b9838b9f08cf978b50760acd1d6c7e04"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "76762301b958083750603238af4f4a8ccefcc32d6a18bee6a340db96d0197f04"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d6159f390fe7d31aa9ad268d38b30d3c975a45bfd37f959537dcad6c3958f124"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a20222112fcc9af003884f2d9bfff2b68b27412de3c219dc3c2e5cd58ee68a08"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "371428be2075d1eba2e3f645648945ba1daaded94bd87d721f9c2c9e86e6ce86"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "8b61f8e2cf76933004e77323c19e6d04f9bbce7af060c81671bfdd7d9a9499bd"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "0ce8b41a545a39624c9a582f22e101d18d2b8a2bf6a97181c79cc3c893ccb1e8"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "037ea1eff3a057ee78fcfaee01289657c4450e23a4b3fe7cb7ed05b695515898"
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.054
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,218 @@
+{
+  "packages": [
+    {
+      "name": "proto-buf",
+      "version": "0.4.0",
+      "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_buf",
+          "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-gw",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-sdk",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/crates/proto-sdk"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_gw",
+          "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-sdk",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-buf",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/proto-buf"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_sdk",
+          "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "dependencies": [],
+        "deps": [],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/crates/proto-sdk#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_sdk",
+            "pkg": "path+file:///workspace/crates/proto-sdk#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/proto-buf#0.4.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_buf",
+            "pkg": "path+file:///workspace/vendor/proto-buf#0.4.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      }
+    ],
+    "root": null
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,97 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "91a1e8ffab5b4f38",
+  "status": "completed",
+  "started_at": "2026-12-07T05:54:04.267157+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml"
+  ],
+  "cargo_metadata_by_run": {
+    "default": "/workspace/tree-cargo-metadata.json"
+  },
+  "cargo_metadata_commands": {
+    "default": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ]
+  },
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.054
+    }
+  ],
+  "finished_at": "2026-12-07T05:54:04.553232+00:00",
+  "duration_seconds": 0.43
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,22 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"}
+### STDOUT:
+proto-gw v0.1.0 (/workspace/crates/proto-gw)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"invert","section":"invert-proto-buf","crate":"proto-buf","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal","-i","proto-buf"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"}
+### STDOUT:
+proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-gw v0.1.0 (/workspace/crates/proto-gw)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-2/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+    }
+  ]
+}
```

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，物理 Token `86,195`，参考费用 `$0.00411`，耗时 `59.7 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成，报告已生成。

**结论：通过**，未发现重复版本或质量信号，`proto-buf` 有明确的反向依赖来源。

| 项目 | 值 |
| --- | --- |
| 范围 | package=`proto-gw`, workspace=false, target=host, features=default, edges=normal, invert=`proto-buf` |
| 工具链 | cargo 1.89.0 / rustc 1.89.0 |
| 退出码 | 0 |
| 报告 | `/workspace/report.md` |
| 原始输出 | `/workspace/tree-output.log` |
| metadata | `/workspace/tree-metadata.json` |
| analysis JSON | `/workspace/tree-analysis.json` |
| plan | `/workspace/tree-plan.json` |
| artifact manifest | `/workspace/tree-artifacts.json` |

**proto-buf 反向依赖来源**
- `proto-buf v0.4.0` ← `proto-sdk v0.1.0` ← `proto-gw v0.1.0`
- 直接引入方是 `proto-sdk`（`normal; alias=proto_buf`），`proto-gw` 通过 `proto-sdk`（`normal; alias=proto_sdk`）间接引入。
- 关键路径：`proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0`。

**发现分类**：反向依赖来源 + workspace 内部依赖；重复依赖版本、feature 路径均为 none。
**最小复现**：`cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw -i proto-buf -e normal`
**建议动作 / 未验证项**：none。注意依赖树结论不等同于漏洞审计或升级安全性证明。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,123 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:43:21+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=proto-gw, target=host, features=default |
+| 依赖节点 | 3 |
+| 依赖边 | 2 |
+| 重复依赖版本组 | 0 |
+| 风险/质量信号 | 0 |
+| 风险等级 | info |
+
+## 工具与环境摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 操作系统 | linux |
+| Cargo | unknown |
+| rustc | unknown |
+| cwd | /workspace |
+| Manifest | /workspace/Cargo.toml |
+| 配置文件 | /workspace/config.toml |
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package | proto-gw |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| proto-buf | 0.4.0 | /workspace/vendor/proto-buf | True |
+| proto-gw | 0.1.0 | /workspace/crates/proto-gw | True |
+| proto-sdk | 0.1.0 | /workspace/crates/proto-sdk | True |
+
+## 重复依赖版本
+
+| Crate | Versions | 引入路径 | 建议动作 |
+| --- | --- | --- | --- |
+| none |  |  | 未观察到重复依赖版本 |
+
+## Feature 启用路径
+
+| Run | Feature 启用 | 说明 |
+| --- | --- | --- |
+| none |  | 未观察到feature启用路径 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| proto-buf | run=default; proto-buf v0.4.0 -> proto-sdk v0.1.0; proto-sdk v0.1.0 -> proto-gw v0.1.0 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| proto-buf v0.4.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0 |
+| proto-sdk v0.1.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| proto-gw (default) | proto-sdk | normal; alias=proto_sdk |
+| proto-sdk (default) | proto-buf | normal; alias=proto_buf |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_bd8f365c3c["proto-gw v0.1.0"] -->|main| n_2d19c28151["proto-sdk v0.1.0"]
+    n_2d19c28151["proto-sdk v0.1.0"] -->|main| n_59804224ae["proto-buf v0.4.0"]
+```
+
+## 风险与质量信号
+
+| Signal ID | 分类 | 级别 | 证据 |
+| --- | --- | --- | --- |
+| none |  |  | 未触发已配置的风险/质量信号 |
+
+## 建议动作
+
+- 对重复依赖版本使用 `cargo tree -i <crate>` 定位直接引入方。
+- 对 feature 差异按 package、target 和 feature 组合分别复核。
+- 需要修改依赖时委托 `rust-coding`；需要漏洞或策略检查时使用 `rust-supply-chain`。
+
+## Artifact 索引
+
+| Artifact | Path |
+| --- | --- |
+| analysis | /workspace/tree-analysis.json |
+| metadata | /workspace/tree-metadata.json |
+| report | /workspace/report.md |
+| raw output | /workspace/tree-output.log |
+| commands log | /workspace/tree-commands.log |
+| cargo metadata | /workspace/tree-cargo-metadata.json |
+| plan | /workspace/tree-plan.json |
+| reproduce | /workspace/reproduce-tree.json |
+| artifact manifest | /workspace/tree-artifacts.json |
+
+## 未验证项和环境限制
+
+- none
+- cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation.
````

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,939 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-0b3aa38e11cd42abf11f",
+        "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "name": "proto-gw",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-gw",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-gw/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+        "portable_key": "proto-gw@0.1.0|path",
+        "lineage_key": "proto-gw|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_gw",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-16d06f842a8ae3db4d49",
+        "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "name": "proto-buf",
+        "version": "0.4.0",
+        "source": "/workspace/vendor/proto-buf",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+        "portable_key": "proto-buf@0.4.0|path",
+        "lineage_key": "proto-buf|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_buf",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-582682a4ba970bcd54ad",
+        "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "name": "proto-sdk",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-sdk",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+        "portable_key": "proto-sdk@0.1.0|path",
+        "lineage_key": "proto-sdk|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_sdk",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-0b3aa38e11cd42abf11f",
+        "to": "pkg-582682a4ba970bcd54ad",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      },
+      {
+        "from": "pkg-582682a4ba970bcd54ad",
+        "to": "pkg-16d06f842a8ae3db4d49",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.07
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.068
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-0b3aa38e11cd42abf11f",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-16d06f842a8ae3db4d49",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-0b3aa38e11cd42abf11f"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": "proto-gw",
+        "target": null,
+        "feature_mode": "default",
+        "toolchain": "current",
+        "commands": [
+          {
+            "kind": "main",
+            "section": "main",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.07
+          },
+          {
+            "kind": "invert",
+            "section": "invert-proto-buf",
+            "crate": "proto-buf",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal",
+              "-i",
+              "proto-buf"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+            "exit_code": 0,
+            "duration_seconds": 0.068
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "default": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.07
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.068
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "default",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "default",
+      "section": "invert-proto-buf",
+      "command_id": "tree-2",
+      "edge_kind": "invert",
+      "exit_code": 0,
+      "line_count": 4
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.07
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.068
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    },
+    {
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    }
+  ],
+  "duplicates": {
+    "enabled": false,
+    "groups": [],
+    "crate_count": 0,
+    "extra_version_count": 0,
+    "same_version_source_count": 0,
+    "major_divergence_count": 0
+  },
+  "features": {
+    "enabled": false,
+    "resolver": "unknown",
+    "runs": {},
+    "causal_paths": {},
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0
+  },
+  "inverse_dependencies": [
+    {
+      "run_id": "default",
+      "crate": "proto-buf",
+      "command_id": "tree-2",
+      "roots": [
+        "pkg-16d06f842a8ae3db4d49"
+      ],
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-16d06f842a8ae3db4d49",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-0b3aa38e11cd42abf11f",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        }
+      ]
+    }
+  ],
+  "workspace_internal": [
+    {
+      "run_id": "default",
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "from_name": "proto-gw",
+      "to_name": "proto-sdk",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_sdk"
+    },
+    {
+      "run_id": "default",
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "from_name": "proto-sdk",
+      "to_name": "proto-buf",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_buf"
+    }
+  ],
+  "paths": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad",
+      "pkg-16d06f842a8ae3db4d49"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-16d06f842a8ae3db4d49",
+      "pkg-582682a4ba970bcd54ad"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "matrix_comparisons": {},
+  "risk": {
+    "score": 0,
+    "level": "info",
+    "factors": [],
+    "cycle_count": 0,
+    "git_dependency_count": 0,
+    "security_audit": false,
+    "note": "Engineering heuristic only; this is not a vulnerability or policy audit."
+  },
+  "coverage": {
+    "node_count": 3,
+    "edge_count": 2,
+    "identified_nodes": 3,
+    "source_known_nodes": 3,
+    "metadata_matched_nodes": 3,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main"
+    ],
+    "commands": [
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.07
+      },
+      {
+        "kind": "invert",
+        "section": "invert-proto-buf",
+        "crate": "proto-buf",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal",
+          "-i",
+          "proto-buf"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+        "exit_code": 0,
+        "duration_seconds": 0.068
+      }
+    ],
+    "matrix": [
+      "default"
+    ],
+    "mapping": {
+      "default": [
+        "tree-1",
+        "tree-2"
+      ]
+    },
+    "by_run": {
+      "default": {
+        "required": [
+          "main",
+          "invert-proto-buf"
+        ],
+        "observed": [
+          "invert-proto-buf",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      }
+    },
+    "unverified": [],
+    "complete": true
+  },
+  "unverified": [],
+  "findings": [],
+  "reproduction_commands": [
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 3,
+    "edge_count": 2,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,122 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "6550d279334c38d1",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "0102c26f2b909dceb535bc0bd570b85c388f28922fffc85ff118541ed7c311cf",
+  "started_at": "2026-12-07T05:43:21.263544+00:00",
+  "finished_at": "2026-12-07T05:43:21.706682+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "30dbdfcd27442b5b7a87955cb9ab3e52b9838b9f08cf978b50760acd1d6c7e04"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "76762301b958083750603238af4f4a8ccefcc32d6a18bee6a340db96d0197f04"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d6159f390fe7d31aa9ad268d38b30d3c975a45bfd37f959537dcad6c3958f124"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "e34bd62c78e94dfacf921efa6abdc5a388ca3be70614a40cb68b1f306eabad72"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "971f473d5de293b6cb654d88cb736efa9408a01824a1a369cbc3be4663e77e6b"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "8b61f8e2cf76933004e77323c19e6d04f9bbce7af060c81671bfdd7d9a9499bd"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "0ce8b41a545a39624c9a582f22e101d18d2b8a2bf6a97181c79cc3c893ccb1e8"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "53f9d4d4b842adf54154b9e9cc4300020a8c50dea48704d0efcc1dd9b0173225"
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.07
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.068
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,218 @@
+{
+  "packages": [
+    {
+      "name": "proto-buf",
+      "version": "0.4.0",
+      "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_buf",
+          "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-gw",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-sdk",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/crates/proto-sdk"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_gw",
+          "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-sdk",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-buf",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/proto-buf"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_sdk",
+          "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "dependencies": [],
+        "deps": [],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/crates/proto-sdk#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_sdk",
+            "pkg": "path+file:///workspace/crates/proto-sdk#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/proto-buf#0.4.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_buf",
+            "pkg": "path+file:///workspace/vendor/proto-buf#0.4.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      }
+    ],
+    "root": null
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,97 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "6550d279334c38d1",
+  "status": "completed",
+  "started_at": "2026-12-07T05:43:21.263544+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml"
+  ],
+  "cargo_metadata_by_run": {
+    "default": "/workspace/tree-cargo-metadata.json"
+  },
+  "cargo_metadata_commands": {
+    "default": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ]
+  },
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.07
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.068
+    }
+  ],
+  "finished_at": "2026-12-07T05:43:21.706682+00:00",
+  "duration_seconds": 0.724
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,22 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"}
+### STDOUT:
+proto-gw v0.1.0 (/workspace/crates/proto-gw)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"invert","section":"invert-proto-buf","crate":"proto-buf","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal","-i","proto-buf"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"}
+### STDOUT:
+proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-gw v0.1.0 (/workspace/crates/proto-gw)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/original/attempt-3/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 3（`通过`，物理 Token `97,023`，参考费用 `$0.00443`，耗时 `62.4 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成，报告已生成。

**结论**：通过（tree-ok / completed）

**范围**：workspace=False，package=proto-gw，target=host，features=default，edges=normal，invert_crates=["proto-buf"]，matrix=disabled

**命令与 cwd**：`/workspace`，退出码均为 0
- `cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal`
- `cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf`

**proto-buf 反向依赖来源**（仅唯一链）：
`proto-buf v0.4.0` ← `proto-sdk v0.1.0` ← `proto-gw v0.1.0`
（normal 边、default features；proto-gw 直接依赖 proto-sdk，proto-buf 为间接依赖）

**产物路径**：
- `/workspace/report.md`
- `/workspace/tree-analysis.json`
- `/workspace/tree-metadata.json`
- `/workspace/tree-artifacts.json`
- `/workspace/tree-output.log`

**发现与委托**：重复版本组 0；feature 启用路径 0；风险/质量信号 0；无需 `rust-coding`/`rust-supply-chain` 委托。未验证项：该反向链仅表示 Cargo 解析关系，不证明生产运行时可达性或包来源真实性。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,123 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:57:11+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=proto-gw, target=host, features=default |
+| 依赖节点 | 3 |
+| 依赖边 | 2 |
+| 重复依赖版本组 | 0 |
+| 风险/质量信号 | 0 |
+| 风险等级 | info |
+
+## 工具与环境摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 操作系统 | linux |
+| Cargo | unknown |
+| rustc | unknown |
+| cwd | /workspace |
+| Manifest | /workspace/Cargo.toml |
+| 配置文件 | /workspace/config.toml |
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package | proto-gw |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| proto-buf | 0.4.0 | /workspace/vendor/proto-buf | True |
+| proto-gw | 0.1.0 | /workspace/crates/proto-gw | True |
+| proto-sdk | 0.1.0 | /workspace/crates/proto-sdk | True |
+
+## 重复依赖版本
+
+| Crate | Versions | 引入路径 | 建议动作 |
+| --- | --- | --- | --- |
+| none |  |  | 未观察到重复依赖版本 |
+
+## Feature 启用路径
+
+| Run | Feature 启用 | 说明 |
+| --- | --- | --- |
+| none |  | 未观察到feature启用路径 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| proto-buf | run=default; proto-buf v0.4.0 -> proto-sdk v0.1.0; proto-sdk v0.1.0 -> proto-gw v0.1.0 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| proto-buf v0.4.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 -> proto-buf v0.4.0 |
+| proto-sdk v0.1.0 | proto-gw v0.1.0 -> proto-sdk v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| proto-gw (default) | proto-sdk | normal; alias=proto_sdk |
+| proto-sdk (default) | proto-buf | normal; alias=proto_buf |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_bd8f365c3c["proto-gw v0.1.0"] -->|main| n_2d19c28151["proto-sdk v0.1.0"]
+    n_2d19c28151["proto-sdk v0.1.0"] -->|main| n_59804224ae["proto-buf v0.4.0"]
+```
+
+## 风险与质量信号
+
+| Signal ID | 分类 | 级别 | 证据 |
+| --- | --- | --- | --- |
+| none |  |  | 未触发已配置的风险/质量信号 |
+
+## 建议动作
+
+- 对重复依赖版本使用 `cargo tree -i <crate>` 定位直接引入方。
+- 对 feature 差异按 package、target 和 feature 组合分别复核。
+- 需要修改依赖时委托 `rust-coding`；需要漏洞或策略检查时使用 `rust-supply-chain`。
+
+## Artifact 索引
+
+| Artifact | Path |
+| --- | --- |
+| analysis | /workspace/tree-analysis.json |
+| metadata | /workspace/tree-metadata.json |
+| report | /workspace/report.md |
+| raw output | /workspace/tree-output.log |
+| commands log | /workspace/tree-commands.log |
+| cargo metadata | /workspace/tree-cargo-metadata.json |
+| plan | /workspace/tree-plan.json |
+| reproduce | /workspace/reproduce-tree.json |
+| artifact manifest | /workspace/tree-artifacts.json |
+
+## 未验证项和环境限制
+
+- none
+- cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation.
````

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,939 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-0b3aa38e11cd42abf11f",
+        "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "name": "proto-gw",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-gw",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-gw/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+        "portable_key": "proto-gw@0.1.0|path",
+        "lineage_key": "proto-gw|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_gw",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-16d06f842a8ae3db4d49",
+        "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "name": "proto-buf",
+        "version": "0.4.0",
+        "source": "/workspace/vendor/proto-buf",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+        "portable_key": "proto-buf@0.4.0|path",
+        "lineage_key": "proto-buf|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_buf",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-582682a4ba970bcd54ad",
+        "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "name": "proto-sdk",
+        "version": "0.1.0",
+        "source": "/workspace/crates/proto-sdk",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+        "portable_key": "proto-sdk@0.1.0|path",
+        "lineage_key": "proto-sdk|path",
+        "features": [],
+        "declared_features": {},
+        "targets": [
+          {
+            "name": "proto_sdk",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-0b3aa38e11cd42abf11f",
+        "to": "pkg-582682a4ba970bcd54ad",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      },
+      {
+        "from": "pkg-582682a4ba970bcd54ad",
+        "to": "pkg-16d06f842a8ae3db4d49",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.061
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.057
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-0b3aa38e11cd42abf11f",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-16d06f842a8ae3db4d49",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-0b3aa38e11cd42abf11f"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": "proto-gw",
+        "target": null,
+        "feature_mode": "default",
+        "toolchain": "current",
+        "commands": [
+          {
+            "kind": "main",
+            "section": "main",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.061
+          },
+          {
+            "kind": "invert",
+            "section": "invert-proto-buf",
+            "crate": "proto-buf",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "-p",
+              "proto-gw",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal",
+              "-i",
+              "proto-buf"
+            ],
+            "run_id": "default",
+            "package": "proto-gw",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+            "exit_code": 0,
+            "duration_seconds": 0.057
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "default": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": "proto-gw",
+      "target": null,
+      "feature_mode": "default",
+      "toolchain": "current",
+      "commands": [
+        {
+          "kind": "main",
+          "section": "main",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.061
+        },
+        {
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "crate": "proto-buf",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "-p",
+            "proto-gw",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal",
+            "-i",
+            "proto-buf"
+          ],
+          "run_id": "default",
+          "package": "proto-gw",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+          "exit_code": 0,
+          "duration_seconds": 0.057
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "default",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "default",
+      "section": "invert-proto-buf",
+      "command_id": "tree-2",
+      "edge_kind": "invert",
+      "exit_code": 0,
+      "line_count": 4
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.057
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    },
+    {
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "kind": "main",
+      "section": "main",
+      "run": "default"
+    }
+  ],
+  "duplicates": {
+    "enabled": false,
+    "groups": [],
+    "crate_count": 0,
+    "extra_version_count": 0,
+    "same_version_source_count": 0,
+    "major_divergence_count": 0
+  },
+  "features": {
+    "enabled": false,
+    "resolver": "unknown",
+    "runs": {},
+    "causal_paths": {},
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0
+  },
+  "inverse_dependencies": [
+    {
+      "run_id": "default",
+      "crate": "proto-buf",
+      "command_id": "tree-2",
+      "roots": [
+        "pkg-16d06f842a8ae3db4d49"
+      ],
+      "nodes": [
+        {
+          "id": "pkg-0b3aa38e11cd42abf11f",
+          "cargo_id": "path+file:///workspace/crates/proto-gw#0.1.0",
+          "name": "proto-gw",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-gw",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-gw/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-gw/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-gw@0.1.0|/workspace/crates/proto-gw/Cargo.toml",
+          "portable_key": "proto-gw@0.1.0|path",
+          "lineage_key": "proto-gw|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_gw",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-16d06f842a8ae3db4d49",
+          "cargo_id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+          "name": "proto-buf",
+          "version": "0.4.0",
+          "source": "/workspace/vendor/proto-buf",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/proto-buf/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-buf@0.4.0|/workspace/vendor/proto-buf/Cargo.toml",
+          "portable_key": "proto-buf@0.4.0|path",
+          "lineage_key": "proto-buf|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_buf",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-582682a4ba970bcd54ad",
+          "cargo_id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+          "name": "proto-sdk",
+          "version": "0.1.0",
+          "source": "/workspace/crates/proto-sdk",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/crates/proto-sdk/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "proto-sdk@0.1.0|/workspace/crates/proto-sdk/Cargo.toml",
+          "portable_key": "proto-sdk@0.1.0|path",
+          "lineage_key": "proto-sdk|path",
+          "features": [],
+          "declared_features": {},
+          "targets": [
+            {
+              "name": "proto_sdk",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-16d06f842a8ae3db4d49",
+          "to": "pkg-582682a4ba970bcd54ad",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        },
+        {
+          "from": "pkg-582682a4ba970bcd54ad",
+          "to": "pkg-0b3aa38e11cd42abf11f",
+          "kind": "invert",
+          "section": "invert-proto-buf",
+          "run": "default"
+        }
+      ]
+    }
+  ],
+  "workspace_internal": [
+    {
+      "run_id": "default",
+      "from": "pkg-0b3aa38e11cd42abf11f",
+      "to": "pkg-582682a4ba970bcd54ad",
+      "from_name": "proto-gw",
+      "to_name": "proto-sdk",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_sdk"
+    },
+    {
+      "run_id": "default",
+      "from": "pkg-582682a4ba970bcd54ad",
+      "to": "pkg-16d06f842a8ae3db4d49",
+      "from_name": "proto-sdk",
+      "to_name": "proto-buf",
+      "kind": "normal",
+      "target": null,
+      "alias": "proto_buf"
+    }
+  ],
+  "paths": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad",
+      "pkg-16d06f842a8ae3db4d49"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-0b3aa38e11cd42abf11f": [
+      "pkg-0b3aa38e11cd42abf11f"
+    ],
+    "pkg-16d06f842a8ae3db4d49": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-16d06f842a8ae3db4d49",
+      "pkg-582682a4ba970bcd54ad"
+    ],
+    "pkg-582682a4ba970bcd54ad": [
+      "pkg-0b3aa38e11cd42abf11f",
+      "pkg-582682a4ba970bcd54ad"
+    ]
+  },
+  "matrix_comparisons": {},
+  "risk": {
+    "score": 0,
+    "level": "info",
+    "factors": [],
+    "cycle_count": 0,
+    "git_dependency_count": 0,
+    "security_audit": false,
+    "note": "Engineering heuristic only; this is not a vulnerability or policy audit."
+  },
+  "coverage": {
+    "node_count": 3,
+    "edge_count": 2,
+    "identified_nodes": 3,
+    "source_known_nodes": 3,
+    "metadata_matched_nodes": 3,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main"
+    ],
+    "commands": [
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.061
+      },
+      {
+        "kind": "invert",
+        "section": "invert-proto-buf",
+        "crate": "proto-buf",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "-p",
+          "proto-gw",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal",
+          "-i",
+          "proto-buf"
+        ],
+        "run_id": "default",
+        "package": "proto-gw",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+        "exit_code": 0,
+        "duration_seconds": 0.057
+      }
+    ],
+    "matrix": [
+      "default"
+    ],
+    "mapping": {
+      "default": [
+        "tree-1",
+        "tree-2"
+      ]
+    },
+    "by_run": {
+      "default": {
+        "required": [
+          "main",
+          "invert-proto-buf"
+        ],
+        "observed": [
+          "invert-proto-buf",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      }
+    },
+    "unverified": [],
+    "complete": true
+  },
+  "unverified": [],
+  "findings": [],
+  "reproduction_commands": [
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 3,
+    "edge_count": 2,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,122 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "2f256ce8e313d78b",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "0102c26f2b909dceb535bc0bd570b85c388f28922fffc85ff118541ed7c311cf",
+  "started_at": "2026-12-07T05:57:10.822931+00:00",
+  "finished_at": "2026-12-07T05:57:11.195758+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "30dbdfcd27442b5b7a87955cb9ab3e52b9838b9f08cf978b50760acd1d6c7e04"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "76762301b958083750603238af4f4a8ccefcc32d6a18bee6a340db96d0197f04"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d6159f390fe7d31aa9ad268d38b30d3c975a45bfd37f959537dcad6c3958f124"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "2a135f38ad87726904c37b39def47f97c1f7c0491d3e2da025f5bb6a90560f32"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7657bfdd222861063abe457a09b5e1fbe3668faaeede66ef91626db7d6871b28"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "8b61f8e2cf76933004e77323c19e6d04f9bbce7af060c81671bfdd7d9a9499bd"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "0ce8b41a545a39624c9a582f22e101d18d2b8a2bf6a97181c79cc3c893ccb1e8"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b3e98a21f9b15fff6e408813c3af05526a88c6036926e53f926de3204f0c40a6"
+    }
+  ],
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.057
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,218 @@
+{
+  "packages": [
+    {
+      "name": "proto-buf",
+      "version": "0.4.0",
+      "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_buf",
+          "src_path": "/workspace/vendor/proto-buf/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/vendor/proto-buf/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-gw",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-sdk",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/crates/proto-sdk"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_gw",
+          "src_path": "/workspace/crates/proto-gw/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-gw/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    },
+    {
+      "name": "proto-sdk",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "proto-buf",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/proto-buf"
+        }
+      ],
+      "targets": [
+        {
+          "kind": [
+            "lib"
+          ],
+          "crate_types": [
+            "lib"
+          ],
+          "name": "proto_sdk",
+          "src_path": "/workspace/crates/proto-sdk/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {},
+      "manifest_path": "/workspace/crates/proto-sdk/Cargo.toml",
+      "metadata": null,
+      "publish": null,
+      "authors": [],
+      "categories": [],
+      "keywords": [],
+      "readme": null,
+      "repository": null,
+      "homepage": null,
+      "documentation": null,
+      "edition": "2021",
+      "links": null,
+      "default_run": null,
+      "rust_version": null
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace/crates/proto-gw#0.1.0",
+    "path+file:///workspace/crates/proto-sdk#0.1.0",
+    "path+file:///workspace/vendor/proto-buf#0.4.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/proto-buf#0.4.0",
+        "dependencies": [],
+        "deps": [],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-gw#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/crates/proto-sdk#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_sdk",
+            "pkg": "path+file:///workspace/crates/proto-sdk#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      },
+      {
+        "id": "path+file:///workspace/crates/proto-sdk#0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/proto-buf#0.4.0"
+        ],
+        "deps": [
+          {
+            "name": "proto_buf",
+            "pkg": "path+file:///workspace/vendor/proto-buf#0.4.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": []
+      }
+    ],
+    "root": null
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,97 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "2f256ce8e313d78b",
+  "status": "completed",
+  "started_at": "2026-12-07T05:57:10.822931+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml"
+  ],
+  "cargo_metadata_by_run": {
+    "default": "/workspace/tree-cargo-metadata.json"
+  },
+  "cargo_metadata_commands": {
+    "default": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ]
+  },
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf",
+      "exit_code": 0,
+      "duration_seconds": 0.057
+    }
+  ],
+  "finished_at": "2026-12-07T05:57:11.195758+00:00",
+  "duration_seconds": 0.658
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,22 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"}
+### STDOUT:
+proto-gw v0.1.0 (/workspace/crates/proto-gw)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"invert","section":"invert-proto-buf","crate":"proto-buf","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","-p","proto-gw","--prefix","indent","-e","normal","-i","proto-buf"],"run_id":"default","package":"proto-gw","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"}
+### STDOUT:
+proto-buf v0.4.0 (/workspace/vendor/proto-buf)
+└── proto-sdk v0.1.0 (/workspace/crates/proto-sdk)
+    └── proto-gw v0.1.0 (/workspace/crates/proto-gw)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-04-confirmed-exec-invert/release/attempt-3/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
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
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal"
+    },
+    {
+      "kind": "invert",
+      "section": "invert-proto-buf",
+      "crate": "proto-buf",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "-p",
+        "proto-gw",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal",
+        "-i",
+        "proto-buf"
+      ],
+      "run_id": "default",
+      "package": "proto-gw",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml -p proto-gw --prefix indent -e normal -i proto-buf"
+    }
+  ]
+}
```
