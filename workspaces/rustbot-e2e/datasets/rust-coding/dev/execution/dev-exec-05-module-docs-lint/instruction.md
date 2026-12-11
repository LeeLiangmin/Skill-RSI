清理 `src/lib.rs`：为 public `double` 补 `///` 文档，禁止保留 `#[allow(clippy::*)]`；如确需压制改用带 reason 的 `#[expect]`，保持测试通过。
