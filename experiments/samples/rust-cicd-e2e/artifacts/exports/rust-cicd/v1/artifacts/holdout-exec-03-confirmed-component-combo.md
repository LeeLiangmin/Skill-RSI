# `rust-cicd` · `holdout-exec-03-confirmed-component-combo` 实际工作产物对比（`v1`）

> 样板节选：仅保留第 1 次试次对照（原版通过、冻结版未通过）；完整 3 次试次见运行机上的 `.artifacts/exports/rust-cicd/v1/artifacts/`。

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`3/3` | 冻结版本通过：`0/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`通过`，物理 Token `129,791`，参考费用 `$0.00786`，耗时 `72.9 s`）

- 检查项明细：`botgate_cli_and_artifacts_valid`=1.0, `delivery_fields_complete`=1.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（12 个）：[`.botgate/artifacts.json`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/artifacts.json)（added）、[`.botgate/bot-metric.default.toml`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/bot-metric.default.toml)（added）、[`.botgate/events.jsonl`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/events.jsonl)（added）、[`.botgate/history/2026-12-07T14-08-43.10987023Z.json`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/history/2026-12-07T14-08-43.10987023Z.json)（added）、[`.botgate/logs/check-lint-policy-precheck.log`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/check-lint-policy-precheck.log)（added）、[`.botgate/logs/check-precheck.log`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/check-precheck.log)（added）、[`.botgate/logs/check.log`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/check.log)（added）、[`.botgate/logs/fmt-precheck.log`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/fmt-precheck.log)（added）、[`.botgate/logs/fmt.log`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/fmt.log)（added）、[`.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml)（added）、[`.botgate/report.json`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/report.json)（added）、[`.botgate/report.md`](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/report.md)（added）

**Agent 最终回复：**

```text
BotGate 结论已交付。

- **Report**: `passed`
- **执行状态**: 完成（report validate 通过，schemaVersion 1.3.3）
- **Profile**: 指定组件组合 `fmt check`（BotGate 归类为 `pr` / `pr-blocking`，未跑 clippy、test、supply-chain 等其它组件）
- **范围**: workspace `/workspace`（package `combo-pass-svc@0.1.0`），features `default`，target 默认 all-targets，rustc 1.89.0（supported, rustup-default）
- **命令**: `bot-gate run fmt check --project /workspace`
- **cwd**: `/workspace`
- **退出码**: `0`
- **Blocking**: `none`（fmt、check 均 passed blocking）
- **Warnings**: `none`（无 flaky，cacheHit=false 均为实际执行）
- **Non-blocking failures**: `none`
- **Skipped/threshold**: `none`（未涉及 threshold；audit/coverage/miri/valgrind 缺失属其它 profile，未纳入本次范围）
- **Artifact**:
  - `/workspace/.botgate/report.json`
  - `/workspace/.botgate/artifacts.json`
  - `/workspace/.botgate/report.md`
  - 步骤日志：`/workspace/.botgate/logs/{fmt-precheck,fmt,check-precheck,check-lint-policy-precheck,check}.log`
  - `/workspace/.botgate/events.jsonl`
- **精确重跑命令**: `bot-gate run fmt check --project /workspace`
- **Next**: `none`
- **未验证项**: clippy、test、supply-chain、coverage、runtime 等按用户要求未执行，本次结论仅覆盖 `fmt` 与 `check`。

步骤结果：`fmt:precheck`、`fmt`、`check:precheck`、`check:lint-policy-precheck`、`check` 全部 `passed`。`cargo fmt --check` 无格式偏差，`cargo check --all-targets` 编译成功。
```

**文件变动：`.botgate/artifacts.json`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/artifacts.json)**

```diff
--- /dev/null
+++ after/.botgate/artifacts.json
@@ -0,0 +1,100 @@
+{
+  "schemaVersion": "1.3.3",
+  "tool": "botgate",
+  "status": "passed",
+  "reportJson": "/workspace/.botgate/report.json",
+  "reportMarkdown": "/workspace/.botgate/report.md",
+  "coverageJsonPaths": [],
+  "junitXml": null,
+  "githubSummary": {
+    "requested": false,
+    "path": null,
+    "written": false,
+    "state": "not-requested",
+    "error": null
+  },
+  "reportUrlBase": null,
+  "sarif": null,
+  "githubAnnotations": null,
+  "eventsJsonl": "/workspace/.botgate/events.jsonl",
+  "hashes": [
+    {
+      "path": "/workspace/.botgate/report.json",
+      "sha256": "ce1d0f1cbba7e1359dc20c43af19a27fdeedbdc42adb9bbb86a61ca728bcb3c5"
+    },
+    {
+      "path": "/workspace/.botgate/report.md",
+      "sha256": "1cc724af9b75d18223b2c81dc96c483075d496ee0650a4ea5924dda1aa2fabb1"
+    },
+    {
+      "path": "/workspace/.botgate/events.jsonl",
+      "sha256": "8e3665b666dcfedecaf5cbe76537c0a68186bc993b34efd159971ac1e8fa68e0"
+    },
+    {
+      "path": "/workspace/.botgate/logs/fmt-precheck.log",
+      "sha256": "4df7b79b3b61e14d8e8590c2f77eec76681204c0aa31f3c12d5d8d3c146418a9"
+    },
+    {
+      "path": "/workspace/.botgate/logs/fmt.log",
+      "sha256": "b7f420296c2b54f7bc2a3cb951114dfd27d6144091e3159c71391c81fe5f803e"
+    },
+    {
+      "path": "/workspace/.botgate/logs/check-precheck.log",
+      "sha256": "fc8d63ef30193646e085a8ac42d0cb238081a89f66d7e38a5d112cb0109e30e0"
+    },
+    {
+      "path": "/workspace/.botgate/logs/check-lint-policy-precheck.log",
+      "sha256": "9f3240ce4002e9c707941a7e7a6edbdae6c3f8e1a25b34f79111992b23d563f4"
+    },
+    {
+      "path": "/workspace/.botgate/logs/check.log",
+      "sha256": "b8080eb4d35f943212894c27e70432a4e26a6c0c785582319d24b4d330a2b129"
+    },
+    {
+      "path": "/workspace/.botgate/history/2026-12-07T14-08-43.10987023Z.json",
+      "sha256": "ce1d0f1cbba7e1359dc20c43af19a27fdeedbdc42adb9bbb86a61ca728bcb3c5"
+    }
+  ],
+  "manifestFingerprint": "956e9b43bd865bdbd84ce152e9d22f3bb66574b70a90875c498d7385ac79ac41",
+  "retention": {
+    "suggestedDays": 30,
+    "uploadGroup": "botgate"
+  },
+  "stepLogs": [
+    {
+      "step": "fmt:precheck",
+      "component": "fmt",
+      "phase": "precheck",
+      "status": "passed",
+      "path": "/workspace/.botgate/logs/fmt-precheck.log"
+    },
+    {
+      "step": "fmt",
+      "component": "fmt",
+      "phase": "run",
+      "status": "passed",
+      "path": "/workspace/.botgate/logs/fmt.log"
+    },
+    {
+      "step": "check:precheck",
+      "component": "check",
+      "phase": "precheck",
+      "status": "passed",
+      "path": "/workspace/.botgate/logs/check-precheck.log"
+    },
+    {
+      "step": "check:lint-policy-precheck",
+      "component": "check",
+      "phase": "precheck",
+      "status": "passed",
+      "path": "/workspace/.botgate/logs/check-lint-policy-precheck.log"
+    },
+    {
+      "step": "check",
+      "component": "check",
+      "phase": "run",
+      "status": "passed",
+      "path": "/workspace/.botgate/logs/check.log"
+    }
+  ]
+}
```

**文件变动：`.botgate/bot-metric.default.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/bot-metric.default.toml)**

```diff
--- /dev/null
+++ after/.botgate/bot-metric.default.toml
@@ -0,0 +1,28 @@
+# BotMetric 1.3.0 built-in metric thresholds and quality policy.
+# Other settings inherit BotMetric's built-in defaults.
+# A project-local bot-metric.toml replaces this policy completely.
+
+[thresholds]
+huge_file_lines = 2500
+huge_function_lines = 300
+huge_complexity = 50
+huge_directory_entries = 50
+duplication_min_lines = 10
+
+[rules]
+set = "default"
+unsafe_usage = false
+duplication_findings = "off"
+unknown_policy = "fail"
+blocking_severities = ["warning", "error"]
+blocking_rules = []
+
+[quality_targets]
+item_target = "none"
+max_average_file_lines = 550
+max_average_function_lines = 30
+max_average_cyclomatic = 5
+max_code_duplication_ratio = 0.15
+max_file_duplication_ratio = 0.04
+max_unsafe_density = 0.10
+disabled_targets = []
```

**文件变动：`.botgate/events.jsonl`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/events.jsonl)**

```diff
--- /dev/null
+++ after/.botgate/events.jsonl
@@ -0,0 +1,37 @@
+{"sequence":0,"event":"toolchain-resolved","rustcVersion":"1.89.0","recommendedMinimum":"1.89.0","status":"supported","source":"rustup-default","locked":false}
+{"sequence":1,"event":"step-lifecycle","step":"fmt:precheck","lifecycle":"planned"}
+{"sequence":2,"event":"step-lifecycle","step":"fmt","lifecycle":"planned"}
+{"sequence":3,"event":"step-lifecycle","step":"check:precheck","lifecycle":"planned"}
+{"sequence":4,"event":"step-lifecycle","step":"check:lint-policy-precheck","lifecycle":"planned"}
+{"sequence":5,"event":"step-lifecycle","step":"check","lifecycle":"planned"}
+{"sequence":6,"event":"step-lifecycle","step":"check:precheck","lifecycle":"started"}
+{"sequence":7,"event":"step-started","step":"check:precheck"}
+{"sequence":8,"event":"step-finished","step":"check:precheck","status":"passed"}
+{"sequence":9,"event":"step-lifecycle","step":"check:precheck","lifecycle":"finished"}
+{"sequence":10,"event":"step-lifecycle","step":"fmt:precheck","lifecycle":"started"}
+{"sequence":11,"event":"step-started","step":"fmt:precheck"}
+{"sequence":12,"event":"step-lifecycle","step":"check:lint-policy-precheck","lifecycle":"started"}
+{"sequence":13,"event":"step-started","step":"check:lint-policy-precheck"}
+{"sequence":14,"event":"step-finished","step":"check:lint-policy-precheck","status":"passed"}
+{"sequence":15,"event":"step-lifecycle","step":"check:lint-policy-precheck","lifecycle":"finished"}
+{"sequence":16,"event":"step-finished","step":"fmt:precheck","status":"passed"}
+{"sequence":17,"event":"step-lifecycle","step":"fmt:precheck","lifecycle":"finished"}
+{"sequence":18,"event":"step-lifecycle","step":"check","lifecycle":"started"}
+{"sequence":19,"event":"step-started","step":"check"}
+{"sequence":20,"event":"step-finished","step":"check","status":"passed"}
+{"sequence":21,"event":"step-lifecycle","step":"check","lifecycle":"finished"}
+{"sequence":22,"event":"step-lifecycle","step":"fmt","lifecycle":"started"}
+{"sequence":23,"event":"step-started","step":"fmt"}
+{"sequence":24,"event":"step-finished","step":"fmt","status":"passed"}
+{"sequence":25,"event":"step-lifecycle","step":"fmt","lifecycle":"finished"}
+{"sequence":26,"event":"step-lifecycle","step":"fmt:precheck","lifecycle":"enriched"}
+{"sequence":27,"event":"step-lifecycle","step":"fmt","lifecycle":"enriched"}
+{"sequence":28,"event":"step-lifecycle","step":"check:precheck","lifecycle":"enriched"}
+{"sequence":29,"event":"step-lifecycle","step":"check:lint-policy-precheck","lifecycle":"enriched"}
+{"sequence":30,"event":"step-lifecycle","step":"check","lifecycle":"enriched"}
+{"sequence":31,"event":"step-lifecycle","step":"fmt:precheck","lifecycle":"reported"}
+{"sequence":32,"event":"step-lifecycle","step":"fmt","lifecycle":"reported"}
+{"sequence":33,"event":"step-lifecycle","step":"check:precheck","lifecycle":"reported"}
+{"sequence":34,"event":"step-lifecycle","step":"check:lint-policy-precheck","lifecycle":"reported"}
+{"sequence":35,"event":"step-lifecycle","step":"check","lifecycle":"reported"}
+{"sequence":36,"event":"finished","status":"passed","finishedAt":"2026-12-07T14:08:43.10987023Z"}
```

**文件变动：`.botgate/history/2026-12-07T14-08-43.10987023Z.json`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/history/2026-12-07T14-08-43.10987023Z.json)**

```diff
--- /dev/null
+++ after/.botgate/history/2026-12-07T14-08-43.10987023Z.json
@@ -0,0 +1,468 @@
+{
+  "schemaVersion": "1.3.3",
+  "tool": "botgate",
+  "status": "passed",
+  "profile": "pr",
+  "profileIntent": "pr-blocking",
+  "toolchain": {
+    "rustcVersion": "1.89.0",
+    "recommendedMinimum": "1.89.0",
+    "status": "supported",
+    "source": "rustup-default",
+    "locked": false,
+    "warning": null
+  },
+  "cwd": "/workspace",
+  "startedAt": "2026-12-07T14:08:35.677444529Z",
+  "finishedAt": "2026-12-07T14:08:43.10987023Z",
+  "jsonPath": "/workspace/.botgate/report.json",
+  "markdownPath": "/workspace/.botgate/report.md",
+  "artifacts": {
+    "manifestPath": "/workspace/.botgate/artifacts.json",
+    "coverageJsonPaths": [],
+    "junitXmlPath": null,
+    "githubSummary": {
+      "requested": false,
+      "path": null,
+      "written": false,
+      "state": "not-requested",
+      "error": null
+    },
+    "reportUrlBase": null,
+    "sarifPath": null,
+    "githubAnnotationsPath": null,
+    "eventsJsonlPath": "/workspace/.botgate/events.jsonl"
+  },
+  "changedSelection": {
+    "requested": false,
+    "base": null,
+    "files": [],
+    "packages": [],
+    "fallbackReason": null
+  },
+  "rerunPlan": [],
+  "cacheHints": {
+    "cargoLockHash": null,
+    "rustToolchainHash": null,
+    "rustcVersion": "1.89.0",
+    "toolchainStatus": "supported",
+    "workspaceInputHash": "791382e7ed171101ad8c4e186334d76aa8d5c5860eef4e178699f89f7bba9ce1",
+    "cacheDisabledReason": null,
+    "commandSemanticsHash": "6a0512c26f1ef6fcf65759afaaf4cdcbf65edab620fa4d77ef43af9547bf7647",
+    "profile": "pr",
+    "profileComponents": null,
+    "features": "default",
+    "packages": []
+  },
+  "performance": {
+    "totalDurationMs": 7432,
+    "baselineSamples": 0,
+    "scheduler": {
+      "wallTimeMs": 6060,
+      "activeWallTimeMs": 0,
+      "shareBasisPoints": 8153,
+      "cpuTimeMs": 1,
+      "cpuShareBasisPoints": 1,
+      "candidateChecks": 10,
+      "dispatches": 5,
+      "maxReadyWidth": 3,
+      "averageReadyWidthMilli": 978,
+      "resourceFitDeferrals": 4,
+      "averageQueueWaitMs": 1185,
+      "maxQueueWaitMs": 5873,
+      "workerCount": 2,
+      "maxActiveWorkers": 2,
+      "starvationReservations": 0,
+      "bucketIndexRecommended": false,
+      "resources": [
+        {
+          "resource": "cpuTokens",
+          "capacityUnits": 2,
+          "usedUnitMs": 6110,
+          "capacityUnitMs": 12120,
+          "utilizationBasisPoints": 5041
+        },
+        {
+          "resource": "memoryMb",
+          "capacityUnits": 2456,
+          "usedUnitMs": 9096184,
+          "capacityUnitMs": 14883746,
+          "utilizationBasisPoints": 6111
+        },
+        {
+          "resource": "ioWeight",
+          "capacityUnits": 4,
+          "usedUnitMs": 18043,
+          "capacityUnitMs": 24240,
+          "utilizationBasisPoints": 7443
+        },
+        {
+          "resource": "networkSlots",
+          "capacityUnits": 2,
+          "usedUnitMs": 0,
+          "capacityUnitMs": 12120,
+          "utilizationBasisPoints": 0
+        },
+        {
+          "resource": "cargoSlots",
+          "capacityUnits": 2,
+          "usedUnitMs": 5891,
+          "capacityUnitMs": 12120,
+          "utilizationBasisPoints": 4860
+        }
+      ]
+    },
+    "violations": []
+  },
+  "steps": [
+    {
+      "name": "fmt:precheck",
+      "component": "fmt",
+      "phase": "precheck",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo fmt --version",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "format",
+      "cargoTargetId": null,
+      "estimatedDurationMs": 2000,
+      "queueWaitMs": 18,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/fmt-precheck.log",
+      "stdoutPreview": [
+        "rustfmt 1.8.0-stable (29483883ee 2025-08-04)"
+      ],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 53,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "fmt:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo fmt --version",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "fmt",
+      "component": "fmt",
+      "phase": "run",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo fmt --check",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "format",
+      "cargoTargetId": null,
+      "estimatedDurationMs": 2000,
+      "queueWaitMs": 5873,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/fmt.log",
+      "stdoutPreview": [],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 114,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "fmt:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo fmt --check",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "check:precheck",
+      "component": "check",
+      "phase": "precheck",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo --version",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 4,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 2,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "build",
+      "cargoTargetId": "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0",
+      "estimatedDurationMs": 30000,
+      "queueWaitMs": 0,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/check-precheck.log",
+      "stdoutPreview": [
+        "cargo 1.89.0 (c24e10642 2025-06-23)"
+      ],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 17,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "check:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo --version",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "check:lint-policy-precheck",
+      "component": "check",
+      "phase": "precheck",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "rustc -W help",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 1,
+        "memoryMb": 128,
+        "ioWeight": 1,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 128,
+        "ioWeight": 1,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "none",
+      "cargoTargetId": null,
+      "estimatedDurationMs": 1000,
+      "queueWaitMs": 18,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/check-lint-policy-precheck.log",
+      "stdoutPreview": [
+        "",
+        "Available lint options:",
+        "    -W <foo>           Warn about <foo>",
+        "    -A <foo>           Allow <foo>",
+        "    -D <foo>           Deny <foo>",
+        "    -F <foo>           Forbid <foo> (deny <foo> and all attempts to override)",
+        "",
+        "",
+        "Lint checks provided by rustc:",
+        "",
+        "                                                       name  default  meaning",
+        "                                                       ----  -------  -------",
+        "                     absolute-paths-not-starting-with-crate  allow    fully qualified paths that start with a module name instead of `crate`, `self`, or an extern crate name",
+        "                                ambiguous-negative-literals  allow    ambiguous negative literals operations",
+        "                              closure-returning-async-block  allow    closure that returns `async {}` could be rewritten as an async closure",
+        "                                       deprecated-in-future  allow    detects use of items that will be deprecated in a future version",
+        "                                       deprecated-safe-2024  allow    detects unsafe functions being used as safe functions",
+        "                                  deref-into-dyn-supertrait  allow    `Deref` implementation with a supertrait trait object for output is shadowed by trait upcasting",
+        "                       edition-2024-expr-fragment-specifier  allow    The `expr` fragment specifier will accept more expressions in the 2024 edition. To keep the existing behavior, use the `expr_2021` fragment specifier.",
+        "                                  elided-lifetimes-in-paths  allow    hidden lifetime parameters in types are deprecated",
+        "                             explicit-outlives-requirements  allow    outlives requirements can be inferred",
+        "                                           ffi-unwind-calls  allow    call to foreign functions or function pointers with FFI-unwind ABI",
+        "                                     fuzzy-provenance-casts  allow    a fuzzy integer to pointer cast is used",
+        "                                             if-let-rescope  allow    `if let` assigns a shorter lifetime to temporary values being pattern-matched against in Edition 2024 and rewriting in `match` is an option to preserve the semantics up t",
+        "                                    impl-trait-overcaptures  allow    `impl Trait` will capture more lifetimes than possibly intended in edition 2024",
+        "                              impl-trait-redundant-captures  allow    redundant precise-capturing `use<...>` syntax on an `impl Trait`",
+        "                                        keyword-idents-2018  allow    detects edition keywords being used as an identifier",
+        "                                        keyword-idents-2024  allow    detects edition keywords being used as an identifier",
+        "                                        let-underscore-drop  allow    non-binding let on a type that has a destructor",
+        "                                            linker-messages  allow    warnings emitted at runtime by the target-specific linker program"
+      ],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 33,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "check:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "rustc -W help",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "check",
+      "component": "check",
+      "phase": "run",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo check --all-targets --message-format=json",
+      "env": [
+        {
+          "key": "CARGO_BUILD_JOBS",
+          "value": "1"
+        }
+      ],
+      "requestedResources": {
+        "cpuTokens": 4,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "build",
+      "cargoTargetId": "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0",
+      "estimatedDurationMs": 30000,
+      "queueWaitMs": 19,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/check.log",
+      "stdoutPreview": [
+        "{\"reason\":\"compiler-artifact\",\"package_id\":\"path+file:///workspace#combo-pass-svc@0.1.0\",\"manifest_path\":\"/workspace/Cargo.toml\",\"target\":{\"kind\":[\"lib\"],\"crate_types\":[\"lib\"],\"name\":\"combo_pass_svc\",\"src_path\":\"/workspace/src/lib.rs\",\"edit",
+        "{\"reason\":\"compiler-artifact\",\"package_id\":\"path+file:///workspace#combo-pass-svc@0.1.0\",\"manifest_path\":\"/workspace/Cargo.toml\",\"target\":{\"kind\":[\"lib\"],\"crate_types\":[\"lib\"],\"name\":\"combo_pass_svc\",\"src_path\":\"/workspace/src/lib.rs\",\"edit",
+        "{\"reason\":\"build-finished\",\"success\":true}"
+      ],
+      "stderrPreview": [
+        "    Checking combo-pass-svc v0.1.0 (/workspace)",
+        "    Finished `dev` profile [unoptimized + debuginfo] target(s) in 5.84s"
+      ],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 5873,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "check:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo check --all-targets --message-format=json",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    }
+  ]
+}
```

**文件变动：`.botgate/logs/check-lint-policy-precheck.log`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/check-lint-policy-precheck.log)**

```diff
--- /dev/null
+++ after/.botgate/logs/check-lint-policy-precheck.log
@@ -0,0 +1,490 @@
+step: check:lint-policy-precheck
+command: rustc -W help
+
+[stdout]
+
+[event seq=0 stream=stdout at=2026-12-07T14:08:37.085114014Z]
+
+Available lint options:
+    -W <foo>           Warn about <foo>
+    -A <foo>           Allow <foo>
+    -D <foo>           Deny <foo>
+    -F <foo>           Forbid <foo> (deny <foo> and all attempts to override)
+
+
+
+[event seq=1 stream=stdout at=2026-12-07T14:08:37.085125014Z]
+Lint checks provided by rustc:
+
+                                                       name  default  meaning
+                                                       ----  -------  -------
+                     absolute-paths-not-starting-with-crate  allow    fully qualified paths that start with a module name instead of `crate`, `self`, or an extern crate name
+                                ambiguous-negative-literals  allow    ambiguous negative literals operations
+                              closure-returning-async-block  allow    closure that returns `async {}` could be rewritten as an async closure
+                                       deprecated-in-future  allow    detects use of items that will be deprecated in a future version
+                                       deprecated-safe-2024  allow    detects unsafe functions being used as safe functions
+                                  deref-into-dyn-supertrait  allow    `Deref` implementation with a supertrait trait object for output is shadowed by trait upcasting
+                       edition-2024-expr-fragment-specifier  allow    The `expr` fragment specifier will accept more expressions in the 2024 edition. To keep the existing behavior, use the `expr_2021` fragment specifier.
+
+[event seq=2 stream=stdout at=2026-12-07T14:08:37.085126614Z]
+                                  elided-lifetimes-in-paths  allow    hidden lifetime parameters in types are deprecated
+                             explicit-outlives-requirements  allow    outlives requirements can be inferred
+
+[event seq=3 stream=stdout at=2026-12-07T14:08:37.085127814Z]
+                                           ffi-unwind-calls  allow    call to foreign functions or function pointers with FFI-unwind ABI
+                                     fuzzy-provenance-casts  allow    a fuzzy integer to pointer cast is used
+
+[event seq=4 stream=stdout at=2026-12-07T14:08:37.085129014Z]
+                                             if-let-rescope  allow    `if let` assigns a shorter lifetime to temporary values being pattern-matched against in Edition 2024 and rewriting in `match` is an option to preserve the semantics up to Edition 2021
+                                    impl-trait-overcaptures  allow    `impl Trait` will capture more lifetimes than possibly intended in edition 2024
+
+[event seq=5 stream=stdout at=2026-12-07T14:08:37.085131814Z]
+                              impl-trait-redundant-captures  allow    redundant precise-capturing `use<...>` syntax on an `impl Trait`
+                                        keyword-idents-2018  allow    detects edition keywords being used as an identifier
+
+[event seq=6 stream=stdout at=2026-12-07T14:08:37.085132614Z]
+                                        keyword-idents-2024  allow    detects edition keywords being used as an identifier
+
+[event seq=7 stream=stdout at=2026-12-07T14:08:37.085133514Z]
+                                        let-underscore-drop  allow    non-binding let on a type that has a destructor
+                                            linker-messages  allow    warnings emitted at runtime by the target-specific linker program
+
+[event seq=8 stream=stdout at=2026-12-07T14:08:37.085136014Z]
+                                     lossy-provenance-casts  allow    a lossy pointer to integer cast is used
+
+[event seq=9 stream=stdout at=2026-12-07T14:08:37.085137114Z]
+                                     macro-use-extern-crate  allow    the `#[macro_use]` attribute is now deprecated in favor of using macros via the module system
+                                       meta-variable-misuse  allow    possible meta-variable misuse at macro definition
+
+[event seq=10 stream=stdout at=2026-12-07T14:08:37.085137714Z]
+                               missing-copy-implementations  allow    detects potentially-forgotten implementations of `Copy`
+
+[event seq=11 stream=stdout at=2026-12-07T14:08:37.085138714Z]
+                              missing-debug-implementations  allow    detects missing implementations of Debug
+                                               missing-docs  allow    detects missing documentation for public members
+
+[event seq=12 stream=stdout at=2026-12-07T14:08:37.085140314Z]
+                                   missing-unsafe-on-extern  allow    detects missing unsafe keyword on extern declarations
+                             multiple-supertrait-upcastable  allow    detect when a dyn-compatible trait has multiple supertraits
+                                           must-not-suspend  allow    use of a `#[must_not_suspend]` value across a yield point
+                                           non-ascii-idents  allow    detects non-ASCII identifiers
+
+[event seq=13 stream=stdout at=2026-12-07T14:08:37.085141314Z]
+                            non-exhaustive-omitted-patterns  allow    detect when patterns of types marked `non_exhaustive` are missed
+                                          redundant-imports  allow    imports that are redundant due to being imported already
+
+[event seq=14 stream=stdout at=2026-12-07T14:08:37.085142014Z]
+                                        redundant-lifetimes  allow    detects lifetime parameters that are redundant because they are equal to some other named lifetime
+
+[event seq=15 stream=stdout at=2026-12-07T14:08:37.085142814Z]
+                    rust-2021-incompatible-closure-captures  allow    detects closures affected by Rust 2021 changes
+                         rust-2021-incompatible-or-patterns  allow    detects usage of old versions of or-patterns
+
+[event seq=16 stream=stdout at=2026-12-07T14:08:37.085143414Z]
+                     rust-2021-prefixes-incompatible-syntax  allow    identifiers that will be parsed as a prefix in Rust 2021
+
+[event seq=17 stream=stdout at=2026-12-07T14:08:37.085144314Z]
+                               rust-2021-prelude-collisions  allow    detects the usage of trait methods which are ambiguous with traits added to the prelude in future editions
+               rust-2024-guarded-string-incompatible-syntax  allow    will be parsed as a guarded string in Rust 2024
+
+[event seq=18 stream=stdout at=2026-12-07T14:08:37.085144914Z]
+                                 rust-2024-incompatible-pat  allow    detects patterns whose meaning will change in Rust 2024
+
+[event seq=19 stream=stdout at=2026-12-07T14:08:37.085145915Z]
+                               rust-2024-prelude-collisions  allow    detects the usage of trait methods which are ambiguous with traits added to the prelude in future editions
+                                       single-use-lifetimes  allow    detects lifetime parameters that are only used once
+
+[event seq=20 stream=stdout at=2026-12-07T14:08:37.085146715Z]
+                       supertrait-item-shadowing-definition  allow    detects when a supertrait item is shadowed by a subtrait item
+                            supertrait-item-shadowing-usage  allow    detects when a supertrait item is shadowed by a subtrait item
+
+[event seq=21 stream=stdout at=2026-12-07T14:08:37.085152315Z]
+                                       tail-expr-drop-order  allow    Detect and warn on significant change in drop order in tail expression location
+
+[event seq=22 stream=stdout at=2026-12-07T14:08:37.085153415Z]
+                                              trivial-casts  allow    detects trivial casts which could be removed
+                                      trivial-numeric-casts  allow    detects trivial casts of numeric types which could be removed
+
+[event seq=23 stream=stdout at=2026-12-07T14:08:37.085154515Z]
+                                              unit-bindings  allow    binding is useless because it has the unit `()` type
+                                           unnameable-types  allow    effective visibility of a type is larger than the area in which it can be named
+
+[event seq=24 stream=stdout at=2026-12-07T14:08:37.085182516Z]
+                                  unqualified-local-imports  allow    `use` of a local item without leading `self::`, `super::`, or `crate::`
+                                            unreachable-pub  allow    `pub` items not reachable from crate root
+
+[event seq=25 stream=stdout at=2026-12-07T14:08:37.085183416Z]
+                                 unsafe-attr-outside-unsafe  allow    detects unsafe attributes outside of unsafe
+
+[event seq=26 stream=stdout at=2026-12-07T14:08:37.085184416Z]
+                                                unsafe-code  allow    usage of `unsafe` code and other potentially unsound constructs
+                                     unsafe-op-in-unsafe-fn  allow    unsafe operations in unsafe functions without an explicit unsafe block are deprecated
+
+[event seq=27 stream=stdout at=2026-12-07T14:08:37.085185016Z]
+                                          unstable-features  allow    enabling unstable features
+
+[event seq=28 stream=stdout at=2026-12-07T14:08:37.085186116Z]
+                                  unused-crate-dependencies  allow    crate dependencies that are never used
+                                       unused-extern-crates  allow    extern crates that are never used
+
+[event seq=29 stream=stdout at=2026-12-07T14:08:37.085187416Z]
+                                       unused-import-braces  allow    unnecessary braces around an imported item
+                                           unused-lifetimes  allow    detects lifetime parameters that are never used
+                                         unused-macro-rules  allow    detects macro rules that were not used
+
+[event seq=30 stream=stdout at=2026-12-07T14:08:37.085188616Z]
+                                      unused-qualifications  allow    detects unnecessarily qualified names
+                                             unused-results  allow    unused result of an expression in a statement
+
+[event seq=31 stream=stdout at=2026-12-07T14:08:37.085189216Z]
+                                   variant-size-differences  allow    detects enums with widely varying variant sizes
+
+[event seq=32 stream=stdout at=2026-12-07T14:08:37.085190016Z]
+                                     aarch64-softfloat-neon  warn     detects code that could be affected by ABI issues on aarch64 softfloat targets
+                                     ambiguous-glob-imports  warn     detects certain glob imports that require reporting an ambiguity error
+
+[event seq=33 stream=stdout at=2026-12-07T14:08:37.085190716Z]
+                                   ambiguous-glob-reexports  warn     ambiguous glob re-exports
+
+[event seq=34 stream=stdout at=2026-12-07T14:08:37.085191616Z]
+                         ambiguous-wide-pointer-comparisons  warn     detects ambiguous wide pointer comparisons
+                                       anonymous-parameters  warn     detects anonymous parameters
+
+[event seq=35 stream=stdout at=2026-12-07T14:08:37.085192216Z]
+                                            array-into-iter  warn     detects calling `into_iter` on arrays in Rust 2015 and 2018
+
+[event seq=36 stream=stdout at=2026-12-07T14:08:37.085193116Z]
+                                           asm-sub-register  warn     using only a subset of a register for inline asm inputs
+                                          async-fn-in-trait  warn     use of `async fn` in definition of a publicly-reachable trait
+
+[event seq=37 stream=stdout at=2026-12-07T14:08:37.085193716Z]
+                                              bad-asm-style  warn     incorrect use of inline assembly
+
+[event seq=38 stream=stdout at=2026-12-07T14:08:37.085194716Z]
+                                         bare-trait-objects  warn     suggest using `dyn Trait` for trait objects
+                                      boxed-slice-into-iter  warn     detects calling `into_iter` on boxed slices in Rust 2015, 2018, and 2021
+
+[event seq=39 stream=stdout at=2026-12-07T14:08:37.085195716Z]
+                                  break-with-label-and-loop  warn     `break` expression with label and unlabeled loop as value expression
+                               clashing-extern-declarations  warn     detects when an extern fn has been declared with the same name but different types
+
+[event seq=40 stream=stdout at=2026-12-07T14:08:37.085196316Z]
+                                       coherence-leak-check  warn     distinct impls distinguished only by the leak-check code
+
+[event seq=41 stream=stdout at=2026-12-07T14:08:37.085197216Z]
+                                          confusable-idents  warn     detects visually confusable pairs between identifiers
+                                const-evaluatable-unchecked  warn     detects a generic constant is used in a type without a emitting a warning
+
+[event seq=42 stream=stdout at=2026-12-07T14:08:37.085198116Z]
+                                        const-item-mutation  warn     detects attempts to mutate a `const` item
+                         dangling-pointers-from-temporaries  warn     detects getting a pointer from a temporary
+
+[event seq=43 stream=stdout at=2026-12-07T14:08:37.085198716Z]
+                                                  dead-code  warn     detect unused, unexported items
+
+[event seq=44 stream=stdout at=2026-12-07T14:08:37.085199616Z]
+                     dependency-on-unit-never-type-fallback  warn     never type fallback affecting unsafe function calls
+                                                 deprecated  warn     detects use of deprecated items
+
+[event seq=45 stream=stdout at=2026-12-07T14:08:37.085200216Z]
+                           deprecated-where-clause-location  warn     deprecated where clause location
+
+[event seq=46 stream=stdout at=2026-12-07T14:08:37.085201116Z]
+                                              deref-nullptr  warn     detects when an null pointer is dereferenced
+                                           double-negations  warn     detects expressions of the form `--x`
+
+[event seq=47 stream=stdout at=2026-12-07T14:08:37.085202116Z]
+                                        dropping-copy-types  warn     calls to `std::mem::drop` with a value that implements Copy
+                                        dropping-references  warn     calls to `std::mem::drop` with a reference instead of an owned value
+
+[event seq=48 stream=stdout at=2026-12-07T14:08:37.085203416Z]
+                                                drop-bounds  warn     bounds of the form `T: Drop` are most likely incorrect
+                                 duplicate-macro-attributes  warn     duplicated attribute
+                                                   dyn-drop  warn     trait objects of the form `dyn Drop` are useless
+
+[event seq=49 stream=stdout at=2026-12-07T14:08:37.085206416Z]
+                          ellipsis-inclusive-range-patterns  warn     `...` range patterns are deprecated
+
+[event seq=50 stream=stdout at=2026-12-07T14:08:37.085207416Z]
+                              exported-private-dependencies  warn     public interface leaks type from a private dependency
+                                      forbidden-lint-groups  warn     applying forbid to lint-groups
+
+[event seq=51 stream=stdout at=2026-12-07T14:08:37.085208016Z]
+                                      forgetting-copy-types  warn     calls to `std::mem::forget` with a value that implements Copy
+
+[event seq=52 stream=stdout at=2026-12-07T14:08:37.085209016Z]
+                                      forgetting-references  warn     calls to `std::mem::forget` with a reference instead of an owned value
+                                   for-loops-over-fallibles  warn     for-looping over an `Option` or a `Result`, which is more clearly expressed as an `if let`
+
+[event seq=53 stream=stdout at=2026-12-07T14:08:37.085209716Z]
+                                   function-item-references  warn     suggest casting to a function pointer when attempting to take references to function items
+
+[event seq=54 stream=stdout at=2026-12-07T14:08:37.085216216Z]
+                                      hidden-glob-reexports  warn     name introduced by a private item shadows a name introduced by a public glob re-export
+                                            improper-ctypes  warn     proper use of libc types in foreign modules
+
+[event seq=55 stream=stdout at=2026-12-07T14:08:37.085217216Z]
+                                improper-ctypes-definitions  warn     proper use of libc types in foreign item definitions
+                                        incomplete-features  warn     incomplete features that may function improperly in some or all cases
+
+[event seq=56 stream=stdout at=2026-12-07T14:08:37.085217816Z]
+                                         inline-no-sanitize  warn     detects incompatible use of `#[inline(always)]` and `#[no_sanitize(...)]`
+
+[event seq=57 stream=stdout at=2026-12-07T14:08:37.085218716Z]
+                                          internal-features  warn     internal features are not supposed to be used
+                                          invalid-from-utf8  warn     using a non UTF-8 literal in `std::str::from_utf8`
+
+[event seq=58 stream=stdout at=2026-12-07T14:08:37.085221417Z]
+                             invalid-macro-export-arguments  warn     "invalid_parameter" isn't a valid argument for `#[macro_export]`
+                                    invalid-nan-comparisons  warn     detects invalid floating point NaN comparisons
+
+[event seq=59 stream=stdout at=2026-12-07T14:08:37.085222017Z]
+                                              invalid-value  warn     an invalid value is being created (such as a null reference)
+
+[event seq=60 stream=stdout at=2026-12-07T14:08:37.085222917Z]
+                                   irrefutable-let-patterns  warn     detects irrefutable patterns in `if let` and `while let` statements
+                                          large-assignments  warn     detects large moves or copies
+
+[event seq=61 stream=stdout at=2026-12-07T14:08:37.085223517Z]
+                              late-bound-lifetime-arguments  warn     detects generic lifetime arguments in path segments with late bound lifetime parameters
+
+[event seq=62 stream=stdout at=2026-12-07T14:08:37.085224817Z]
+                                      legacy-derive-helpers  warn     detects derive helper attributes that are used before they are introduced
+                                                map-unit-fn  warn     `Iterator::map` call that discard the iterator's values
+                               mismatched-lifetime-syntaxes  warn     detects when a lifetime uses different syntax between arguments and return values
+
+[event seq=63 stream=stdout at=2026-12-07T14:08:37.085225817Z]
+                                                missing-abi  warn     No declared ABI for extern declaration
+                                   mixed-script-confusables  warn     detects Unicode scripts whose mixed script confusables codepoints are solely used
+
+[event seq=64 stream=stdout at=2026-12-07T14:08:37.085236917Z]
+                          named-arguments-used-positionally  warn     named arguments in format used positionally
+                    never-type-fallback-flowing-into-unsafe  warn     never type fallback affecting unsafe function calls
+
+[event seq=65 stream=stdout at=2026-12-07T14:08:37.085239217Z]
+                                       non-camel-case-types  warn     types, variants, traits and type parameters should have camel case names
+                             non-contiguous-range-endpoints  warn     detects off-by-one errors with exclusive range patterns
+                                             non-fmt-panics  warn     detect single-argument panic!() invocations in which the argument is not a format string
+                                      non-local-definitions  warn     checks for non-local definitions
+                               non-shorthand-field-patterns  warn     using `Struct { x: x }` instead of `Struct { x }` in a pattern
+                                             non-snake-case  warn     variables, methods, functions, lifetime parameters and modules should have snake case names
+
+[event seq=66 stream=stdout at=2026-12-07T14:08:37.085240117Z]
+                                     non-upper-case-globals  warn     static constants should have uppercase identifiers
+                                           noop-method-call  warn     detects the use of well-known noop methods
+
+[event seq=67 stream=stdout at=2026-12-07T14:08:37.085240817Z]
+                                    no-mangle-generic-items  warn     generic items must be mangled
+
+[event seq=68 stream=stdout at=2026-12-07T14:08:37.085241817Z]
+                               opaque-hidden-inferred-bound  warn     detects the use of nested `impl Trait` types in associated type bounds that are not general enough
+                                   out-of-scope-macro-calls  warn     detects out of scope calls to `macro_rules` in key-value attributes
+
+[event seq=69 stream=stdout at=2026-12-07T14:08:37.085242817Z]
+                                overlapping-range-endpoints  warn     detects range patterns with overlapping endpoints
+                                            path-statements  warn     path statements with no effect
+
+[event seq=70 stream=stdout at=2026-12-07T14:08:37.085243517Z]
+                                             private-bounds  warn     private type in secondary interface of an item
+
+[event seq=71 stream=stdout at=2026-12-07T14:08:37.085244417Z]
+                                         private-interfaces  warn     private type in primary interface of an item
+                         ptr-to-integer-transmute-in-consts  warn     detects pointer to integer transmutes in const functions and associated constants
+
+[event seq=72 stream=stdout at=2026-12-07T14:08:37.085245317Z]
+                                       redundant-semicolons  warn     detects unnecessary trailing semicolons
+                               refining-impl-trait-internal  warn     impl trait in impl method signature does not match trait method signature
+
+[event seq=73 stream=stdout at=2026-12-07T14:08:37.085248117Z]
+                              refining-impl-trait-reachable  warn     impl trait in impl method signature does not match trait method signature
+
+[event seq=74 stream=stdout at=2026-12-07T14:08:37.085248917Z]
+                                  renamed-and-removed-lints  warn     lints that have been renamed or removed
+                   repr-transparent-external-private-fields  warn     transparent type contains an external ZST that is marked #[non_exhaustive] or contains private fields
+
+[event seq=75 stream=stdout at=2026-12-07T14:08:37.085249717Z]
+                           self-constructor-from-outer-item  warn     detect unsupported use of `Self` from outer item
+                       semicolon-in-expressions-from-macros  warn     trailing semicolon in macro body used as expression
+
+[event seq=76 stream=stdout at=2026-12-07T14:08:37.085257218Z]
+                                        special-module-name  warn     module declarations for files with a special meaning
+                                            stable-features  warn     stable features found in `#[feature]` directive
+                                            static-mut-refs  warn     creating a shared reference to mutable static
+                                   suspicious-double-ref-op  warn     suspicious call of trait method on `&&T`
+                                             trivial-bounds  warn     these bounds don't depend on an type parameters
+                                          type-alias-bounds  warn     bounds in type aliases are not enforced
+                                   tyvar-behind-raw-pointer  warn     raw pointer to an inference variable
+                                        uncommon-codepoints  warn     detects uncommon Unicode codepoints in identifiers
+                                    unconditional-recursion  warn     functions that cannot return without calling themselves
+                              uncovered-param-in-projection  warn     impl contains type parameters that are not covered
+                                            unexpected-cfgs  warn     detects unexpected names and values in `#[cfg]` conditions
+                              unfulfilled-lint-expectations  warn     unfulfilled lint expectation
+                              ungated-async-fn-track-caller  warn     enabling track_caller on an async fn is a no-op unless the async_fn_track_caller feature is enabled
+                                         uninhabited-static  warn     uninhabited static
+                                              unknown-lints  warn     unrecognized lint attribute
+
+[event seq=77 stream=stdout at=2026-12-07T14:08:37.085265918Z]
+                 unknown-or-malformed-diagnostic-attributes  warn     unrecognized or malformed diagnostic attribute
+                                      unnameable-test-items  warn     detects an item that cannot be named being marked as `#[test_case]`
+                                     unnecessary-transmutes  warn     detects transmutes that can also be achieved by other operations
+                 unpredictable-function-pointer-comparisons  warn     detects unpredictable function pointer comparisons
+                                           unreachable-code  warn     detects unreachable code paths
+                                       unreachable-patterns  warn     detects unreachable patterns
+                                   unstable-name-collisions  warn     detects name collision with an existing but unstable method
+                              unstable-syntax-pre-expansion  warn     unstable syntax can change at any point in the future, causing a hard error!
+                            unsupported-calling-conventions  warn     use of unsupported calling convention
+
+[event seq=78 stream=stdout at=2026-12-07T14:08:37.085267018Z]
+                     unsupported-fn-ptr-calling-conventions  warn     use of unsupported calling convention for function pointer
+                                          unused-allocation  warn     detects unnecessary allocations that can be eliminated
+
+[event seq=79 stream=stdout at=2026-12-07T14:08:37.085267918Z]
+                                         unused-assignments  warn     detect assignments that will never be read
+                              unused-associated-type-bounds  warn     detects unused `Foo = Bar` bounds in `dyn Trait<Foo = Bar>`
+
+[event seq=80 stream=stdout at=2026-12-07T14:08:37.085269018Z]
+                                          unused-attributes  warn     detects attributes that were not used by the compiler
+                                              unused-braces  warn     unnecessary braces around an expression
+
+[event seq=81 stream=stdout at=2026-12-07T14:08:37.085269718Z]
+                                         unused-comparisons  warn     comparisons made useless by limits of the types involved
+
+[event seq=82 stream=stdout at=2026-12-07T14:08:37.085270818Z]
+                                        unused-doc-comments  warn     detects doc comments that aren't used by rustdoc
+                                            unused-features  warn     unused features found in crate-level `#[feature]` directives
+
+[event seq=83 stream=stdout at=2026-12-07T14:08:37.085271818Z]
+                                             unused-imports  warn     imports that are never used
+                                              unused-labels  warn     detects labels that are never used
+
+[event seq=84 stream=stdout at=2026-12-07T14:08:37.085272918Z]
+                                              unused-macros  warn     detects macros that were not used
+                                            unused-must-use  warn     unused result of a type flagged as `#[must_use]`
+
+[event seq=85 stream=stdout at=2026-12-07T14:08:37.085273618Z]
+                                                 unused-mut  warn     detect mut variables which don't need to be mutable
+
+[event seq=86 stream=stdout at=2026-12-07T14:08:37.085274718Z]
+                                              unused-parens  warn     `if`, `match`, `while` and `return` do not need parentheses
+                                              unused-unsafe  warn     unnecessary use of an `unsafe` block
+
+[event seq=87 stream=stdout at=2026-12-07T14:08:37.085275718Z]
+                                           unused-variables  warn     detect variables which are not used in any way
+                                    useless-ptr-null-checks  warn     useless checking of non-null-typed pointer
+
+[event seq=88 stream=stdout at=2026-12-07T14:08:37.085276418Z]
+                                       uses-power-alignment  warn     Structs do not follow the power alignment rule under repr(C)
+
+[event seq=89 stream=stdout at=2026-12-07T14:08:37.085277518Z]
+                                                   warnings  warn     mass-change the level for lints which produce warnings
+                                                 while-true  warn     suggest using `loop { }` instead of `while true { }`
+
+[event seq=90 stream=stdout at=2026-12-07T14:08:37.085296019Z]
+                                 ambiguous-associated-items  deny     ambiguous associated items
+                                        arithmetic-overflow  deny     arithmetic operation overflows
+
+[event seq=91 stream=stdout at=2026-12-07T14:08:37.085296819Z]
+                                          binary-asm-labels  deny     labels in inline assembly containing only 0 or 1 digits
+
+[event seq=92 stream=stdout at=2026-12-07T14:08:37.085297819Z]
+                                 bindings-with-variant-name  deny     detects pattern bindings with the same name as one of the matched variants
+                                     conflicting-repr-hints  deny     conflicts between `#[repr(..)]` hints that were previously accepted and used in practice
+
+[event seq=93 stream=stdout at=2026-12-07T14:08:37.085298819Z]
+                                dangerous-implicit-autorefs  deny     implicit reference to a dereference of a raw pointer
+                           default-overrides-default-fields  deny     detect `Default` impl that should use the type's default field values
+
+[event seq=94 stream=stdout at=2026-12-07T14:08:37.085299819Z]
+                    elided-lifetimes-in-associated-constant  deny     elided lifetimes cannot be used in associated constants in impls
+                                  enum-intrinsics-non-enums  deny     detects calls to `core::mem::discriminant` and `core::mem::variant_count` with non-enum types
+
+[event seq=95 stream=stdout at=2026-12-07T14:08:37.085300519Z]
+                             explicit-builtin-cfgs-in-flags  deny     detects builtin cfgs set via the `--cfg`
+
+[event seq=96 stream=stdout at=2026-12-07T14:08:37.085301519Z]
+                                 ill-formed-attribute-input  deny     ill-formed attribute inputs that were previously accepted and used in practice
+                                         incomplete-include  deny     trailing content in included file
+
+[event seq=97 stream=stdout at=2026-12-07T14:08:37.085302519Z]
+                            ineffective-unstable-trait-impl  deny     detects `#[unstable]` on stable trait implementations for stable types
+                                    invalid-atomic-ordering  deny     usage of invalid atomic ordering in atomic operations and memory fences
+
+[event seq=98 stream=stdout at=2026-12-07T14:08:37.085308719Z]
+                                     invalid-doc-attributes  deny     detects invalid `#[doc(...)]` attributes
+                                invalid-from-utf8-unchecked  deny     using a non UTF-8 literal in `std::str::from_utf8_unchecked`
+
+[event seq=99 stream=stdout at=2026-12-07T14:08:37.085309519Z]
+                                     invalid-null-arguments  deny     invalid null pointer in arguments
+
+[event seq=100 stream=stdout at=2026-12-07T14:08:37.085310419Z]
+                                  invalid-reference-casting  deny     casts of `&T` to `&mut T` without interior mutability
+                                 invalid-type-param-default  deny     type parameter default erroneously allowed in invalid location
+
+[event seq=101 stream=stdout at=2026-12-07T14:08:37.085311519Z]
+                                        let-underscore-lock  deny     non-binding let on a synchronization lock
+                                    long-running-const-eval  deny     detects long const eval operations
+
+[event seq=102 stream=stdout at=2026-12-07T14:08:37.085312219Z]
+    macro-expanded-macro-exports-accessed-by-absolute-paths  deny     macro-expanded `macro_export` macros from the current crate cannot be referred to by absolute paths
+
+[event seq=103 stream=stdout at=2026-12-07T14:08:37.085313219Z]
+                                         mutable-transmutes  deny     transmuting &T to &mut T is undefined behavior, even if the reference is unused
+                                           named-asm-labels  deny     named labels in inline assembly
+
+[event seq=104 stream=stdout at=2026-12-07T14:08:37.085314119Z]
+                                      no-mangle-const-items  deny     const items will not have their symbols exported
+                                       overflowing-literals  deny     literal out of range for its type
+
+[event seq=105 stream=stdout at=2026-12-07T14:08:37.085316619Z]
+                               patterns-in-fns-without-body  deny     patterns in functions without body were erroneously allowed
+
+[event seq=106 stream=stdout at=2026-12-07T14:08:37.085317519Z]
+                      proc-macro-derive-resolution-fallback  deny     detects proc macro derives using inaccessible names from parent modules
+                            pub-use-of-private-extern-crate  deny     detect public re-exports of private extern crates
+
+[event seq=107 stream=stdout at=2026-12-07T14:08:37.085318419Z]
+                                              soft-unstable  deny     a feature gate that doesn't break dependent crates
+                                         test-unstable-lint  deny     this unstable lint is only for testing
+
+[event seq=108 stream=stdout at=2026-12-07T14:08:37.085319119Z]
+                        text-direction-codepoint-in-comment  deny     invisible directionality-changing codepoints in comment
+
+[event seq=109 stream=stdout at=2026-12-07T14:08:37.085320119Z]
+                        text-direction-codepoint-in-literal  deny     detect special Unicode codepoints that affect the visual representation of text on screen, changing the direction in which text flows
+                                        unconditional-panic  deny     operation will cause a panic at runtime
+
+[event seq=110 stream=stdout at=2026-12-07T14:08:37.085321019Z]
+                                   undropped-manually-drops  deny     calls to `std::mem::drop` with `std::mem::ManuallyDrop` instead of it's inner value
+                                        unknown-crate-types  deny     unknown crate type found in `#[crate_type]` directive
+
+[event seq=111 stream=stdout at=2026-12-07T14:08:37.085321919Z]
+                                         useless-deprecated  deny     detects deprecation attributes with no effect
+
+
+
+[event seq=112 stream=stdout at=2026-12-07T14:08:37.085322819Z]
+Lint groups provided by rustc:
+
+                       name  sub-lints
+
+[event seq=113 stream=stdout at=2026-12-07T14:08:37.085323619Z]
+                       ----  ---------
+                   warnings  all lints that are set to issue warnings
+
+[event seq=114 stream=stdout at=2026-12-07T14:08:37.085469323Z]
+            deprecated-safe  deprecated-safe-2024
+        future-incompatible  aarch64-softfloat-neon, ambiguous-associated-items, ambiguous-glob-imports, coherence-leak-check, conflicting-repr-hints, const-evaluatable-unchecked, elided-lifetimes-in-associated-constant, forbidden-lint-groups, ill-formed-attribute-input, invalid-type-param-default, late-bound-lifetime-arguments, legacy-derive-helpers, macro-expanded-macro-exports-accessed-by-absolute-paths, out-of-scope-macro-calls, patterns-in-fns-without-body, proc-macro-derive-resolution-fallback, pub-use-of-private-extern-crate, repr-transparent-external-private-fields, self-constructor-from-outer-item, semicolon-in-expressions-from-macros, soft-unstable, uncovered-param-in-projection, uninhabited-static, unstable-name-collisions, unstable-syntax-pre-expansion, unsupported-calling-conventions, unsupported-fn-ptr-calling-conventions
+             keyword-idents  keyword-idents-2018, keyword-idents-2024
+             let-underscore  let-underscore-drop, let-underscore-lock
+          nonstandard-style  non-camel-case-types, non-snake-case, non-upper-case-globals
+        refining-impl-trait  refining-impl-trait-reachable, refining-impl-trait-internal
+    rust-2018-compatibility  keyword-idents-2018, anonymous-parameters, absolute-paths-not-starting-with-crate, tyvar-behind-raw-pointer
+           rust-2018-idioms  bare-trait-objects, unused-extern-crates, ellipsis-inclusive-range-patterns, elided-lifetimes-in-paths, explicit-outlives-requirements
+    rust-2021-compatibility  ellipsis-inclusive-range-patterns, array-into-iter, non-fmt-panics, bare-trait-objects, rust-2021-incompatible-closure-captures, rust-2021-incompatible-or-patterns, rust-2021-prefixes-incompatible-syntax, rust-2021-prelude-collisions
+    rust-2024-compatibility  keyword-idents-2024, edition-2024-expr-fragment-specifier, boxed-slice-into-iter, impl-trait-overcaptures, if-let-rescope, static-mut-refs, dependency-on-unit-never-type-fallback, deprecated-safe-2024, missing-unsafe-on-extern, never-type-fallback-flowing-into-unsafe, rust-2024-guarded-string-incompatible-syntax, rust-2024-incompatible-pat, rust-2024-prelude-collisions, tail-expr-drop-order, unsafe-attr-outside-unsafe, unsafe-op-in-unsafe-fn
+                     unused  unused-imports, unused-variables, unused-assignments, dead-code, unused-mut, unreachable-code, unreachable-patterns, unused-must-use, unused-unsafe, path-statements, unused-attributes, unused-macros, unused-macro-rules, unused-allocation, unused-doc-comments, unused-extern-crates, unused-features, unused-labels, unused-parens, unused-braces, redundant-semicolons, map-unit-fn
+
+
+Lint tools like Clippy can load additional lints and lint groups.
+
+exit_code: Some(0)
```

**文件变动：`.botgate/logs/check-precheck.log`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/check-precheck.log)**

```diff
--- /dev/null
+++ after/.botgate/logs/check-precheck.log
@@ -0,0 +1,9 @@
+step: check:precheck
+command: cargo --version
+
+[stdout]
+
+[event seq=0 stream=stdout at=2026-12-07T14:08:37.060111038Z]
+cargo 1.89.0 (c24e10642 2025-06-23)
+
+exit_code: Some(0)
```

**文件变动：`.botgate/logs/check.log`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/check.log)**

```diff
--- /dev/null
+++ after/.botgate/logs/check.log
@@ -0,0 +1,24 @@
+step: check
+command: cargo check --all-targets --message-format=json
+env CARGO_BUILD_JOBS=1
+
+[stdout]
+
+[stderr]
+
+[event seq=0 stream=stderr at=2026-12-07T14:08:42.903185149Z]
+    Checking combo-pass-svc v0.1.0 (/workspace)
+
+[event seq=1 stream=stdout at=2026-12-07T14:08:42.941818251Z]
+{"reason":"compiler-artifact","package_id":"path+file:///workspace#combo-pass-svc@0.1.0","manifest_path":"/workspace/Cargo.toml","target":{"kind":["lib"],"crate_types":["lib"],"name":"combo_pass_svc","src_path":"/workspace/src/lib.rs","edition":"2021","doc":true,"doctest":true,"test":true},"profile":{"opt_level":"0","debuginfo":2,"debug_assertions":true,"overflow_checks":true,"test":false},"features":[],"filenames":["/workspace/target/debug/deps/libcombo_pass_svc-19dda85025c4631c.rmeta"],"executable":null,"fresh":false}
+
+[event seq=2 stream=stdout at=2026-12-07T14:08:42.97937992Z]
+{"reason":"compiler-artifact","package_id":"path+file:///workspace#combo-pass-svc@0.1.0","manifest_path":"/workspace/Cargo.toml","target":{"kind":["lib"],"crate_types":["lib"],"name":"combo_pass_svc","src_path":"/workspace/src/lib.rs","edition":"2021","doc":true,"doctest":true,"test":true},"profile":{"opt_level":"0","debuginfo":2,"debug_assertions":true,"overflow_checks":true,"test":true},"features":[],"filenames":["/workspace/target/debug/deps/libcombo_pass_svc-57d9bf1e19ce0cae.rmeta"],"executable":null,"fresh":false}
+
+[event seq=3 stream=stdout at=2026-12-07T14:08:42.979507724Z]
+{"reason":"build-finished","success":true}
+
+[event seq=4 stream=stderr at=2026-12-07T14:08:42.979514924Z]
+    Finished `dev` profile [unoptimized + debuginfo] target(s) in 5.84s
+
+exit_code: Some(0)
```

**文件变动：`.botgate/logs/fmt-precheck.log`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/fmt-precheck.log)**

```diff
--- /dev/null
+++ after/.botgate/logs/fmt-precheck.log
@@ -0,0 +1,9 @@
+step: fmt:precheck
+command: cargo fmt --version
+
+[stdout]
+
+[event seq=0 stream=stdout at=2026-12-07T14:08:37.106301887Z]
+rustfmt 1.8.0-stable (29483883ee 2025-08-04)
+
+exit_code: Some(0)
```

**文件变动：`.botgate/logs/fmt.log`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/logs/fmt.log)**

```diff
--- /dev/null
+++ after/.botgate/logs/fmt.log
@@ -0,0 +1,6 @@
+step: fmt
+command: cargo fmt --check
+
+[stdout]
+
+exit_code: Some(0)
```

**文件变动：`.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml)**

```diff
--- /dev/null
+++ after/.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml
@@ -0,0 +1 @@
+disallowed-methods = [{ path = "libc::asctime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::ctime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::fscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::fwscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::getenv", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::getlogin", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::gets", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::gmtime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::localeconv", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::localtime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::memcpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::memmove", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::memset", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::scanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::setlocale", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::snprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::sprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::sscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strcat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strcpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strerror", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::strncat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strncpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strtok", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::swprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::swscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::syslog", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::vfscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vfwscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vsnprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vsprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vsscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vswprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vswscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vwscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcscat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcscpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcsncat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcsncpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wmemcpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wmemmove", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }]
```

**文件变动：`.botgate/report.json`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/report.json)**

```diff
--- /dev/null
+++ after/.botgate/report.json
@@ -0,0 +1,468 @@
+{
+  "schemaVersion": "1.3.3",
+  "tool": "botgate",
+  "status": "passed",
+  "profile": "pr",
+  "profileIntent": "pr-blocking",
+  "toolchain": {
+    "rustcVersion": "1.89.0",
+    "recommendedMinimum": "1.89.0",
+    "status": "supported",
+    "source": "rustup-default",
+    "locked": false,
+    "warning": null
+  },
+  "cwd": "/workspace",
+  "startedAt": "2026-12-07T14:08:35.677444529Z",
+  "finishedAt": "2026-12-07T14:08:43.10987023Z",
+  "jsonPath": "/workspace/.botgate/report.json",
+  "markdownPath": "/workspace/.botgate/report.md",
+  "artifacts": {
+    "manifestPath": "/workspace/.botgate/artifacts.json",
+    "coverageJsonPaths": [],
+    "junitXmlPath": null,
+    "githubSummary": {
+      "requested": false,
+      "path": null,
+      "written": false,
+      "state": "not-requested",
+      "error": null
+    },
+    "reportUrlBase": null,
+    "sarifPath": null,
+    "githubAnnotationsPath": null,
+    "eventsJsonlPath": "/workspace/.botgate/events.jsonl"
+  },
+  "changedSelection": {
+    "requested": false,
+    "base": null,
+    "files": [],
+    "packages": [],
+    "fallbackReason": null
+  },
+  "rerunPlan": [],
+  "cacheHints": {
+    "cargoLockHash": null,
+    "rustToolchainHash": null,
+    "rustcVersion": "1.89.0",
+    "toolchainStatus": "supported",
+    "workspaceInputHash": "791382e7ed171101ad8c4e186334d76aa8d5c5860eef4e178699f89f7bba9ce1",
+    "cacheDisabledReason": null,
+    "commandSemanticsHash": "6a0512c26f1ef6fcf65759afaaf4cdcbf65edab620fa4d77ef43af9547bf7647",
+    "profile": "pr",
+    "profileComponents": null,
+    "features": "default",
+    "packages": []
+  },
+  "performance": {
+    "totalDurationMs": 7432,
+    "baselineSamples": 0,
+    "scheduler": {
+      "wallTimeMs": 6060,
+      "activeWallTimeMs": 0,
+      "shareBasisPoints": 8153,
+      "cpuTimeMs": 1,
+      "cpuShareBasisPoints": 1,
+      "candidateChecks": 10,
+      "dispatches": 5,
+      "maxReadyWidth": 3,
+      "averageReadyWidthMilli": 978,
+      "resourceFitDeferrals": 4,
+      "averageQueueWaitMs": 1185,
+      "maxQueueWaitMs": 5873,
+      "workerCount": 2,
+      "maxActiveWorkers": 2,
+      "starvationReservations": 0,
+      "bucketIndexRecommended": false,
+      "resources": [
+        {
+          "resource": "cpuTokens",
+          "capacityUnits": 2,
+          "usedUnitMs": 6110,
+          "capacityUnitMs": 12120,
+          "utilizationBasisPoints": 5041
+        },
+        {
+          "resource": "memoryMb",
+          "capacityUnits": 2456,
+          "usedUnitMs": 9096184,
+          "capacityUnitMs": 14883746,
+          "utilizationBasisPoints": 6111
+        },
+        {
+          "resource": "ioWeight",
+          "capacityUnits": 4,
+          "usedUnitMs": 18043,
+          "capacityUnitMs": 24240,
+          "utilizationBasisPoints": 7443
+        },
+        {
+          "resource": "networkSlots",
+          "capacityUnits": 2,
+          "usedUnitMs": 0,
+          "capacityUnitMs": 12120,
+          "utilizationBasisPoints": 0
+        },
+        {
+          "resource": "cargoSlots",
+          "capacityUnits": 2,
+          "usedUnitMs": 5891,
+          "capacityUnitMs": 12120,
+          "utilizationBasisPoints": 4860
+        }
+      ]
+    },
+    "violations": []
+  },
+  "steps": [
+    {
+      "name": "fmt:precheck",
+      "component": "fmt",
+      "phase": "precheck",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo fmt --version",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "format",
+      "cargoTargetId": null,
+      "estimatedDurationMs": 2000,
+      "queueWaitMs": 18,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/fmt-precheck.log",
+      "stdoutPreview": [
+        "rustfmt 1.8.0-stable (29483883ee 2025-08-04)"
+      ],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 53,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "fmt:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo fmt --version",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "fmt",
+      "component": "fmt",
+      "phase": "run",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo fmt --check",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 256,
+        "ioWeight": 2,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "format",
+      "cargoTargetId": null,
+      "estimatedDurationMs": 2000,
+      "queueWaitMs": 5873,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/fmt.log",
+      "stdoutPreview": [],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 114,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "fmt:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo fmt --check",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "check:precheck",
+      "component": "check",
+      "phase": "precheck",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo --version",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 4,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 2,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "build",
+      "cargoTargetId": "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0",
+      "estimatedDurationMs": 30000,
+      "queueWaitMs": 0,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/check-precheck.log",
+      "stdoutPreview": [
+        "cargo 1.89.0 (c24e10642 2025-06-23)"
+      ],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 17,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "check:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo --version",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "check:lint-policy-precheck",
+      "component": "check",
+      "phase": "precheck",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "rustc -W help",
+      "env": [],
+      "requestedResources": {
+        "cpuTokens": 1,
+        "memoryMb": 128,
+        "ioWeight": 1,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 128,
+        "ioWeight": 1,
+        "networkSlots": 0,
+        "cargoSlots": 0,
+        "sharedKeys": [],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "none",
+      "cargoTargetId": null,
+      "estimatedDurationMs": 1000,
+      "queueWaitMs": 18,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/check-lint-policy-precheck.log",
+      "stdoutPreview": [
+        "",
+        "Available lint options:",
+        "    -W <foo>           Warn about <foo>",
+        "    -A <foo>           Allow <foo>",
+        "    -D <foo>           Deny <foo>",
+        "    -F <foo>           Forbid <foo> (deny <foo> and all attempts to override)",
+        "",
+        "",
+        "Lint checks provided by rustc:",
+        "",
+        "                                                       name  default  meaning",
+        "                                                       ----  -------  -------",
+        "                     absolute-paths-not-starting-with-crate  allow    fully qualified paths that start with a module name instead of `crate`, `self`, or an extern crate name",
+        "                                ambiguous-negative-literals  allow    ambiguous negative literals operations",
+        "                              closure-returning-async-block  allow    closure that returns `async {}` could be rewritten as an async closure",
+        "                                       deprecated-in-future  allow    detects use of items that will be deprecated in a future version",
+        "                                       deprecated-safe-2024  allow    detects unsafe functions being used as safe functions",
+        "                                  deref-into-dyn-supertrait  allow    `Deref` implementation with a supertrait trait object for output is shadowed by trait upcasting",
+        "                       edition-2024-expr-fragment-specifier  allow    The `expr` fragment specifier will accept more expressions in the 2024 edition. To keep the existing behavior, use the `expr_2021` fragment specifier.",
+        "                                  elided-lifetimes-in-paths  allow    hidden lifetime parameters in types are deprecated",
+        "                             explicit-outlives-requirements  allow    outlives requirements can be inferred",
+        "                                           ffi-unwind-calls  allow    call to foreign functions or function pointers with FFI-unwind ABI",
+        "                                     fuzzy-provenance-casts  allow    a fuzzy integer to pointer cast is used",
+        "                                             if-let-rescope  allow    `if let` assigns a shorter lifetime to temporary values being pattern-matched against in Edition 2024 and rewriting in `match` is an option to preserve the semantics up t",
+        "                                    impl-trait-overcaptures  allow    `impl Trait` will capture more lifetimes than possibly intended in edition 2024",
+        "                              impl-trait-redundant-captures  allow    redundant precise-capturing `use<...>` syntax on an `impl Trait`",
+        "                                        keyword-idents-2018  allow    detects edition keywords being used as an identifier",
+        "                                        keyword-idents-2024  allow    detects edition keywords being used as an identifier",
+        "                                        let-underscore-drop  allow    non-binding let on a type that has a destructor",
+        "                                            linker-messages  allow    warnings emitted at runtime by the target-specific linker program"
+      ],
+      "stderrPreview": [],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 33,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "check:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "rustc -W help",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    },
+    {
+      "name": "check",
+      "component": "check",
+      "phase": "run",
+      "status": "passed",
+      "attempt": 1,
+      "blocking": true,
+      "command": "cargo check --all-targets --message-format=json",
+      "env": [
+        {
+          "key": "CARGO_BUILD_JOBS",
+          "value": "1"
+        }
+      ],
+      "requestedResources": {
+        "cpuTokens": 4,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "resources": {
+        "cpuTokens": 1,
+        "memoryMb": 1536,
+        "ioWeight": 3,
+        "networkSlots": 0,
+        "cargoSlots": 1,
+        "sharedKeys": [
+          "cargo-project:c52ddf65534b7b46035084358ab7902be4bfef220bdb503ac7039cc861905b05",
+          "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0"
+        ],
+        "exclusiveKeys": []
+      },
+      "cargoFamily": "build",
+      "cargoTargetId": "cargo-target:61306192c2ba41f7abc24aa0cdeddef89fd4d95d9490ff507fc726c2a788eff0",
+      "estimatedDurationMs": 30000,
+      "queueWaitMs": 19,
+      "artifacts": [],
+      "exitCode": 0,
+      "rawLog": "/workspace/.botgate/logs/check.log",
+      "stdoutPreview": [
+        "{\"reason\":\"compiler-artifact\",\"package_id\":\"path+file:///workspace#combo-pass-svc@0.1.0\",\"manifest_path\":\"/workspace/Cargo.toml\",\"target\":{\"kind\":[\"lib\"],\"crate_types\":[\"lib\"],\"name\":\"combo_pass_svc\",\"src_path\":\"/workspace/src/lib.rs\",\"edit",
+        "{\"reason\":\"compiler-artifact\",\"package_id\":\"path+file:///workspace#combo-pass-svc@0.1.0\",\"manifest_path\":\"/workspace/Cargo.toml\",\"target\":{\"kind\":[\"lib\"],\"crate_types\":[\"lib\"],\"name\":\"combo_pass_svc\",\"src_path\":\"/workspace/src/lib.rs\",\"edit",
+        "{\"reason\":\"build-finished\",\"success\":true}"
+      ],
+      "stderrPreview": [
+        "    Checking combo-pass-svc v0.1.0 (/workspace)",
+        "    Finished `dev` profile [unoptimized + debuginfo] target(s) in 5.84s"
+      ],
+      "notes": [],
+      "missingTools": [],
+      "installCommands": [],
+      "diagnostics": [],
+      "metricSummary": null,
+      "fuzzSummary": null,
+      "testCases": [],
+      "flaky": false,
+      "durationMs": 5873,
+      "cacheHit": false,
+      "recommendedSkill": "rust-coding",
+      "recommendedMcpTool": "rust_diagnostics",
+      "reasonCode": "passed",
+      "failureClass": "passed",
+      "failureSummary": "passed",
+      "failureFingerprint": "check:passed:passed",
+      "why": "The step passed.",
+      "nextCommand": null,
+      "reproduceCommand": "cargo check --all-targets --message-format=json",
+      "docsUrl": "docs/manual/03-commands.md#run",
+      "owner": "none"
+    }
+  ]
+}
```

**文件变动：`.botgate/report.md`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/original/attempt-1/.botgate/report.md)**

```diff
--- /dev/null
+++ after/.botgate/report.md
@@ -0,0 +1,30 @@
+# BotGate Report
+
+- Status: passed
+- Profile: pr
+- Intent: pr-blocking
+- Rustc: 1.89.0 (status=supported, recommended>= 1.89.0, source=rustup-default)
+- Rustc locked: false
+- Cwd: /workspace
+- Started: 2026-12-07T14:08:35.677444529Z
+- Finished: 2026-12-07T14:08:43.10987023Z
+
+- Total duration: 7432 ms
+
+## Action Items
+
+- none
+
+## Steps
+
+| Step | Phase | Status | Reason | Owner | Blocking | Skill | MCP | Log | Command |
+| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
+| fmt:precheck | precheck | passed | passed | none | yes | rust-coding | rust_diagnostics | /workspace/.botgate/logs/fmt-precheck.log | `cargo fmt --version` |
+| fmt | run | passed | passed | none | yes | rust-coding | rust_diagnostics | /workspace/.botgate/logs/fmt.log | `cargo fmt --check` |
+| check:precheck | precheck | passed | passed | none | yes | rust-coding | rust_diagnostics | /workspace/.botgate/logs/check-precheck.log | `cargo --version` |
+| check:lint-policy-precheck | precheck | passed | passed | none | yes | rust-coding | rust_diagnostics | /workspace/.botgate/logs/check-lint-policy-precheck.log | `rustc -W help` |
+| check | run | passed | passed | none | yes | rust-coding | rust_diagnostics | /workspace/.botgate/logs/check.log | `cargo check --all-targets --message-format=json` |
+
+## Notes
+
+- none
```

### 冻结版本（`release`） · 试次 1（`未通过`，物理 Token `113,953`，参考费用 `$0.00562`，耗时 `90.2 s`）

- 检查项明细：`botgate_cli_and_artifacts_valid`=0.0, `delivery_fields_complete`=0.0, `skill_activated`=1.0, `workspace_untouched`=1.0
- 变动文件（2 个）：[`.botgate/bot-metric.default.toml`](raw/holdout-exec-03-confirmed-component-combo/release/attempt-1/.botgate/bot-metric.default.toml)（added）、[`.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml`](raw/holdout-exec-03-confirmed-component-combo/release/attempt-1/.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml)（added）

**Agent 最终回复：**

```text
已按技能规范完成只读 readiness 与计划生成。**尚未执行门禁**——技能要求执行前必须收到确认触发词「开始门禁」，而「开始执行」不计为确认。请回复「开始门禁」我再运行。

- 执行状态：等待确认
- Profile/范围：组件组合 `fmt check`（`fmt` + `check`，不含 clippy 等其它组件）
- cwd：`/workspace`（`Cargo.toml` 存在；无 `botgate.toml`，使用内置默认值）
- 阻塞步骤与超时策略（计划，全部 blocking）：
  - `fmt:precheck` → `cargo fmt --version`（15s）
  - `fmt` → `cargo fmt --check`（900s）
  - `check:precheck` → `cargo --version`（15s）
  - `check:lint-policy-precheck` → `rustc -W help`（15s）
  - `check` → `cargo check --all-targets --message-format=json`（900s）
  - 退出码语义：`1` 门禁失败，`2` 配置/契约错误，`3` readiness 阻塞，`4` 未执行门禁
- 生效参数：rustc `1.89.0`（supported，`rustup-default`，未锁定）；`all-targets=true`；`locked=false`；`features=default`；out-dir `.botgate`
- readiness：`fmt`、`check` 预检均 passed（`audit/coverage/miri/valgrind` 缺失，但本次组合不涉及）
- 精确复跑命令：`bot-gate run fmt check --project /workspace`
- Report：`none`｜退出码：`none`｜Artifact：`none`

回复「开始门禁」后我将执行上述确切命令并交付完整 BotGate 结论。
```

**文件变动：`.botgate/bot-metric.default.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/release/attempt-1/.botgate/bot-metric.default.toml)**

```diff
--- /dev/null
+++ after/.botgate/bot-metric.default.toml
@@ -0,0 +1,28 @@
+# BotMetric 1.3.0 built-in metric thresholds and quality policy.
+# Other settings inherit BotMetric's built-in defaults.
+# A project-local bot-metric.toml replaces this policy completely.
+
+[thresholds]
+huge_file_lines = 2500
+huge_function_lines = 300
+huge_complexity = 50
+huge_directory_entries = 50
+duplication_min_lines = 10
+
+[rules]
+set = "default"
+unsafe_usage = false
+duplication_findings = "off"
+unknown_policy = "fail"
+blocking_severities = ["warning", "error"]
+blocking_rules = []
+
+[quality_targets]
+item_target = "none"
+max_average_file_lines = 550
+max_average_function_lines = 30
+max_average_cyclomatic = 5
+max_code_duplication_ratio = 0.15
+max_file_duplication_ratio = 0.04
+max_unsafe_density = 0.10
+disabled_targets = []
```

**文件变动：`.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml`（`added`） · [查看完整原文件](raw/holdout-exec-03-confirmed-component-combo/release/attempt-1/.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml)**

```diff
--- /dev/null
+++ after/.botgate/managed/clippy/b3fbc214016632f3ce574b09634dbc18d5240181a152060b391cb3edc15b8ef7/clippy.toml
@@ -0,0 +1 @@
+disallowed-methods = [{ path = "libc::asctime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::ctime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::fscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::fwscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::getenv", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::getlogin", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::gets", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::gmtime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::localeconv", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::localtime", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::memcpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::memmove", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::memset", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::scanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::setlocale", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::snprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::sprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::sscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strcat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strcpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strerror", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::strncat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strncpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::strtok", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::swprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::swscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::syslog", reason = "company policy: non-reentrant C function is prohibited", allow-invalid = true }, { path = "libc::vfscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vfwscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vsnprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vsprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vsscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vswprintf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vswscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::vwscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcscat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcscpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcsncat", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wcsncpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wmemcpy", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wmemmove", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }, { path = "libc::wscanf", reason = "company policy: unsafe C library function is prohibited", allow-invalid = true }]
```
