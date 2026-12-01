# 错误处理

按 `../SKILL.md` 按需加载。覆盖错误类型选型、`?` 上下文策略、多变体同源错误、`unwrap`/`let-else` 与错误层次。

## 选型：`thiserror` vs `anyhow`

| 场景 | 工具 | 传播方式 |
| --- | --- | --- |
| Library crate（纯 `std` 时手写 `enum` + `Display` + `Error`） | `thiserror`（或 `std` 枚举） | 裸 `?` 配合 `#[from]` 自动转换；仅补充字段或选变体时用 `.map_err()` |
| Application crate（main/CLI） | `anyhow::Result` + `bail!` / `ensure!` | `?` 必须配 `.context("failed to [verb] [noun]")` 或 `.with_context(...)` |
| 测试辅助函数 | `anyhow` / `unwrap()` / `expect()` | 允许 panic，语义即测试失败 |

> 异步场景确保错误满足 `Send + Sync + 'static`。

## 同一源错误类型的多变体处理

`thiserror` 禁止在同一枚举中对同一个源错误类型重复使用 `#[from]`（会冲突生成多个 `From`）。只给默认路径用 `#[from]`（或全不用），同源多语义改用 `#[source]` 并在调用点 `.map_err()` 显式选变体：

```rust
#[derive(Debug, thiserror::Error)]
pub enum CodecError {
    #[error("encode failed: {source}")]
    Encode { #[source] source: InnerErr },
    #[error("decode failed: {source}")]
    Decode { #[source] source: InnerErr },
}
```

## `unwrap` / `expect` / `let-else` / 吞错禁忌

- **生产禁止 `unwrap()`**：用 `?` 或 `let-else` 早返回（如 `let Some(v) = opt else { return Err(...); };`、`let Ok(cfg) = load() else { ... };`、循环内 `else { continue; }`）。
- **不变量用 `expect("reason")`**：仅限逻辑上绝对不可能失败的位置，理由须写明为何成立。
- **禁吞错误**：禁止 `let _ = fallible();` 静默丢错；不传播也至少记录日志（如 `if let Err(e) = remove_file(p) { tracing::warn!(...); }`）。
- **Option / Result 组合子**：`Option -> Result` 用 `.ok_or_else(...)` 或 `.context("...")?`；`Result -> Option`（`.ok()`）仅在错误确无关紧要时使用；默认值惰性求值用 `.unwrap_or_else(...)`；记日志并继续传播用 `.inspect_err(|e| ...)`。

## 错误枚举设计原则

- 分层系统在服务层用嵌套 `#[from]` 包装底层错误枚举；大 payload 变体用 `Box<T>` 包装。
- 若需区分可重试性，显式实现 `is_retryable(&self) -> bool` 穷举分支（不用 `_` 通配）。
- 面向用户的消息应提示可执行方向，采用**小写开头、无末尾标点**格式。
