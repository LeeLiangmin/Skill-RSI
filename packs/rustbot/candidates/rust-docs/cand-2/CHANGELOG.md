# `rust-docs` 候选 `cand-2` 修改记录（基于 3 次开发集复核证据）

在 `cand-1` 基础上，根据开发集 3 次复核暴露的两处 `2/3` / `1/3` 偶发问题做定点补强：

1. **补齐第 4 类改写方法（修正触发描述）**：
   - 依据：`cand-1`（未改 frontmatter 原文）在 3 次触发复核中为 `23/27`（`85.2% < 90%`，误触 `0/27`），其中 `dev-trig-01`（补齐 `src/arena.rs` 的中文 rustdoc）与 `dev-trig-05`（修订模块导航与修泛型 HTML 告警）在模型先读项目文件时漏调了技能。
   - 改法：在 `description` 与 `when_to_use` 中补充“补齐模块级文档（`//!`）、泛型尖括号 HTML 告警修复”锚点并写明“收到文档或注释相关请求时，在读取或修改文件前必须先加载本技能”，同时在 `not_for` 中明确排除 `rust-coding`、`rust-test`、`rust-clippy`。
2. **强化 `src/lib.rs` 顶部 `//!` 模块导航必补提示**：
   - 依据：`dev-exec-05` 的 `MM2TZDu` 试次中，模型完整写出了 `# Safety` 与 `// SAFETY:`，但因聚焦局部结构体和函数而漏写了 `src/lib.rs` 顶部的 `//!` 模块说明（导致 `2/3`）。
   - 改法：在 Step 1 文档修订、Step 2 P0 优先级、Step 4 最终核对及 `doc-guidelines.md` 示例中显式强调修订 `src/lib.rs`（crate root）时顶部若缺 `//!` 须一并补齐。
