# `rust-test` 候选快照说明

基线原版：`rustbot/engineer-pack/rust-test`（提交 `84078944`，总计 `14,396` 字符，其中 `SKILL.md` `10,518` 字符）。所有候选均原样保留 `templates/config.toml`、`templates/report.md` 与只读 `scripts/`。

## 候选清单

1. **`cand-a1`（A 档：等价去重与结构紧缩包）**
   - 依据：`datasets/rust-test/clauses.md` 静态拆解；不改变任何行为规则与操作锚点。
   - 改动：合并“能力边界”“核心原则”“重要限制”“常见错误”四处重复约束为单一《核心规则》；移除重复的 Mermaid 图；合并 Step 0 与答疑模式、Step 1 与 Step 3 重复字段；删去 Step 6 中脚本内部实现清单。
   - 预期保留：全部 7 条核心契约（`C-1`～`C-7`）与完整 TOML→MCP 字段映射表。

2. **`cand-b1`（B 档假设 1：按需读取测试帮助）**
   - 依据：`baseline-dev-v1` 轨迹实测 12/12 次多步尝试均执行 `cargo test -h`，11/12 次编译临时 `rustc --test` 读取 libtest `--help`。
   - 改动（相对 `cand-a1` 仅改 Step 2）：保留 `cargo/rustc --version`、缺工具即停和项目配置检查；将 `cargo test -h` 与临时 `rustc --test --help` 改为仅在构造未知复杂参数或用户询问帮助时按需读取。
   - 预期影响：减少工具轮次、未缓存输入和平均费用，契约与通过率不降。

3. **`cand-b2`（B 档假设 2：MCP 已生成报告时不重复调脚本）**
   - 依据：`baseline-dev-v1` 轨迹实测 4/12 次多步尝试在 MCP 已产出报告后又通过 bash 重复调用 `scripts/generate-report.py`。
   - 改动（相对 `cand-a1` 仅改核心规则第 4 条与 Step 5）：明确 MCP 传入 `configPath` / `reportPath` 已生成完整产物时直接核验汇报，仅产物缺失或需重算时显式调脚本。
   - 快筛实测：`cand-b2-screen-v1` 4/4（100%），`bash generate-report.py` 降至 `0/4`，多步均价 `$0.00752`（较原版 `-14.4%`）。

4. **`cand-ab`（A+B 合并候选：`cand-a1` + `cand-b1` + `cand-b2`）**
   - 依据：`cand-a1` 完整开发集 18/18 通过（`建议采用`，均价 `-7.4%`），`cand-b1`（`4/4`，`cargo_h=0/4`、`rustc_h=0/4`，多步均价 `-22.2%`）与 `cand-b2`（`4/4`，`bash_genrep=0/4`，多步均价 `-14.4%`）均通过快筛且收益明确。
   - 改动：合并 `cand-a1` 的等价去重、`cand-b1` 的按需读取帮助、`cand-b2` 的 MCP 已产报告免重复调脚本；`templates/` 与 `scripts/` 仍保持原版不变。
   - 开发集实测：`cand-ab-dev-v1` 18/18（100%），7 条契约全部 100%，全集均价 `$0.00498`（较原版 `-22.8%`），多步均价 `$0.00636`（`-27.6%`），`cargo_h=0/12`、`rustc_h=0/12`、`genrep=0/12`，Cortex 门控结论 **`建议采用`**；`cand-ab-dev-trig-v2`（19 个兄弟 skill 竞争）9/9（100%，漏触发 0、误触发 0）。

5. **`v1-frozen`（冻结待验收快照）**
   - 复制自 `cand-ab`（总长 `9,620` 字符，`-33.18%`；`SKILL.md` `5,742` 字符，`-45.4%`），冻结用于 `val/trigger`（10×3×2=60 次）与 `val/workflow`（8×3×2=48 次）独立配对验收。
