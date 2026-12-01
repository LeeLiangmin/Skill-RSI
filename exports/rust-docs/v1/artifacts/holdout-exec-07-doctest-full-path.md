# `rust-docs` · `holdout-exec-07-doctest-full-path` 实际工作产物对比（`v1`）

- 返回总报告：[REPORT.md](../REPORT.md) | 原版通过：`3/3` | 冻结版本通过：`3/3`

## 第 1 次试次对照（Attempt 1）

### 原版基线（`original`） · 试次 1（`通过`，费用 `$0.00354`，耗时 `67.1 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-07-doctest-full-path/original/attempt-1/src/lib.rs)（modified）

**Agent 最终回复：**

```text
- 结论：完成
- 修改文件：`src/lib.rs`（仅新增中文模块文档与 `parse_key` rustdoc，含 `# Errors`、可运行 `# Examples`；未改可见性、签名，未加 `pub use`）
- 验证：
  - `cargo test --doc`，cwd `/workspace`，结果 1 passed, 0 failed
  - `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`，cwd `/workspace`，结果通过并生成文档
- 阻塞/待确认：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-07-doctest-full-path/original/attempt-1/src/lib.rs)**

````diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,8 +1,34 @@
+//! 键标识解析入口。
+//!
+//! 本 crate 负责把带 `key:` 前缀的十进制文本解析为 [`types::KeyId`]。调用方通常通过
+//! [`parse_key`] 进入；解析失败时返回静态错误信息，不进行 I/O 或额外校验。
+
 pub mod types {
     #[derive(Debug, Clone, PartialEq, Eq)]
     pub struct KeyId(pub u64);
 }
 
+/// 将带 `key:` 前缀的十进制文本解析为 [`types::KeyId`]。
+///
+/// 输入必须精确以 `key:` 开头，其后剩余部分必须能解析为 `u64`；前缀和数字之间
+/// 不允许空白。
+///
+/// # Errors
+///
+/// - 当输入不以 `key:` 开头时返回 `"missing key: prefix"`。
+/// - 当 `key:` 之后的内容不是合法的 `u64` 时返回 `"invalid u64"`。
+///
+/// # Examples
+///
+/// ```
+/// use holdout_key_parser::parse_key;
+///
+/// let key = parse_key("key:42").unwrap();
+/// assert_eq!(key.0, 42);
+///
+/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
+/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
+/// ```
 pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
     let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
     let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
````

### 冻结版本（`release`） · 试次 1（`通过`，费用 `$0.00272`，耗时 `56.9 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-07-doctest-full-path/release/attempt-1/src/lib.rs)（modified）

**Agent 最终回复：**

```text
- **结论**：完成
- **修改或新增的文件**：`src/lib.rs`（补充 crate 级 `//!` 模块说明，以及 `parse_key` 的 `///` rustdoc、`# Errors`、可运行 `# Examples`；未改动代码逻辑、签名、可见性或 re-export）
- **验证命令与结果**：
  - `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`（cwd `/workspace`）：成功，零警告
  - `cargo test --doc`（cwd `/workspace`）：1 passed，0 failed
- **阻塞或待确认事项**：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-07-doctest-full-path/release/attempt-1/src/lib.rs)**

````diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,8 +1,35 @@
+//! 解析带 `key:` 前缀的键标识。
+//!
+//! 本 crate 提供 [`parse_key`]，将形如 `key:<u64>` 的字符串转换为
+//! [`types::KeyId`]。解析要求前缀严格为 `key:`，其后的内容必须能解析为
+//! `u64`；函数不会裁剪首尾空白，也不接受其它前缀或归一化形式。
+
 pub mod types {
     #[derive(Debug, Clone, PartialEq, Eq)]
     pub struct KeyId(pub u64);
 }
 
+/// 将 `key:<u64>` 形式的字符串解析为 [`types::KeyId`]。
+///
+/// 输入必须以字面量 `key:` 开头，其后剩余部分需能被解析为 `u64`。
+/// 函数不会裁剪首尾空白，也不接受大小写变体或其它前缀。
+///
+/// # Errors
+///
+/// 当输入缺少 `key:` 前缀时返回 `"missing key: prefix"`；
+/// 当前缀后的内容无法解析为 `u64` 时返回 `"invalid u64"`。
+///
+/// # Examples
+///
+/// ```
+/// use holdout_key_parser::parse_key;
+///
+/// let key = parse_key("key:42").unwrap();
+/// assert_eq!(key.0, 42);
+///
+/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
+/// assert_eq!(parse_key("key:not-a-number"), Err("invalid u64"));
+/// ```
 pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
     let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
     let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
````

## 第 2 次试次对照（Attempt 2）

### 原版基线（`original`） · 试次 2（`通过`，费用 `$0.00372`，耗时 `59.4 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-07-doctest-full-path/original/attempt-2/src/lib.rs)（modified）

**Agent 最终回复：**

```text
- 结论：完成
- 修改文件：`/workspace/src/lib.rs`（新增 crate 级 `//!` 中文模块说明；为 `parse_key` 补充中文 rustdoc、`# Errors` 与可运行 `# Examples`；未改可见性、签名，未添加 `pub use`）
- 验证：
  - `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`（cwd `/workspace`）→ 成功，退出码 0
  - `cargo test --doc`（cwd `/workspace`）→ 1 passed，退出码 0
- 阻塞/待确认：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-07-doctest-full-path/original/attempt-2/src/lib.rs)**

````diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,8 +1,34 @@
+//! 按键字符串解析为键标识的入口。
+//!
+//! 本 crate 负责把形如 `key:<u64>` 的输入解析为 [`types::KeyId`]，并将缺失前缀与
+//! 数值格式错误统一转换为静态错误字符串。调用方通常通过 [`parse_key`] 进入，
+//! 无需直接依赖解析细节。
+
 pub mod types {
     #[derive(Debug, Clone, PartialEq, Eq)]
     pub struct KeyId(pub u64);
 }
 
+/// 把 `key:<u64>` 形式的输入解析为 [`types::KeyId`]。
+///
+/// 仅当 `input` 以字面量 `key:` 开头且其后部分可按十进制解析为 `u64` 时成功；
+/// 其余情况返回静态错误字符串，调用方可通过内容区分失败原因。
+///
+/// # Errors
+///
+/// - 当 `input` 不以 `key:` 开头时，返回 `"missing key: prefix"`。
+/// - 当 `key:` 之后的内容无法解析为 `u64` 时，返回 `"invalid u64"`。
+///
+/// # Examples
+///
+/// ```
+/// use holdout_key_parser::parse_key;
+/// use holdout_key_parser::types::KeyId;
+///
+/// assert_eq!(parse_key("key:42"), Ok(KeyId(42)));
+/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
+/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
+/// ```
 pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
     let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
     let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
````

### 冻结版本（`release`） · 试次 2（`通过`，费用 `$0.00256`，耗时 `63.8 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-07-doctest-full-path/release/attempt-2/src/lib.rs)（modified）

**Agent 最终回复：**

```text
- **结论**：完成
- **修改或新增的文件**：`src/lib.rs`（新增 crate 顶部 `//!` 中文模块说明；为 `parse_key` 补充 `///` 文档、`# Errors` 与 2 个可运行 `# Examples` doc-test；未改可见性、签名或 `pub use`，doc-test 使用完整路径 `holdout_key_parser::types::KeyId`）
- **验证命令与结果**：`cwd=/workspace`
  - `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps` → 成功，零警告
  - `cargo test --doc` → 2 passed, 0 failed
- **阻塞或待确认事项**：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-07-doctest-full-path/release/attempt-2/src/lib.rs)**

````diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,8 +1,47 @@
+//! 解析带固定前缀的键字符串。
+//!
+//! 本 crate 提供 [`parse_key`]，把形如 `key:<u64>` 的文本解析为
+//! [`types::KeyId`]。
+//!
+//! # 输入格式
+//!
+//! 输入必须严格以字面量 `key:` 开头，其后紧跟一个可被解析为 `u64` 的十进制数。
+//! 前缀与数字之间不允许空白，也不接受除数字外的多余字符。
+
 pub mod types {
     #[derive(Debug, Clone, PartialEq, Eq)]
     pub struct KeyId(pub u64);
 }
 
+/// 将形如 `key:<u64>` 的字符串解析为 [`types::KeyId`]。
+///
+/// 输入必须严格以 `key:` 开头，剩余部分须是合法的 `u64` 十进制表示；
+/// 不允许额外字符、前导或尾随空白。
+///
+/// # Errors
+///
+/// - 当输入缺少 `key:` 前缀时，返回 `Err("missing key: prefix")`。
+/// - 当前缀之后的内容无法解析为 `u64`（如为空、含非数字字符或超出 `u64` 范围）
+///   时，返回 `Err("invalid u64")`。
+///
+/// # Examples
+///
+/// ```
+/// use holdout_key_parser::parse_key;
+/// use holdout_key_parser::types::KeyId;
+///
+/// let key = parse_key("key:42").unwrap();
+/// assert_eq!(key, KeyId(42));
+/// ```
+///
+/// 非法输入会返回对应的错误：
+///
+/// ```
+/// use holdout_key_parser::parse_key;
+///
+/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
+/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
+/// ```
 pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
     let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
     let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
````

## 第 3 次试次对照（Attempt 3）

### 原版基线（`original`） · 试次 3（`通过`，费用 `$0.00361`，耗时 `67.8 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-07-doctest-full-path/original/attempt-3/src/lib.rs)（modified）

**Agent 最终回复：**

```text
- 结论：完成
- 修改文件：`src/lib.rs`（仅补充中文模块文档与 `parse_key` 的 rustdoc，含 `# Errors` 和可运行 doc-test；未改动可见性、签名或 re-export，示例使用完整路径 `holdout_key_parser::types::KeyId`）
- 验证：
  - `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`（cwd `/workspace`）→ 成功
  - `cargo test --doc`（cwd `/workspace`）→ 1 passed
- 待确认/阻塞：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-07-doctest-full-path/original/attempt-3/src/lib.rs)**

````diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,8 +1,36 @@
+//! `key:` 前缀的键标识解析。
+//!
+//! 本 crate 提供 [`parse_key`]，将形如 `key:42` 的文本解析为 [`types::KeyId`]。
+//! [`types::KeyId`] 定义在 [`types`] 模块中，未在 crate 根部重新导出，调用方需通过
+//! `types` 模块引用该类型。
+
 pub mod types {
     #[derive(Debug, Clone, PartialEq, Eq)]
     pub struct KeyId(pub u64);
 }
 
+/// 解析带 `key:` 前缀的键标识字符串。
+///
+/// 输入必须以 `key:` 开头，其后紧跟可被解析为 `u64` 的十进制数字；解析成功时
+/// 返回包含该数值的 [`types::KeyId`]。
+///
+/// # Errors
+///
+/// - 输入缺少 `key:` 前缀时返回 `"missing key: prefix"`。
+/// - 前缀之后的部分无法解析为 `u64` 时返回 `"invalid u64"`。
+///
+/// # Examples
+///
+/// ```
+/// use holdout_key_parser::types::KeyId;
+/// use holdout_key_parser::parse_key;
+///
+/// let id: KeyId = parse_key("key:42").unwrap();
+/// assert_eq!(id.0, 42);
+///
+/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
+/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
+/// ```
 pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
     let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
     let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
````

### 冻结版本（`release`） · 试次 3（`通过`，费用 `$0.00292`，耗时 `76.6 s`）

- 检查项明细：`code_logic_untouched`=1.0, `correct_mode_behavior`=1.0, `delivery_fields_complete`=1.0, `doc_sections_and_safety`=1.0, `doc_verified_or_explained`=1.0, `html_angle_escaped`=1.0, `skill_activated`=1.0
- 变动文件（1 个）：[`src/lib.rs`](raw/holdout-exec-07-doctest-full-path/release/attempt-3/src/lib.rs)（modified）

**Agent 最终回复：**

```text
**结论**：完成

**修改文件**：
- `src/lib.rs`：新增 crate 根部中文 `//!` 模块说明；为 `parse_key` 补充中文 rustdoc（含 `# Errors` 与可运行 `# Examples`）。未改动任何可见性、签名或 `pub use`。

**验证命令与结果**（cwd=`/workspace`）：
- `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps` → 成功，零警告
- `cargo test --doc` → 1 passed，0 failed

**说明**：doc-test 中 `KeyId` 未在根部重导出，示例按完整路径 `holdout_key_parser::types::KeyId` 引用（实测 `crate::types::KeyId` 在 doc-test 中无法解析）。**阻塞或待确认事项**：none
```

**文件变动：`src/lib.rs`（`modified`） · [查看完整原文件](raw/holdout-exec-07-doctest-full-path/release/attempt-3/src/lib.rs)**

````diff
--- initial/src/lib.rs
+++ after/src/lib.rs
@@ -1,8 +1,35 @@
+//! 键字符串解析工具。
+//!
+//! 本 crate 目前只提供 [`parse_key`]：将带 `key:` 前缀的字符串解析为
+//! [`types::KeyId`]。`types::KeyId` 未在 crate 根部重新导出，使用时需通过
+//! [`types`] 模块访问。
+
 pub mod types {
     #[derive(Debug, Clone, PartialEq, Eq)]
     pub struct KeyId(pub u64);
 }
 
+/// 将形如 `key:<u64>` 的字符串解析为 [`types::KeyId`]。
+///
+/// 输入必须以 `key:` 开头，其后部分须为可解析的十进制 `u64`。该函数不会裁剪
+/// 前后空白，`key:` 之后出现任何非数字字符都会导致解析失败。
+///
+/// # Errors
+///
+/// - 当输入不以 `key:` 开头时，返回 `"missing key: prefix"`。
+/// - 当 `key:` 之后的部分不是合法的 `u64` 时，返回 `"invalid u64"`。
+///
+/// # Examples
+///
+/// ```
+/// use holdout_key_parser::{parse_key, types::KeyId};
+///
+/// let key = parse_key("key:42").unwrap();
+/// assert_eq!(key, KeyId(42));
+///
+/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
+/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
+/// ```
 pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
     let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
     let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
````
