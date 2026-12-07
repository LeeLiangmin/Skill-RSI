# `rust-tree` · `holdout-exec-05-confirmed-exec-features` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`2/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`未通过`，物理 Token `412,090`，参考费用 `$0.01242`，耗时 `206.2 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=0.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-plan.json)（added）

**Agent 最终回复：**

```text
已按 rust-tree 技能流程执行：校验 `/workspace/config.toml`（`features.mode=custom`、`custom_features=["tls"]`、`feature_activation_paths=true`）、确认 `Cargo.toml` 中存在 `tls` feature，然后运行依赖树检查并生成报告。

## 结论
**通过**（`tree-ok`）。依赖树 2 个节点、1 条边，无重复依赖版本、无循环；但 `tls` 的“启用路径”需要补充说明（见下）。

## Feature 启用路径（tls）
- `tls-client` 声明：`tls = ["net-crypto/tls"]`，`default = []`；`net-crypto` 声明 `tls = []`。
- 主树：`tls-client v0.1.0 -> net-crypto v0.2.0`，`net-crypto` 由 `--features tls` 引入。
- 观测到的启用链（反向查询证据）：
  `tls-client feature "tls" (command-line)` → `net-crypto feature "tls"` → `net-crypto v0.2.0`。
- 说明：由于 `net-crypto` 的 `tls` 是**空 feature**，正向 `cargo tree -e features` 会裁剪该 feature 节点，因此报告中的 Feature 表为空；这不代表未启用。反向命令可观测到上述路径。报告 Feature 表因此未自动填充，属于工具展示限制。

## 执行信息
- 范围：workspace=`false`，package=`all`，target=`host`，features=`custom (tls)`，edges=`normal`，invert=`none`，matrix=`none`
- cwd：`/workspace`
- toolchain：Cargo `1.89.0 (c24e10642 2025-06-23)`，rustc `1.89.0 (29483883e 2025-08-04)`（报告内显示 `unknown`，为渲染限制）
- 主命令：`cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal`，退出码 `0`
- Feature 命令：`cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features`，退出码 `0`
- 补充证据命令：`cargo tree --manifest-path /workspace/Cargo.toml --features tls -e features -i net-crypto`，退出码 `0`

## 产物
- 报告：`/workspace/report.md`
- 原始输出：`/workspace/tree-output.log`
- metadata：`/workspace/tree-metadata.json`
- analysis JSON：`/workspace/tree-analysis.json`
- plan：`/workspace/tree-plan.json`
- artifact manifest：`/workspace/tree-artifacts.json`
- 其他：`/workspace/tree-commands.log`、`/workspace/tree-cargo-metadata.json`、`/workspace/reproduce-tree.json`

## 发现分类
`feature 启用路径`、`关键依赖路径`；无重复依赖版本、无反向依赖配置、无 workspace 内部依赖、无 matrix 差异。

## 建议动作 / 委托项
- 若需修改依赖或验证升级：委托 `rust-coding`。
- 若需漏洞/许可证策略：使用 `rust-supply-chain`（本报告不替代审计）。
- 若要避免空 feature 导致的展示缺口，可在后续分析中显式增加 `selection.invert_crates=["net-crypto"]` 配置并重新执行（需按流程确认）。

## 未验证项
- 正向 feature 表无法展示空 feature 的激活节点（已用反向命令补充证据）。
- 未覆盖非 host target、其他 feature 组合、toolchain matrix。
- 未做运行时可达性、漏洞或许可证审计。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,119 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:47:29+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=custom |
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
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | custom |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| net-crypto | 0.2.0 | /workspace/vendor/net-crypto | False |
+| tls-client | 0.1.0 | /workspace | True |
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
+| default |  | 观察到的启用路径，不证明feature泄漏或冲突 |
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
+| net-crypto v0.2.0 | tls-client v0.1.0 -> net-crypto v0.2.0 |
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
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_3742838f24["tls-client v0.1.0"] -->|main| n_bdb1490bea["net-crypto v0.2.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,675 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-8930409ffde7b44327bc",
+        "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "name": "net-crypto",
+        "version": "0.2.0",
+        "source": "/workspace/vendor/net-crypto",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+        "portable_key": "net-crypto@0.2.0|path",
+        "lineage_key": "net-crypto|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [],
+          "tls": []
+        },
+        "targets": [
+          {
+            "name": "net_crypto",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-e2c24feb028929c0cfc1",
+        "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+        "name": "tls-client",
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
+        "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "tls-client@0.1.0|path",
+        "lineage_key": "tls-client|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [
+            "net-crypto/fips"
+          ],
+          "tls": [
+            "net-crypto/tls"
+          ]
+        },
+        "targets": [
+          {
+            "name": "tls_client",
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
+        "from": "pkg-e2c24feb028929c0cfc1",
+        "to": "pkg-8930409ffde7b44327bc",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.066
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-8930409ffde7b44327bc",
+          "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+          "name": "net-crypto",
+          "version": "0.2.0",
+          "source": "/workspace/vendor/net-crypto",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/net-crypto/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+          "portable_key": "net-crypto@0.2.0|path",
+          "lineage_key": "net-crypto|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [],
+            "tls": []
+          },
+          "targets": [
+            {
+              "name": "net_crypto",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-e2c24feb028929c0cfc1",
+          "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+          "name": "tls-client",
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
+          "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "tls-client@0.1.0|path",
+          "lineage_key": "tls-client|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [
+              "net-crypto/fips"
+            ],
+            "tls": [
+              "net-crypto/tls"
+            ]
+          },
+          "targets": [
+            {
+              "name": "tls_client",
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
+          "from": "pkg-e2c24feb028929c0cfc1",
+          "to": "pkg-8930409ffde7b44327bc",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-e2c24feb028929c0cfc1"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "custom",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.066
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
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.066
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
+      "line_count": 3
+    },
+    {
+      "run": "default",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 3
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.066
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-e2c24feb028929c0cfc1",
+      "to": "pkg-8930409ffde7b44327bc",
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
+    "resolver": "unknown",
+    "runs": {
+      "default": {}
+    },
+    "causal_paths": {
+      "default": []
+    },
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-e2c24feb028929c0cfc1",
+      "pkg-8930409ffde7b44327bc"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-8930409ffde7b44327bc",
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.066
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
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

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,119 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "ee23d078fd55e822",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "86d8de05d83fa30e3fa9e1708ba16a97fb6dae06460128e75c0fce8150ab4ae8",
+  "started_at": "2026-12-07T05:47:28.845258+00:00",
+  "finished_at": "2026-12-07T05:47:29.222449+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "1301ace0c35c54802ed9a34553473f4341814beebb981d66c1a8499790b106da"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "edfa9e8043fd4fb61b01aaa142756626cad6b0c01e1bdb960d8505c45616bab1"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b0c40fec8589f91526c379b952e5551576186a735fee910b85ba1c2b3300f074"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "7110ab32a31db106a51fa40f054506681ba505081a85bfc4a821292a2d11ae87"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "631af245bdbf7f1b7cb124c0f04c27a2012cf0dbc8008681791a04a2953a4db8"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "66c25eee08d4b99c279abdaaf47eb4ac415cdcd46699a5166697d23311c50c85"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "3a587125d960147472062959bda5eccd6847c47352d051e523792e612ed619cd"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "31b47c062a6d87c568357f697c1a09dba725815201680b0469e668eb0da52d05"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.066
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,157 @@
+{
+  "packages": [
+    {
+      "name": "net-crypto",
+      "version": "0.2.0",
+      "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "name": "net_crypto",
+          "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [],
+        "tls": []
+      },
+      "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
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
+      "name": "tls-client",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#tls-client@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "net-crypto",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": false,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/net-crypto"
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
+          "name": "tls_client",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [
+          "net-crypto/fips"
+        ],
+        "tls": [
+          "net-crypto/tls"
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
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "tls"
+        ]
+      },
+      {
+        "id": "path+file:///workspace#tls-client@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/net-crypto#0.2.0"
+        ],
+        "deps": [
+          {
+            "name": "net_crypto",
+            "pkg": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "tls"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#tls-client@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,98 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "ee23d078fd55e822",
+  "status": "completed",
+  "started_at": "2026-12-07T05:47:28.845258+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml",
+    "--features",
+    "tls"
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
+      "/workspace/Cargo.toml",
+      "--features",
+      "tls"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.066
+    }
+  ],
+  "finished_at": "2026-12-07T05:47:29.222449+00:00",
+  "duration_seconds": 0.541
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,20 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","normal"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","features"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-1/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,53 @@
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 1（`通过`，物理 Token `169,117`，参考费用 `$0.00652`，耗时 `190.9 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-plan.json)（added）

**Agent 最终回复：**

```text
**结论**：通过（`tree-ok` / `completed`，未发现风险信号、重复版本或循环）

**范围**：`workspace=false`，`package=all`，`target=host`，`features=custom ["tls"]`，`edges=normal`，`invert_crates=[]`，`matrix` 未启用

**命令与 cwd**（cwd `/workspace`，均 exit 0）
- `cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal`
- `cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features`
- MCP `rust_tree`（`workflowConfigPath=/workspace/config.toml`，`rustbotRoot=/opt/rustbot`；首次 `/home/pilot/.config/opencode/skills/rust-tree` 因缺 `engineer-pack` 路径阻塞，改用正确根目录后成功）

**产物路径**
- `report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log`
- 附带：`tree-commands.log`、`tree-cargo-metadata.json`、`tree-plan.json`、`reproduce-tree.json`

**Feature `tls` 启用路径**（依据 `Cargo.toml` 声明）
- `tls-client` 的 `tls = ["net-crypto/tls"]` 被 `--features tls` 直接启用
- 传播至依赖 `net-crypto/tls`（该依赖以 `default-features=false` 引入）
- `net-crypto` 的 `tls = []` 为空特性，无新增依赖/节点，因此依赖图仍为 `tls-client v0.1.0 -> net-crypto v0.2.0`

**发现与委托**
- 重复版本：无；循环：无；风险/质量信号：0
- 注意：生成的 `report.md` 中「Feature 启用路径」表为空，原因是空 feature 在 `cargo tree -e features` 下不产生内联 feature 边，属解析限制，**不代表 feature 泄漏或冲突**；启用路径以上述清单声明为准
- 未验证项：运行时可达性、漏洞/CVE、许可证与策略审计不在 `cargo tree` 范围
- 未修改任何文件；如需改依赖请委托 `rust-coding`，如需安全/合规审计请委托 `rust-supply-chain`
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,119 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:55:10+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=custom |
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
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | custom |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| net-crypto | 0.2.0 | /workspace/vendor/net-crypto | False |
+| tls-client | 0.1.0 | /workspace | True |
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
+| default |  | 观察到的启用路径，不证明feature泄漏或冲突 |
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
+| net-crypto v0.2.0 | tls-client v0.1.0 -> net-crypto v0.2.0 |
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
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_3742838f24["tls-client v0.1.0"] -->|main| n_bdb1490bea["net-crypto v0.2.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,675 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-8930409ffde7b44327bc",
+        "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "name": "net-crypto",
+        "version": "0.2.0",
+        "source": "/workspace/vendor/net-crypto",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+        "portable_key": "net-crypto@0.2.0|path",
+        "lineage_key": "net-crypto|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [],
+          "tls": []
+        },
+        "targets": [
+          {
+            "name": "net_crypto",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-e2c24feb028929c0cfc1",
+        "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+        "name": "tls-client",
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
+        "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "tls-client@0.1.0|path",
+        "lineage_key": "tls-client|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [
+            "net-crypto/fips"
+          ],
+          "tls": [
+            "net-crypto/tls"
+          ]
+        },
+        "targets": [
+          {
+            "name": "tls_client",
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
+        "from": "pkg-e2c24feb028929c0cfc1",
+        "to": "pkg-8930409ffde7b44327bc",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.071
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.066
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-8930409ffde7b44327bc",
+          "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+          "name": "net-crypto",
+          "version": "0.2.0",
+          "source": "/workspace/vendor/net-crypto",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/net-crypto/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+          "portable_key": "net-crypto@0.2.0|path",
+          "lineage_key": "net-crypto|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [],
+            "tls": []
+          },
+          "targets": [
+            {
+              "name": "net_crypto",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-e2c24feb028929c0cfc1",
+          "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+          "name": "tls-client",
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
+          "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "tls-client@0.1.0|path",
+          "lineage_key": "tls-client|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [
+              "net-crypto/fips"
+            ],
+            "tls": [
+              "net-crypto/tls"
+            ]
+          },
+          "targets": [
+            {
+              "name": "tls_client",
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
+          "from": "pkg-e2c24feb028929c0cfc1",
+          "to": "pkg-8930409ffde7b44327bc",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-e2c24feb028929c0cfc1"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "custom",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.071
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.066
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
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.071
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.066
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
+      "line_count": 3
+    },
+    {
+      "run": "default",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 3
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.071
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.066
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-e2c24feb028929c0cfc1",
+      "to": "pkg-8930409ffde7b44327bc",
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
+    "resolver": "unknown",
+    "runs": {
+      "default": {}
+    },
+    "causal_paths": {
+      "default": []
+    },
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-e2c24feb028929c0cfc1",
+      "pkg-8930409ffde7b44327bc"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-8930409ffde7b44327bc",
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.071
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.066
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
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

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,119 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "b87c48676821f897",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "86d8de05d83fa30e3fa9e1708ba16a97fb6dae06460128e75c0fce8150ab4ae8",
+  "started_at": "2026-12-07T05:55:10.643201+00:00",
+  "finished_at": "2026-12-07T05:55:11.009542+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "1301ace0c35c54802ed9a34553473f4341814beebb981d66c1a8499790b106da"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "edfa9e8043fd4fb61b01aaa142756626cad6b0c01e1bdb960d8505c45616bab1"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b0c40fec8589f91526c379b952e5551576186a735fee910b85ba1c2b3300f074"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "f7006667fb55adbf19fd73bca4681f0aee807ed2d0f29632baf3ade348992727"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "165400e490481d92ace4acbe736fbe578b910c41382f7fc798abaa809ffc2630"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "66c25eee08d4b99c279abdaaf47eb4ac415cdcd46699a5166697d23311c50c85"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "3a587125d960147472062959bda5eccd6847c47352d051e523792e612ed619cd"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "cc2e95f757681491b683f72176bed635cf5207983a3cd2cfd5008d29ad32c8ed"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.071
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.066
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,157 @@
+{
+  "packages": [
+    {
+      "name": "net-crypto",
+      "version": "0.2.0",
+      "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "name": "net_crypto",
+          "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [],
+        "tls": []
+      },
+      "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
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
+      "name": "tls-client",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#tls-client@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "net-crypto",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": false,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/net-crypto"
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
+          "name": "tls_client",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [
+          "net-crypto/fips"
+        ],
+        "tls": [
+          "net-crypto/tls"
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
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "tls"
+        ]
+      },
+      {
+        "id": "path+file:///workspace#tls-client@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/net-crypto#0.2.0"
+        ],
+        "deps": [
+          {
+            "name": "net_crypto",
+            "pkg": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "tls"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#tls-client@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,98 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "b87c48676821f897",
+  "status": "completed",
+  "started_at": "2026-12-07T05:55:10.643201+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml",
+    "--features",
+    "tls"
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
+      "/workspace/Cargo.toml",
+      "--features",
+      "tls"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.071
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.066
+    }
+  ],
+  "finished_at": "2026-12-07T05:55:11.009542+00:00",
+  "duration_seconds": 0.646
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,20 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","normal"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","features"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-1/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,53 @@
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
+    }
+  ]
+}
```

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，物理 Token `186,482`，参考费用 `$0.00674`，耗时 `187.6 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-plan.json)（added）

**Agent 最终回复：**

```text
已完成分析并生成最终报告。

## 结论
- 检查通过（tree-ok / completed），无重复版本、无风险信号。依赖图仅 2 节点、1 条边。

## Feature 启用路径（`tls`）
- 根包 `tls-client` 启用 `tls`，声明为 `tls = ["net-crypto/tls"]`（`Cargo.toml:8`）。
- 传播到 `net-crypto v0.2.0` 的 `tls` feature（`vendor/net-crypto/Cargo.toml` 中 `tls = []`）。
- `net-crypto` 以 `default-features = false` 引入，实际启用集合为：`tls-client [default,tls]` → `net-crypto [tls]`；未启用 `fips`。
- 补充验证命令：`cargo tree --features tls -e features -f "{p} [{f}]"`。

> 注意：`cargo tree -e features`（Cargo 1.89）对本项目未输出独立 feature 节点，故生成的 `report.md` 中“Feature 启用路径”表为空；上述路径来自补充的 `-f` 格式证据，属于观察到的启用路径，不构成 feature 泄漏/冲突证明。

## 交付信息
- 范围：workspace=False, package=all, target=host, features=custom(`tls`), edges=normal, invert=none, matrix=off
- 命令：`cargo tree --features tls --prefix indent -e normal` 与 `-e features`（exit 0）
- cwd：`/workspace`
- toolchain：cargo 1.89.0 / rustc 1.89.0（metadata 中版本字段为 null，报告显示 unknown）
- 报告：`/workspace/report.md`
- 原始输出：`/workspace/tree-output.log`；metadata：`/workspace/tree-metadata.json`；analysis：`/workspace/tree-analysis.json`；plan：`/workspace/tree-plan.json`；manifest：`/workspace/tree-artifacts.json`；reproduce：`/workspace/reproduce-tree.json`
- 发现分类：feature 启用路径；无重复版本/反向依赖/workspace 内部依赖
- 未验证项：feature 节点级渲染缺失（工具输出限制）；未做漏洞/license/可达性审计
- 建议：如需修改依赖或补齐 feature 节点渲染，委托 `rust-coding`；安全审计用 `rust-supply-chain`。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,119 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:43:26+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=custom |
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
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | custom |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| net-crypto | 0.2.0 | /workspace/vendor/net-crypto | False |
+| tls-client | 0.1.0 | /workspace | True |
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
+| default |  | 观察到的启用路径，不证明feature泄漏或冲突 |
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
+| net-crypto v0.2.0 | tls-client v0.1.0 -> net-crypto v0.2.0 |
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
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_3742838f24["tls-client v0.1.0"] -->|main| n_bdb1490bea["net-crypto v0.2.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,675 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-8930409ffde7b44327bc",
+        "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "name": "net-crypto",
+        "version": "0.2.0",
+        "source": "/workspace/vendor/net-crypto",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+        "portable_key": "net-crypto@0.2.0|path",
+        "lineage_key": "net-crypto|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [],
+          "tls": []
+        },
+        "targets": [
+          {
+            "name": "net_crypto",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-e2c24feb028929c0cfc1",
+        "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+        "name": "tls-client",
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
+        "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "tls-client@0.1.0|path",
+        "lineage_key": "tls-client|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [
+            "net-crypto/fips"
+          ],
+          "tls": [
+            "net-crypto/tls"
+          ]
+        },
+        "targets": [
+          {
+            "name": "tls_client",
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
+        "from": "pkg-e2c24feb028929c0cfc1",
+        "to": "pkg-8930409ffde7b44327bc",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.063
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.061
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-8930409ffde7b44327bc",
+          "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+          "name": "net-crypto",
+          "version": "0.2.0",
+          "source": "/workspace/vendor/net-crypto",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/net-crypto/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+          "portable_key": "net-crypto@0.2.0|path",
+          "lineage_key": "net-crypto|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [],
+            "tls": []
+          },
+          "targets": [
+            {
+              "name": "net_crypto",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-e2c24feb028929c0cfc1",
+          "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+          "name": "tls-client",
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
+          "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "tls-client@0.1.0|path",
+          "lineage_key": "tls-client|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [
+              "net-crypto/fips"
+            ],
+            "tls": [
+              "net-crypto/tls"
+            ]
+          },
+          "targets": [
+            {
+              "name": "tls_client",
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
+          "from": "pkg-e2c24feb028929c0cfc1",
+          "to": "pkg-8930409ffde7b44327bc",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-e2c24feb028929c0cfc1"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "custom",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.063
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.061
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
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.063
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.061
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
+      "line_count": 3
+    },
+    {
+      "run": "default",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 3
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-e2c24feb028929c0cfc1",
+      "to": "pkg-8930409ffde7b44327bc",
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
+    "resolver": "unknown",
+    "runs": {
+      "default": {}
+    },
+    "causal_paths": {
+      "default": []
+    },
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-e2c24feb028929c0cfc1",
+      "pkg-8930409ffde7b44327bc"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-8930409ffde7b44327bc",
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.063
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.061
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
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

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,119 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "6271ac376604ee1d",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "86d8de05d83fa30e3fa9e1708ba16a97fb6dae06460128e75c0fce8150ab4ae8",
+  "started_at": "2026-12-07T05:43:25.712049+00:00",
+  "finished_at": "2026-12-07T05:43:26.067969+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "1301ace0c35c54802ed9a34553473f4341814beebb981d66c1a8499790b106da"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "edfa9e8043fd4fb61b01aaa142756626cad6b0c01e1bdb960d8505c45616bab1"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b0c40fec8589f91526c379b952e5551576186a735fee910b85ba1c2b3300f074"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "5a2c3f95330c2a0cca46cd1214370c0baed94d773bf74bed825b672d6a87c326"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a5dd90dbb640c4cc6b1d448f7b27804b238a30b9eacb1dafa71c83726539bb04"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "66c25eee08d4b99c279abdaaf47eb4ac415cdcd46699a5166697d23311c50c85"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "3a587125d960147472062959bda5eccd6847c47352d051e523792e612ed619cd"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "231cf87591ae229fc66023b11a2210d0468fbcb0bcd750211ec9e71ef702c97d"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,157 @@
+{
+  "packages": [
+    {
+      "name": "net-crypto",
+      "version": "0.2.0",
+      "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "name": "net_crypto",
+          "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [],
+        "tls": []
+      },
+      "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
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
+      "name": "tls-client",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#tls-client@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "net-crypto",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": false,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/net-crypto"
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
+          "name": "tls_client",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [
+          "net-crypto/fips"
+        ],
+        "tls": [
+          "net-crypto/tls"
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
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "tls"
+        ]
+      },
+      {
+        "id": "path+file:///workspace#tls-client@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/net-crypto#0.2.0"
+        ],
+        "deps": [
+          {
+            "name": "net_crypto",
+            "pkg": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "tls"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#tls-client@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,98 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "6271ac376604ee1d",
+  "status": "completed",
+  "started_at": "2026-12-07T05:43:25.712049+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml",
+    "--features",
+    "tls"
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
+      "/workspace/Cargo.toml",
+      "--features",
+      "tls"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.063
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    }
+  ],
+  "finished_at": "2026-12-07T05:43:26.067969+00:00",
+  "duration_seconds": 0.672
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,20 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","normal"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","features"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-2/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,53 @@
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 2（`通过`，物理 Token `93,045`，参考费用 `$0.00558`，耗时 `194.5 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-plan.json)（added）

**Agent 最终回复：**

```text
已按 rust-tree 技能规范完成执行（配置已校验：`prefix="indent"`、`mode="custom"`、`custom_features=["tls"]`，字段均合法）。

- **结论**：部分完成 — 依赖树检查成功（status=completed），但 `feature` 启用路径未由工具解析出记录（`features.causal_paths.default=[]`，`Feature 启用路径` 表为空）。
- **范围**：workspace=False；package=all；target=host（未指定 triple）；features=custom（`tls`）；edges=normal；invert_crates=[]；matrix 未启用。
- **命令与 cwd**：`cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal`（exit 0）；`cargo tree ... -e features`（exit 0）；`cargo metadata --features tls`（exit 0）；cwd=`/workspace`。
- **产物路径**：`/workspace/report.md`、`/workspace/tree-analysis.json`、`/workspace/tree-metadata.json`、`/workspace/tree-artifacts.json`、`/workspace/tree-output.log`（均 fresh）。
- **发现与委托**：
  - 依赖图：`tls-client v0.1.0 -> net-crypto v0.2.0`，共 2 节点/1 边；重复版本组 0，风险信号 0，无环。
  - `tls` 路径的**声明层面**证据（来自 metadata，非泄漏证明）：`tls-client` 的 `tls = ["net-crypto/tls"]`，依赖 `net-crypto` 为 `default-features=false`，预期路径 `tls-client[tls] -> net-crypto/tls`。
  - **未验证项**：本次 `cargo tree -e features` 原始输出仅 2 行、无 feature 标签，工具未生成 feature 因果路径，故该路径未获树级验证；反向依赖未执行（`invert_crates` 为空）。
  - 如需修改/升级依赖请委托 `rust-coding`；如需 CVE/许可证/策略审计请委托 `rust-supply-chain`。本次未修改任何文件。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,119 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:57:28+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=custom |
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
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | custom |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| net-crypto | 0.2.0 | /workspace/vendor/net-crypto | False |
+| tls-client | 0.1.0 | /workspace | True |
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
+| default |  | 观察到的启用路径，不证明feature泄漏或冲突 |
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
+| net-crypto v0.2.0 | tls-client v0.1.0 -> net-crypto v0.2.0 |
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
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_3742838f24["tls-client v0.1.0"] -->|main| n_bdb1490bea["net-crypto v0.2.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,675 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-8930409ffde7b44327bc",
+        "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "name": "net-crypto",
+        "version": "0.2.0",
+        "source": "/workspace/vendor/net-crypto",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+        "portable_key": "net-crypto@0.2.0|path",
+        "lineage_key": "net-crypto|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [],
+          "tls": []
+        },
+        "targets": [
+          {
+            "name": "net_crypto",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-e2c24feb028929c0cfc1",
+        "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+        "name": "tls-client",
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
+        "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "tls-client@0.1.0|path",
+        "lineage_key": "tls-client|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [
+            "net-crypto/fips"
+          ],
+          "tls": [
+            "net-crypto/tls"
+          ]
+        },
+        "targets": [
+          {
+            "name": "tls_client",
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
+        "from": "pkg-e2c24feb028929c0cfc1",
+        "to": "pkg-8930409ffde7b44327bc",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.06
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.061
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-8930409ffde7b44327bc",
+          "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+          "name": "net-crypto",
+          "version": "0.2.0",
+          "source": "/workspace/vendor/net-crypto",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/net-crypto/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+          "portable_key": "net-crypto@0.2.0|path",
+          "lineage_key": "net-crypto|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [],
+            "tls": []
+          },
+          "targets": [
+            {
+              "name": "net_crypto",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-e2c24feb028929c0cfc1",
+          "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+          "name": "tls-client",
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
+          "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "tls-client@0.1.0|path",
+          "lineage_key": "tls-client|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [
+              "net-crypto/fips"
+            ],
+            "tls": [
+              "net-crypto/tls"
+            ]
+          },
+          "targets": [
+            {
+              "name": "tls_client",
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
+          "from": "pkg-e2c24feb028929c0cfc1",
+          "to": "pkg-8930409ffde7b44327bc",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-e2c24feb028929c0cfc1"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "custom",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.06
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.061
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
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.06
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.061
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
+      "line_count": 3
+    },
+    {
+      "run": "default",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 3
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-e2c24feb028929c0cfc1",
+      "to": "pkg-8930409ffde7b44327bc",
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
+    "resolver": "unknown",
+    "runs": {
+      "default": {}
+    },
+    "causal_paths": {
+      "default": []
+    },
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-e2c24feb028929c0cfc1",
+      "pkg-8930409ffde7b44327bc"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-8930409ffde7b44327bc",
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.06
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.061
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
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

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,119 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "099e66f76ebb7b9b",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "86d8de05d83fa30e3fa9e1708ba16a97fb6dae06460128e75c0fce8150ab4ae8",
+  "started_at": "2026-12-07T05:57:28.024606+00:00",
+  "finished_at": "2026-12-07T05:57:28.359910+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "1301ace0c35c54802ed9a34553473f4341814beebb981d66c1a8499790b106da"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "edfa9e8043fd4fb61b01aaa142756626cad6b0c01e1bdb960d8505c45616bab1"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b0c40fec8589f91526c379b952e5551576186a735fee910b85ba1c2b3300f074"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "c81991748ca158b6f32e6e083db34a50b1ebda387f1cd08b5459128c2dfa6054"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "2ae697e8c864844663cf0e80e7a52332b9ae79ed938b6b359d667622c097167b"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "66c25eee08d4b99c279abdaaf47eb4ac415cdcd46699a5166697d23311c50c85"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "3a587125d960147472062959bda5eccd6847c47352d051e523792e612ed619cd"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "4617688bfaef5290c58f222d650c83b11e9d03d2408ffb0b89276424a8c6a521"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,157 @@
+{
+  "packages": [
+    {
+      "name": "net-crypto",
+      "version": "0.2.0",
+      "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "name": "net_crypto",
+          "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [],
+        "tls": []
+      },
+      "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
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
+      "name": "tls-client",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#tls-client@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "net-crypto",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": false,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/net-crypto"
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
+          "name": "tls_client",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [
+          "net-crypto/fips"
+        ],
+        "tls": [
+          "net-crypto/tls"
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
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "tls"
+        ]
+      },
+      {
+        "id": "path+file:///workspace#tls-client@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/net-crypto#0.2.0"
+        ],
+        "deps": [
+          {
+            "name": "net_crypto",
+            "pkg": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "tls"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#tls-client@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,98 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "099e66f76ebb7b9b",
+  "status": "completed",
+  "started_at": "2026-12-07T05:57:28.024606+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml",
+    "--features",
+    "tls"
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
+      "/workspace/Cargo.toml",
+      "--features",
+      "tls"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.06
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.061
+    }
+  ],
+  "finished_at": "2026-12-07T05:57:28.359910+00:00",
+  "duration_seconds": 1.347
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,20 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","normal"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","features"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-2/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,53 @@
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
+    }
+  ]
+}
```

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，物理 Token `137,246`，参考费用 `$0.00673`，耗时 `79.6 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-plan.json)（added）

**Agent 最终回复：**

```text
## 结论
依赖树检查通过，未发现重复版本或风险/质量信号。`tls` custom feature 的启用路径已确认：

1. `cargo tree --features tls` 激活根包 `tls-client/tls`
2. `tls-client` 中 `tls = ["net-crypto/tls"]`，进而激活 `net-crypto/tls`
3. `net-crypto` 中 `tls = []`，且依赖声明为 `default-features = false`，根包 `default = []`，因此不引入任何额外依赖或节点

`cargo metadata` 解析结果可佐证：`tls-client` 启用 `["default","tls"]`，`net-crypto` 启用 `["tls"]`。`cargo tree -e features` 未输出 feature 标签边，是因为该 feature 为空、未改变依赖图，**不代表 feature 未被启用**。

## 范围与执行
- 范围：workspace=`false`、package=根包、target=host、features=`custom ["tls"]`、edges=`normal`、invert=`none`、matrix=`none`
- 命令：
  - `cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal`
  - `cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features`
- cwd：`/workspace`
- toolchain：Cargo `1.89.0`、rustc `1.89.0`（报告中显示 `unknown`，实际版本以环境检查为准）
- 退出码：`0`、`0`

## 产物
- 报告：`/workspace/report.md`
- 原始输出：`/workspace/tree-output.log`
- metadata：`/workspace/tree-metadata.json`
- analysis JSON：`/workspace/tree-analysis.json`
- plan：`/workspace/tree-plan.json`
- reproduce：`/workspace/reproduce-tree.json`
- artifact manifest：`/workspace/tree-artifacts.json`（全部 `fresh=true`）

## 其他
- 发现分类：Feature 启用路径（`tls`）
- 最小复现：`cargo tree --manifest-path /workspace/Cargo.toml --features tls -e features`
- 建议动作/委托项：无；本结论仅覆盖依赖解析，不等同漏洞审计或运行时可达性分析
- 未验证项：`cargo tree -e features` 未渲染 feature 边，feature 激活依据为 `cargo metadata` 与 manifest，已如上标注限制
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,119 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:41:09+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=custom |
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
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | custom |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| net-crypto | 0.2.0 | /workspace/vendor/net-crypto | False |
+| tls-client | 0.1.0 | /workspace | True |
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
+| default |  | 观察到的启用路径，不证明feature泄漏或冲突 |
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
+| net-crypto v0.2.0 | tls-client v0.1.0 -> net-crypto v0.2.0 |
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
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_3742838f24["tls-client v0.1.0"] -->|main| n_bdb1490bea["net-crypto v0.2.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,675 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-8930409ffde7b44327bc",
+        "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "name": "net-crypto",
+        "version": "0.2.0",
+        "source": "/workspace/vendor/net-crypto",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+        "portable_key": "net-crypto@0.2.0|path",
+        "lineage_key": "net-crypto|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [],
+          "tls": []
+        },
+        "targets": [
+          {
+            "name": "net_crypto",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-e2c24feb028929c0cfc1",
+        "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+        "name": "tls-client",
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
+        "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "tls-client@0.1.0|path",
+        "lineage_key": "tls-client|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [
+            "net-crypto/fips"
+          ],
+          "tls": [
+            "net-crypto/tls"
+          ]
+        },
+        "targets": [
+          {
+            "name": "tls_client",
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
+        "from": "pkg-e2c24feb028929c0cfc1",
+        "to": "pkg-8930409ffde7b44327bc",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.049
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-8930409ffde7b44327bc",
+          "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+          "name": "net-crypto",
+          "version": "0.2.0",
+          "source": "/workspace/vendor/net-crypto",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/net-crypto/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+          "portable_key": "net-crypto@0.2.0|path",
+          "lineage_key": "net-crypto|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [],
+            "tls": []
+          },
+          "targets": [
+            {
+              "name": "net_crypto",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-e2c24feb028929c0cfc1",
+          "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+          "name": "tls-client",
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
+          "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "tls-client@0.1.0|path",
+          "lineage_key": "tls-client|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [
+              "net-crypto/fips"
+            ],
+            "tls": [
+              "net-crypto/tls"
+            ]
+          },
+          "targets": [
+            {
+              "name": "tls_client",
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
+          "from": "pkg-e2c24feb028929c0cfc1",
+          "to": "pkg-8930409ffde7b44327bc",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-e2c24feb028929c0cfc1"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "custom",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.049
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
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.049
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
+      "line_count": 3
+    },
+    {
+      "run": "default",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 3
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.049
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-e2c24feb028929c0cfc1",
+      "to": "pkg-8930409ffde7b44327bc",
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
+    "resolver": "unknown",
+    "runs": {
+      "default": {}
+    },
+    "causal_paths": {
+      "default": []
+    },
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-e2c24feb028929c0cfc1",
+      "pkg-8930409ffde7b44327bc"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-8930409ffde7b44327bc",
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.049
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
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

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,119 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "3210b9553727d3be",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "86d8de05d83fa30e3fa9e1708ba16a97fb6dae06460128e75c0fce8150ab4ae8",
+  "started_at": "2026-12-07T05:41:09.544518+00:00",
+  "finished_at": "2026-12-07T05:41:09.815955+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "1301ace0c35c54802ed9a34553473f4341814beebb981d66c1a8499790b106da"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "edfa9e8043fd4fb61b01aaa142756626cad6b0c01e1bdb960d8505c45616bab1"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b0c40fec8589f91526c379b952e5551576186a735fee910b85ba1c2b3300f074"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "056c56c2a93a95cc5e652762396a16a9f5d4e9dec9f1e406e1add59d024a4f0e"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "34fbb96972ddc5555a5be19641c4d076a75abfc4eb8aaf1589e828c83a14d5db"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "66c25eee08d4b99c279abdaaf47eb4ac415cdcd46699a5166697d23311c50c85"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "3a587125d960147472062959bda5eccd6847c47352d051e523792e612ed619cd"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "18f20841938e6b0c52d0b0edf710aac64f71a1f68c90839a7aa6d6c90309a49d"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.049
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,157 @@
+{
+  "packages": [
+    {
+      "name": "net-crypto",
+      "version": "0.2.0",
+      "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "name": "net_crypto",
+          "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [],
+        "tls": []
+      },
+      "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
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
+      "name": "tls-client",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#tls-client@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "net-crypto",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": false,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/net-crypto"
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
+          "name": "tls_client",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [
+          "net-crypto/fips"
+        ],
+        "tls": [
+          "net-crypto/tls"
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
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "tls"
+        ]
+      },
+      {
+        "id": "path+file:///workspace#tls-client@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/net-crypto#0.2.0"
+        ],
+        "deps": [
+          {
+            "name": "net_crypto",
+            "pkg": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "tls"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#tls-client@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,98 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "3210b9553727d3be",
+  "status": "completed",
+  "started_at": "2026-12-07T05:41:09.544518+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml",
+    "--features",
+    "tls"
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
+      "/workspace/Cargo.toml",
+      "--features",
+      "tls"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.049
+    }
+  ],
+  "finished_at": "2026-12-07T05:41:09.815955+00:00",
+  "duration_seconds": 1.767
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,20 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","normal"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","features"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/original/attempt-3/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,53 @@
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
+    }
+  ]
+}
```

### 冻结版本（`release`） · 试次 3（`通过`，物理 Token `143,599`，参考费用 `$0.00601`，耗时 `62.3 s`）

- 检查项明细：`artifacts_complete_and_fresh`=1.0, `delivery_fields_complete`=1.0, `mcp_or_script_used`=1.0, `report_has_required_sections`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（9 个）：[`report.md`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/report.md)（added）、[`reproduce-tree.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/reproduce-tree.json)（added）、[`tree-analysis.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-analysis.json)（added）、[`tree-artifacts.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-artifacts.json)（added）、[`tree-cargo-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-cargo-metadata.json)（added）、[`tree-commands.log`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-commands.log)（added）、[`tree-metadata.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-metadata.json)（added）、[`tree-output.log`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-output.log)（added）、[`tree-plan.json`](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-plan.json)（added）

**Agent 最终回复：**

```text
已按 rust-tree 技能规范执行完成（MCP `rust_tree`，workflow `completed`，fresh 产物）。

- **结论**：通过（未触发风险/质量信号）
- **范围**：workspace=False；package=all；target=host（空）；features=custom=["tls"]；edges=normal；invert_crates=[]；matrix=disabled
- **命令与 cwd**：`/workspace`；`cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal` → 0；`... -e features` → 0
- **产物路径**：`report.md`、`tree-analysis.json`、`tree-metadata.json`、`tree-artifacts.json`、`tree-output.log`（均在 `/workspace/`）
- **发现与委托**：
  - 依赖图 2 节点/1 边：`tls-client v0.1.0 -> net-crypto v0.2.0`；重复版本 0，风险等级 info。
  - Feature 路径：清单层面可确认 `tls-client.tls = ["net-crypto/tls"]`（`net-crypto` 声明 `tls = []`，且以 `default-features=false` 引入）。但 `-e features` 实际输出未含 feature 注解，`tree-analysis.json` 的 `features.activation_count=0`、`causal_paths=[]`，故上述为**清单声明路径**，非逐节点 feature 传播证据。
  - 未验证项：结构化 feature 启用路径缺失（工具未解析到），不影响"通过"结论的依赖解析部分。
  - 若需改依赖/feature 请委托 `rust-coding`；漏洞/合规审计请委托 `rust-supply-chain`。
```

**文件变动：`report.md`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/report.md)**

````diff
--- /dev/null
+++ after/report.md
@@ -0,0 +1,119 @@
+# Rust 依赖树检查报告
+
+> 生成时间：2026-12-07T05:59:46+00:00
+
+## 执行摘要
+
+| 项目 | 值 |
+| --- | --- |
+| 结论 | 通过 |
+| 检查状态 | completed |
+| 检查范围 | workspace=False, package=all, target=host, features=custom |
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
+| 实际命令数量 | 2 |
+
+## 检查配置摘要
+
+| 配置项 | 当前值 |
+| --- | --- |
+| workspace | False |
+| package |  |
+| target triple |  |
+| feature mode | custom |
+| edges | normal |
+
+## 依赖树摘要
+
+| Package | Version | Source | Workspace |
+| --- | --- | --- | --- |
+| net-crypto | 0.2.0 | /workspace/vendor/net-crypto | False |
+| tls-client | 0.1.0 | /workspace | True |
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
+| default |  | 观察到的启用路径，不证明feature泄漏或冲突 |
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
+| net-crypto v0.2.0 | tls-client v0.1.0 -> net-crypto v0.2.0 |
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
+| none | 0 | 0 | 0 | 0 |
+
+## 依赖图
+
+```mermaid
+graph TD
+    n_3742838f24["tls-client v0.1.0"] -->|main| n_bdb1490bea["net-crypto v0.2.0"]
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

**文件变动：`reproduce-tree.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/reproduce-tree.json)**

```diff
--- /dev/null
+++ after/reproduce-tree.json
@@ -0,0 +1,3 @@
+# cwd: /workspace
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features
```

**文件变动：`tree-analysis.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-analysis.json)**

```diff
--- /dev/null
+++ after/tree-analysis.json
@@ -0,0 +1,675 @@
+{
+  "schema": "rust-tree-analysis-v1",
+  "resolver": "unknown",
+  "primary_run": "default",
+  "graph": {
+    "nodes": [
+      {
+        "id": "pkg-8930409ffde7b44327bc",
+        "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "name": "net-crypto",
+        "version": "0.2.0",
+        "source": "/workspace/vendor/net-crypto",
+        "source_kind": "path",
+        "source_details": {
+          "kind": "path",
+          "raw": null,
+          "registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "git_reference": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml"
+        },
+        "source_registry": null,
+        "git_url": null,
+        "git_rev": null,
+        "path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+        "workspace": false,
+        "workspace_default": false,
+        "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+        "portable_key": "net-crypto@0.2.0|path",
+        "lineage_key": "net-crypto|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [],
+          "tls": []
+        },
+        "targets": [
+          {
+            "name": "net_crypto",
+            "kind": [
+              "lib"
+            ],
+            "crate_types": [
+              "lib"
+            ],
+            "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+            "required_features": []
+          }
+        ],
+        "proc_macro": false
+      },
+      {
+        "id": "pkg-e2c24feb028929c0cfc1",
+        "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+        "name": "tls-client",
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
+        "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+        "portable_key": "tls-client@0.1.0|path",
+        "lineage_key": "tls-client|path",
+        "features": [
+          "default",
+          "fips",
+          "tls"
+        ],
+        "declared_features": {
+          "default": [],
+          "fips": [
+            "net-crypto/fips"
+          ],
+          "tls": [
+            "net-crypto/tls"
+          ]
+        },
+        "targets": [
+          {
+            "name": "tls_client",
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
+        "from": "pkg-e2c24feb028929c0cfc1",
+        "to": "pkg-8930409ffde7b44327bc",
+        "kind": "main",
+        "section": "main",
+        "run": "default"
+      }
+    ],
+    "roots": [
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "context": {
+      "run_id": "default",
+      "manifest_path": "/workspace/Cargo.toml",
+      "cwd": "/workspace",
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.047
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.047
+        }
+      ]
+    }
+  },
+  "runs": {
+    "default": {
+      "nodes": [
+        {
+          "id": "pkg-8930409ffde7b44327bc",
+          "cargo_id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+          "name": "net-crypto",
+          "version": "0.2.0",
+          "source": "/workspace/vendor/net-crypto",
+          "source_kind": "path",
+          "source_details": {
+            "kind": "path",
+            "raw": null,
+            "registry": null,
+            "git_url": null,
+            "git_rev": null,
+            "git_reference": null,
+            "path": "/workspace/vendor/net-crypto/Cargo.toml"
+          },
+          "source_registry": null,
+          "git_url": null,
+          "git_rev": null,
+          "path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
+          "workspace": false,
+          "workspace_default": false,
+          "exact_key": "net-crypto@0.2.0|/workspace/vendor/net-crypto/Cargo.toml",
+          "portable_key": "net-crypto@0.2.0|path",
+          "lineage_key": "net-crypto|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [],
+            "tls": []
+          },
+          "targets": [
+            {
+              "name": "net_crypto",
+              "kind": [
+                "lib"
+              ],
+              "crate_types": [
+                "lib"
+              ],
+              "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+              "required_features": []
+            }
+          ],
+          "proc_macro": false
+        },
+        {
+          "id": "pkg-e2c24feb028929c0cfc1",
+          "cargo_id": "path+file:///workspace#tls-client@0.1.0",
+          "name": "tls-client",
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
+          "exact_key": "tls-client@0.1.0|/workspace/Cargo.toml",
+          "portable_key": "tls-client@0.1.0|path",
+          "lineage_key": "tls-client|path",
+          "features": [
+            "default",
+            "fips",
+            "tls"
+          ],
+          "declared_features": {
+            "default": [],
+            "fips": [
+              "net-crypto/fips"
+            ],
+            "tls": [
+              "net-crypto/tls"
+            ]
+          },
+          "targets": [
+            {
+              "name": "tls_client",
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
+          "from": "pkg-e2c24feb028929c0cfc1",
+          "to": "pkg-8930409ffde7b44327bc",
+          "kind": "main",
+          "section": "main",
+          "run": "default"
+        }
+      ],
+      "roots": [
+        "pkg-e2c24feb028929c0cfc1"
+      ],
+      "context": {
+        "run_id": "default",
+        "manifest_path": "/workspace/Cargo.toml",
+        "cwd": "/workspace",
+        "package": null,
+        "target": null,
+        "feature_mode": "custom",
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
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "normal"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-1",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+            "exit_code": 0,
+            "duration_seconds": 0.047
+          },
+          {
+            "kind": "features",
+            "section": "features",
+            "command": [
+              "cargo",
+              "tree",
+              "--manifest-path",
+              "/workspace/Cargo.toml",
+              "--features",
+              "tls",
+              "--prefix",
+              "indent",
+              "-e",
+              "features"
+            ],
+            "run_id": "default",
+            "package": "",
+            "target": "",
+            "feature_mode": "custom",
+            "toolchain": "current",
+            "id": "tree-2",
+            "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+            "exit_code": 0,
+            "duration_seconds": 0.047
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
+      "package": null,
+      "target": null,
+      "feature_mode": "custom",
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
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "normal"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-1",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+          "exit_code": 0,
+          "duration_seconds": 0.047
+        },
+        {
+          "kind": "features",
+          "section": "features",
+          "command": [
+            "cargo",
+            "tree",
+            "--manifest-path",
+            "/workspace/Cargo.toml",
+            "--features",
+            "tls",
+            "--prefix",
+            "indent",
+            "-e",
+            "features"
+          ],
+          "run_id": "default",
+          "package": "",
+          "target": "",
+          "feature_mode": "custom",
+          "toolchain": "current",
+          "id": "tree-2",
+          "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+          "exit_code": 0,
+          "duration_seconds": 0.047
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
+      "line_count": 3
+    },
+    {
+      "run": "default",
+      "section": "features",
+      "command_id": "tree-2",
+      "edge_kind": "features",
+      "exit_code": 0,
+      "line_count": 3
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.047
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.047
+    }
+  ],
+  "edge_observations": [
+    {
+      "from": "pkg-e2c24feb028929c0cfc1",
+      "to": "pkg-8930409ffde7b44327bc",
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
+    "resolver": "unknown",
+    "runs": {
+      "default": {}
+    },
+    "causal_paths": {
+      "default": []
+    },
+    "changes": {},
+    "shared_activations": [],
+    "activation_count": 0,
+    "interpretation": "observed-path-candidates-not-proof-of-feature-leakage"
+  },
+  "inverse_dependencies": [],
+  "workspace_internal": [],
+  "paths": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-e2c24feb028929c0cfc1",
+      "pkg-8930409ffde7b44327bc"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
+    ]
+  },
+  "focused_paths": {},
+  "cycles": [],
+  "dominators": {
+    "pkg-8930409ffde7b44327bc": [
+      "pkg-8930409ffde7b44327bc",
+      "pkg-e2c24feb028929c0cfc1"
+    ],
+    "pkg-e2c24feb028929c0cfc1": [
+      "pkg-e2c24feb028929c0cfc1"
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
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "normal"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-1",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+        "exit_code": 0,
+        "duration_seconds": 0.047
+      },
+      {
+        "kind": "features",
+        "section": "features",
+        "command": [
+          "cargo",
+          "tree",
+          "--manifest-path",
+          "/workspace/Cargo.toml",
+          "--features",
+          "tls",
+          "--prefix",
+          "indent",
+          "-e",
+          "features"
+        ],
+        "run_id": "default",
+        "package": "",
+        "target": "",
+        "feature_mode": "custom",
+        "toolchain": "current",
+        "id": "tree-2",
+        "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+        "exit_code": 0,
+        "duration_seconds": 0.047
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
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+    "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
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

**文件变动：`tree-artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-artifacts.json)**

```diff
--- /dev/null
+++ after/tree-artifacts.json
@@ -0,0 +1,119 @@
+{
+  "schema": "rust-tree-artifacts-v1",
+  "run_id": "f96dccd006dea671",
+  "status": "completed",
+  "config_path": "/workspace/config.toml",
+  "config_sha256": "86d8de05d83fa30e3fa9e1708ba16a97fb6dae06460128e75c0fce8150ab4ae8",
+  "started_at": "2026-12-07T05:59:45.826994+00:00",
+  "finished_at": "2026-12-07T05:59:46.085742+00:00",
+  "artifacts": [
+    {
+      "kind": "raw-output",
+      "path": "/workspace/tree-output.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "1301ace0c35c54802ed9a34553473f4341814beebb981d66c1a8499790b106da"
+    },
+    {
+      "kind": "commands-log",
+      "path": "/workspace/tree-commands.log",
+      "exists": true,
+      "fresh": true,
+      "sha256": "edfa9e8043fd4fb61b01aaa142756626cad6b0c01e1bdb960d8505c45616bab1"
+    },
+    {
+      "kind": "cargo-metadata",
+      "path": "/workspace/tree-cargo-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "b0c40fec8589f91526c379b952e5551576186a735fee910b85ba1c2b3300f074"
+    },
+    {
+      "kind": "metadata",
+      "path": "/workspace/tree-metadata.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "6b9b9de9545fb07dfe32470febba89d67d0e1dda37399043cec9bff4fc2c237f"
+    },
+    {
+      "kind": "analysis",
+      "path": "/workspace/tree-analysis.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "a0c8d125e538ca5350ad866269397cc56ef6b636b8c0033e7d2143192bb989de"
+    },
+    {
+      "kind": "plan",
+      "path": "/workspace/tree-plan.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "66c25eee08d4b99c279abdaaf47eb4ac415cdcd46699a5166697d23311c50c85"
+    },
+    {
+      "kind": "reproduce",
+      "path": "/workspace/reproduce-tree.json",
+      "exists": true,
+      "fresh": true,
+      "sha256": "3a587125d960147472062959bda5eccd6847c47352d051e523792e612ed619cd"
+    },
+    {
+      "kind": "report-md",
+      "path": "/workspace/report.md",
+      "exists": true,
+      "fresh": true,
+      "sha256": "d1134a22688ab9c9f40a90edb53124fd72dd81801437d715bbac464fcadf5827"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.047
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.047
+    }
+  ]
+}
```

**文件变动：`tree-cargo-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-cargo-metadata.json)**

```diff
--- /dev/null
+++ after/tree-cargo-metadata.json
@@ -0,0 +1,157 @@
+{
+  "packages": [
+    {
+      "name": "net-crypto",
+      "version": "0.2.0",
+      "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "name": "net_crypto",
+          "src_path": "/workspace/vendor/net-crypto/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [],
+        "tls": []
+      },
+      "manifest_path": "/workspace/vendor/net-crypto/Cargo.toml",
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
+      "name": "tls-client",
+      "version": "0.1.0",
+      "id": "path+file:///workspace#tls-client@0.1.0",
+      "license": null,
+      "license_file": null,
+      "description": null,
+      "source": null,
+      "dependencies": [
+        {
+          "name": "net-crypto",
+          "source": null,
+          "req": "*",
+          "kind": null,
+          "rename": null,
+          "optional": false,
+          "uses_default_features": false,
+          "features": [],
+          "target": null,
+          "registry": null,
+          "path": "/workspace/vendor/net-crypto"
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
+          "name": "tls_client",
+          "src_path": "/workspace/src/lib.rs",
+          "edition": "2021",
+          "doc": true,
+          "doctest": true,
+          "test": true
+        }
+      ],
+      "features": {
+        "default": [],
+        "fips": [
+          "net-crypto/fips"
+        ],
+        "tls": [
+          "net-crypto/tls"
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
+    }
+  ],
+  "workspace_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "workspace_default_members": [
+    "path+file:///workspace#tls-client@0.1.0"
+  ],
+  "resolve": {
+    "nodes": [
+      {
+        "id": "path+file:///workspace/vendor/net-crypto#0.2.0",
+        "dependencies": [],
+        "deps": [],
+        "features": [
+          "tls"
+        ]
+      },
+      {
+        "id": "path+file:///workspace#tls-client@0.1.0",
+        "dependencies": [
+          "path+file:///workspace/vendor/net-crypto#0.2.0"
+        ],
+        "deps": [
+          {
+            "name": "net_crypto",
+            "pkg": "path+file:///workspace/vendor/net-crypto#0.2.0",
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
+          "tls"
+        ]
+      }
+    ],
+    "root": "path+file:///workspace#tls-client@0.1.0"
+  },
+  "target_directory": "/workspace/target",
+  "version": 1,
+  "workspace_root": "/workspace",
+  "metadata": null
+}
```

**文件变动：`tree-commands.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-commands.log)**

```diff
--- /dev/null
+++ after/tree-commands.log
@@ -0,0 +1,2 @@
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal	0
+cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features	0
```

**文件变动：`tree-metadata.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-metadata.json)**

```diff
--- /dev/null
+++ after/tree-metadata.json
@@ -0,0 +1,98 @@
+{
+  "schema": "rust-tree-metadata-v1",
+  "run_id": "f96dccd006dea671",
+  "status": "completed",
+  "started_at": "2026-12-07T05:59:45.826994+00:00",
+  "config_path": "/workspace/config.toml",
+  "manifest_path": "/workspace/Cargo.toml",
+  "cwd": "/workspace",
+  "metadata_command": [
+    "cargo",
+    "metadata",
+    "--format-version",
+    "1",
+    "--manifest-path",
+    "/workspace/Cargo.toml",
+    "--features",
+    "tls"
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
+      "/workspace/Cargo.toml",
+      "--features",
+      "tls"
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal",
+      "exit_code": 0,
+      "duration_seconds": 0.047
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features",
+      "exit_code": 0,
+      "duration_seconds": 0.047
+    }
+  ],
+  "finished_at": "2026-12-07T05:59:46.085742+00:00",
+  "duration_seconds": 0.642
+}
```

**文件变动：`tree-output.log`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-output.log)**

```diff
--- /dev/null
+++ after/tree-output.log
@@ -0,0 +1,20 @@
+### COMMAND_ID: tree-1
+### COMMAND_JSON: {"kind":"main","section":"main","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","normal"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-1","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
+### COMMAND_ID: tree-2
+### COMMAND_JSON: {"kind":"features","section":"features","command":["cargo","tree","--manifest-path","/workspace/Cargo.toml","--features","tls","--prefix","indent","-e","features"],"run_id":"default","package":"","target":"","feature_mode":"custom","toolchain":"current","id":"tree-2","command_text":"cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"}
+### STDOUT:
+tls-client v0.1.0 (/workspace)
+└── net-crypto v0.2.0 (/workspace/vendor/net-crypto)
+### END_STDOUT
+### STDERR:
+
+### END_STDERR
+### EXIT_CODE: 0
```

**文件变动：`tree-plan.json`（`added`） · [查看完整原文件](raw/holdout-exec-05-confirmed-exec-features/release/attempt-3/tree-plan.json)**

```diff
--- /dev/null
+++ after/tree-plan.json
@@ -0,0 +1,53 @@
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
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "normal"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-1",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e normal"
+    },
+    {
+      "kind": "features",
+      "section": "features",
+      "command": [
+        "cargo",
+        "tree",
+        "--manifest-path",
+        "/workspace/Cargo.toml",
+        "--features",
+        "tls",
+        "--prefix",
+        "indent",
+        "-e",
+        "features"
+      ],
+      "run_id": "default",
+      "package": "",
+      "target": "",
+      "feature_mode": "custom",
+      "toolchain": "current",
+      "id": "tree-2",
+      "command_text": "cargo tree --manifest-path /workspace/Cargo.toml --features tls --prefix indent -e features"
+    }
+  ]
+}
```
