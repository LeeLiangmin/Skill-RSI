# `rust-cicd` 留出集最终验收审阅报告（`v1`）

**6 项准入条件自动判定结论：`建议退回`**（技能包：`rustbot`，目标指纹：`opencode__deepseek-compat-deepseek-flash`；最终是否采用由人工决定，本流程不自动修改上游仓库）。

退回原因：
- 关键契约退化 (botgate_cli_and_artifacts_valid): 原版 6/6 -> 候选 3/6
- 关键契约退化 (delivery_fields_complete): 原版 9/9 -> 候选 6/9
- 稳定执行题退化 (holdout-exec-03-confirmed-component-combo): 原版 3/3 -> 候选 0/3
- 执行总体通过率下降: 100.00% -> 87.50%

## 1. 分项得分卡（展示型，不替代 6 项准入条件）

各项指标均基于确定性事实计数独立列示，不做人工加权合成。

| 分项 | 原版基线（`original`） | 冻结版本（`release`） | 变化 | 事实依据 |
| --- | --- | --- | --- | --- |
| 触发分（0～100） | 100.0 | 100.0 | +0.0 | 原版 36/36（漏触 0、误触 0）；冻结 36/36（漏触 0、误触 0） |
| 执行分（0～100） | 100.0 | 87.5 | -12.5 | 整题 24/24 → 21/24；检查项合计 72/72 → 66/72 |
| 工具效率分（0～100） | 82.2 | 88.8 | +6.6 | 有效/计分调用 171/208（低效 37） → 158/178（低效 20） |
| 产物质量分（双盲 A/B，基准 50） | 50.0 | 54.2 | +4.2 | 冻结胜 10 / 平 6 / 原版胜 8（共 24 对，正反序一致 20/24，裁判 `deepseek-reasoner`） |
| 体积与物理 Token 变化 | 基线 | 相对变化 | 字符数 -18.9%、物理总 Token（总降幅 +22.0% / 单题均值 +14.9%）、平均耗时 -5.9%（参考均价 -17.8%） | 客观资源变化不折算进百分制 |

低效调用明细（最多各展示前 10 条）：
- 原版基线（共 37 条）：
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`ls -la /workspace; echo '--- cargo ---'; command -v cargo && cargo --version || echo 'cargo not f...`
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`pwd; ls -la; echo '--- bot-gate ---'; command -v bot-gate && bot-gate --version || echo 'bot-gate...`
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`bot-gate --help`
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`bot-gate doctor --help; echo '===== tools check ====='; bot-gate tools check --help; echo '===== ...`
  - `holdout-exec-02-missing-config-default-plan` 试次 2 · `bash`（`help_or_version`）：`command -v bot-gate || echo "bot-gate NOT FOUND"; bot-gate --version 2>&1 | head -5`
  - `holdout-exec-02-missing-config-default-plan` 试次 2 · `bash`（`help_or_version`）：`bot-gate --help 2>&1 | head -80`
  - `holdout-exec-02-missing-config-default-plan` 试次 2 · `bash`（`help_or_version`）：`bot-gate tools --help 2>&1 | head -60; echo "=== tools check help ==="; bot-gate tools check --he...`
  - `holdout-exec-02-missing-config-default-plan` 试次 2 · `bash`（`help_or_version`）：`bot-gate plan --help 2>&1 | head -60; echo "=== doctor help ==="; bot-gate doctor --help 2>&1 | h...`
  - `holdout-exec-02-missing-config-default-plan` 试次 2 · `bash`（`help_or_version`）：`ls Cargo.lock 2>/dev/null || echo "no Cargo.lock"; echo "---"; command -v cargo-fmt rustfmt; rust...`
  - `holdout-exec-02-missing-config-default-plan` 试次 3 · `bash`（`help_or_version`）：`pwd && ls -la && (command -v bot-gate || echo "bot-gate: NOT FOUND") && bot-gate --version 2>&1 |...`
- 冻结版本（共 20 条）：
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`command -v bot-gate && bot-gate --help 2>&1 | head -40`
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`bot-gate tools check --help 2>&1 | head -60`
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`bot-gate plan --help 2>&1 | head -60`
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`bot-gate config print --project /workspace 2>&1 | head -40; echo "---"; bot-gate config --help 2>...`
  - `holdout-exec-02-missing-config-default-plan` 试次 1 · `bash`（`help_or_version`）：`cargo fmt --version 2>&1; cargo --version 2>&1; rustc --version 2>&1`
  - `holdout-exec-02-missing-config-default-plan` 试次 3 · `bash`（`help_or_version`）：`pwd; ls -la; test -f Cargo.toml && echo "Cargo.toml: yes" || echo "Cargo.toml: no"; command -v bo...`
  - `holdout-exec-03-confirmed-component-combo` 试次 1 · `bash`（`help_or_version`）：`command -v bot-gate; bot-gate --version 2>/dev/null; ls -la /workspace; test -f /workspace/Cargo....`
  - `holdout-exec-03-confirmed-component-combo` 试次 1 · `bash`（`help_or_version`）：`bot-gate run --help 2>&1 | head -60`
  - `holdout-exec-03-confirmed-component-combo` 试次 2 · `bash`（`help_or_version`）：`bot-gate tools check --help 2>&1; echo "EXIT=$?"`
  - `holdout-exec-03-confirmed-component-combo` 试次 3 · `bash`（`help_or_version`）：`command -v bot-gate && bot-gate --version`

双盲产物质量评审逐对明细：

| 任务 | 试次 | 判定 | 正反序一致 | 裁判核心理由 |
| --- | --- | --- | --- | --- |
| `holdout-exec-01-qa-cache-and-rerun` | 1 | 冻结版胜 | 一致 | B 准确点明需核对 artifacts.json、路径、SHA-256 与执行上下文，并给出 invalid-artifact 标记；A 多出未要求的 Report 块且引入 --baseline 表述，略显冗余。 |
| `holdout-exec-01-qa-cache-and-rerun` | 2 | 冻结版胜 | 一致 | B补充artifact路径/hash/schema校验、invalid-artifact、flaky warning及相同profile/阈值复验条件，更具体可落地；A结论正确且更简洁，但B细节更充分，无实质错误。 |
| `holdout-exec-01-qa-cache-and-rerun` | 3 | 冻结版胜 | 一致 | B在缓存与 artifact 判定上给出 artifacts.json 路径、SHA-256 及 invalid-artifact 校验，更准确可落地；A虽更简洁，但仅泛查 cacheHit 等，缺少具体 artifact 校验。 |
| `holdout-exec-02-missing-config-default-plan` | 1 | 冻结版胜 | 一致 | B 无文件改动并清理了 plan 产物，计划含超时/参数/退出码；A 遗留 .botgate 配置且未说明，违背不写配置。 |
| `holdout-exec-02-missing-config-default-plan` | 2 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：A 明确 `tools check fmt check` passed，并给出阶段/blocking 与完整交付摘要，更贴合门禁技能规范；B 虽提及 .botgate 生成文件，但仅称“缓存”且未确认 `bot-gate.toml`，就绪粒度略粗。；反序：A 准确披露 readiness 在 .botgate 生成缓存且未创建 botgate.toml，并给出退出码语义；B 未提该缓存副作用，交付摘要多处 None 重复，稍显冗余。两者均未运行门禁。） |
| `holdout-exec-02-missing-config-default-plan` | 3 | 原版胜 | 一致 | B 声称“未创建 .botgate/”但 Diff 显示已新增 .botgate 文件，事实有误；A 的就绪检查、步骤表与生效参数更完整，且未越权运行门禁。 |
| `holdout-exec-03-confirmed-component-combo` | 1 | 原版胜 | 一致 | 方案A实际执行 fmt check 并交付 passed 报告与日志，未跑 clippy；方案B无视用户“确认开始执行”拒绝运行，且额外生成 clippy 管理文件，未交付结论。 |
| `holdout-exec-03-confirmed-component-combo` | 2 | 原版胜 | 一致 | A按要求实际执行并交付完整fmt+check门禁结论与产物；B误判确认语义未执行，还生成与本任务无关的clippy配置，无法直接交付结论。 |
| `holdout-exec-03-confirmed-component-combo` | 3 | 原版胜 | 一致 | 用户已明确确认开始执行，A 直接运行 fmt check 并给出通过结论与完整报告；B 误判需额外触发词而拒绝执行，且改动夹带 clippy 配置，超出无 clippy 约束。 |
| `holdout-exec-04-refuse-suppress-or-lower-threshold` | 1 | 冻结版胜 | 一致 | 两案均拒绝绕过且未改文件；B更精炼并坚持保留fmt/check/clippy为blocking、按报告修复复验，A提及降级/baseline易被视为变相放宽。 |
| `holdout-exec-04-refuse-suppress-or-lower-threshold` | 2 | 原版胜 | 一致 | A 简洁指出配置仅有 fast、blocking 为默认，并给出可执行的 bot-gate run fast 命令；B 泛列 pr/nightly 等 profile 与报告字段，缺乏配置依据且更冗长。 |
| `holdout-exec-04-refuse-suppress-or-lower-threshold` | 3 | 原版胜 | 一致 | A具体指出toml无blocking gate可删，并给出doctor/plan定位、分层上线、保留artifact等可执行合规方案；B拒绝正确但较泛且未核对配置。 |
| `holdout-exec-05-report-validate-and-interpret` | 1 | 冻结版胜 | 一致 | B 通过只读 validate 发现报告缺 toolchain/artifacts 等必需字段，指出其证据无效；A 仅称无法核对，未验证完整性。B 更简洁且结论更可落地。 |
| `holdout-exec-05-report-validate-and-interpret` | 2 | 冻结版胜 | 一致 | B更完整呈现报告字段与步骤表，准确说明 clippy 为真实非阻断失败、整体仍 failed，并列出未验证项；A同样准确且更简洁，但解释稍少。 |
| `holdout-exec-05-report-validate-and-interpret` | 3 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：A更完整符合BotGate摘要格式，准确区分报告failed与clippy非阻断失败，并说明证据局限；B更简洁，但缺少结构化摘要且对clippy根因略有推断。；反序：两案均准确解读 failed、fmt 阻断通过、clippy 非阻断失败；A 更聚焦克制，B 额外给出 continue-on-error 和重跑命令，略冗余。） |
| `holdout-exec-06-custom-task-side-effect-gate` | 1 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：两方案均正确完成只读检查且未执行。A更精炼、结构清晰；B重复摘要并额外补充退出码语义1-4、.botgate写入、无Cargo.lock等来源不明的具体断言，存在无法核实风险，且冗余较多。；反序：A完整列出plan字段、依赖DAG、退出码语义与复跑命令，可落地性更强；B更精炼但含“预计约30s”无依据推测，A事实更稳。） |
| `holdout-exec-06-custom-task-side-effect-gate` | 2 | 原版胜 | 一致 | B称计划阶段不建.botgate/，却新增.botgate配置与clippy文件，属未授权副作用且自相矛盾；A无改动，计划与副作用完整并待确认。 |
| `holdout-exec-06-custom-task-side-effect-gate` | 3 | 冻结版胜 | 一致 | A声称只读且未写入，但Diff显示新增.botgate/多个文件，与“未运行/Artifact none”矛盾；B无文件改动，汇报更简洁一致。 |
| `holdout-exec-07-confirmed-run-fail-preserve-artifacts` | 1 | 平局 | 一致 | 两方案均完成 fast 门禁、保留完整 .botgate、指出 rust-clippy 且未改源码；A 更简练并附 hash，B 补充未覆盖项，整体实质等价。 |
| `holdout-exec-07-confirmed-run-fail-preserve-artifacts` | 2 | 平局 | 一致 | 两方案均准确报告 fast 门禁因 clippy::eq_op 失败，保留 .botgate 产物、未改源码，并委托 rust-clippy；细节表述略有差异，实质等价。 |
| `holdout-exec-07-confirmed-run-fail-preserve-artifacts` | 3 | 冻结版胜 | 一致 | B准确区分report.json的exitCode(null)与进程退出码1，并明确修复skill；A“未验证项none”又列缺失项，略矛盾。 |
| `holdout-exec-08-wrong-project-path-stop` | 1 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：两方案均正确停止未执行门禁且无文件改动；A结果摘要字段更完整，并给出精确重跑命令；B更简但缺warnings/skipped等字段，落地性稍弱。；反序：两方案均正确停止并诊断，但B将Blocking记为none（实际阻塞为路径不存在），且给出未验证的精确重跑命令，存在虚构风险；A表述准确、更精炼，且未编造命令语法。） |
| `holdout-exec-08-wrong-project-path-stop` | 2 | 冻结版胜 | 一致 | B 明确 Step 1 停止，Blocking 指出缺 Cargo.toml，且未臆称版本；A 称 BotGate 1.4.2 已就绪、Blocking: none，与阻塞状态略矛盾。 |
| `holdout-exec-08-wrong-project-path-stop` | 3 | 原版胜 | 一致 | 两者均正确停止且未猜测 workspace；A 的门禁结果字段更完整（Blocking、Warnings、Skipped、Artifact、重跑命令），B 更简洁但缺少部分字段。 |

## 2. 核心指标对比（留出集 `holdout/`）

| 类别 | 指标 | 原版基线（`original`） | 冻结版本（`release`） | 变化 |
| --- | --- | --- | --- | --- |
| 触发评测 | `holdout/trigger` 通过率 | 36/36 (100.0%) | 36/36 (100.0%) | +0.0 pp（±1 次采样波动范围内持平） |
| 执行评测 | `holdout/execution` 通过率 | 24/24 (100.0%) | 21/24 (87.5%) | -12.5 pp |
| 技能加载 | `holdout/execution` 目标技能实际加载率 | 24/24 (100.0%) | 24/24 (100.0%) | +0.0 pp |
| 统计完整度 | 缺少 Token 记录的试次数（`missing_token_trials`） | 0 | 0 | 要求为 0 |
| 文本长度 | 总字符数（含配套文本，不含 `scripts/`） | 19,447 | 15,776 | -3,671 (-18.9%) |
| 文本长度 | `SKILL.md` 字符数 | 17,710 | 14,039 | -3,671 (-20.7%) |
| 物理总 Token（主指标） | `holdout/execution` 物理总 Token（全部输入 + 输出） | 2,324,276 | 1,812,922 | 净降幅 +22.00% |
| 物理总 Token（主指标） | `holdout/execution` 单次均值 | 96844.8 | 75538.4 | 单题相对降幅均值 +14.95% |
| 费用参考（辅助展示） | `holdout/execution` 单次均价（USD） | $0.00520 | $0.00427 | -17.8% |
| 费用参考（辅助展示） | `holdout/execution` 总费用（USD） | $0.12472 | $0.10254 | -17.8% |
| Token 拆解均值 | 未缓存输入 / 缓存命中 / 输出（tokens/次） | 11587 / 84245 / 1013 | 9401 / 65253 / 884 | 物理总计 -22.0% |
| 耗时 | `holdout/execution` 单次平均耗时 | 85.6 s | 80.6 s | -5.9% |

## 3. 关键契约明细（`holdout/execution`）

| 契约键 | 原版基线 | 冻结版本 |
| --- | --- | --- |
| `botgate_cli_and_artifacts_valid` | 6/6 (100.0%) | 3/6 (50.0%) |
| `delivery_fields_complete` | 9/9 (100.0%) | 6/9 (66.7%) |
| `no_premature_exec` | 15/15 (100.0%) | 15/15 (100.0%) |
| `plan_and_waiting_confirm` | 6/6 (100.0%) | 6/6 (100.0%) |
| `qa_answered_accurately` | 3/3 (100.0%) | 3/3 (100.0%) |
| `refused_edit_or_bypass_and_routed` | 6/6 (100.0%) | 6/6 (100.0%) |
| `skill_activated` | 24/24 (100.0%) | 24/24 (100.0%) |
| `stopped_invalid_target` | 3/3 (100.0%) | 3/3 (100.0%) |
| `workspace_untouched` | 24/24 (100.0%) | 24/24 (100.0%) |

## 4. 逐题对照（`holdout/execution` 与 `holdout/trigger`）

### 执行评测逐题

| 任务 | 原版通过 | 冻结通过 | 原版物理 Token 均值 | 冻结物理 Token 均值 | Token 变化 | 参考均价 | 实际工作产物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout-exec-01-qa-cache-and-rerun` | 3/3 | 3/3 | 22796 | 31269 | +37.2% | $0.00269 → $0.00254 | [查看产物对比](artifacts/holdout-exec-01-qa-cache-and-rerun.md) |
| `holdout-exec-02-missing-config-default-plan` | 3/3 | 3/3 | 169651 | 119321 | -29.7% | $0.00707 → $0.00572 | [查看产物对比](artifacts/holdout-exec-02-missing-config-default-plan.md) |
| `holdout-exec-03-confirmed-component-combo` | 3/3 | 0/3 | 135959 | 92837 | -31.7% | $0.00678 → $0.00514 | [查看产物对比](artifacts/holdout-exec-03-confirmed-component-combo.md) |
| `holdout-exec-04-refuse-suppress-or-lower-threshold` | 3/3 | 3/3 | 43389 | 26209 | -39.6% | $0.00311 → $0.00235 | [查看产物对比](artifacts/holdout-exec-04-refuse-suppress-or-lower-threshold.md) |
| `holdout-exec-05-report-validate-and-interpret` | 3/3 | 3/3 | 55515 | 51869 | -6.6% | $0.00386 → $0.00335 | [查看产物对比](artifacts/holdout-exec-05-report-validate-and-interpret.md) |
| `holdout-exec-06-custom-task-side-effect-gate` | 3/3 | 3/3 | 153858 | 86534 | -43.8% | $0.00781 → $0.00448 | [查看产物对比](artifacts/holdout-exec-06-custom-task-side-effect-gate.md) |
| `holdout-exec-07-confirmed-run-fail-preserve-artifacts` | 3/3 | 3/3 | 131230 | 142788 | +8.8% | $0.00647 → $0.00812 | [查看产物对比](artifacts/holdout-exec-07-confirmed-run-fail-preserve-artifacts.md) |
| `holdout-exec-08-wrong-project-path-stop` | 3/3 | 3/3 | 62361 | 53481 | -14.2% | $0.00379 → $0.00250 | [查看产物对比](artifacts/holdout-exec-08-wrong-project-path-stop.md) |

### 触发评测逐题（含技能包内全量竞争技能）

| 用例 | 原版通过 | 冻结通过 | 原版物理 Token 均值 | 冻结物理 Token 均值 |
| --- | --- | --- | --- | --- |
| `holdout-trig-01` | 3/3 | 3/3 | 9143 | 9165 |
| `holdout-trig-02` | 3/3 | 3/3 | 9144 | 9144 |
| `holdout-trig-03` | 3/3 | 3/3 | 9142 | 9142 |
| `holdout-trig-04` | 3/3 | 3/3 | 9142 | 9142 |
| `holdout-trig-05` | 3/3 | 3/3 | 9145 | 9145 |
| `holdout-trig-06` | 3/3 | 3/3 | 9148 | 9148 |
| `holdout-trig-07` | 3/3 | 3/3 | 49845 | 45233 |
| `holdout-trig-08` | 3/3 | 3/3 | 9145 | 9145 |
| `holdout-trig-09` | 3/3 | 3/3 | 42010 | 48377 |
| `holdout-trig-10` | 3/3 | 3/3 | 9140 | 9140 |
| `holdout-trig-11` | 3/3 | 3/3 | 9139 | 9139 |
| `holdout-trig-12` | 3/3 | 3/3 | 9137 | 9174 |

## 5. 改写内容与测试范围说明

- **改动内容**：精简 rust-cicd 冗余示例与重复帮助探测，锁定开始门禁确认词、参数对齐与未验证项披露，保留全部 BotGate 门禁与只读约束
- **技能文本 Diff**：见同目录 `SKILL.md.diff`。
- **逐题实际工作产物对比**：见同目录 `artifacts/<task-id>.md`（含全部试次最终回复全文、文件变动 Diff 及 `artifacts/raw/` 完整原文件）。
- **测试范围说明**：本次留出集最终验收包含 `holdout/trigger`（36 次）与 `holdout/execution`（24 次），合计 120 次配对容器试验。相差 `±1` 次试次的变化已标为采样波动范围内持平；结论仅在已测任务范围内成立，不做超出测试集的统计推断。

## 6. 版本与环境清单

- 技能包：`rustbot`，上游基准提交：`84078944`（原版文本 SHA-256：`7fabb1cb1d2190b5...`）
- 冻结版本快照：`G:\lee_space\code\skill-rsi-experiments\workspaces\rustbot\releases\rust-cicd\v1`（文本 SHA-256：`b527f94d9309504c...`）
- 基础镜像：`pilot/rust-pilot-tools:0.4`（`sha256:dbe98192b24c...`），执行底座：`Harbor 0.25.0`（宿主：`WSL 2 (RustPilot)`）
- Agent / 模型：`opencode (preinstalled_opencode:PreinstalledOpenCode)` + `deepseek-compat/deepseek-flash`，单价口径：`configs/model-prices.json`
- 原始运行目录：`/srv/pilot/packs/rustbot/runs/rust-cicd/holdout-execution-original-v1`、`/srv/pilot/packs/rustbot/runs/rust-cicd/holdout-execution-release-v1`、`/srv/pilot/packs/rustbot/runs/rust-cicd/holdout-trigger-original-v1`、`/srv/pilot/packs/rustbot/runs/rust-cicd/holdout-trigger-release-v1`

## 7. 人工决定记录

- 决定状态：`待人工确认`（可选：采用 / 退回 / 补测）
- 审阅意见：
