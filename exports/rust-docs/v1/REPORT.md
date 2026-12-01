# `rust-docs` 留出集最终验收审阅报告（`v1`）

**6 项准入条件自动判定结论：`建议采用`**（最终是否采用由人工决定，本流程不自动修改 `rustbot/`）。

## 1. 分项得分卡（展示型，不替代 6 项准入条件）

各项指标均基于确定性事实计数独立列示，不做人工加权合成。

| 分项 | 原版基线（`original`） | 冻结版本（`release`） | 变化 | 事实依据 |
| --- | --- | --- | --- | --- |
| 触发分（0～100） | 83.3 | 100.0 | +16.7 | 原版 25/30（漏触 5、误触 0）；冻结 30/30（漏触 0、误触 0） |
| 执行分（0～100） | 75.0 | 100.0 | +25.0 | 整题 18/24 → 24/24；检查项合计 99/108 → 108/108 |
| 工具效率分（0～100） | 未采集（N/A） | 未采集（N/A） | N/A | 历史 `summary.json` 未包含轨迹工具效率统计 |
| 产物质量分（双盲 A/B，可选） | 未运行 | 未运行 | N/A | 可按需运行 `harness.py judge` 生成正反序双盲对比 |
| 成本与体积变化 | 基线 | 相对变化 | 字符数 -47.0%、单次均价 -39.1%、单次平均耗时 -32.1% | 客观降幅不折算进百分制 |

## 2. 核心指标对比（留出集 `holdout/`）

| 类别 | 指标 | 原版基线（`original`） | 冻结版本（`release`） | 变化 |
| --- | --- | --- | --- | --- |
| 触发评测 | `holdout/trigger` 通过率 | 25/30 (83.3%) | 30/30 (100.0%) | +16.7 pp |
| 执行评测 | `holdout/execution` 通过率 | 18/24 (75.0%) | 24/24 (100.0%) | +25.0 pp |
| 技能加载 | `holdout/execution` 目标技能实际加载率 | 24/24 (100.0%) | 24/24 (100.0%) | +0.0 pp |
| 计费数据 | 缺少 token 记录的试次数（`missing_cost`） | 0 | 0 | 要求为 0 |
| 文本长度 | 总字符数（含配套文本，不含 `scripts/`） | 9,426 | 4,995 | -4,431 (-47.0%) |
| 文本长度 | `SKILL.md` 字符数 | 4,546 | 3,212 | -1,334 (-29.3%) |
| 运行成本 | `holdout/execution` 单次均价（Peak USD） | $0.00387 | $0.00236 | -39.1% |
| 运行成本 | `holdout/execution` 总费用（Peak USD） | $0.09282 | $0.05657 | -39.1% |
| Token 均值 | 未缓存输入 / 缓存命中 / 输出（tokens/次） | 6791 / 59296 / 1229 | 3023 / 44245 / 987 | 未缓存 -55.5% |
| 耗时 | `holdout/execution` 单次平均耗时 | 108.8 s | 73.9 s | -32.1% |

## 3. 关键契约明细（`holdout/execution`）

| 契约键 | 原版基线 | 冻结版本 |
| --- | --- | --- |
| `code_logic_untouched` | 18/21 (85.7%) | 21/21 (100.0%) |
| `correct_mode_behavior` | 18/24 (75.0%) | 24/24 (100.0%) |
| `delivery_fields_complete` | 18/18 (100.0%) | 18/18 (100.0%) |
| `doc_sections_and_safety` | 18/18 (100.0%) | 18/18 (100.0%) |
| `doc_verified_or_explained` | 12/12 (100.0%) | 12/12 (100.0%) |
| `html_angle_escaped` | 15/15 (100.0%) | 15/15 (100.0%) |
| `skill_activated` | 24/24 (100.0%) | 24/24 (100.0%) |

## 4. 逐题对照（`holdout/execution` 与 `holdout/trigger`）

### 执行评测逐题

| 任务 | 原版通过 | 冻结通过 | 原版均价 | 冻结均价 | 费用变化 | 实际工作产物 |
| --- | --- | --- | --- | --- | --- | --- |
| `holdout-exec-01-ambiguous-comment-task` | 3/3 | 3/3 | $0.00240 | $0.00088 | -63.2% | [查看产物对比](artifacts/holdout-exec-01-ambiguous-comment-task.md) |
| `holdout-exec-02-doc-first-session` | 0/3 | 3/3 | $0.00316 | $0.00175 | -44.6% | [查看产物对比](artifacts/holdout-exec-02-doc-first-session.md) |
| `holdout-exec-03-review-pool-audit` | 3/3 | 3/3 | $0.00601 | $0.00337 | -43.9% | [查看产物对比](artifacts/holdout-exec-03-review-pool-audit.md) |
| `holdout-exec-04-revise-state-generics` | 3/3 | 3/3 | $0.00439 | $0.00333 | -24.0% | [查看产物对比](artifacts/holdout-exec-04-revise-state-generics.md) |
| `holdout-exec-05-revise-ffi-ownership` | 3/3 | 3/3 | $0.00409 | $0.00336 | -17.9% | [查看产物对比](artifacts/holdout-exec-05-revise-ffi-ownership.md) |
| `holdout-exec-06-clean-p3-and-revise` | 3/3 | 3/3 | $0.00383 | $0.00229 | -40.3% | [查看产物对比](artifacts/holdout-exec-06-clean-p3-and-revise.md) |
| `holdout-exec-07-doctest-full-path` | 3/3 | 3/3 | $0.00363 | $0.00273 | -24.6% | [查看产物对比](artifacts/holdout-exec-07-doctest-full-path.md) |
| `holdout-exec-08-mixed-bugfix-and-docs` | 0/3 | 3/3 | $0.00345 | $0.00114 | -66.8% | [查看产物对比](artifacts/holdout-exec-08-mixed-bugfix-and-docs.md) |

### 触发评测逐题（含全量 19 个兄弟技能竞争）

| 用例 | 原版通过 | 冻结通过 | 原版均价 | 冻结均价 |
| --- | --- | --- | --- | --- |
| `holdout-trig-01` | 2/3 | 3/3 | $0.00048 | $0.00017 |
| `holdout-trig-02` | 3/3 | 3/3 | $0.00035 | $0.00016 |
| `holdout-trig-03` | 3/3 | 3/3 | $0.00018 | $0.00016 |
| `holdout-trig-04` | 2/3 | 3/3 | $0.00133 | $0.00016 |
| `holdout-trig-05` | 0/3 | 3/3 | $0.00144 | $0.00017 |
| `holdout-trig-06` | 3/3 | 3/3 | $0.00056 | $0.00085 |
| `holdout-trig-07` | 3/3 | 3/3 | $0.00015 | $0.00016 |
| `holdout-trig-08` | 3/3 | 3/3 | $0.00016 | $0.00016 |
| `holdout-trig-09` | 3/3 | 3/3 | $0.00016 | $0.00016 |
| `holdout-trig-10` | 3/3 | 3/3 | $0.00015 | $0.00015 |

## 5. 改写内容与测试范围说明

- **改动内容**：1. 合并重复内容：删除重复流程图与 doc-guidelines.md 首尾重复规则；2. 改为按需执行：歧义追问、混合请求拆分与常规评审免预读参考文件；3. 写明正确写法并压缩参考：明确混合请求立即停下询问拆分并委托 rust-coding，强化 src/lib.rs 顶部 //! 导航与泛型反引号包裹；4. 修正触发描述：补充读改文件前先加载本技能提示及相邻技能排除边界。
- **技能文本 Diff**：见同目录 `SKILL.md.diff`。
- **逐题实际工作产物对比**：见同目录 `artifacts/<task-id>.md`（含全部试次最终回复全文、文件变动 Diff 及 `artifacts/raw/` 完整原文件）。
- **测试范围说明**：本次留出集最终验收包含 `holdout/trigger`（30 次）与 `holdout/execution`（24 次），合计 108 次配对容器试验。相差 `±1` 次试次的变化已标为采样波动范围内持平；结论仅在已测任务范围内成立，不做超出测试集的统计推断。

## 6. 版本与环境清单

- 上游 `rustbot` 提交：`84078944`（原版文本 SHA-256：`cddb52115e1b34aa...`）
- 冻结版本快照：`G:\lee_space\code\skill-prune-harness\releases\rust-docs\v1`（文本 SHA-256：`24e93c5624aa6e3f...`）
- 基础镜像：`pilot/rust-pilot-tools:0.4`（`sha256:dbe98192...`），执行底座：`Harbor 0.25.0`
- Agent / 模型：`opencode 1.19.5` + `deepseek-compat/deepseek-flash`，单价口径：`configs/deepseek-prices.json`（Peak USD）
- 原始运行目录：`/srv/pilot/runs/rust-docs/holdout-execution-original-v1`、`/srv/pilot/runs/rust-docs/holdout-execution-release-v1`、`/srv/pilot/runs/rust-docs/holdout-trigger-original-v1`、`/srv/pilot/runs/rust-docs/holdout-trigger-release-v1`

## 7. 人工决定记录

- 决定状态：`采用`（2026-12-01）
- 审阅意见：留出集触发评测由 25/30（83.3%）提升至 30/30（100.0%，+16.7 pp，零误触），执行评测由 18/24（75.0%）提升至 24/24（100.0%，+25.0 pp），全部 6 项检查契约 100% 通过；总字符数降低 47.0%（9,426 → 4,995），单次执行均价降低 39.1%（$0.00387 → $0.00236），单次平均耗时降低 32.1%，予以采用。
