# API 设计

按 `../SKILL.md` 按需加载。覆盖对外 API、Newtype、Builder、命名结构体、`#[must_use]`、`#[non_exhaustive]` 与 `serde` feature。

## 关键模式

- **Newtype 防错序**：裸原始类型（如多个 `u64` / `String`）易传混，包装为 `pub struct AccountId(u64);`、`pub struct Amount(u64);` 在编译期拦截错序。
- **枚举代布尔参数**：`connect(addr, Transport::Tls)` 替代 `connect(addr, true)`，调用侧语义自明。
- **Builder / Config 结构体**：参数 > 3 个时收拢为配置结构体或提供 `builder()`，避免长位置参数列表。
- **命名结构体代多值 tuple**：对外不返回 `(String, usize, bool)` 等无名 tuple，改为命名 `pub struct`；私有辅助函数返回 2 个紧密值（如 `(key, value)`）可例外。
- **积极派生与转换**：几乎所有数据/配置类型派生 `#[derive(Debug, Clone, PartialEq)]`；`Config` 类派生或实现 `Default`；类型转换只实现 `From`（自动得 `Into`），不反向实现 `Into`。
- **灵活输入签名**：需要拥有 `String` 时接收 `impl Into<String>`；接收路径/借用缓冲时用 `impl AsRef<Path>` 等；只读仍优先 `&str`/`&[T]`。
- **确定性集合输出**：序列化、比较、快照测试或面向用户展示的 Map 优先 `BTreeMap` 而非 `HashMap`，避免迭代顺序抖动。
- **前向兼容 `#[non_exhaustive]`**：公开且需跨版本扩展的 `pub enum`/`pub struct` 加 `#[non_exhaustive]`；`pub(crate)` 内部类型无需默认添加。

## `#[must_use]` 决策规则

- 返回自定义状态、Builder、Guard、Token、Diff、Plan 等非 `Result`/`Option` 值时加 `#[must_use]`。
- `Result<T, E>` 与 `Option<T>` 自带 `#[must_use]`，返回它们时**不要**加裸 `#[must_use]`（会触发 double-must-use lint）。
- 仅当需提示具体领域后果时才在 `Result`/`Option` 函数上加带消息的 `#[must_use = "call commit() or rollback()"]`。
- 返回 `()` 或纯副作用函数不加。

## Library crate 的 `serde` feature

Library crate 不强制开启 `serde`，必须放进 optional feature 并同时打开 `serde/derive`；**外层派生后必须递归检查所有 `pub` 字段与嵌套自定义类型**，确保同样在 `serde` feature 下派生或标注 `#[serde(skip)]`/`#[serde(with = "...")]`。

```rust
// Cargo.toml: serde = { version = "1", optional = true }; [features] serde = ["dep:serde", "serde/derive"]
#[non_exhaustive]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[cfg_attr(feature = "serde", derive(serde::Serialize, serde::Deserialize))]
pub enum FrameType { Data, Control }

#[derive(Debug, Clone, PartialEq, Eq)]
#[cfg_attr(feature = "serde", derive(serde::Serialize, serde::Deserialize))]
pub struct FrameHeader {
    pub frame_type: FrameType,
    pub value: u32,
}
```
