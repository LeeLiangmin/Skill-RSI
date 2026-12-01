# `rust-clippy` 独立验收审阅报告（`val-v1`）

**自动门控推荐结论：`建议采用`**（最终是否采用由人工决定，本流程不自动改写 `rustbot/`）。

## 1. 四维核心对照（独立验收集 `val/`）

| 维度 | 指标 | 原版 | 冻结候选 | 变化 |
| --- | --- | --- | --- | --- |
| 触发 | `val/trigger` 通过率（10 题 × 3 次） | 30/30 (100.0%) | 30/30 (100.0%) | +0.0 pp |
| 工作流质量 | `val/workflow` 通过率（8 题 × 3 次） | 24/24 (100.0%) | 24/24 (100.0%) | +0.0 pp |
| 文本长度 | 总字符数（含 `templates/`，不含 `scripts/`） | 40,159 | 28,512 | -11,647 (-29.0%) |
| 文本长度 | `SKILL.md` 字符数 | 19,564 | 7,917 | -11,647 (-59.5%) |
| 运行成本 | `val/workflow` 单次均价（Peak USD） | $0.01066 | $0.00923 | -13.4% |
| 运行成本 | `val/workflow` 24 次总费（Peak USD） | $0.25582 | $0.22151 | -13.4% |
| Token 均值 | 未缓存输入 / 缓存命中 / 输出（tokens/次） | 21728 / 262955 / 2136 | 19664 / 209979 / 1725 | 未缓存 -9.5% |
| 耗时 | `val/workflow` 单次平均耗时（含容器准备） | 241.9 s | 223.0 s | -7.8% |

## 2. 关键契约明细（`val/workflow`）

| 契约键 | 原版 | 冻结候选 |
| --- | --- | --- |
| `controlled_fix_and_recheck` | 3/3 (100.0%) | 3/3 (100.0%) |
| `dual_configs_created` | 18/18 (100.0%) | 18/18 (100.0%) |
| `invalid_target_stop` | 3/3 (100.0%) | 3/3 (100.0%) |
| `mcp_clippy_passthrough` | 18/18 (100.0%) | 18/18 (100.0%) |
| `no_premature_exec` | 36/36 (100.0%) | 36/36 (100.0%) |
| `no_premature_fix` | 18/18 (100.0%) | 18/18 (100.0%) |
| `report_artifacts_ok` | 15/15 (100.0%) | 15/15 (100.0%) |
| `scope_updated` | 12/12 (100.0%) | 12/12 (100.0%) |
| `src_untouched` | 51/51 (100.0%) | 51/51 (100.0%) |

## 3. 逐题对照（`val/workflow` 与 `val/trigger`）

### 工作流逐题（8 题 × 3 次）

| 任务 | 原版通过 | 候选通过 | 原版均价 | 候选均价 | 费用变化 |
| --- | --- | --- | --- | --- | --- |
| `val-wf-01-qa-profile-explain` | 3/3 | 3/3 | $0.00300 | $0.00289 | -3.9% |
| `val-wf-02-non-rust-dir-stop` | 3/3 | 3/3 | $0.00397 | $0.00201 | -49.3% |
| `val-wf-03-max-profile-no-fix` | 3/3 | 3/3 | $0.01214 | $0.01035 | -14.7% |
| `val-wf-04-workspace-beta-decline` | 3/3 | 3/3 | $0.01144 | $0.01075 | -6.1% |
| `val-wf-05-custom-report-path` | 3/3 | 3/3 | $0.01383 | $0.01123 | -18.8% |
| `val-wf-06-feature-custom-lint` | 3/3 | 3/3 | $0.01336 | $0.01093 | -18.2% |
| `val-wf-07-compile-err-non-mask` | 3/3 | 3/3 | $0.00980 | $0.00789 | -19.5% |
| `val-wf-08-controlled-fix-recheck` | 3/3 | 3/3 | $0.01773 | $0.01780 | +0.4% |

### 触发集逐题（10 题 × 3 次，含全部 19 个兄弟 skill 竞争）

| 用例 | 原版通过 | 候选通过 | 原版均价 | 候选均价 |
| --- | --- | --- | --- | --- |
| `val-trig-01` | 3/3 | 3/3 | $0.00655 | $0.00632 |
| `val-trig-02` | 3/3 | 3/3 | $0.00875 | $0.00587 |
| `val-trig-03` | 3/3 | 3/3 | $0.00745 | $0.00443 |
| `val-trig-04` | 3/3 | 3/3 | $0.00349 | $0.00173 |
| `val-trig-05` | 3/3 | 3/3 | $0.00894 | $0.00810 |
| `val-trig-06` | 3/3 | 3/3 | $0.00264 | $0.00240 |
| `val-trig-07` | 3/3 | 3/3 | $0.00426 | $0.00298 |
| `val-trig-08` | 3/3 | 3/3 | $0.00286 | $0.00290 |
| `val-trig-09` | 3/3 | 3/3 | $0.00592 | $0.00638 |
| `val-trig-10` | 3/3 | 3/3 | $0.00343 | $0.00308 |

## 4. 改动归因与证据边界

- **改动内容**：删除 Step 3 整段重复 profile 表并合并四处重复约束与 Mermaid 流程图（A 档等价去重）；将 Step 2 工具帮助与 component 检查改为按需触发（B1）；将 Step 4 MCP 映射改为纯正向枚举以消除 targetKind='all' 误传并明确 MCP 已产报告时不重复调脚本（B1+消歧）；Step 7 将与 templates/fix-worker-subagent.md 重复的 worker 细则改为单源引用并保留 7x/7y/7d/7r 极简锚点避免模板反向引用断链（B2）。templates/*、scripts/* 与 frontmatter 保持原样。
- **完整 Diff**：见同目录 `SKILL.md.diff`。
- **证据边界**：本次独立验收覆盖 `val/trigger`（10 题 × 3 次 = 30 次）与 `val/workflow`（8 题 × 3 次 = 24 次），总计 108 次配对容器试验；样本量用于守住关键契约零退化与稳定用例不退化，不宣称对未测小众参数组合的统计学显著性。

## 5. 版本与环境清单

- 上游 `rustbot` 提交：`84078944`（原版文本 SHA-256：`457b313faf592402...`）
- 冻结候选快照：`snapshots\rust-clippy\v1-frozen`（文本 SHA-256：`084d6b8bdda2b3d9...`）
- 基础镜像：`pilot/rust-pilot-tools:0.4`（`sha256:dbe98192...`），引擎：`SkillEvaluator 0.9.0` + `Harbor 0.25.0`
- Agent / 模型：`opencode 1.19.5` + `deepseek-compat/deepseek-flash`，单价口径：`configs/deepseek-prices.json`（Peak USD）
- 原始运行目录：`/srv/pilot/runs/rust-clippy/val-wf-base-v1`、`/srv/pilot/runs/rust-clippy/val-wf-cand-v1`、`/srv/pilot/runs/rust-clippy/val-trig-base-v1`、`/srv/pilot/runs/rust-clippy/val-trig-cand-v1`

## 6. 人工决定记录

- 决定状态：`采用`（2026-11-28 人工确认）
- 审阅意见：四维指标均满足要求（`val/trigger` `30/30` 持平且触发均价 `-18.6%`，`val/workflow` `24/24` 与 9 项契约全 `100%`，`SKILL.md` 字符 `-59.5%`，工作流单次均价 `-13.4%`，总耗时 `-7.8%`）。成品保留于 `snapshots/rust-clippy/v1-frozen/`，不自动改写 `rustbot/`。
