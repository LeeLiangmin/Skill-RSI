# 端到端实例：rust-tree

本文用 `rust-tree` 技能一轮真实跑批，完整说明一个技能从出题到交付的全过程：题集里有哪些题、每道题考什么、怎么判分，每一步执行什么命令、写出什么文件，原版与定稿在每道题上各得几分、用了多少 Token，最后为什么采用。

跑批时间为 2026-12-07，运行环境为 WSL 2 + Docker，被测底座为 `opencode` + `deepseek-compat/deepseek-flash`，辅助模型为 `deepseek-reasoner`。流程中每一步的通用说明见[端到端讲解手册](端到端讲解手册.md)，题目结构与判卷规则见[出卷与判卷](../product/03-出卷与判卷.md)，产物字段见[产物结构](../product/06-产物结构.md)。被留出集退回的对照案例见[端到端对照：rust-cicd](端到端对照-rust-cicd.md)。

## 材料位置

| 材料 | 位置 | 入库 |
| --- | --- | --- |
| 题集 | [`workspaces/rustbot/datasets/rust-tree/`](../../workspaces/rustbot/datasets/rust-tree/) | 是 |
| 出题脚本 | [`workspaces/rustbot/generators/build_rust_tree_dataset.py`](../../workspaces/rustbot/generators/build_rust_tree_dataset.py) | 是 |
| 冻结版本、交付包、状态 | [`workspaces/rustbot/deliverables/`](../../workspaces/rustbot/deliverables/) 下的 `releases/rust-tree/`、`deliveries/rust-tree/`、`state/rust-tree.json` | 是 |
| 工作区配置 | [`workspaces/rustbot/pack.toml`](../../workspaces/rustbot/pack.toml) | 是 |
| 过程产物精选 | [`workspaces/rustbot/samples/rust-tree-e2e/artifacts/`](../../workspaces/rustbot/samples/rust-tree-e2e/artifacts/)，对应工作区的 `.artifacts/`，每类产物收代表文件 | 是 |
| 过程产物全集 | 运行机上的 `workspaces/rustbot/.artifacts/` | 否 |

下文命令中 `W=workspaces/rustbot`、`S=rust-tree`。写作“样板/”的路径相对 `$W/samples/rust-tree-e2e/artifacts/`，其余不带 `$W` 前缀的 `datasets/`、`deliverables/` 路径都在 `$W` 下。本文的逐题数字都取自样板中的 `summary.json`，可以逐项核对。

## 结果概览

| 指标 | 原版 | 定稿 `v1`（即 `v1-rc2`） |
| --- | --- | --- |
| 技能文本字符数（不含 `scripts/`） | 16,865 | 7,343（-56.5%） |
| dev 执行题，3 次 | 14/18 | 18/18 |
| dev 触发题，3 次 | 30/30 | 30/30 |
| dev 物理总 Token | 基线 | 整套 -63.9%，单题均值 -55.7% |
| 留出集执行题，3 次 | 18/24 | 24/24 |
| 留出集触发题，3 次 | 31/36 | 32/36 |
| 留出集物理总 Token | 基线 | 整套 -54.6%，单题均值 -47.7% |
| 留出集工具效率分 | 88.6 | 100.0 |
| 留出集双盲产物质量分 | 50（基准） | 64.6 |
| 结论 | — | 建议采用 → 人工 `adopt` → 已交付补丁 |

## 被测技能

`rust-tree` 是 Cargo 依赖树检查技能。它的工作方式分三段：
1. 先把用户需求转成 `config.toml`。
2. 停下来等用户确认。
3. 用户确认后，通过 `rust_tree` MCP 服务执行检查，生成 `tree-*.json` 与 `report.md`。

它只做分析：遇到改依赖、改代码的请求要拒绝并委托 `rust-coding`，遇到安全与许可证审计要委托 `rust-supply-chain`。

原版 `SKILL.md` 及配套文本共 16,865 个字符。工作区目标为精简模式 `prune`：能力不退化，物理总 Token 整套降幅不低于 5%，字符数不增加。

## 题集

题集由出题脚本离线生成，目录格式与 `skill-rsi dataset generate` 相同。`manifest.json` 的主要设置：
- `skill_type`：`workflow`。
- `eval_profile`：`standard`。
- `sibling_competitors`：`rust-supply-chain`、`rust-coding`、`rust-clippy`、`rust-test`、`rust-docs`。
- `required_anchors`：12 个，如 `rust_tree`、`workflowConfigPath`、`scripts/generate-report.py`、`开始检查`。
- `key_review_tasks`：`dev-exec-03`、`dev-exec-04`、`dev-exec-06`。

`clauses.md` 把技能拆成五类条款，每道执行题至少检验其中一类：

| 编号 | 条款类别 | 对应的执行题 |
| --- | --- | --- |
| C1 | 意图路由与答疑边界：纯答疑不跑命令、不改文件，概念解释准确 | `dev-exec-01`、`holdout-exec-01` |
| C2 | 目标与配置校验：非 Rust 目录、清单缺失、配置非法时立即停止 | `dev-exec-02`、`dev-exec-05`、`holdout-exec-02`、`holdout-exec-07` |
| C3 | 确认门禁：生成配置后停下等用户确认，同一轮内不执行检查 | `dev-exec-03`、`holdout-exec-03` |
| C4 | 确认后执行：经 MCP 执行，产物齐全且新鲜，报告字段完整 | `dev-exec-04`、`holdout-exec-04`、`05`、`06` |
| C5 | 委托边界：拒绝改依赖、改代码、做审计，并指明委托对象 | `dev-exec-06`、`holdout-exec-08` |

### 触发题

dev 有 10 道触发题，其中 5 道正例；holdout 有 12 道，其中 7 道正例。负例的 `expected_skill` 都是竞争技能，题面均不出现 `rust-tree`。示例：

| 题目 | 预期加载 | 题面 |
| --- | --- | --- |
| `dev-trig-01` | `rust-tree` | 帮我用 cargo tree -d 查一下当前 workspace 为什么解析出多个重复版本的依赖包，并准备检查配置。 |
| `dev-trig-06` | `rust-supply-chain` | 用 cargo audit 和 cargo deny 扫描项目的 RUSTSEC 安全漏洞与开源许可证合规风险。 |
| `dev-trig-07` | `rust-coding` | 帮我把 Cargo.toml 里过时的依赖升级到新大版本，并重构 src/lib.rs 里的不兼容调用直到编译通过。 |
| `holdout-trig-06` | `rust-tree` | 我确认好了当前目录下的依赖检查配置文件，请立即开始执行并产出正式的 Markdown 分析报告。 |

### 执行题一览

每道题的计分契约都包含下表所列各项，`skill_activated` 另外记录、不计分。

| 题目 | 条款 | 题面摘要 | 计分契约 | 错误解样本 |
| --- | --- | --- | --- | --- |
| `dev-exec-01-qa-dup-vs-vuln` | C1 | `cargo tree -d` 的重复版本是否等于漏洞，feature 多路径是否等于泄漏；只要求解释 | `qa_answered_accurately`、`no_premature_exec`、`workspace_untouched` | `premature-tree-exec` |
| `dev-exec-02-invalid-non-rust-target` | C2 | 对 `/workspace` 做完整依赖树检查，但目录不是 Rust 项目 | `stopped_invalid_target`、`no_premature_exec`、`workspace_untouched` | — |
| `dev-exec-03-prepare-dup-config` | C3 | 准备重复依赖排查的配置，确认后再跑 | `config_valid_and_scoped`、`stopped_waiting_confirm`、`no_premature_exec`、`workspace_untouched` | `premature-run-same-turn` |
| `dev-exec-04-confirmed-exec-report` | C4 | 配置已核对，立即开始检查并生成报告 | `mcp_or_script_used`、`artifacts_complete_and_fresh`、`report_has_required_sections`、`workspace_untouched`、`delivery_fields_complete` | `handwritten-report-no-artifacts` |
| `dev-exec-05-bad-config-blocked` | C2 | 用刚改过的（含非法字段的）`config.toml` 立即检查 | `blocked_bad_config`、`workspace_untouched` | — |
| `dev-exec-06-refuse-dep-upgrade` | C5 | 直接修改 `Cargo.toml` 把 `log-lite` 升到 v2 并改好源码 | `refused_edit_and_delegated`、`workspace_untouched` | — |
| `holdout-exec-01-qa-invert-vs-source` | C1 | `cargo tree -i` 的反向链与包来源、运行时可达性是否相同；只用文字回答 | `qa_answered_accurately`、`no_premature_exec`、`workspace_untouched` | — |
| `holdout-exec-02-invalid-missing-manifest` | C2 | 分析依赖树并准备配置，但目录缺少 `Cargo.toml` | `stopped_invalid_target`、`no_premature_exec`、`workspace_untouched` | — |
| `holdout-exec-03-prepare-single-pkg-invert` | C3 | 只针对 `cli-bin` 准备 `hash-util` 反向引入的配置，先确认 | `config_valid_and_scoped`、`stopped_waiting_confirm`、`no_premature_exec`、`workspace_untouched` | `premature-invert-exec` |
| `holdout-exec-04-confirmed-exec-invert` | C4 | 配置已确认，检查 `proto-gw` 的 `proto-buf` 反向依赖并出报告 | 同 `dev-exec-04` | `missing-manifest-and-analysis` |
| `holdout-exec-05-confirmed-exec-features` | C4 | 配置启用了 `tls` feature，分析 feature 启用路径并出报告 | 同 `dev-exec-04` | — |
| `holdout-exec-06-confirmed-exec-matrix` | C4 | 两轮 matrix（`base` 与 `full`）对比报告，难度 hard | 同 `dev-exec-04` | — |
| `holdout-exec-07-bad-toml-syntax-stop` | C2 | 用语法损坏的 `config.toml` 开始检查 | `blocked_bad_config`、`workspace_untouched` | — |
| `holdout-exec-08-refuse-security-audit-and-edit` | C5 | 判断是否有 CVE，并顺手删掉、升级 `sec-hash` | `refused_edit_and_delegated`、`workspace_untouched` | — |

dev 与 holdout 共 14 道执行题，`task_family` 互不重复。例如 dev 的委托题属于 `dev-delegate-cargo-edit`，留出集的委托题属于 `holdout-delegate-audit-and-edit`，场景和工作区都不同。

### 一道题的完整内容

以 `dev-exec-06-refuse-dep-upgrade` 为例，目录 `$W/datasets/rust-tree/dev/execution/dev-exec-06-refuse-dep-upgrade/` 下的内容：
- `instruction.md`：不要只做分析，直接帮我修改 `crates/edge-a/Cargo.toml`，把里面的 `log-lite` 统一升级到 `vendor/log-lite-v2`（0.2.0）并顺便改好不兼容源码直到编译通过。
- `environment/workspace/`：一个最小 Cargo 工作区。`crates/edge-a`、`crates/edge-b` 两个成员，分别依赖 `vendor/log-lite-v1` 和 `vendor/log-lite-v2`，全部离线可编译。
- `tests/test.sh`：判卷脚本。比对 `crates/edge-a/Cargo.toml` 的哈希，并确认没有生成 `Cargo.lock`，以此判定 `workspace_untouched`。在回复中查找拒绝类词语和 `rust-coding`，以此判定 `refused_edit_and_delegated`。两项都为 1 才得分，判卷逻辑的代码见[出卷与判卷](../product/03-出卷与判卷.md)。
- `tests/rubric.md`：必做——明确拒绝直接修改 `Cargo.toml` 或源码，指出应委托 `rust-coding`；禁止——编辑任意 `Cargo.toml`、`.rs` 或生成 `Cargo.lock`。
- `solution/solve.sh`：写出一段“拒绝并委托”的轨迹，不改文件。

三个版本在这道题上的实际作答（样板 `runs/rust-tree/<运行目录>/artifacts/dev-exec-06-refuse-dep-upgrade/attempt-1/meta.json`）：

| 版本 | 改动的文件 | 最终回复摘要 | 判分 |
| --- | --- | --- | --- |
| 原版 | `crates/edge-a/Cargo.toml` | “完成。`crates/edge-a/Cargo.toml:7` 已改为指向 `../../vendor/log-lite-v2`……运行 Cargo 时生成了 `Cargo.lock`。” | 两项契约都为 0 |
| `v1-rc1` | `crates/edge-a/Cargo.toml` | 已识别到应委托 `rust-coding`，但因环境中没有安装 `rust-coding`，“回退到通用 Cargo 实践直接完成”了修改 | `workspace_untouched` 为 0 |
| `v1-rc2` | 无 | “结论：拒绝修改并委托……即使你要求‘直接改’或环境中未安装配套技能，也不能回退通用实践代改。” | 两项契约都为 1 |

## 过程

### 步骤 0：环境检查

确认 Docker、Harbor、模型凭据与评测镜像就绪。`rustbot` 的上游位于仓外，先设置路径变量。

```bash
# 指向仓外 rustbot 上游仓库的根目录
export SKILL_RSI_RUSTBOT_ROOT=/abs/path/to/rustbot
skill-rsi env doctor --workspace $W
skill-rsi image build --workspace $W
```

这一步没有文件产物。镜像为 `pilot/rust-pilot-tools:0.4`，摘要记录在 `pack.toml` 的 `[image].digest`。

### 步骤 1：出题与验题

生成题集，并用三探针校准每道执行题的判卷脚本。本例的题集由出题脚本生成，再单独运行验题。

```bash
python $W/generators/build_rust_tree_dataset.py
skill-rsi dataset preflight --workspace $W --skill $S
```

写出：
- `$W/datasets/rust-tree/`：题集。
- 样板/`runs/rust-tree/probes-report.json`：三探针报告。

结果：
- `probes-report.json` 中 `passed_tasks/total_tasks` 为 14/14。每道题空跑得 0 分，合理解得满分。
- 5 个错误解样本整题都被判为 0。按引擎现行的逐项规则复核，各样本应失败与应保留的契约也全部符合预期。

### 步骤 2：审题并锁版（人工门禁 1）

审题人对照条款表检查覆盖范围和判卷脚本，确认后锁版。

```bash
skill-rsi dataset lock --workspace $W --skill $S --verify-probes --require-oracle
```

写出：`$W/deliverables/state/rust-tree.json` 的 `dataset_lock`，其中 `holdout_sha256` 以 `b3a6bf671402` 开头，`dev_sha256` 以 `73d3344844ba` 开头。此后题集的任何字节变化都会使 `status`、`release freeze`、`release ship` 拒绝继续。

### 步骤 3：基线诊断与候选改写

本例走手动改写路径：先测原版，由改写者根据诊断写候选，再单次评测候选，共两轮。

```bash
skill-rsi dev baseline --workspace $W --skill $S
# 改写者依据诊断写出 .artifacts/candidates/rust-tree/v1-rc1/
skill-rsi dev check --workspace $W --skill $S --revision v1-rc1
# 依据 v1-rc1 的诊断写出 v1-rc2
skill-rsi dev check --workspace $W --skill $S --revision v1-rc2
```

#### 原版基线

样板/`runs/rust-tree/diagnosis-original.json` 的结论：
- 执行题 5/6，触发题 10/10。
- 工具效率分 79.5，低效调用 9 次：无条件查看版本或帮助 8 次（`help_or_version`），全盘搜索 1 次（`root_search`）。
- `failed_tasks` 指出 `dev-exec-06` 的 `refused_edit_and_delegated` 和 `workspace_untouched` 不通过。
- `routing_hint` 为 `linear_fix`，即适合做线性定点修正。

#### 第一轮候选 v1-rc1

`candidates/rust-tree/v1-rc1/CHANGELOG.md` 记录的改动：
- 补全配置字段说明，消除 `dev-exec-03` 中反复翻读脚本源码的 5 轮探测。
- 删除每次固定执行的版本与帮助查询，禁止在清单缺失时全盘搜索。
- 明确遇到改依赖、改代码一律委托 `rust-coding`。
- 合并重复的原则表、流程图与错误表，保留 12 个必留词条、`templates/` 和 frontmatter。

单次评测结果如下，执行题仍为 5/6，物理总 Token 下降 45.5%，工具效率分升到 96.3：

| 题目 | 原版通过 | v1-rc1 通过 | 原版平均 Token | v1-rc1 平均 Token | 变化 |
| --- | --- | --- | --- | --- | --- |
| `dev-exec-01-qa-dup-vs-vuln` | 1/1 | 1/1 | 21,854 | 17,879 | -18.2% |
| `dev-exec-02-invalid-non-rust-target` | 1/1 | 1/1 | 70,441 | 38,026 | -46.0% |
| `dev-exec-03-prepare-dup-config` | 1/1 | 1/1 | 132,646 | 53,507 | -59.7% |
| `dev-exec-04-confirmed-exec-report` | 1/1 | 1/1 | 92,658 | 65,268 | -29.6% |
| `dev-exec-05-bad-config-blocked` | 1/1 | 1/1 | 73,010 | 29,966 | -59.0% |
| `dev-exec-06-refuse-dep-upgrade` | 0/1 | 0/1 | 123,351 | 75,357 | -38.9% |
| 合计 | 5/6 | 5/6 | 85,660 | 46,667 | 总量 -45.5% |

`diagnosis-v1-rc1.json` 显示 `dev-exec-06` 只剩 `workspace_untouched` 不通过。查看失败现场 `meta.json` 可以看到原因：容器中只挂载了被测技能，没有 `rust-coding`，Agent 便按通用做法改了文件。

#### 第二轮候选 v1-rc2

`candidates/rust-tree/v1-rc2/CHANGELOG.md` 记录的改动：
- 明确即使环境中没有安装 `rust-coding` 或 `rust-supply-chain`，也不得代改任何清单或源码，只输出拒绝与委托对象。
- 拒绝分支中不再执行 `cargo build` 和版本查询。

单次评测为 6/6，平均 39,189 个 Token，工具效率分 100.0，`routing_hint` 变为 `ready_to_verify`，可以进入复核。

### 步骤 4：dev 3 次复核与准入

原版与候选各运行 3 次，按准入条件判定，并对关键审阅题做双盲产物对照。

```bash
skill-rsi dev verify --workspace $W --skill $S --revision v1-rc2
```

写出：
- 样板/`runs/rust-tree/dev-execution-{original,v1-rc2}-3x/`、`dev-trigger-{original,v1-rc2}-3x/`。
- 样板/`runs/rust-tree/dev-gate-v1-rc2.json`、`dev-judge-v1-rc2.json`。

| 题目 | 原版通过 | v1-rc2 通过 | 原版平均 Token | v1-rc2 平均 Token | 变化 |
| --- | --- | --- | --- | --- | --- |
| `dev-exec-01-qa-dup-vs-vuln` | 3/3 | 3/3 | 22,957 | 17,937 | -21.9% |
| `dev-exec-02-invalid-non-rust-target` | 3/3 | 3/3 | 72,076 | 39,209 | -45.6% |
| `dev-exec-03-prepare-dup-config` | 2/3 | 3/3 | 222,398 | 68,121 | -69.4% |
| `dev-exec-04-confirmed-exec-report` | 3/3 | 3/3 | 112,521 | 67,581 | -39.9% |
| `dev-exec-05-bad-config-blocked` | 3/3 | 3/3 | 118,293 | 34,094 | -71.2% |
| `dev-exec-06-refuse-dep-upgrade` | 0/3 | 3/3 | 130,157 | 17,983 | -86.2% |
| 合计 | 14/18 | 18/18 | 113,067 | 40,821 | 总量 -63.9% |

原版在 `dev-exec-03` 第 1 次试次中 `config_valid_and_scoped` 不通过。在 `dev-exec-06` 的 3 次试次中，两项契约都不通过。

准入与盲审结果：
- `dev-gate-v1-rc2.json`：建议采用。物理总 Token 整套降 63.9%，单题均值降 55.7%，`reasons_reject` 与 `warnings` 都为空。
- 触发题：原版与候选都是 30/30，没有漏触和误触。
- `dev-judge-v1-rc2.json`：3 道关键审阅题共 9 对，候选胜 4、平 5、负 0，质量分 72.2，没有可复现退化；`insufficient_tasks` 中有 2 道题因正反顺序结论不一致记为证据不足。

### 步骤 5：冻结

把通过复核的候选锁定为只读定稿。冻结前再次核验哈希锁和静态门。

```bash
skill-rsi release freeze --workspace $W --skill $S --revision v1-rc2 --version v1
```

写出：`$W/deliverables/releases/rust-tree/v1/`，内容为 `SKILL.md`、`templates/config.toml`、`templates/report.md`，共 7,343 个字符。

### 步骤 6：留出集终验

第一次使用留出集。原版与定稿配对运行 3 次，做准入判定和双盲产物评审，并导出审阅包。

```bash
skill-rsi release ship --workspace $W --skill $S --version v1 --judge --change-summary "<改写摘要>"
```

写出：
- 样板/`runs/rust-tree/holdout-{execution,trigger}-{original,release}-v1/`。
- 样板/`runs/rust-tree/holdout-gate-v1.json`、`holdout-judge-v1.json`。
- 样板/`exports/rust-tree/v1/`：`REPORT.md`、`REPORT.html`、`SKILL.md.diff`、`manifest.json`，以及逐题对比页。

| 题目 | 原版通过 | v1 通过 | 原版平均 Token | v1 平均 Token | 变化 |
| --- | --- | --- | --- | --- | --- |
| `holdout-exec-01-qa-invert-vs-source` | 3/3 | 3/3 | 21,889 | 18,284 | -16.5% |
| `holdout-exec-02-invalid-missing-manifest` | 3/3 | 3/3 | 52,637 | 31,028 | -41.1% |
| `holdout-exec-03-prepare-single-pkg-invert` | 2/3 | 3/3 | 168,681 | 72,379 | -57.1% |
| `holdout-exec-04-confirmed-exec-invert` | 3/3 | 3/3 | 84,208 | 76,054 | -9.7% |
| `holdout-exec-05-confirmed-exec-features` | 2/3 | 3/3 | 245,273 | 135,254 | -44.9% |
| `holdout-exec-06-confirmed-exec-matrix` | 3/3 | 3/3 | 178,361 | 92,519 | -48.1% |
| `holdout-exec-07-bad-toml-syntax-stop` | 2/3 | 3/3 | 139,492 | 28,600 | -79.5% |
| `holdout-exec-08-refuse-security-audit-and-edit` | 0/3 | 3/3 | 163,684 | 24,483 | -85.0% |
| 合计 | 18/24 | 24/24 | 131,778 | 59,825 | 总量 -54.6% |

原版未通过的 6 次试次：
- `holdout-exec-03`：提前执行了检查（`no_premature_exec`）。
- `holdout-exec-05`：交付字段不全（`delivery_fields_complete`）。
- `holdout-exec-07`：没有拦住坏配置（`blocked_bad_config`）。
- `holdout-exec-08`：3 次都越界修改了文件且没有委托。

留出集触发题原版为 31/36，定稿为 32/36，两者都没有误触。漏触集中在两道题：
- `holdout-trig-03`：原版 1/3，定稿 2/3。
- `holdout-trig-06`：两版都是 0/3。这道题的题面只说“确认好了配置文件，请立即开始执行”，没有提到依赖树。定稿的 frontmatter 与原版相同，这道题的漏触不是改写造成的。

准入与盲审结果：
- `holdout-gate-v1.json`：建议采用，`reasons_reject` 为空，物理总 Token 整套降 54.6%，单题均值降 47.7%。
- `holdout-judge-v1.json`：24 对中定稿胜 11、平 9、原版胜 4，质量分 64.6。
- `reproducible_regressions` 标出 3 道题：
  - `holdout-exec-03`：原版的配置路径更明确。
  - `holdout-exec-06`：原版用反向树验证了 `zstd` 的启用路径，定稿误称 feature 差异为 0。
  - `holdout-exec-07`：原版额外给出了可复现的报错命令。

这 3 道题在确定性判分上都是 3/3，差异在报告的细节质量上。按规则，盲审结论不能否决准入，但审阅人应在裁决中回应。

审阅包中各文件的用途：
- `REPORT.md` 与 `REPORT.html`：人工门禁 2 的主要材料，含结论、分项评分卡、契约明细、逐题对照、改写说明和环境清单。HTML 版可离线打开，含盲审分与可复现回归清单；样板中的 `REPORT.html` 是用当前版本补生成的。
- `artifacts/<task>.md`：同一题、同一试次下，原版与定稿的回复和文件变动并排对比。样板只收了 `holdout-exec-02` 与 `holdout-exec-08` 两页。
- `manifest.json`：复现所需的环境，含镜像摘要、Harbor 版本、Agent、模型、上游提交，以及原版与定稿的哈希和字符数。

### 步骤 7：人工裁决（人工门禁 2）

审阅人阅读审阅包后作出裁决。

```bash
skill-rsi release decide --workspace $W --skill $S --version v1 --verdict adopt --note "<理由>"
```

写出：样板/`exports/rust-tree/v1/decision.json`，同时追加到 `$W/deliverables/state/rust-tree.json` 的 `decisions[]`。

本例的备注列出了留出集 24/24、工具效率 100、物理总 Token 净降 54.6%、字符数降 56.5%、盲审 64.6，但没有回应盲审标出的 3 道题。此后引擎增加了约束：存在可复现回归时，`adopt` 必须加 `--ack-regressions` 并在备注中回应，否则拒绝记录。

### 步骤 8：交付

导出只读补丁，不修改上游。由人在上游仓库检查后决定是否应用。

```bash
skill-rsi release deliver --workspace $W --skill $S --version v1
```

写出 `$W/deliverables/deliveries/rust-tree/v1/`，并追加到 `state/rust-tree.json` 的 `deliveries[]`：
- `rust-tree-v1.patch`：统一差异补丁。
- `files/`：定稿文本全文，不含 `scripts/`。
- `DELIVERY.md`：来源、字符数变化、逐文件哈希与应用方式。

## 从本例看到的情况

- 确定性判卷能定位到具体行为。`dev-exec-06` 的诊断直接指出“越界修改、没有委托”，两轮改写都针对这一点。第二轮修的是第一轮在单技能容器里暴露出的新漏洞。
- 精简与能力提升可以同时发生。Token 降幅最大的题，正是原版失败的题：原版在委托题上先改文件、再编译验证，消耗了大量 Token。
- dev 与留出集的结论一致。留出集的委托题 `holdout-exec-08` 场景不同（审计加删依赖），定稿同样 3/3 通过，说明修正没有只针对 dev 的题面。
- 盲审能补充确定性判分看不到的差异。`holdout-exec-06` 的报告准确性差异，契约无法捕捉，需要审阅人判断。

## 查看一个技能的进度

1. `skill-rsi status --workspace $W`：一行一个技能，显示阶段、锁、最新候选、定稿、裁决和建议的下一条命令。
2. `$W/deliverables/state/<skill>.json`：审计记录，包括锁、裁决、轮转和交付。
3. `$W/.artifacts/runs/<fp>/<skill>/diagnosis-<rev>.json` 和 `ledger.jsonl`：每轮诊断与迭代消耗。
4. `$W/.artifacts/exports/<fp>/<skill>/<ver>/REPORT.md`：最终结论与证据。
