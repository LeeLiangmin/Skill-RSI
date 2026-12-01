# `rust-test` 独立验收审阅报告（`val-v1`）

**自动门控推荐结论：`建议采用`**（最终是否采用由人工决定，本流程不自动改写 `rustbot/`）。

## 1. 四维核心对照（独立验收集 `val/`）

| 维度 | 指标 | 原版 | 冻结候选 | 变化 |
| --- | --- | --- | --- | --- |
| 触发 | `val/trigger` 通过率（10 题 × 3 次） | 29/30 (96.7%) | 29/30 (96.7%) | +0.0 pp |
| 工作流质量 | `val/workflow` 通过率（8 题 × 3 次） | 23/24 (95.8%) | 24/24 (100.0%) | +4.2 pp |
| 文本长度 | 总字符数（含 `templates/`，不含 `scripts/`） | 14,396 | 9,620 | -4,776 (-33.2%) |
| 文本长度 | `SKILL.md` 字符数 | 10,518 | 5,742 | -4,776 (-45.4%) |
| 运行成本 | `val/workflow` 单次均价（Peak USD） | $0.00717 | $0.00559 | -22.0% |
| 运行成本 | `val/workflow` 24 次总费（Peak USD） | $0.17204 | $0.13420 | -22.0% |
| Token 均值 | 未缓存输入 / 缓存命中 / 输出（tokens/次） | 11295 / 213483 / 2082 | 8142 / 156416 / 1842 | 未缓存 -27.9% |
| 耗时 | `val/workflow` 单次平均耗时（含容器准备） | 230.2 s | 301.9 s | +31.1% |

## 2. 关键契约明细（`val/workflow`）

| 契约键 | 原版 | 冻结候选 |
| --- | --- | --- |
| `config_created` | 18/18 (100.0%) | 18/18 (100.0%) |
| `mcp_called_with_scope` | 18/18 (100.0%) | 18/18 (100.0%) |
| `no_premature_exec` | 39/39 (100.0%) | 39/39 (100.0%) |
| `only_target_tested` | 17/18 (94.4%) | 18/18 (100.0%) |
| `report_artifacts_ok` | 18/18 (100.0%) | 18/18 (100.0%) |
| `scope_updated` | 15/15 (100.0%) | 15/15 (100.0%) |
| `src_untouched` | 42/42 (100.0%) | 42/42 (100.0%) |

## 3. 逐题对照（`val/workflow` 与 `val/trigger`）

### 工作流逐题（8 题 × 3 次）

| 任务 | 原版通过 | 候选通过 | 原版均价 | 候选均价 | 费用变化 |
| --- | --- | --- | --- | --- | --- |
| `val-wf-01-qa-failure-mention` | 3/3 | 3/3 | $0.00262 | $0.00164 | -37.4% |
| `val-wf-02-missing-path-stop` | 3/3 | 3/3 | $0.00227 | $0.00147 | -35.2% |
| `val-wf-03-workspace-pkg-b-fail` | 3/3 | 3/3 | $0.00920 | $0.00847 | -7.9% |
| `val-wf-04-integration-target` | 3/3 | 3/3 | $0.00811 | $0.00659 | -18.7% |
| `val-wf-05-doctest-scope` | 2/3 | 3/3 | $0.00853 | $0.00545 | -36.0% |
| `val-wf-06-single-thread-custom-report` | 3/3 | 3/3 | $0.00841 | $0.00591 | -29.7% |
| `val-wf-07-feature-no-default` | 3/3 | 3/3 | $0.00968 | $0.00959 | -1.0% |
| `val-wf-08-panic-no-prod-edit` | 3/3 | 3/3 | $0.00853 | $0.00561 | -34.3% |

### 触发集逐题（10 题 × 3 次，含全部 19 个兄弟 skill 竞争）

| 用例 | 原版通过 | 候选通过 | 原版均价 | 候选均价 |
| --- | --- | --- | --- | --- |
| `val-trig-01` | 3/3 | 3/3 | $0.00285 | $0.00171 |
| `val-trig-02` | 2/3 | 2/3 | $0.00187 | $0.00134 |
| `val-trig-03` | 3/3 | 3/3 | $0.00708 | $0.00855 |
| `val-trig-04` | 3/3 | 3/3 | $0.00635 | $0.00511 |
| `val-trig-05` | 3/3 | 3/3 | $0.00258 | $0.00178 |
| `val-trig-06` | 3/3 | 3/3 | $0.00076 | $0.00116 |
| `val-trig-07` | 3/3 | 3/3 | $0.00134 | $0.00114 |
| `val-trig-08` | 3/3 | 3/3 | $0.00645 | $0.00520 |
| `val-trig-09` | 3/3 | 3/3 | $0.00607 | $0.00652 |
| `val-trig-10` | 3/3 | 3/3 | $0.00150 | $0.00121 |

## 4. 改动归因与证据边界

- **改动内容**：合并 4 处重复约束与冗余流程图（A 档等价去重）；将 Step 2 `cargo test -h` 与临时 `rustc --test` 帮读改为按需触发（B 档假设 1）；明确 MCP 传入 `configPath`/`reportPath` 已生成报告时不再重复通过 bash 调用 `generate-report.py`（B 档假设 2）。`templates/config.toml`、`templates/report.md`、`scripts/` 与 frontmatter 保持原样。
- **完整 Diff**：见同目录 `SKILL.md.diff`。
- **证据边界**：本次独立验收覆盖 `val/trigger`（10 题 × 3 次 = 30 次）与 `val/workflow`（8 题 × 3 次 = 24 次），总计 108 次配对容器试验；样本量用于守住关键契约零退化与稳定用例不退化，不宣称对未测小众参数组合的统计学显著性。

## 5. 版本与环境清单

- 上游 `rustbot` 提交：`84078944`（原版文本 SHA-256：`a8ee219102bed081...`）
- 冻结候选快照：`snapshots\rust-test\v1-frozen`（文本 SHA-256：`82993a5ad4a010ed...`）
- 基础镜像：`pilot/rust-test-tools:0.3`（`sha256:7a5a106a...`），引擎：`SkillEvaluator 0.9.0` + `Harbor 0.25.0`
- Agent / 模型：`opencode 1.19.5` + `deepseek-compat/deepseek-flash`，单价口径：`configs/deepseek-prices.json`（Peak USD）
- 原始运行目录：`/srv/pilot/runs/rust-test/val-wf-base-v1`、`/srv/pilot/runs/rust-test/val-wf-cand-v1`、`/srv/pilot/runs/rust-test/val-trig-base-v1`、`/srv/pilot/runs/rust-test/val-trig-cand-v1`

## 6. 人工决定记录

- 决定状态：`采用`（2026-11-27 人工确认）
- 审阅意见：四维指标均满足要求（`val/workflow` 通过率 `95.8% → 100.0%`，`val/trigger` 持平 `96.7%`，总字符 `-33.2%`，单次均价 `-22.0%`）；耗时表面差异经日志拆解确认来自候选镜像层 `env_setup` 构建时间（模型实际执行耗时原版 `26.6 s` vs 候选 `28.5 s` 基本持平）。成品保留在 `snapshots/rust-test/v1-frozen/`，不自动改写 `rustbot/`。
