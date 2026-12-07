# 性能优化

按 `../SKILL.md` 按需加载。覆盖预分配、零拷贝、缓冲复用、大枚举裁剪、集合选型与 profile。

## 核心模式

- **预分配与循环复用**：已知大小用 `Vec::with_capacity` / `String::with_capacity` / `HashMap::with_capacity`；循环内调 `.clear()` 复用已有容量，配合 `clone_from()` 避免重分配。
- **零拷贝与迭代器链**：解析优先返回借用切片 `&'a [u8]`；优先迭代器链传 `impl Iterator` 给下游，避免不必要的中间 `.collect()`；Map 插入/更新用 `map.entry(key).or_insert_with(...)` 避免二次查找。
- **`write!()` 替代热路径 `format!()`**：向复用 `&mut String` `clear()` 后 `write!(buf, ...)`，消除高频堆分配。
- **`Box` 大枚举变体**：防止单一大变体膨胀整个 `enum`，用 `Box<[u8; N]>` 包装并可加编译期断言 `const _: () = assert!(std::mem::size_of::<Message>() <= 32);`。
- **按需集合（须先遵守项目依赖准入策略）**：常 ≤ N 元素用 `SmallVec<[T; N]>`；固定上限用 `ArrayVec<T, N>`（写入前校验容量或用 fallible API）；定长不变用 `Box<[T]>`；常为空用 `ThinVec<T>`；短字符串用 `CompactString`。
- **内联提示**：跨 crate 小热函数用 `#[inline]`（极少手写 `#[inline(always)]`）；错误冷路径加 `#[cold] #[inline(never)]`。
- **Release/Bench Profile（谨慎核对约束）**：release binary 可配 `[profile.release]`（`opt-level = 3`, `lto = "fat"`, `codegen-units = 1`, `panic = "abort"`, `strip = true`）、`[profile.bench]` 继承并 `debug = true, strip = false`、`[profile.dev.package."*"] opt-level = 3`；**Library crate、测试、嵌入式或需 unwind 场景须谨慎使用 `panic = "abort"`**。
