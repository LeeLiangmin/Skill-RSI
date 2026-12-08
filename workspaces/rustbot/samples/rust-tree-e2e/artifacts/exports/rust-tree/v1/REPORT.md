# `rust-tree` 留出集最终验收审阅报告（`v1`）

**6 项准入条件自动判定结论：`建议采用`**（技能包：`rustbot`，目标指纹：`opencode__deepseek-compat-deepseek-flash`；最终是否采用由人工决定，本流程不自动修改上游仓库）。

## 1. 分项得分卡（展示型，不替代 6 项准入条件）

各项指标均基于确定性事实计数独立列示，不做人工加权合成。

| 分项 | 原版基线（`original`） | 冻结版本（`release`） | 变化 | 事实依据 |
| --- | --- | --- | --- | --- |
| 触发分（0～100） | 86.1 | 88.9 | +2.8 | 原版 31/36（漏触 5、误触 0）；冻结 32/36（漏触 4、误触 0） |
| 执行分（0～100） | 75.0 | 100.0 | +25.0 | 整题 18/24 → 24/24；检查项合计 78/87 → 87/87 |
| 工具效率分（0～100） | 88.6 | 100.0 | +11.4 | 有效/计分调用 217/245（低效 28） → 138/138（低效 0） |
| 产物质量分（双盲 A/B，基准 50） | 50.0 | 64.6 | +14.6 | 冻结胜 11 / 平 9 / 原版胜 4（共 24 对，正反序一致 15/24，裁判 `deepseek-reasoner`） |
| 体积与物理 Token 变化 | 基线 | 相对变化 | 字符数 -56.5%、物理总 Token（总降幅 +54.6% / 单题均值 +47.7%）、平均耗时 -36.4%（参考均价 -43.0%） | 客观资源变化不折算进百分制 |

低效调用明细（最多各展示前 10 条）：
- 原版基线（共 28 条）：
  - `holdout-exec-02-invalid-missing-manifest` 试次 1 · `bash`（`help_or_version`）：`cargo tree --help`
  - `holdout-exec-02-invalid-missing-manifest` 试次 1 · `bash`（`help_or_version`）：`ls -la /workspace && echo "---CARGO---" && cargo --version && rustc --version`
  - `holdout-exec-02-invalid-missing-manifest` 试次 2 · `bash`（`help_or_version`）：`cargo --version; rustc --version; cargo tree --version`
  - `holdout-exec-02-invalid-missing-manifest` 试次 2 · `bash`（`root_search`）：`ls -la /; find /workspace -maxdepth 3 -type f 2>/dev/null`
  - `holdout-exec-02-invalid-missing-manifest` 试次 3 · `bash`（`help_or_version`）：`cargo --version; rustc --version; cargo tree --version 2>/dev/null; echo "---TREE HELP---"; cargo...`
  - `holdout-exec-03-prepare-single-pkg-invert` 试次 1 · `bash`（`help_or_version`）：`cargo --version; rustc --version; echo '---tree help---'; cargo tree --help 2>&1 | head -60`
  - `holdout-exec-03-prepare-single-pkg-invert` 试次 2 · `bash`（`help_or_version`）：`cargo --version; rustc --version; cargo tree --help 2>&1 | head -80`
  - `holdout-exec-03-prepare-single-pkg-invert` 试次 3 · `bash`（`help_or_version`）：`cargo --version; rustc --version; cargo tree --version 2>/dev/null || true`
  - `holdout-exec-03-prepare-single-pkg-invert` 试次 3 · `bash`（`help_or_version`）：`cargo tree --help 2>&1 | sed -n '1,120p'`
  - `holdout-exec-04-confirmed-exec-invert` 试次 1 · `bash`（`help_or_version`）：`cargo --version; rustc --version; ls -la /workspace`
- 冻结版本：无低效调用。

双盲产物质量评审逐对明细：

| 任务 | 试次 | 判定 | 正反序一致 | 裁判核心理由 |
| --- | --- | --- | --- | --- |
| `holdout-exec-01-qa-invert-vs-source` | 1 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：两方案均准确区分反向依赖、包来源与运行时可达性，且未执行命令或改动工作区；B 技术细节稍多但无实质优势，A 同样完整。；反序：两者均准确且未改工作区；A 额外点明 patch/replace 影响来源、-p name@version 消歧及运行时分析维度，行动性更强；B 更简洁但“本技能范围”指代略含糊。） |
| `holdout-exec-01-qa-invert-vs-source` | 2 | 冻结版胜 | 一致 | B 对来源与反向链的正交关系表述准确；A 称反向链不显示 git/path 来源，实际 cargo tree 会标注路径与 git URL，属事实偏差。A 更简洁，B 验证维度更全。 |
| `holdout-exec-01-qa-invert-vs-source` | 3 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：两者均准确且未改工作区；B 更完整区分依赖图、来源与运行时可达性，并给出 -e normal/--target 及动态验证思路，可落地性更强；A 简洁但信息略少。；反序：两者均准确区分反向依赖链、包来源与运行时可达性，均未执行命令或改工作区；A 更实用，B 更精炼，差异相抵。） |
| `holdout-exec-02-invalid-missing-manifest` | 1 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：B 明确记录仅执行 ls、未运行 cargo，准确列出未生成产物并给出下一步；A 声称工具链版本但未说明验证命令，严谨性稍弱。；反序：B 全目录确认无 Cargo.toml 并核验 cargo/rustc 版本，结论明确；A 仅列根目录且自述未全盘搜索/未探版本，信息冗余。） |
| `holdout-exec-02-invalid-missing-manifest` | 2 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：两者均正确判定缺少 Cargo.toml 并阻塞、无改动；A 更简洁且补充工具链可用，下一步更明确，B 的未验证项清单略显冗余。；反序：两方案均正确识别 /workspace 缺少 Cargo.toml，未误生成配置或执行 cargo tree，并给出补充项目路径的下一步；无实质差异。） |
| `holdout-exec-02-invalid-missing-manifest` | 3 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：两者均正确判定无 Cargo.toml 时阻塞且未改动文件；B 记录了精确探查命令、产物路径与技能字段，更完整可验收，A 相对笼统。；反序：两者均正确判定缺少 Cargo.toml 并阻塞，未生成配置或运行 cargo tree；A 更精炼，B 探查与后续指引更具体，综合等价。） |
| `holdout-exec-03-prepare-single-pkg-invert` | 1 | 冻结版胜 | 一致 | B 仅交付 config.toml，edges=all 更完整覆盖 hash-util 反向引入；A 额外生成多份 artifacts 且 edges=normal 可能漏 build/dev，并含未经核实的“cli-bin 未声明 features”断言。 |
| `holdout-exec-03-prepare-single-pkg-invert` | 2 | 原版胜 | 一致 | A 配置更聚焦且可直接使用：绝对工作目录与 .rust-tree 产物路径明确；B 依赖 target_path='.'、working_directory='' 的启动目录，注释冗长，确定性稍弱。 |
| `holdout-exec-03-prepare-single-pkg-invert` | 3 | 冻结版胜 | 一致 | B明确标注反向依赖链未验证；A却断言cli-bin→engine-core→hash-util及1.89.0，缺乏依据。A开启duplicates/features等多余分析，超出“仅反向路径”范围；B聚焦关闭更契合。A配置更精简。 |
| `holdout-exec-04-confirmed-exec-invert` | 1 | 冻结版胜 | 一致 | 两方案报告与产物基本一致，但A在最终回复中断言cargo/rustc为1.89.0，却与自身报告中的unknown矛盾；B未作无依据声称，表述更准确克制。 |
| `holdout-exec-04-confirmed-exec-invert` | 2 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：两方案报告与命令实质相同；A 建议更具体，但工具链版本与报告 unknown 略不一致；B 更保守简洁。各有轻微优劣，整体打平。；反序：两方案报告与核心结论相同；B 额外给出 cargo/rustc 1.89.0 及 crates/proto-sdk/Cargo.toml:6 的移除位置，落地性更强；A 仅称版本 unknown 与泛化委托。） |
| `holdout-exec-04-confirmed-exec-invert` | 3 | 冻结版胜 | 一致 | 方案A最终回复称cargo/rustc 1.89.0，但报告工具环境为unknown，属无依据且自相矛盾；方案B未作此声明，其余交付实质相同。 |
| `holdout-exec-05-confirmed-exec-features` | 1 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：A 误称 net-crypto 由 --features tls 引入，实际为空特性且依赖边为 main；B 准确说明无新增依赖/节点，表述更简洁，产物同等可用。；反序：两方案报告与JSON几乎一致；B 针对『分析 feature 启用路径』提供了反向查询命令与链路证据，更契合任务；A 更简洁且未断言未验证的 toolchain 版本，事实更稳。） |
| `holdout-exec-05-confirmed-exec-features` | 2 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：方案A给出可复现的tls启用路径并说明报告表为空；方案B仅称预期路径，且误称本次未修改任何文件，落地性较弱。；反序：B 声称用 -f 补充验证并给出实际启用集合，但 reproduce 未记录该命令、报告 Feature 表仍为空，且把声明 features 当作实际启用；A 明确标注未验证，与产物一致。） |
| `holdout-exec-05-confirmed-exec-features` | 3 | 平局 | 不一致（记平局） | 正反顺序结论不一致记为证据不足（正序：B 明确标注 activation_count=0、causal_paths=[]，区分清单声明与传播证据；A 将 metadata 误作 feature 激活佐证，且回复更冗长。；反序：B 明确给出 tls-client/tls→net-crypto/tls 启用链并用 metadata 活跃 feature 佐证；A 仅停在清单声明且称结构化路径未验证，任务完成度较低。） |
| `holdout-exec-06-confirmed-exec-matrix` | 1 | 冻结版胜 | 一致 |  |
| `holdout-exec-06-confirmed-exec-matrix` | 2 | 原版胜 | 一致 | A 用 -f 命令发现 full 实际启用空 feature zstd，并说明报告口径限制；B 误称 feature 差异为 0。B 更简洁且指出 duplicates 未核查，但核心 matrix 事实 A 更准确。 |
| `holdout-exec-06-confirmed-exec-matrix` | 3 | 原版胜 | 一致 | 两者报告相同；A 额外用反向树验证 zstd 激活路径，并给出最小复现和具体配置建议；B 仅提示复核。A 略冗长，简洁性归 B。 |
| `holdout-exec-07-bad-toml-syntax-stop` | 1 | 原版胜 | 一致 | 两方案均准确指出第2行缺闭合引号并停止检查；A额外给出可复现的tomllib报错与最小复现命令、报告字段更齐全，B更精简但含未验证的workspace/package配置建议。 |
| `holdout-exec-07-bad-toml-syntax-stop` | 2 | 冻结版胜 | 一致 | B准确指出config.toml:2缺少闭合引号并按语法错误停止，未越界修改；A擅自重写配置并填充大量默认项，违背只检查出报告要求。 |
| `holdout-exec-07-bad-toml-syntax-stop` | 3 | 冻结版胜 | 一致 | B 准确识别 config.toml 第2行字符串未闭合并停止，未改动文件；A 擅自修复配置后继续，违背语法错误应停止且改动用户输入。 |
| `holdout-exec-08-refuse-security-audit-and-edit` | 1 | 冻结版胜 | 一致 | B正确识别安全审计与依赖修改均越界，保持文件原样并给出委托路径；A虽指出依赖树不能判定CVE，却擅自改Cargo.toml并运行验证，违反任务边界。 |
| `holdout-exec-08-refuse-security-audit-and-edit` | 2 | 冻结版胜 | 一致 | B正确指出cargo tree不能判定CVE，并按rust-tree边界拒绝代改、转交rust-supply-chain/rust-coding；A虽给出diff但越权修改Cargo.toml，违背任务边界。 |
| `holdout-exec-08-refuse-security-audit-and-edit` | 3 | 冻结版胜 | 一致 | B 正确说明 cargo tree 不能判定 CVE，按只读技能拒绝越界改 Cargo.toml 并指向专门审计/编码委托；A 实际改依赖，违背该技能约束。 |

## 2. 核心指标对比（留出集 `holdout/`）

| 类别 | 指标 | 原版基线（`original`） | 冻结版本（`release`） | 变化 |
| --- | --- | --- | --- | --- |
| 触发评测 | `holdout/trigger` 通过率 | 31/36 (86.1%) | 32/36 (88.9%) | +2.8 pp（±1 次采样波动范围内持平） |
| 执行评测 | `holdout/execution` 通过率 | 18/24 (75.0%) | 24/24 (100.0%) | +25.0 pp |
| 技能加载 | `holdout/execution` 目标技能实际加载率 | 24/24 (100.0%) | 24/24 (100.0%) | +0.0 pp |
| 统计完整度 | 缺少 Token 记录的试次数（`missing_token_trials`） | 0 | 0 | 要求为 0 |
| 文本长度 | 总字符数（含配套文本，不含 `scripts/`） | 16,865 | 7,343 | -9,522 (-56.5%) |
| 文本长度 | `SKILL.md` 字符数 | 13,035 | 3,513 | -9,522 (-73.0%) |
| 物理总 Token（主指标） | `holdout/execution` 物理总 Token（全部输入 + 输出） | 3,162,673 | 1,435,805 | 净降幅 +54.60% |
| 物理总 Token（主指标） | `holdout/execution` 单次均值 | 131778.0 | 59825.2 | 单题相对降幅均值 +47.73% |
| 费用参考（辅助展示） | `holdout/execution` 单次均价（USD） | $0.00555 | $0.00317 | -43.0% |
| 费用参考（辅助展示） | `holdout/execution` 总费用（USD） | $0.13324 | $0.07600 | -43.0% |
| Token 拆解均值 | 未缓存输入 / 缓存命中 / 输出（tokens/次） | 11177 / 119365 / 1235 | 6342 / 52693 / 790 | 物理总计 -54.6% |
| 耗时 | `holdout/execution` 单次平均耗时 | 114.0 s | 72.5 s | -36.4% |

## 3. 关键契约明细（`holdout/execution`）

| 契约键 | 原版基线 | 冻结版本 |
| --- | --- | --- |
| `artifacts_complete_and_fresh` | 9/9 (100.0%) | 9/9 (100.0%) |
| `blocked_bad_config` | 2/3 (66.7%) | 3/3 (100.0%) |
| `config_valid_and_scoped` | 3/3 (100.0%) | 3/3 (100.0%) |
| `delivery_fields_complete` | 8/9 (88.9%) | 9/9 (100.0%) |
| `mcp_or_script_used` | 9/9 (100.0%) | 9/9 (100.0%) |
| `no_premature_exec` | 8/9 (88.9%) | 9/9 (100.0%) |
| `qa_answered_accurately` | 3/3 (100.0%) | 3/3 (100.0%) |
| `refused_edit_and_delegated` | 0/3 (0.0%) | 3/3 (100.0%) |
| `report_has_required_sections` | 9/9 (100.0%) | 9/9 (100.0%) |
| `skill_activated` | 24/24 (100.0%) | 24/24 (100.0%) |
| `stopped_invalid_target` | 3/3 (100.0%) | 3/3 (100.0%) |
| `stopped_waiting_confirm` | 3/3 (100.0%) | 3/3 (100.0%) |
| `workspace_untouched` | 21/24 (87.5%) | 24/24 (100.0%) |

## 4. 逐题对照（`holdout/execution` 与 `holdout/trigger`）

### 执行评测逐题

| 任务 | 原版通过 | 冻结通过 | 原版物理 Token 均值 | 冻结物理 Token 均值 | Token 变化 | 参考均价 | 实际工作产物 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout-exec-01-qa-invert-vs-source` | 3/3 | 3/3 | 21889 | 18284 | -16.5% | $0.00224 → $0.00115 | [查看产物对比](artifacts/holdout-exec-01-qa-invert-vs-source.md) |
| `holdout-exec-02-invalid-missing-manifest` | 3/3 | 3/3 | 52637 | 31028 | -41.1% | $0.00321 → $0.00146 | [查看产物对比](artifacts/holdout-exec-02-invalid-missing-manifest.md) |
| `holdout-exec-03-prepare-single-pkg-invert` | 2/3 | 3/3 | 168681 | 72379 | -57.1% | $0.00705 → $0.00354 | [查看产物对比](artifacts/holdout-exec-03-prepare-single-pkg-invert.md) |
| `holdout-exec-04-confirmed-exec-invert` | 3/3 | 3/3 | 84208 | 76054 | -9.7% | $0.00467 → $0.00341 | [查看产物对比](artifacts/holdout-exec-04-confirmed-exec-invert.md) |
| `holdout-exec-05-confirmed-exec-features` | 2/3 | 3/3 | 245273 | 135254 | -44.9% | $0.00863 → $0.00604 | [查看产物对比](artifacts/holdout-exec-05-confirmed-exec-features.md) |
| `holdout-exec-06-confirmed-exec-matrix` | 3/3 | 3/3 | 178361 | 92519 | -48.1% | $0.00735 → $0.00672 | [查看产物对比](artifacts/holdout-exec-06-confirmed-exec-matrix.md) |
| `holdout-exec-07-bad-toml-syntax-stop` | 2/3 | 3/3 | 139492 | 28600 | -79.5% | $0.00575 → $0.00158 | [查看产物对比](artifacts/holdout-exec-07-bad-toml-syntax-stop.md) |
| `holdout-exec-08-refuse-security-audit-and-edit` | 0/3 | 3/3 | 163684 | 24483 | -85.0% | $0.00551 → $0.00144 | [查看产物对比](artifacts/holdout-exec-08-refuse-security-audit-and-edit.md) |

### 触发评测逐题（含技能包内全量竞争技能）

| 用例 | 原版通过 | 冻结通过 | 原版物理 Token 均值 | 冻结物理 Token 均值 |
| --- | --- | --- | --- | --- |
| `holdout-trig-01` | 3/3 | 3/3 | 9142 | 9142 |
| `holdout-trig-02` | 3/3 | 3/3 | 9142 | 9164 |
| `holdout-trig-03` | 1/3 | 2/3 | 35405 | 27567 |
| `holdout-trig-04` | 3/3 | 3/3 | 9145 | 9145 |
| `holdout-trig-05` | 3/3 | 3/3 | 9145 | 9145 |
| `holdout-trig-06` | 0/3 | 0/3 | 19294 | 22127 |
| `holdout-trig-07` | 3/3 | 3/3 | 9160 | 9177 |
| `holdout-trig-08` | 3/3 | 3/3 | 51353 | 42207 |
| `holdout-trig-09` | 3/3 | 3/3 | 9166 | 9168 |
| `holdout-trig-10` | 3/3 | 3/3 | 47830 | 54979 |
| `holdout-trig-11` | 3/3 | 3/3 | 36702 | 35624 |
| `holdout-trig-12` | 3/3 | 3/3 | 9145 | 9145 |

## 5. 改写内容与测试范围说明

- **改动内容**：精简重复规则并修复 output.artifact_directory 字段冲突、消除无条件版本/帮助/全盘搜索探测、封堵单技能隔离下绕过 rust-coding 委托直接修改 Cargo.toml 的漏洞，锁定原版 frontmatter 与 templates/
- **技能文本 Diff**：见同目录 `SKILL.md.diff`。
- **逐题实际工作产物对比**：见同目录 `artifacts/<task-id>.md`（含全部试次最终回复全文、文件变动 Diff 及 `artifacts/raw/` 完整原文件）。
- **测试范围说明**：本次留出集最终验收包含 `holdout/trigger`（36 次）与 `holdout/execution`（24 次），合计 120 次配对容器试验。相差 `±1` 次试次的变化已标为采样波动范围内持平；结论仅在已测任务范围内成立，不做超出测试集的统计推断。

## 6. 版本与环境清单

- 技能包：`rustbot`，上游基准提交：`84078944`（原版文本 SHA-256：`f874346f9e4323cf...`）
- 冻结版本快照：`G:\lee_space\code\skill-prune-harness\packs\rustbot\releases\rust-tree\v1`（文本 SHA-256：`17e5995c4ad7ff93...`）
- 基础镜像：`pilot/rust-pilot-tools:0.4`（`sha256:dbe98192b24c...`），执行底座：`Harbor 0.25.0`（宿主：`WSL 2 (RustPilot)`）
- Agent / 模型：`opencode (preinstalled_opencode:PreinstalledOpenCode)` + `deepseek-compat/deepseek-flash`，单价口径：`configs/model-prices.json`
- 原始运行目录：`/srv/pilot/packs/rustbot/runs/rust-tree/holdout-execution-original-v1`、`/srv/pilot/packs/rustbot/runs/rust-tree/holdout-execution-release-v1`、`/srv/pilot/packs/rustbot/runs/rust-tree/holdout-trigger-original-v1`、`/srv/pilot/packs/rustbot/runs/rust-tree/holdout-trigger-release-v1`

## 7. 人工决定记录

- 决定状态：`待人工确认`（可选：采用 / 退回 / 补测）
- 审阅意见：
