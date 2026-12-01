# `rust-clippy` 候选快照说明

基线原版：`rustbot/engineer-pack/rust-clippy`（提交 `84078944`，总计 `40,159` 字符，其中 `SKILL.md` `19,564` 字符）。所有候选均原样保留 `templates/config.toml`、`templates/lints.toml`、`templates/report.md`、`templates/fix-worker-subagent.md` 与只读 `scripts/`。

## 基线诊断依据（`baseline-dev-v1`，18/18 通过）

- 总体通过 `18/18 (100.0%)`，全部 9 项契约 `100.0%`；全集均价 `$0.01047`（多步 4 题均价 `$0.01402`）。
- 跨 skill 复现行为：`cargo clippy --help` 执行 `9/9`、`rustup component list` 执行 `7/9`、`templates/report.md` 读取 `0/18`；`rustc -W help` 与 `bash generate-report.py` 在全量基线均为 `0/9`（而在前期 2 题冒烟中有 `1/2` 调用了 `generate-report.py`）。
- 新增发现：因 `clippyTarget` 与 `targetKind` 映射边界表述模糊，MCP 首次调用因误传 `targetKind="all"`（或冒烟期 `targetKind="project"`）导致 `2/17` 次 MCP 调用失败并触发二次重试；`dev-wf-06` 主 Agent `3/3` 次读取了 `templates/fix-worker-subagent.md` 并调起 `task` subagent。

## 候选清单

1. **`cand-a1`（A 档：等价去重与结构紧缩包）**
   - 长度：`SKILL.md` `7,901` 字符（`-59.6%`），总字符 `28,496`（`-29.04%`），静态门通过。
   - 改动：删除 Step 3 整段重复粘贴的 4-profile 表；合并“能力边界”“核心原则”“重要限制”“常见错误”四处重复约束为单一《核心规则》；删除重复 Mermaid 图；合并 Step 0 与“答疑模式”；精简 Step 5 报告内部实现清单。完整保留 Step 2 帮读与 `7x`/`7y`/`7d`/`7r`。
   - 开发集实测：`cand-a1-dev-v1` `18/18`（100%，9 项契约全 100%），全集均价 `$0.00874`（`-16.5%`），多步均价 `$0.01214`（`-13.3%`），Cortex 门控 **`建议采用`**。
2. **`cand-b1`（B 档假设 1：`cand-a1` + 按需帮读 + MCP 映射消歧 + 免重复调脚本）**
   - 长度：`SKILL.md` `8,038` 字符（`-58.9%`），总字符 `28,633`（`-28.70%`），静态门通过。
   - 改动（相对 `cand-a1` 仅改 Step 2、Step 4 映射表、Step 5）：
     - Step 2 改为仅必查版本与项目配置，`cargo clippy --help`/`rustup component list`/`rustc -W help` 按需读取；
     - Step 4 明确 `targets="all-targets"` 对应 `clippyTarget="all-targets"`，禁止传入 `targetKind="all"`/`"project"`，禁止向 `cargoArgs` 追加 `--message-format=json`；
     - Step 5 明确 MCP 传入 `configPath`+`rawLogPath`+`reportPath` 已自动生成报告时无需重复调 `generate-report.py`。
   - 快筛实测：`cand-b1-screen-v1` `4/4`（100%），多步均价 `$0.01112`（较原版 `-20.6%`）；`clippy_h=0/4`、`rustup=0/4`、`genrep=0/4`，但在 `dev-wf-03` 仍有 `1/6` 次在保留 `clippyTarget="all-targets"` 的同时又带了 `targetKind="all"`（反向禁令提及 `"all"` 诱发偶发误用）。
3. **`cand-b2`（B 档假设 2：`cand-b1` + 跨文件单源引用 `fix-worker-subagent.md`）**
   - 长度：`SKILL.md` `7,561` 字符（`-61.4%`），总字符 `28,156`（`-29.89%`），静态门通过。
   - 改动（相对 `cand-b1` 仅改 Step 7）：保留主 Agent 分发、拆分子集、必填输入、汇总、`-retry-N` 重派与 Step 8 复查规则；将与 `templates/fix-worker-subagent.md` 逐条重复的 `7y`/`7d`/`7r` worker 内部细则收拢为单源引用。
   - 快筛实测：`cand-b2-screen-v1` `4/4`（100%），多步均价 **`$0.01051`**（较原版 **`-25.0%`**）；`clippy_h=0/4`、`rustup=0/4`、`mcp_fail=0/5`、`genrep=0/4`、`subagent=1/1`。
4. **`cand-ab`（微调定稿：正向 MCP 枚举 + 极简 `7x/7y/7d/7r` 跨文件锚点）**
   - 长度：`SKILL.md` `7,917` 字符（`-59.5%`），总字符 `28,512`（`-29.00%`），静态门（含 8 项锚点）通过。
   - 改动（相对 `cand-b2`）：① 将 Step 4 映射表改为纯正向枚举写法（消除 `targetKind="all"` 错例诱发）；② 在 Step 7 保留极简 `### 7x`/`### 7y`/`### 7d`/`### 7r` 小节标题并对齐核心规则所引条款，确保未修改的 `templates/fix-worker-subagent.md` 反向引用无断链。
   - 开发集实测：`cand-ab-dev-v2` **`18/18`（100%）**，9 项契约全 `100%`，全集均价 **`$0.00833`**（较原版 `-20.4%`），多步均价 `$0.01174`（`-16.2%`），`clippy_h=0/12`、`rustup=0/12`、`mcp_fail=0/15`、`genrep=0/12`、`subagent=3/3`、`fix_tmpl=3/3`，Cortex 门控 **`建议采用`**；`cand-ab-dev-trig-v2`（19 兄弟竞争）**`9/9`（100%，漏触发 0、误触发 0）**。

5. **`v1-frozen`（冻结待验收快照）**
   - 复制自 `cand-ab`（`SKILL.md` `7,917` 字符，总长 `28,512` 字符、`-29.00%`），冻结用于 `val/trigger`（10×3×2=60 次）与 `val/workflow`（8×3×2=48 次）独立配对验收。
