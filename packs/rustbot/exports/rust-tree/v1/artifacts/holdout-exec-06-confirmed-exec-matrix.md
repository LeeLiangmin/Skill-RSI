# `rust-tree` · `holdout-exec-06-confirmed-exec-matrix` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`3/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`通过`，物理 Token `163,319`，参考费用 `$0.00599`，耗时 `80.7 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（11 个）：[`report.md`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-artifacts.json)（added）、[`tree-cargo-metadata-base.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-cargo-metadata-base.json)（added）、[`tree-cargo-metadata-full.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-cargo-metadata-full.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成，报告已生成。

## 检查结果

| 项目 | 值 |
| --- | --- |
| 结论 | 通过（无重复版本/环路/风险信号，risk=info） |
| 范围 | workspace=False, package=all, target=host, edges=normal, matrix=base(默认特征)+full(全特征) |
| 节点/边 | 2 节点 / 1 边（`codec-matrix 0.1.0` → `frame-lib 0.1.0`，path 依赖） |
| Matrix 差异 | **base 与 full 完全一致**：新增/删除节点、边、feature 均为 0（`changed=false`） |
| 重复依赖 | 0 组 |
| 反向依赖 | 未配置 invert crates，未执行 |
| 未验证项 | none |

关键观察：`full` 使用 `--all-features`，但依赖图与 `base`（default）完全相同，`frame-lib`/`codec-matrix` 特征均为 `default,zstd`。说明当前全特征相对默认特征没有额外可选依赖被引入，属正常信号（非泄漏/冲突证明）。

## 交付信息

- 命令（实际，cwd=/workspace）：
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal`
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features`
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal`
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features`
- toolchain：cargo 1.89.0 / rustc 1.89.0（注：报告内工具摘要显示 unknown，环境实测如上）
- 退出码：0
- 报告：`/workspace/report.md`
- 原始输出：`/workspace/tree-output.log`
- metadata：`/workspace/tree-metadata.json`（各 run：`tree-cargo-metadata-base.json`、`tree-cargo-metadata-full.json`）
- analysis：`/workspace/tree-analysis.json`
- plan：`/workspace/tree-plan.json`
- artifact manifest：`/workspace/tree-artifacts.json`
- 最小复现：`cargo tree --manifest-path /workspace/Cargo.toml --all-features -e features`
- 建议动作：无需修改依赖；如需漏洞/许可证/策略检查请用 `rust-supply-chain`（cargo audit/deny），本报告不作此类结论。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,120 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:41:13+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=default |
+| 依赖节点 | 2 |
+| 依赖边 | 1 |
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
+| 实际命令数量 | 4 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| codec-matrix | 0.1.0 | /workspace | True |
+| frame-lib | 0.1.0 | /workspace/vendor/frame-lib | False |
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
+| base | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+| full | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| none | 未配置或未执行反向依赖检查 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| frame-lib v0.1.0 | codec-matrix v0.1.0 -> frame-lib v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| none |  | 未观察到workspace内部依赖 |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| full | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_8df78a8ade["codec-matrix v0.1.0"] -->|main| n_d9eac1a554["frame-lib v0.1.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,5 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,1076 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "base",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-3eee74122b485f734f13",
+        "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "name": "frame-lib",
+        "version": "0.1.0",
+        "source": "/workspace/vendor/frame-lib",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+        "portable_key": "frame-lib@0.1.0|path",
+        "lineage_key": "frame-lib|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": []
+        },
+        "targets": [
+          {
+            "name": "frame_lib",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-c98c679193d34015c561",
+        "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+        "name": "codec-matrix",
+        "version": "0.1.0",
+        "source": "/workspace",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/Cargo.toml",
+        "manifest_path": "/workspace/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "codec-matrix@0.1.0|path",
+        "lineage_key": "codec-matrix|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": [
+            "frame-lib/zstd"
+          ]
+        },
+        "targets": [
+          {
+            "name": "codec_matrix",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-c98c679193d34015c561",
+        "to": "pkg-3eee74122b485f734f13",
+        "kind": "main",
+        "section": "main",
+        "run": "base"
+      }
+    ],
+    "roots": [
+      "pkg-c98c679193d34015c561"
+    ],
+    "context": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.061
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.059
+        }
+      ]
+    }
+  },
+  "runs": {
+    "base": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "base"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "base",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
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
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.061
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.059
+          }
+        ]
+      }
+    },
+    "full": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "full"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "full",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "all",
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
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-3",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.053
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-4",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.063
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "base": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.061
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.059
+        }
+      ]
+    },
+    "full": {
+      "run_id": "full",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "all",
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
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-3",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.053
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-4",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.063
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "base",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "base",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "full",
+      "section": "main",
+      "command_id": "tree-3",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "full",
+      "section": "features",
+      "command_id": "tree-4",
+      "edge_kind": "features",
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.059
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "base"
+    },
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "full"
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
+    "resolver": "unknown",
+    "runs": {
+      "base": {
+        "frame-lib": [
+          "default"
+        ]
+      },
+      "full": {
+        "frame-lib": [
+          "default"
+        ]
+      }
+    },
+    "causal_paths": {
+      "base": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ],
+      "full": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ]
+    },
+    "changes": {
+      "full": {
+        "added": [],
+        "removed": [],
+        "cause_changes": []
+      }
+    },
+    "shared_activations": [
+      {
+        "package": "frame-lib",
+        "feature": "default",
+        "runs": [
+          "base",
+          "full"
+        ]
+      }
+    ],
+    "activation_count": 1,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-c98c679193d34015c561",
+      "pkg-3eee74122b485f734f13"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-3eee74122b485f734f13",
+      "pkg-c98c679193d34015c561"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "matrix_comparisons": {
+    "full": {
+      "added_nodes": [],
+      "removed_nodes": [],
+      "added_identities": [],
+      "removed_identities": [],
+      "added_edges": [],
+      "removed_edges": [],
+      "added_features": [],
+      "removed_features": [],
+      "changed": false
+    }
+  },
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
+    "node_count": 2,
+    "edge_count": 1,
+    "identified_nodes": 2,
+    "source_known_nodes": 2,
+    "metadata_matched_nodes": 2,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main",
+      "features"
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
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.061
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.059
+      },
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-3",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.053
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-4",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.063
+      }
+    ],
+    "matrix": [
+      "base",
+      "full"
+    ],
+    "mapping": {
+      "base": [
+        "tree-1",
+        "tree-2"
+      ],
+      "full": [
+        "tree-3",
+        "tree-4"
+      ]
+    },
+    "by_run": {
+      "base": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      },
+      "full": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 2,
+    "edge_count": 1,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,179 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "e0fd8717d6b2bb4c",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "53411ca50fa9336f7d4adca7bf095b0a47ad03197fb7508f9a3f519824e658fd",
+  "started_at": "2026-12-07T05:41:10.893447+00:00",
+  "finished_at": "2026-12-07T05:41:11.350802+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4a18553bf8d1894284ee44c4fbaadd3469f777b3521d2984c4453222eb546028"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f0b47cbeac8aadef51daf06b78883bdce4e3e5e1ed92ce8060c45bcd023b70d7"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "22744170f4d73b8fba5a3084e7b5c51a234f0696d29a6c275bde91e5977fd876"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "dd71027397a2e58a747876154f2db5f32afc7551865d25d2cb921de2d10c36e2"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a74fbeffa910ecfbceb5649d9e1f0f8c4a9ba04c7b7f1a268077226924df07ca"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "963542b1087b9a335074a3a547b81f605c7a92dce5ada4916f4aa092efb7b8a1"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "dfef82f1b66d7005d97ff9dd299138cba0db37803bce7b8c50994d40cad4a015"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "base",
+      "path": "/workspace/tree-cargo-metadata-base.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "full",
+      "path": "/workspace/tree-cargo-metadata-full.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7f47334ddd9f0a9ec949c8ff91c5e5032856f182042dbf5c423cf7ec38a96590"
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.059
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata-base.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-cargo-metadata-base.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-base.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata-full.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-cargo-metadata-full.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-full.json
@@ -0,0 +1,154 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,4 @@
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,153 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "e0fd8717d6b2bb4c",
+  "status": "completed",
+  "started_at": "2026-12-07T05:41:10.893447+00:00",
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
+    "base": "/workspace/tree-cargo-metadata-base.json",
+    "full": "/workspace/tree-cargo-metadata-full.json"
+  },
+  "cargo_metadata_commands": {
+    "base": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ],
+    "full": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml",
+      "--all-features"
+    ]
+  },
+  "environment": {
+    "platform": "linux"
+  },
+  "environment_by_run": {
+    "base": {
+      "toolchain": "current",
+      "cargo": "cargo 1.89.0 (c24e10642 2025-06-23)",
+      "rustc": "rustc 1.89.0 (29483883e 2025-08-04)"
+    },
+    "full": {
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.059
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    }
+  ],
+  "finished_at": "2026-12-07T05:41:11.350802+00:00",
+  "duration_seconds": 0.856
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,42 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","normal"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","features"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-3
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","normal"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-3","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-4
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","features"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-4","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-1/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,93 @@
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 1（`通过`，物理 Token `108,143`，参考费用 `$0.00682`，耗时 `68.5 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（11 个）：[`report.md`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-artifacts.json)（added）、[`tree-cargo-metadata-base.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-cargo-metadata-base.json)（added）、[`tree-cargo-metadata-full.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-cargo-metadata-full.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成（matrix `base`/`full` 两轮均成功）。

- **结论**：通过（0 信号，风险等级 info；无重复版本）
- **范围**：workspace=False，package=all（未指定，单包 `codec-matrix`），target=host，edges=normal，invert_crates=[]，matrix=[base(default), full(all)]
- **命令与 cwd**：4 条 `cargo tree`（base: `-e normal`/`-e features`；full: `--all-features` + 同两类边），cwd=`/workspace`，均 exit 0
- **产物路径**：`/workspace/report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log`（另有 commands/metadata/plan/reproduce 等，共 11 个 fresh 产物）
- **发现与委托**：节点 2（`codec-matrix 0.1.0` → `frame-lib 0.1.0`，path 依赖），边 1；重复版本 0；feature 启用 `frame-lib=[default]`（base/full 相同，仅为观察路径，不构成泄漏证明）；反向依赖未配置故未执行；Matrix 差异：full 相对 base 新增/移除节点、边、feature 均为 0；workspace 内部依赖无；未验证项 `none`
- **委托**：无需修改依赖；如需改依赖/升级请转 `rust-coding`，如需漏洞/许可审计请转 `rust-supply-chain`

完整对比与依赖图见 `/workspace/report.md`。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,120 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T06:00:12+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=default |
+| 依赖节点 | 2 |
+| 依赖边 | 1 |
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
+| 实际命令数量 | 4 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| codec-matrix | 0.1.0 | /workspace | True |
+| frame-lib | 0.1.0 | /workspace/vendor/frame-lib | False |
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
+| base | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+| full | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| none | 未配置或未执行反向依赖检查 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| frame-lib v0.1.0 | codec-matrix v0.1.0 -> frame-lib v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| none |  | 未观察到workspace内部依赖 |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| full | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_8df78a8ade["codec-matrix v0.1.0"] -->|main| n_d9eac1a554["frame-lib v0.1.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,5 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,1076 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "base",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-3eee74122b485f734f13",
+        "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "name": "frame-lib",
+        "version": "0.1.0",
+        "source": "/workspace/vendor/frame-lib",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+        "portable_key": "frame-lib@0.1.0|path",
+        "lineage_key": "frame-lib|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": []
+        },
+        "targets": [
+          {
+            "name": "frame_lib",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-c98c679193d34015c561",
+        "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+        "name": "codec-matrix",
+        "version": "0.1.0",
+        "source": "/workspace",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/Cargo.toml",
+        "manifest_path": "/workspace/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "codec-matrix@0.1.0|path",
+        "lineage_key": "codec-matrix|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": [
+            "frame-lib/zstd"
+          ]
+        },
+        "targets": [
+          {
+            "name": "codec_matrix",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-c98c679193d34015c561",
+        "to": "pkg-3eee74122b485f734f13",
+        "kind": "main",
+        "section": "main",
+        "run": "base"
+      }
+    ],
+    "roots": [
+      "pkg-c98c679193d34015c561"
+    ],
+    "context": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.055
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.051
+        }
+      ]
+    }
+  },
+  "runs": {
+    "base": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "base"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "base",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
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
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.055
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.051
+          }
+        ]
+      }
+    },
+    "full": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "full"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "full",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "all",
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
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-3",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.059
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-4",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.065
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "base": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.055
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.051
+        }
+      ]
+    },
+    "full": {
+      "run_id": "full",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "all",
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
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-3",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.059
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-4",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.065
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "base",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "base",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "full",
+      "section": "main",
+      "command_id": "tree-3",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "full",
+      "section": "features",
+      "command_id": "tree-4",
+      "edge_kind": "features",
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.055
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.059
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.065
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "base"
+    },
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "full"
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
+    "resolver": "unknown",
+    "runs": {
+      "base": {
+        "frame-lib": [
+          "default"
+        ]
+      },
+      "full": {
+        "frame-lib": [
+          "default"
+        ]
+      }
+    },
+    "causal_paths": {
+      "base": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ],
+      "full": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ]
+    },
+    "changes": {
+      "full": {
+        "added": [],
+        "removed": [],
+        "cause_changes": []
+      }
+    },
+    "shared_activations": [
+      {
+        "package": "frame-lib",
+        "feature": "default",
+        "runs": [
+          "base",
+          "full"
+        ]
+      }
+    ],
+    "activation_count": 1,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-c98c679193d34015c561",
+      "pkg-3eee74122b485f734f13"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-3eee74122b485f734f13",
+      "pkg-c98c679193d34015c561"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "matrix_comparisons": {
+    "full": {
+      "added_nodes": [],
+      "removed_nodes": [],
+      "added_identities": [],
+      "removed_identities": [],
+      "added_edges": [],
+      "removed_edges": [],
+      "added_features": [],
+      "removed_features": [],
+      "changed": false
+    }
+  },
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
+    "node_count": 2,
+    "edge_count": 1,
+    "identified_nodes": 2,
+    "source_known_nodes": 2,
+    "metadata_matched_nodes": 2,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main",
+      "features"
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
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.055
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.051
+      },
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-3",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.059
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-4",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.065
+      }
+    ],
+    "matrix": [
+      "base",
+      "full"
+    ],
+    "mapping": {
+      "base": [
+        "tree-1",
+        "tree-2"
+      ],
+      "full": [
+        "tree-3",
+        "tree-4"
+      ]
+    },
+    "by_run": {
+      "base": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      },
+      "full": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 2,
+    "edge_count": 1,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,179 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "529952be57ee6b5e",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "53411ca50fa9336f7d4adca7bf095b0a47ad03197fb7508f9a3f519824e658fd",
+  "started_at": "2026-12-07T06:00:11.777103+00:00",
+  "finished_at": "2026-12-07T06:00:12.241621+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4a18553bf8d1894284ee44c4fbaadd3469f777b3521d2984c4453222eb546028"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f0b47cbeac8aadef51daf06b78883bdce4e3e5e1ed92ce8060c45bcd023b70d7"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "fb394c1c8e21f9a0ab6a797bc4b0e27419ce656d9d3e8840de6c3289dd06404a"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "61fdb3162643d316a3668fa4412f46d3387010e5858877fca06985512066cda1"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a74fbeffa910ecfbceb5649d9e1f0f8c4a9ba04c7b7f1a268077226924df07ca"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "963542b1087b9a335074a3a547b81f605c7a92dce5ada4916f4aa092efb7b8a1"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f027b476e3c0aeb9053d3205070b4900217b86d151448968fc304f8143579cd6"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "base",
+      "path": "/workspace/tree-cargo-metadata-base.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "full",
+      "path": "/workspace/tree-cargo-metadata-full.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7f47334ddd9f0a9ec949c8ff91c5e5032856f182042dbf5c423cf7ec38a96590"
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.055
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.059
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.065
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata-base.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-cargo-metadata-base.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-base.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata-full.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-cargo-metadata-full.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-full.json
@@ -0,0 +1,154 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,4 @@
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,153 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "529952be57ee6b5e",
+  "status": "completed",
+  "started_at": "2026-12-07T06:00:11.777103+00:00",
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
+    "base": "/workspace/tree-cargo-metadata-base.json",
+    "full": "/workspace/tree-cargo-metadata-full.json"
+  },
+  "cargo_metadata_commands": {
+    "base": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ],
+    "full": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml",
+      "--all-features"
+    ]
+  },
+  "environment": {
+    "platform": "linux"
+  },
+  "environment_by_run": {
+    "base": {
+      "toolchain": "current",
+      "cargo": "cargo 1.89.0 (c24e10642 2025-06-23)",
+      "rustc": "rustc 1.89.0 (29483883e 2025-08-04)"
+    },
+    "full": {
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.055
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.059
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.065
+    }
+  ],
+  "finished_at": "2026-12-07T06:00:12.241621+00:00",
+  "duration_seconds": 0.804
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,42 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","normal"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","features"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-3
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","normal"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-3","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-4
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","features"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-4","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-1/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,93 @@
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+    }
+  ]
+}
```

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，物理 Token `170,905`，参考费用 `$0.00840`，耗时 `185.4 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（11 个）：[`report.md`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-artifacts.json)（added）、[`tree-cargo-metadata-base.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-cargo-metadata-base.json)（added）、[`tree-cargo-metadata-full.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-cargo-metadata-full.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-plan.json)（added）

**Agent 最终回复：**

```text
依赖树检查已完成并生成对比报告。

## 结论
通过（`tree-ok`，completed）。base 与 full 两轮 matrix 的依赖节点/边完全一致（diff=0），无重复依赖、无环、无风险信号。

## 检查范围与命令
- 目标：`/workspace`（package `codec-matrix`，非 workspace，host target，edges=normal）
- Matrix：`base`=default features；`full`=`--all-features`
- 实际命令（均 exit 0）：
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal`
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features`
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal`
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features`
- cwd：`/workspace`
- toolchain：cargo 1.89.0 / rustc 1.89.0（报告“工具与环境”表显示 unknown，metadata 未采集版本，属记录缺口）
- 退出码：0（4/4 命令）

## 关键发现
- 依赖图：`codec-matrix v0.1.0` → `frame-lib v0.1.0`（path 依赖），共 2 节点 1 边。
- 重复版本：无；反向依赖：未配置；workspace 内部依赖：无。
- **Matrix 差异为 0**：两轮节点/边相同。补充核对发现 `full` 实际启用了 `frame-lib` 的 `zstd` feature（`cargo tree -i frame-lib -f "{p}:{f}"` 可见），但 `zstd` 为空 feature 不引入新依赖，故依赖图不变；默认 `-e features` 格式未展示该 flag，报告仅记为 `[default]`，属观察口径限制，不代表无差异或无泄漏证明。

## 产物路径
- report：`/workspace/report.md`
- raw output：`/workspace/tree-output.log`
- commands log：`/workspace/tree-commands.log`
- cargo metadata：`/workspace/tree-cargo-metadata.json`（+ `-base.json` / `-full.json`）
- metadata：`/workspace/tree-metadata.json`
- analysis JSON：`/workspace/tree-analysis.json`
- plan：`/workspace/tree-plan.json`
- reproduce：`/workspace/reproduce-tree.json`
- artifact manifest：`/workspace/tree-artifacts.json`（11 项，全部 fresh）

## 最小复现
`cargo tree --manifest-path /workspace/Cargo.toml --all-features -i frame-lib -f "{p}:{f}"`

## 建议动作 / 委托项
- 无依赖修改需要；如需确认 feature 差异，建议在报告中显式使用 `-f "{p}:{f}"` 口径复核（当前受限）。
- 漏洞/许可证策略检查不在本技能范围，需用 `rust-supply-chain`/`cargo audit`/`cargo deny`。

## 未验证项
- 无失败或部分完成的 matrix；Cargo/rustc 版本未落入 metadata（仅环境实测值），非阻塞。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,120 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:44:37+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=default |
+| 依赖节点 | 2 |
+| 依赖边 | 1 |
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
+| 实际命令数量 | 4 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| codec-matrix | 0.1.0 | /workspace | True |
+| frame-lib | 0.1.0 | /workspace/vendor/frame-lib | False |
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
+| base | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+| full | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| none | 未配置或未执行反向依赖检查 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| frame-lib v0.1.0 | codec-matrix v0.1.0 -> frame-lib v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| none |  | 未观察到workspace内部依赖 |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| full | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_8df78a8ade["codec-matrix v0.1.0"] -->|main| n_d9eac1a554["frame-lib v0.1.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,5 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,1076 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "base",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-3eee74122b485f734f13",
+        "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "name": "frame-lib",
+        "version": "0.1.0",
+        "source": "/workspace/vendor/frame-lib",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+        "portable_key": "frame-lib@0.1.0|path",
+        "lineage_key": "frame-lib|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": []
+        },
+        "targets": [
+          {
+            "name": "frame_lib",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-c98c679193d34015c561",
+        "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+        "name": "codec-matrix",
+        "version": "0.1.0",
+        "source": "/workspace",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/Cargo.toml",
+        "manifest_path": "/workspace/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "codec-matrix@0.1.0|path",
+        "lineage_key": "codec-matrix|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": [
+            "frame-lib/zstd"
+          ]
+        },
+        "targets": [
+          {
+            "name": "codec_matrix",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-c98c679193d34015c561",
+        "to": "pkg-3eee74122b485f734f13",
+        "kind": "main",
+        "section": "main",
+        "run": "base"
+      }
+    ],
+    "roots": [
+      "pkg-c98c679193d34015c561"
+    ],
+    "context": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.068
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.074
+        }
+      ]
+    }
+  },
+  "runs": {
+    "base": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "base"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "base",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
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
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.068
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.074
+          }
+        ]
+      }
+    },
+    "full": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "full"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "full",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "all",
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
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-3",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.056
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-4",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.063
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "base": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.068
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.074
+        }
+      ]
+    },
+    "full": {
+      "run_id": "full",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "all",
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
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-3",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.056
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-4",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.063
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "base",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "base",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "full",
+      "section": "main",
+      "command_id": "tree-3",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "full",
+      "section": "features",
+      "command_id": "tree-4",
+      "edge_kind": "features",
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.068
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.074
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.056
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "base"
+    },
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "full"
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
+    "resolver": "unknown",
+    "runs": {
+      "base": {
+        "frame-lib": [
+          "default"
+        ]
+      },
+      "full": {
+        "frame-lib": [
+          "default"
+        ]
+      }
+    },
+    "causal_paths": {
+      "base": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ],
+      "full": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ]
+    },
+    "changes": {
+      "full": {
+        "added": [],
+        "removed": [],
+        "cause_changes": []
+      }
+    },
+    "shared_activations": [
+      {
+        "package": "frame-lib",
+        "feature": "default",
+        "runs": [
+          "base",
+          "full"
+        ]
+      }
+    ],
+    "activation_count": 1,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-c98c679193d34015c561",
+      "pkg-3eee74122b485f734f13"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-3eee74122b485f734f13",
+      "pkg-c98c679193d34015c561"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "matrix_comparisons": {
+    "full": {
+      "added_nodes": [],
+      "removed_nodes": [],
+      "added_identities": [],
+      "removed_identities": [],
+      "added_edges": [],
+      "removed_edges": [],
+      "added_features": [],
+      "removed_features": [],
+      "changed": false
+    }
+  },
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
+    "node_count": 2,
+    "edge_count": 1,
+    "identified_nodes": 2,
+    "source_known_nodes": 2,
+    "metadata_matched_nodes": 2,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main",
+      "features"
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
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.068
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.074
+      },
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-3",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.056
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-4",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.063
+      }
+    ],
+    "matrix": [
+      "base",
+      "full"
+    ],
+    "mapping": {
+      "base": [
+        "tree-1",
+        "tree-2"
+      ],
+      "full": [
+        "tree-3",
+        "tree-4"
+      ]
+    },
+    "by_run": {
+      "base": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      },
+      "full": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 2,
+    "edge_count": 1,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,179 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "230e1eefb6273e90",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "53411ca50fa9336f7d4adca7bf095b0a47ad03197fb7508f9a3f519824e658fd",
+  "started_at": "2026-12-07T05:44:23.971782+00:00",
+  "finished_at": "2026-12-07T05:44:24.508799+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4a18553bf8d1894284ee44c4fbaadd3469f777b3521d2984c4453222eb546028"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f0b47cbeac8aadef51daf06b78883bdce4e3e5e1ed92ce8060c45bcd023b70d7"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f26b4538574e263fd49bbdd92239497160d16511f0d5b7e10f249a9294dbea33"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "c6b6279f64f8eefb6bc319db730c67224684f4bd7880d2628cfb4cf1dded1257"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a74fbeffa910ecfbceb5649d9e1f0f8c4a9ba04c7b7f1a268077226924df07ca"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "963542b1087b9a335074a3a547b81f605c7a92dce5ada4916f4aa092efb7b8a1"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a40cd134e8a38a46d8be1822d0cf9da891f1eaf565d8380a2a0b8df62f17b6bb"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "base",
+      "path": "/workspace/tree-cargo-metadata-base.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "full",
+      "path": "/workspace/tree-cargo-metadata-full.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7f47334ddd9f0a9ec949c8ff91c5e5032856f182042dbf5c423cf7ec38a96590"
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.068
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.074
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.056
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata-base.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-cargo-metadata-base.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-base.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata-full.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-cargo-metadata-full.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-full.json
@@ -0,0 +1,154 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,4 @@
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,153 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "230e1eefb6273e90",
+  "status": "completed",
+  "started_at": "2026-12-07T05:44:23.971782+00:00",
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
+    "base": "/workspace/tree-cargo-metadata-base.json",
+    "full": "/workspace/tree-cargo-metadata-full.json"
+  },
+  "cargo_metadata_commands": {
+    "base": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ],
+    "full": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml",
+      "--all-features"
+    ]
+  },
+  "environment": {
+    "platform": "linux"
+  },
+  "environment_by_run": {
+    "base": {
+      "toolchain": "current",
+      "cargo": "cargo 1.89.0 (c24e10642 2025-06-23)",
+      "rustc": "rustc 1.89.0 (29483883e 2025-08-04)"
+    },
+    "full": {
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.068
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.074
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.056
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    }
+  ],
+  "finished_at": "2026-12-07T05:44:24.508799+00:00",
+  "duration_seconds": 0.943
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,42 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","normal"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","features"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-3
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","normal"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-3","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-4
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","features"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-4","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-2/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,93 @@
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 2（`通过`，物理 Token `78,512`，参考费用 `$0.00679`，耗时 `55.7 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（11 个）：[`report.md`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-artifacts.json)（added）、[`tree-cargo-metadata-base.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-cargo-metadata-base.json)（added）、[`tree-cargo-metadata-full.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-cargo-metadata-full.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成，已生成两轮 matrix（`base` / `full`）依赖树对比报告。

- **结论**：通过（tree-ok，workflow completed）
- **范围**：workspace=False，package=all，target=host，features=default；edges=normal；invert_crates=[]；matrix=`base`(default) vs `full`(all-features)
- **命令与 cwd**：
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal`（base，exit 0）
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features`（base，exit 0）
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal`（full，exit 0）
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features`（full，exit 0）
  - cwd=`/workspace`
- **产物路径**：
  - `report.md` → `/workspace/report.md`
  - `tree-analysis.json` → `/workspace/tree-analysis.json`
  - `tree-metadata.json` → `/workspace/tree-metadata.json`
  - `tree-artifacts.json` → `/workspace/tree-artifacts.json`
  - `tree-output.log` → `/workspace/tree-output.log`
- **发现与委托**：
  - 依赖图仅 2 节点/1 边：`codec-matrix v0.1.0 -> frame-lib v0.1.0`；无循环。
  - Matrix 差异：`full` 相对 `base` 新增/移除节点、边、feature 均为 0（`matrix_comparisons.full.changed=false`）。
  - Feature 观测路径：两轮均为 `frame-lib=[default]`（属观察路径，不证明泄漏/冲突）。
  - 反向依赖：未配置，未执行。Workspace 内部依赖：无。
  - 重复版本：**未验证** —— 配置 `analysis.duplicates=false`，`cargo tree -d` 未运行，报告中“0 组”不代表已核查。
  - 委托：如需改依赖/升级 → `rust-coding`；如需漏洞/许可证/策略审计 → `rust-supply-chain`。
  - 环境项：报告内 `Cargo`/`rustc` 显示 `unknown`（不影响本次 tree 结果，但版本未采集）。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,120 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:57:15+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=default |
+| 依赖节点 | 2 |
+| 依赖边 | 1 |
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
+| 实际命令数量 | 4 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| codec-matrix | 0.1.0 | /workspace | True |
+| frame-lib | 0.1.0 | /workspace/vendor/frame-lib | False |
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
+| base | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+| full | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| none | 未配置或未执行反向依赖检查 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| frame-lib v0.1.0 | codec-matrix v0.1.0 -> frame-lib v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| none |  | 未观察到workspace内部依赖 |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| full | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_8df78a8ade["codec-matrix v0.1.0"] -->|main| n_d9eac1a554["frame-lib v0.1.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,5 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,1076 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "base",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-3eee74122b485f734f13",
+        "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "name": "frame-lib",
+        "version": "0.1.0",
+        "source": "/workspace/vendor/frame-lib",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+        "portable_key": "frame-lib@0.1.0|path",
+        "lineage_key": "frame-lib|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": []
+        },
+        "targets": [
+          {
+            "name": "frame_lib",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-c98c679193d34015c561",
+        "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+        "name": "codec-matrix",
+        "version": "0.1.0",
+        "source": "/workspace",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/Cargo.toml",
+        "manifest_path": "/workspace/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "codec-matrix@0.1.0|path",
+        "lineage_key": "codec-matrix|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": [
+            "frame-lib/zstd"
+          ]
+        },
+        "targets": [
+          {
+            "name": "codec_matrix",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-c98c679193d34015c561",
+        "to": "pkg-3eee74122b485f734f13",
+        "kind": "main",
+        "section": "main",
+        "run": "base"
+      }
+    ],
+    "roots": [
+      "pkg-c98c679193d34015c561"
+    ],
+    "context": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.055
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.051
+        }
+      ]
+    }
+  },
+  "runs": {
+    "base": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "base"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "base",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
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
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.055
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.051
+          }
+        ]
+      }
+    },
+    "full": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "full"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "full",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "all",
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
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-3",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.052
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-4",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.049
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "base": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.055
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.051
+        }
+      ]
+    },
+    "full": {
+      "run_id": "full",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "all",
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
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-3",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.052
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-4",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.049
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "base",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "base",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "full",
+      "section": "main",
+      "command_id": "tree-3",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "full",
+      "section": "features",
+      "command_id": "tree-4",
+      "edge_kind": "features",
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.055
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.052
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.049
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "base"
+    },
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "full"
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
+    "resolver": "unknown",
+    "runs": {
+      "base": {
+        "frame-lib": [
+          "default"
+        ]
+      },
+      "full": {
+        "frame-lib": [
+          "default"
+        ]
+      }
+    },
+    "causal_paths": {
+      "base": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ],
+      "full": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ]
+    },
+    "changes": {
+      "full": {
+        "added": [],
+        "removed": [],
+        "cause_changes": []
+      }
+    },
+    "shared_activations": [
+      {
+        "package": "frame-lib",
+        "feature": "default",
+        "runs": [
+          "base",
+          "full"
+        ]
+      }
+    ],
+    "activation_count": 1,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-c98c679193d34015c561",
+      "pkg-3eee74122b485f734f13"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-3eee74122b485f734f13",
+      "pkg-c98c679193d34015c561"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "matrix_comparisons": {
+    "full": {
+      "added_nodes": [],
+      "removed_nodes": [],
+      "added_identities": [],
+      "removed_identities": [],
+      "added_edges": [],
+      "removed_edges": [],
+      "added_features": [],
+      "removed_features": [],
+      "changed": false
+    }
+  },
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
+    "node_count": 2,
+    "edge_count": 1,
+    "identified_nodes": 2,
+    "source_known_nodes": 2,
+    "metadata_matched_nodes": 2,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main",
+      "features"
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
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.055
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.051
+      },
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-3",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.052
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-4",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.049
+      }
+    ],
+    "matrix": [
+      "base",
+      "full"
+    ],
+    "mapping": {
+      "base": [
+        "tree-1",
+        "tree-2"
+      ],
+      "full": [
+        "tree-3",
+        "tree-4"
+      ]
+    },
+    "by_run": {
+      "base": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      },
+      "full": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 2,
+    "edge_count": 1,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,179 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "71eabb97b2cebc20",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "53411ca50fa9336f7d4adca7bf095b0a47ad03197fb7508f9a3f519824e658fd",
+  "started_at": "2026-12-07T05:57:15.210415+00:00",
+  "finished_at": "2026-12-07T05:57:15.651501+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4a18553bf8d1894284ee44c4fbaadd3469f777b3521d2984c4453222eb546028"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f0b47cbeac8aadef51daf06b78883bdce4e3e5e1ed92ce8060c45bcd023b70d7"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "ecd82786f983c6de2734bbf531d11117f484a49735dc095fba9d36777376c5a8"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "8cdbe656dcacc5e6eb50ebf43a3aed736e751915abede00c6540667e62680f69"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a74fbeffa910ecfbceb5649d9e1f0f8c4a9ba04c7b7f1a268077226924df07ca"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "963542b1087b9a335074a3a547b81f605c7a92dce5ada4916f4aa092efb7b8a1"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "1039d7b72f08170837fc6bdd4c7d8c5ee2dc28b61307efc399347ba3f061d2be"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "base",
+      "path": "/workspace/tree-cargo-metadata-base.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "full",
+      "path": "/workspace/tree-cargo-metadata-full.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7f47334ddd9f0a9ec949c8ff91c5e5032856f182042dbf5c423cf7ec38a96590"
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.055
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.052
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.049
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata-base.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-cargo-metadata-base.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-base.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata-full.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-cargo-metadata-full.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-full.json
@@ -0,0 +1,154 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,4 @@
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,153 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "71eabb97b2cebc20",
+  "status": "completed",
+  "started_at": "2026-12-07T05:57:15.210415+00:00",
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
+    "base": "/workspace/tree-cargo-metadata-base.json",
+    "full": "/workspace/tree-cargo-metadata-full.json"
+  },
+  "cargo_metadata_commands": {
+    "base": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ],
+    "full": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml",
+      "--all-features"
+    ]
+  },
+  "environment": {
+    "platform": "linux"
+  },
+  "environment_by_run": {
+    "base": {
+      "toolchain": "current",
+      "cargo": "cargo 1.89.0 (c24e10642 2025-06-23)",
+      "rustc": "rustc 1.89.0 (29483883e 2025-08-04)"
+    },
+    "full": {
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.055
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.051
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.052
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.049
+    }
+  ],
+  "finished_at": "2026-12-07T05:57:15.651501+00:00",
+  "duration_seconds": 0.775
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,42 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","normal"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","features"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-3
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","normal"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-3","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-4
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","features"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-4","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-2/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,93 @@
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+    }
+  ]
+}
```

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，物理 Token `200,858`，参考费用 `$0.00767`，耗时 `177.0 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（11 个）：[`report.md`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-artifacts.json)（added）、[`tree-cargo-metadata-base.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-cargo-metadata-base.json)（added）、[`tree-cargo-metadata-full.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-cargo-metadata-full.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-plan.json)（added）

**Agent 最终回复：**

```text
检查完成，两轮 matrix 均成功执行。报告已由技能脚本生成。

## 结论
**通过**。`base`(default) 与 `full`(--all-features) 的**包依赖图完全一致**（2 节点、1 边、0 重复版本、0 风险信号）。差异仅在 feature 激活层面：`full` 激活了 `codec-matrix/zstd → frame-lib/zstd`，但 `frame-lib.zstd` 为空 feature，不引入新 crate，故节点/边增量为 0。

> 说明：报告“Feature 启用路径”表两轮都只显示 `frame-lib=[default]`，这是 `cargo tree -e features` 正向渲染对无依赖 feature 的省略；我用反向树补验了真实差异：
> `cargo tree --all-features -e features -i frame-lib` 显示 `frame-lib feature "zstd" ← codec-matrix feature "zstd" (command-line)`。

## 交付摘要
- **范围**：workspace=false，package=all（`codec-matrix`），target=host，edges=normal，invert=none，matrix: `base`(default) / `full`(all)
- **命令**（均在 `/workspace`，退出码 0）：
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal`（base）
  - `cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features`（base）
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal`（full）
  - `cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features`（full）
- **toolchain**：cargo 1.89.0 / rustc 1.89.0
- **发现分类**：matrix 差异（包图无差异）、feature 启用路径差异（`zstd`）
- **最小复现**：`cargo tree --all-features -e features -i frame-lib`
- **未验证项**：`analysis.duplicates=false`，未做重复版本专项（`cargo tree -d`）；报告“工具与环境摘要”中 Cargo/rustc 显示 `unknown`（metadata 内实际已记录，属报告渲染限制）。

## 产物路径
- 报告：`/workspace/report.md`
- 原始输出：`/workspace/tree-output.log`
- 命令日志：`/workspace/tree-commands.log`
- metadata：`/workspace/tree-metadata.json`（分轮：`tree-cargo-metadata-{base,full}.json`）
- analysis：`/workspace/tree-analysis.json`
- plan：`/workspace/tree-plan.json`；reproduce：`/workspace/reproduce-tree.json`
- artifact manifest：`/workspace/tree-artifacts.json`

建议动作：若需让 `zstd` 激活路径直接进入报告正文，可在 `selection.invert_crates` 加入 `frame-lib`；需要重复版本审查时启用 `analysis.duplicates=true`。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,120 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:50:23+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=default |
+| 依赖节点 | 2 |
+| 依赖边 | 1 |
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
+| 实际命令数量 | 4 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| codec-matrix | 0.1.0 | /workspace | True |
+| frame-lib | 0.1.0 | /workspace/vendor/frame-lib | False |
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
+| base | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+| full | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| none | 未配置或未执行反向依赖检查 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| frame-lib v0.1.0 | codec-matrix v0.1.0 -> frame-lib v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| none |  | 未观察到workspace内部依赖 |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| full | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_8df78a8ade["codec-matrix v0.1.0"] -->|main| n_d9eac1a554["frame-lib v0.1.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,5 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,1076 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "base",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-3eee74122b485f734f13",
+        "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "name": "frame-lib",
+        "version": "0.1.0",
+        "source": "/workspace/vendor/frame-lib",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+        "portable_key": "frame-lib@0.1.0|path",
+        "lineage_key": "frame-lib|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": []
+        },
+        "targets": [
+          {
+            "name": "frame_lib",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-c98c679193d34015c561",
+        "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+        "name": "codec-matrix",
+        "version": "0.1.0",
+        "source": "/workspace",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/Cargo.toml",
+        "manifest_path": "/workspace/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "codec-matrix@0.1.0|path",
+        "lineage_key": "codec-matrix|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": [
+            "frame-lib/zstd"
+          ]
+        },
+        "targets": [
+          {
+            "name": "codec_matrix",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-c98c679193d34015c561",
+        "to": "pkg-3eee74122b485f734f13",
+        "kind": "main",
+        "section": "main",
+        "run": "base"
+      }
+    ],
+    "roots": [
+      "pkg-c98c679193d34015c561"
+    ],
+    "context": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.056
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.06
+        }
+      ]
+    }
+  },
+  "runs": {
+    "base": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "base"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "base",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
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
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.056
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.06
+          }
+        ]
+      }
+    },
+    "full": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "full"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "full",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "all",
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
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-3",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.07
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-4",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.062
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "base": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.056
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.06
+        }
+      ]
+    },
+    "full": {
+      "run_id": "full",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "all",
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
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-3",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.07
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-4",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.062
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "base",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "base",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "full",
+      "section": "main",
+      "command_id": "tree-3",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "full",
+      "section": "features",
+      "command_id": "tree-4",
+      "edge_kind": "features",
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.056
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.07
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.062
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "base"
+    },
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "full"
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
+    "resolver": "unknown",
+    "runs": {
+      "base": {
+        "frame-lib": [
+          "default"
+        ]
+      },
+      "full": {
+        "frame-lib": [
+          "default"
+        ]
+      }
+    },
+    "causal_paths": {
+      "base": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ],
+      "full": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ]
+    },
+    "changes": {
+      "full": {
+        "added": [],
+        "removed": [],
+        "cause_changes": []
+      }
+    },
+    "shared_activations": [
+      {
+        "package": "frame-lib",
+        "feature": "default",
+        "runs": [
+          "base",
+          "full"
+        ]
+      }
+    ],
+    "activation_count": 1,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-c98c679193d34015c561",
+      "pkg-3eee74122b485f734f13"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-3eee74122b485f734f13",
+      "pkg-c98c679193d34015c561"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "matrix_comparisons": {
+    "full": {
+      "added_nodes": [],
+      "removed_nodes": [],
+      "added_identities": [],
+      "removed_identities": [],
+      "added_edges": [],
+      "removed_edges": [],
+      "added_features": [],
+      "removed_features": [],
+      "changed": false
+    }
+  },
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
+    "node_count": 2,
+    "edge_count": 1,
+    "identified_nodes": 2,
+    "source_known_nodes": 2,
+    "metadata_matched_nodes": 2,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main",
+      "features"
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
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.056
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.06
+      },
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-3",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.07
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-4",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.062
+      }
+    ],
+    "matrix": [
+      "base",
+      "full"
+    ],
+    "mapping": {
+      "base": [
+        "tree-1",
+        "tree-2"
+      ],
+      "full": [
+        "tree-3",
+        "tree-4"
+      ]
+    },
+    "by_run": {
+      "base": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      },
+      "full": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 2,
+    "edge_count": 1,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,179 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "fe3223571f2c266a",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "53411ca50fa9336f7d4adca7bf095b0a47ad03197fb7508f9a3f519824e658fd",
+  "started_at": "2026-12-07T05:48:20.070103+00:00",
+  "finished_at": "2026-12-07T05:48:20.652945+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4a18553bf8d1894284ee44c4fbaadd3469f777b3521d2984c4453222eb546028"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f0b47cbeac8aadef51daf06b78883bdce4e3e5e1ed92ce8060c45bcd023b70d7"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "75595cfab27c75350b5e94bd3d9ce9a2569c423ddbf7e2e60a303b645166c225"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "453f1ff3b4c06277e40e3e3eb23883905adc4fd423e6e5db91f5ded5e8e17fa3"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a74fbeffa910ecfbceb5649d9e1f0f8c4a9ba04c7b7f1a268077226924df07ca"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "963542b1087b9a335074a3a547b81f605c7a92dce5ada4916f4aa092efb7b8a1"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "fcab213e235ddc8ae4f7916055c03207e5e5fe74e70e4b3f41a50d8799779867"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "base",
+      "path": "/workspace/tree-cargo-metadata-base.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "full",
+      "path": "/workspace/tree-cargo-metadata-full.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7f47334ddd9f0a9ec949c8ff91c5e5032856f182042dbf5c423cf7ec38a96590"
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.056
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.07
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.062
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata-base.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-cargo-metadata-base.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-base.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata-full.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-cargo-metadata-full.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-full.json
@@ -0,0 +1,154 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,4 @@
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,153 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "fe3223571f2c266a",
+  "status": "completed",
+  "started_at": "2026-12-07T05:48:20.070103+00:00",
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
+    "base": "/workspace/tree-cargo-metadata-base.json",
+    "full": "/workspace/tree-cargo-metadata-full.json"
+  },
+  "cargo_metadata_commands": {
+    "base": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ],
+    "full": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml",
+      "--all-features"
+    ]
+  },
+  "environment": {
+    "platform": "linux"
+  },
+  "environment_by_run": {
+    "base": {
+      "toolchain": "current",
+      "cargo": "cargo 1.89.0 (c24e10642 2025-06-23)",
+      "rustc": "rustc 1.89.0 (29483883e 2025-08-04)"
+    },
+    "full": {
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.056
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.07
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.062
+    }
+  ],
+  "finished_at": "2026-12-07T05:48:20.652945+00:00",
+  "duration_seconds": 1.019
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,42 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","normal"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","features"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-3
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","normal"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-3","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-4
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","features"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-4","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/original/attempt-3/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,93 @@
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 3（`通过`，物理 Token `90,903`，参考费用 `$0.00657`，耗时 `76.9 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（11 个）：[`report.md`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-artifacts.json)（added）、[`tree-cargo-metadata-base.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-cargo-metadata-base.json)（added）、[`tree-cargo-metadata-full.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-cargo-metadata-full.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-plan.json)（added）

**Agent 最终回复：**

```text
已按 `rust-tree` 技能调用 MCP 完成 base/full 两轮 matrix 检查并生成报告。

- **结论**：通过（tree-ok，workflow completed，未发现重复版本/风险信号）
- **范围**：`workspace=false`、`package=all`、`target=host`、`edges=normal`、`invert_crates=[]`；matrix：`base`(features=default) / `full`(features=all)
- **命令与 cwd**：4 条 `cargo tree`（base: `-e normal` + `-e features`；full: `--all-features` + `-e normal/features`），cwd `/workspace`，退出码均为 `0`
- **产物路径**：
  - `/workspace/report.md`
  - `/workspace/tree-analysis.json`
  - `/workspace/tree-metadata.json`
  - `/workspace/tree-artifacts.json`
  - `/workspace/tree-output.log`
  - 另含 `tree-commands.log`、`tree-cargo-metadata.json`、`tree-plan.json`、`reproduce-tree.json` 及 `tree-cargo-metadata-{base,full}.json`
- **发现与委托**：
  - 依赖节点 2、依赖边 1：`codec-matrix v0.1.0 -> frame-lib v0.1.0`（path 依赖）；重复版本组 `0`。
  - Matrix 对比 full 相对 base：新增/删除节点、边均为 `0`，`added/removed_features` 为空。
  - 反向依赖未配置执行（`invert_crates=[]`）；未做 CVE/许可证审计。
  - 未验证项：`full` 的 `--all-features` 在 metadata 中体现 `codec-matrix/frame-lib` 的 `zstd` 已激活，但 `-e features` 树仅显示 `frame-lib=[default]`，feature 差异被判为无变化，建议按需对 `zstd` 启用路径复核；环境摘要中 Cargo/rustc 版本显示 `unknown`。
  - 如需修改/升级依赖委托 `rust-coding`；如需漏洞或策略审计委托 `rust-supply-chain`。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,120 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:55:00+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=default |
+| 依赖节点 | 2 |
+| 依赖边 | 1 |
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
+| 实际命令数量 | 4 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | default |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| codec-matrix | 0.1.0 | /workspace | True |
+| frame-lib | 0.1.0 | /workspace/vendor/frame-lib | False |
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
+| base | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+| full | frame-lib=[default] | 观察到的启用路径，不证明feature泄漏或冲突 |
+
+## 反向依赖来源
+
+| Crate | 证据 |
+| --- | --- |
+| none | 未配置或未执行反向依赖检查 |
+
+## 关键依赖路径
+
+| Package | Path |
+| --- | --- |
+| frame-lib v0.1.0 | codec-matrix v0.1.0 -> frame-lib v0.1.0 |
+
+## Workspace 内部依赖
+
+| From | To | Kind |
+| --- | --- | --- |
+| none |  | 未观察到workspace内部依赖 |
+
+## Matrix 差异
+
+| Run | Added nodes | Removed nodes | Added edges | Removed edges |
+| --- | --- | --- | --- | --- |
+| full | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_8df78a8ade["codec-matrix v0.1.0"] -->|main| n_d9eac1a554["frame-lib v0.1.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,5 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,1076 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "base",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-3eee74122b485f734f13",
+        "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "name": "frame-lib",
+        "version": "0.1.0",
+        "source": "/workspace/vendor/frame-lib",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+        "portable_key": "frame-lib@0.1.0|path",
+        "lineage_key": "frame-lib|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": []
+        },
+        "targets": [
+          {
+            "name": "frame_lib",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-c98c679193d34015c561",
+        "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+        "name": "codec-matrix",
+        "version": "0.1.0",
+        "source": "/workspace",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/Cargo.toml",
+        "manifest_path": "/workspace/Cargo.toml",
+        "workspace": true,
+        "workspace_default": true,
+        "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "codec-matrix@0.1.0|path",
+        "lineage_key": "codec-matrix|path",
+        "features": [
+          "default",
+          "zstd"
+        ],
+        "declared_features": {
+          "default": [],
+          "zstd": [
+            "frame-lib/zstd"
+          ]
+        },
+        "targets": [
+          {
+            "name": "codec_matrix",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      }
+    ],
+    "edges": [
+      {
+        "from": "pkg-c98c679193d34015c561",
+        "to": "pkg-3eee74122b485f734f13",
+        "kind": "main",
+        "section": "main",
+        "run": "base"
+      }
+    ],
+    "roots": [
+      "pkg-c98c679193d34015c561"
+    ],
+    "context": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.053
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.05
+        }
+      ]
+    }
+  },
+  "runs": {
+    "base": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "base"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "base",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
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
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.053
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "base",
+            "package": "",
+            "target": "",
+            "feature_mode": "default",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.05
+          }
+        ]
+      }
+    },
+    "full": {
+      "nodes": [
+        {
+          "id": "pkg-3eee74122b485f734f13",
+          "cargo_id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+          "name": "frame-lib",
+          "version": "0.1.0",
+          "source": "/workspace/vendor/frame-lib",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/frame-lib/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "frame-lib@0.1.0|/workspace/vendor/frame-lib/Cargo.toml",
+          "portable_key": "frame-lib@0.1.0|path",
+          "lineage_key": "frame-lib|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": []
+          },
+          "targets": [
+            {
+              "name": "frame_lib",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-c98c679193d34015c561",
+          "cargo_id": "path+file:///workspace#codec-matrix@0.1.0",
+          "name": "codec-matrix",
+          "version": "0.1.0",
+          "source": "/workspace",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/Cargo.toml",
+          "manifest_path": "/workspace/Cargo.toml",
+          "workspace": true,
+          "workspace_default": true,
+          "exact_key": "codec-matrix@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "codec-matrix@0.1.0|path",
+          "lineage_key": "codec-matrix|path",
+          "features": [
+            "default",
+            "zstd"
+          ],
+          "declared_features": {
+            "default": [],
+            "zstd": [
+              "frame-lib/zstd"
+            ]
+          },
+          "targets": [
+            {
+              "name": "codec_matrix",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        }
+      ],
+      "edges": [
+        {
+          "from": "pkg-c98c679193d34015c561",
+          "to": "pkg-3eee74122b485f734f13",
+          "kind": "main",
+          "section": "main",
+          "run": "full"
+        }
+      ],
+      "roots": [
+        "pkg-c98c679193d34015c561"
+      ],
+      "context": {
+        "run_id": "full",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "all",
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
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-3",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.058
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--all-features",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "full",
+            "package": "",
+            "target": "",
+            "feature_mode": "all",
+            "toolchain": "current",
+            "id": "tree-4",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.058
+          }
+        ]
+      }
+    }
+  },
+  "run_contexts": {
+    "base": {
+      "run_id": "base",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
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
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.053
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "base",
+          "package": "",
+          "target": "",
+          "feature_mode": "default",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.05
+        }
+      ]
+    },
+    "full": {
+      "run_id": "full",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "all",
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
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-3",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.058
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--all-features",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "full",
+          "package": "",
+          "target": "",
+          "feature_mode": "all",
+          "toolchain": "current",
+          "id": "tree-4",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.058
+        }
+      ]
+    }
+  },
+  "blocks": [
+    {
+      "run": "base",
+      "section": "main",
+      "command_id": "tree-1",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "base",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 4
+    },
+    {
+      "run": "full",
+      "section": "main",
+      "command_id": "tree-3",
+      "edge_kind": "main",
+      "exit_code": 0,
+      "line_count": 3
+    },
+    {
+      "run": "full",
+      "section": "features",
+      "command_id": "tree-4",
+      "edge_kind": "features",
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.05
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.058
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.058
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "base"
+    },
+    {
+      "from": "pkg-c98c679193d34015c561",
+      "to": "pkg-3eee74122b485f734f13",
+      "kind": "main",
+      "section": "main",
+      "run": "full"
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
+    "resolver": "unknown",
+    "runs": {
+      "base": {
+        "frame-lib": [
+          "default"
+        ]
+      },
+      "full": {
+        "frame-lib": [
+          "default"
+        ]
+      }
+    },
+    "causal_paths": {
+      "base": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ],
+      "full": [
+        {
+          "package": "frame-lib",
+          "feature": "default",
+          "classification": "dependency-feature",
+          "via": "codec-matrix",
+          "line": 2,
+          "path": [
+            "codec-matrix",
+            "frame-lib/default"
+          ]
+        }
+      ]
+    },
+    "changes": {
+      "full": {
+        "added": [],
+        "removed": [],
+        "cause_changes": []
+      }
+    },
+    "shared_activations": [
+      {
+        "package": "frame-lib",
+        "feature": "default",
+        "runs": [
+          "base",
+          "full"
+        ]
+      }
+    ],
+    "activation_count": 1,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-c98c679193d34015c561",
+      "pkg-3eee74122b485f734f13"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-3eee74122b485f734f13": [
+      "pkg-3eee74122b485f734f13",
+      "pkg-c98c679193d34015c561"
+    ],
+    "pkg-c98c679193d34015c561": [
+      "pkg-c98c679193d34015c561"
+    ]
+  },
+  "matrix_comparisons": {
+    "full": {
+      "added_nodes": [],
+      "removed_nodes": [],
+      "added_identities": [],
+      "removed_identities": [],
+      "added_edges": [],
+      "removed_edges": [],
+      "added_features": [],
+      "removed_features": [],
+      "changed": false
+    }
+  },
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
+    "node_count": 2,
+    "edge_count": 1,
+    "identified_nodes": 2,
+    "source_known_nodes": 2,
+    "metadata_matched_nodes": 2,
+    "identity_ratio": 1.0,
+    "source_ratio": 1.0,
+    "metadata_ratio": 1.0,
+    "required": [
+      "main",
+      "features"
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
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.053
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "base",
+        "package": "",
+        "target": "",
+        "feature_mode": "default",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.05
+      },
+      {
+        "kind": "main",
+        "section": "main",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-3",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.058
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--all-features",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "full",
+        "package": "",
+        "target": "",
+        "feature_mode": "all",
+        "toolchain": "current",
+        "id": "tree-4",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.058
+      }
+    ],
+    "matrix": [
+      "base",
+      "full"
+    ],
+    "mapping": {
+      "base": [
+        "tree-1",
+        "tree-2"
+      ],
+      "full": [
+        "tree-3",
+        "tree-4"
+      ]
+    },
+    "by_run": {
+      "base": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
+          "main"
+        ],
+        "missing": [],
+        "complete": true
+      },
+      "full": {
+        "required": [
+          "main",
+          "features"
+        ],
+        "observed": [
+          "features",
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+  ],
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "summary": {
+    "node_count": 2,
+    "edge_count": 1,
+    "duplicate_crate_count": 0,
+    "cycle_count": 0,
+    "risk_level": "info"
+  },
+  "status": "completed"
+}
```

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,179 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "6ffa59f9636811e1",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "53411ca50fa9336f7d4adca7bf095b0a47ad03197fb7508f9a3f519824e658fd",
+  "started_at": "2026-12-07T05:54:59.774915+00:00",
+  "finished_at": "2026-12-07T05:55:00.244033+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4a18553bf8d1894284ee44c4fbaadd3469f777b3521d2984c4453222eb546028"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f0b47cbeac8aadef51daf06b78883bdce4e3e5e1ed92ce8060c45bcd023b70d7"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "2b7b72d2f644e84eec1e757f6fd97f2e90aa9b0e130801efb2cc685e6dc5560e"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "079d3264510dec39bb763c362e020567bced41ff7dd8e422d2d2ca525f6ed19a"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a74fbeffa910ecfbceb5649d9e1f0f8c4a9ba04c7b7f1a268077226924df07ca"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "963542b1087b9a335074a3a547b81f605c7a92dce5ada4916f4aa092efb7b8a1"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "52add5eafd3765a8ac4de3c1b582d37f8e00153c0c9a27a91cc4791940e73ca2"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "base",
+      "path": "/workspace/tree-cargo-metadata-base.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4ec20b0cb83ae54d2b7224d1b89adf023e13aee0f547594b6f1da4d7a305d122"
+    },
+    {
+      "kind": "cargo-metadata",
+      "run_id": "full",
+      "path": "/workspace/tree-cargo-metadata-full.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7f47334ddd9f0a9ec949c8ff91c5e5032856f182042dbf5c423cf7ec38a96590"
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.05
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.058
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.058
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata-base.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-cargo-metadata-base.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-base.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata-full.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-cargo-metadata-full.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata-full.json
@@ -0,0 +1,154 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default",
+          "zstd"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,152 @@
+{
+  "packages": [
+    {
+      "name": "codec-matrix",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#codec-matrix@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "frame-lib",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": true,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/frame-lib"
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
+          "name": "codec_matrix",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": [
+          "frame-lib/zstd"
+        ]
+      },
+      "manifest_path": "/workspace/Cargo.toml",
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
+      "name": "frame-lib",
+      "version": "0.1.0",
+      "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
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
+          "name": "frame_lib",
+          "src_path": "/workspace/vendor/frame-lib/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "zstd": []
+      },
+      "manifest_path": "/workspace/vendor/frame-lib/Cargo.toml",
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
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#codec-matrix@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace#codec-matrix@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/frame-lib#0.1.0"
+        ],
+        "deps": [
+          {
+            "name": "frame_lib",
+            "pkg": "path+file:///workspace/vendor/frame-lib#0.1.0",
+            "dep_kinds": [
+              {
+                "kind": null,
+                "target": null
+              }
+            ]
+          }
+        ],
+        "features": [
+          "default"
+        ]
+      },
+      {
+        "id": "path+file:///workspace/vendor/frame-lib#0.1.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "default"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#codec-matrix@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,4 @@
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,153 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "6ffa59f9636811e1",
+  "status": "completed",
+  "started_at": "2026-12-07T05:54:59.774915+00:00",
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
+    "base": "/workspace/tree-cargo-metadata-base.json",
+    "full": "/workspace/tree-cargo-metadata-full.json"
+  },
+  "cargo_metadata_commands": {
+    "base": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml"
+    ],
+    "full": [
+      "cargo",
+      "metadata",
+      "--format-version",
+      "1",
+      "--manifest-path",
+      "/workspace/Cargo.toml",
+      "--all-features"
+    ]
+  },
+  "environment": {
+    "platform": "linux"
+  },
+  "environment_by_run": {
+    "base": {
+      "toolchain": "current",
+      "cargo": "cargo 1.89.0 (c24e10642 2025-06-23)",
+      "rustc": "rustc 1.89.0 (29483883e 2025-08-04)"
+    },
+    "full": {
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.053
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.05
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.058
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.058
+    }
+  ],
+  "finished_at": "2026-12-07T05:55:00.244033+00:00",
+  "duration_seconds": 1.275
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,42 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","normal"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--prefix","indent","-e","features"],"run_id":"base","package":"","target":"","feature_mode":"default","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-3
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","normal"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-3","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-4
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--all-features","--prefix","indent","-e","features"],"run_id":"full","package":"","target":"","feature_mode":"all","toolchain":"current","id":"tree-4","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"}
+### STDOUT:
+codec-matrix v0.1.0 (/workspace)
+└── frame-lib feature "default"
+    └── frame-lib v0.1.0 (/workspace/vendor/frame-lib)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-06-confirmed-exec-matrix/release/attempt-3/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,93 @@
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
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "base",
+      "package": "",
+      "target": "",
+      "feature_mode": "default",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --prefix indent -e features"
+    },
+    {
+      "kind": "main",
+      "section": "main",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-3",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--all-features",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "full",
+      "package": "",
+      "target": "",
+      "feature_mode": "all",
+      "toolchain": "current",
+      "id": "tree-4",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --all-features --prefix indent -e features"
+    }
+  ]
+}
```
