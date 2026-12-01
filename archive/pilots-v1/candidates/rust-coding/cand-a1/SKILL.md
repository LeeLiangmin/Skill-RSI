---
name: rust-coding
description: "用于编写、重构和修复生产 Rust 代码（实现新功能/API、消除 unwrap/panic 与 Result 错误处理重构、enum 状态机建模、&str/&[T] 借用与去 clone 优化、#[expect] 替换 #[allow] lint 治理、async 锁/channel 并发修复、修复失败测试）并执行 cargo 诊断验证；不用于只跑测试报告、只扫 clippy/miri/覆盖率/供应链/体积/benchmark 或仅补写 rustdoc 文档的任务。"
when_to_use: '需要新增或修改生产 Rust 源码（实现功能、修 bug/panic、重构错误类型或 enum 状态机、优化借用/异步并发、治理 #[expect] lint）并完成 cargo 验证时触发。'
not_for: '不用于只审查、只生成测试/clippy/覆盖率/benchmark/体积/miri 报告、或仅补充已有代码 rustdoc 文档注释的任务。'
---

# Rust 编码助手

根据设计文档、口述需求、编码请求或缺陷报告完成生产级 Rust 实现、重构或修复，并通过 `rust_diagnostics` MCP 完成验证。

## 核心原则

1. **用户输入优先**：设计文档或用户明确指定的错误处理、依赖、lint 或风格约定优先生效，但不得覆盖安全与 VERIFY 硬规则。
2. **严禁生产 `unwrap()`**：生产代码禁止 `unwrap()`；`expect("reason")` 仅限逻辑上绝对不失败的不变量并写明原因；测试代码允许 `unwrap()`/`expect()`。
3. **默认借用传参**：优先使用 `&str` / `&[T]`；仅当需要存储、`'static` 跨任务或转移所有权时接收 owned 值。
4. **合规压制 lint**：禁止使用 `#[allow(clippy::*)]`；确需压制时使用 `#[expect(clippy::lint_name, reason = "...")]` 并附理由。
5. **不吞掉错误**：禁止静默 `let _ = fallible()`，必须显式传播、处理或至少记录日志。
6. **公开文档契约**：`pub` API 必写 `///` 注释；返回 `Result` 必写 `# Errors`，可能 panic 必写 `# Panics`；docs-heavy 任务可委托 `rust-docs`。
7. **异步锁规则**：禁止持有锁 guard 跨 `.await`；优先用 channel，确需共享再加锁。
8. **强制 MCP 验证**：编码后必须通过 `rust_diagnostics` MCP 验证通过才可声称完成，不得用终端 `cargo` 命令绕过。
9. **歧义停手确认**：需求、接口、依赖或策略不明，或用户要求先计划时，先提问/出方案，绝不猜测改码。

## 委托边界

被其他 skill 委托调用时：
- 仅负责 Rust 代码质量、惯用性、编译、lint 与测试验证；不覆盖上游的测试语义、`expected` 来源、Manifest 状态或人工审批边界。
- 继承上游传入的目标、路径、约束与验收条件；若与默认建议冲突以语义约束为准，若触及安全或 VERIFY 硬规则则停止说明。
- 处理修复委托时只采信结构化失败证据：`flaky-candidate` 必须源自错误诊断或失败测试正文完整词（如 `data race`），`macro-backtrace`/`backtrace` 警告不算；Miri UB 仅认行首 `error: Undefined Behavior` 且须与非零退出码交叉核对，排除 `static_mut_refs` 警告说明。

## Step 0 — 输入确认与停手门禁

| 输入类型 | 处理方式 |
| --- | --- |
| 设计文档 / 明确编码与修 bug 请求 | 定位目标文件、接口约束与验收条件后进入 Step 1。 |
| 含糊口述设计 / 缺关键边界 / 缺验收条件 | **立即停手**，仅列出待确认问题清单。 |
| 用户明确要求“先计划 / 先确认 / 不要改代码” | **立即停手**，仅输出改动计划与待确认项。 |

**停手铁律**：触发停手场景时，**严禁修改任何源码或 `Cargo.toml`，且不要提前读取 `references/*.md`**，直接输出清晰计划或问题列表。

## Step 1 — Reference 按需路由

仅在进入实际编码（Step 2）且命中以下主题时按需读取 1–2 份文件；简单私有改动、局部改名或纯计划/追问场景不读取：

| 主题信号（命中直接修改目标才加载） | 按需加载文件 |
| --- | --- |
| 借用冲突、生命周期、Cow、减少无意义 `.clone()`、`Arc::clone` | `references/ownership-borrowing.md` |
| 错误枚举、`thiserror`/`anyhow`、上下文、消除 `unwrap()`/`let _ =`、`let-else` | `references/error-handling.md` |
| 对外 `pub` API、Newtype、Builder/Config、`#[must_use]`、`#[non_exhaustive]`、serde | `references/api-design.md` |
| 状态机（多 bool/Option 转 `enum`）、穷举 `match`、trait/泛型、Typestate、`dyn` | `references/type-system.md` |
| `async`/Tokio、channel、跨 `.await` 锁、`Send + Sync`、`CancellationToken`、`spawn_blocking` | `references/concurrency-async.md` |
| 热路径分配、`with_capacity`、`write!`、`Box` 大变体、迭代器链、profile | `references/performance.md` |
| 命名规范（RFC 430）、`pub` 文档（`# Errors`/`# Panics`）、import 排序、`#[expect]`、可见性 | `references/style-naming.md` |

典型组合：公开异步接口（`api-design` + `concurrency-async` + `error-handling`）；对外错误 API（`error-handling` + `api-design`）；状态机/trait API（`api-design` + `type-system`）。参考示例若与用户输入冲突以用户为准，但不可破核心原则。

## Step 2 — CODE

- 做最小正确修改，保持原有模块结构、命名与测试风格。
- 互斥或关联可选状态用 `enum` 表达，消除非法组合；借用冲突先收窄作用域或调结构，不用 `.clone()`/`Arc` 硬绕。
- 遵守仓库/提示中的 `std`/`core`-only 约束，不擅自加依赖；禁无 `// SAFETY:` 注释的 `unsafe`；消除所有编译器警告。

## Step 3 — VERIFY（强制调用 `rust_diagnostics` MCP）

每次改动源码后，**必须**调用 `rust_diagnostics` MCP 工具（**禁止**只跑终端 `cargo fmt/check/clippy/test` 代替）：

| 改动范围 | 必跑调用 | 追加调用 |
| --- | --- | --- |
| 单 crate 内部实现 / `pub` API | `rust_diagnostics[mode=full, workingDirectory=<crate>]` | 下游 crate 可识别时补跑对应 `check`/`full` |
| 改动测试文件或影响测试行为的生产代码 | `rust_diagnostics[mode=full, workingDirectory=<crate>]` | `rust_diagnostics[mode=test, workingDirectory=<crate>]` |
| 跨 crate 接口、`Cargo.toml`、CI/lint 配置 | workspace 根目录 `rust_diagnostics[mode=full]` | 影响测试行为时追加 workspace `rust_diagnostics[mode=test]` |

- 常用参数：`featuresMode=default|no-default|custom`、`customFeatures=[...]`、`allTargets=false`、`targetTriple=<triple>`、`package=<crate>`、`release=true`、`lintProfile=relaxed|default|strict`、`cargoArgs=[...]`、`testArgs=[...]`。
- 判定：`status: "passed"` 为通过；`"failed"` 必须进入 Step 4 修复并重跑；`failureGroups` 仅作线索，处理 `flaky-candidate` 须核对错误正文完整词。若 MCP 工具本身不可用，标记为 `blocked` 并写明缺失工具及目标 payload，不得用终端命令冒充主验证。

## Step 4 — FIX

按优先级逐层修复后重跑 VERIFY：`1. fmt` → `2. check` → `3. clippy` → `4. warnings` → `5. tests`。不引入无关重构；若卡在产品语义或外部策略，停止并说明阻塞点。

## Step 5 — 交付清单

仅当所需编译/lint/测试验证全通过时结论写 `完成`，否则写 `阻塞` 或 `部分完成`（跳过测试或非全量验证须说明原因）。交付内容须列明：
- 结论：`完成` / `阻塞` / `部分完成`
- 修改或新增文件清单
- 实际执行的 `rust_diagnostics` 验证参数、`cwd` 与结果
- 待确认/阻塞事项（无则写 `none`）
