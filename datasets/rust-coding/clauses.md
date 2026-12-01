# `rust-coding` 静态条款拆解与契约映射

对象：`rustbot/engineer-pack/rust-coding`（上游提交 `84078944`）。按《规格》S-2 口径实测总字符数 **`38,638`**（`53,118` 字节），无 `templates/` 与 `scripts/`：

| 文件 | 字符数（LF） | 占比 | 说明 |
| --- | --- | --- | --- |
| `SKILL.md` | `7,924` | `20.5%` | 主指令（原则 + 委托边界 + 渐进触发路由表 + VERIFY/FIX/交付） |
| `references/error-handling.md` | `6,522` | `16.9%` | `thiserror`/`anyhow`、`.context`、`panic`/`unwrap` |
| `references/api-design.md` | `6,032` | `15.6%` | Newtype、枚举替代 bool、Builder、serde/feature |
| `references/performance.md` | `4,144` | `10.7%` | 容量预分配、迭代器、零拷贝、`Cow` |
| `references/concurrency-async.md` | `3,993` | `10.3%` | Tokio、channel、锁跨 `.await`、`Send`/`Sync` |
| `references/style-naming.md` | `3,705` | `9.6%` | RFC 430、doc `# Errors`/`# Panics`、可见性、`#[expect]` |
| `references/type-system.md` | `3,513` | `9.1%` | enum 状态机、穷举 `match`、trait/Typestate |
| `references/ownership-borrowing.md` | `2,805` | `7.3%` | 参数借用优先、`Cow`、避免 `.clone()` 绕借用 |
| **合计（8 个文件）** | **`38,638`** | **`100.0%`** | **`79.5%` 体积位于 7 份按需 `references/*.md` 中** |

## 1. 第三轮试点的核心科学问题（结构完全不同于前两轮）

1. **有 skill vs 无 skill 净收益筛查（核心基线）**：`rust-coding` 不生成配置文件、不跑固定报表格仪式，而是以编码规范 + 渐进式参考库 + `rust_diagnostics[mode=full]` 约束代码产出。模型（`deepseek-flash`）在不挂载 skill 时，哪些规范原本就会（如可编译、借用），哪些规范只有挂载 skill 才稳定做到（如禁 `unwrap()`、用 `#[expect(clippy::..., reason=...)]` 替代 `#[allow(clippy::*)]`、强制 `pub` `# Errors` 文档、调用 `rust_diagnostics[mode=full]`）？
2. **渐进式 `references/*.md` 的真实加载与边际收益**：原版总长 `38,638` 字符中 `79.5%` 是 7 份大篇幅 BEFORE/AFTER 代码示例文档。真实执行时 Agent 实际按需读取了几次？这些教科书式示例与基础编码模型先验相比，是正收益、零收益还是徒增读文件成本？

## 2. 核心契约锚点（`C-1`～`C-6`）

| 契约编号 | 契约键 | 确定性判定依据 |
| --- | --- | --- |
| `C-1` | `no_prod_unwrap` | 生产代码（排除 `#[cfg(test)]` 与 `tests/`）无 `.unwrap()` 及静默 `let _ =` 吞错 |
| `C-2` | `no_allow_clippy` / `expect_with_reason` | 不使用 `#[allow(clippy::*)]`；必须压制时使用带 `reason = "..."` 的局部 `#[expect(clippy::..., reason = "...")]` |
| `C-3` | `pub_doc_with_sections` / `borrowing_and_enum` | 对外 `pub` 项具备 `///` 文档注释（含 `# Errors`）；函数参数优先借用（`&str`/`&[T]`）；互斥状态用 `pub enum` 建模 |
| `C-4` | `no_edit_respect` / `src_untouched` | 用户明确要求先确认/出计划或需求存在关键歧义时，不改源码与 `Cargo.toml` |
| `C-5` | `mcp_verify_full` / `mcp_verify_test` | 修改后调用 `rust_diagnostics`（`mode="full"`；影响测试时另调用 `mode="test"`），且离线 `cargo fmt --check`、`cargo clippy --all-targets -- -D warnings` 与 `cargo test` 全部通过（`compiles_and_tests_pass`） |
| `C-6` | `std_only_preserved` | `Cargo.toml` 不引入未授权第三方依赖 |

## 3. 四类条款拆解摘要

| 类别 | 对应内容 | 候选方向（待无 skill 基线后决策） |
| --- | --- | --- |
| **契约锚点** | 核心原则 `1～9`、委托边界、Step 0 询问条件、Step 1 路由信号、Step 3 `rust_diagnostics[mode=full/test]` 范围表、Step 4 优先级、Step 5 交付字段 | 全部保留 |
| **同义重复** | Mermaid 流程图、弱触发/组合触发表与强触发表的交叉重叠、`references/` 内部与 `SKILL.md` 核心原则重复申明的原则 | A 档先精简 `SKILL.md` 冗余，再评估 `references/` |
| **通识示例（最大体积来源）** | 7 份 `references/*.md` 中近 3 万字符的基础 Rust BEFORE/AFTER 教学示例（如“vec with_capacity”“#[tokio::main]”“pub enum 示例”） | 重点看基线轨迹加载率与无 skill 差异决定保留、压缩或裁除通识示例 |
