# 所有权与借用

按 `../SKILL.md` 按需加载。覆盖所有权边界、借用、`Cow`、生命周期、`clone_from` 与 `Arc::clone`。

## 核心模式

- **优先借用而非拥有**：只读参数用 `&str` / `&[T]` / `&T`；仅在结构体需要存储或异步任务需 `'static` 时接收 owned 值。
- **`Cow<'_, T>` 条件所有权**：大多只读、少数修改返回 `Cow<'_, str>`（未修改返回 `Cow::Borrowed(input)` 零分配）；若调用方必然消费 `String` 则直接返回 `String`。
- **禁止用 `.clone()` 绕过借用检查**：借用冲突先缩小引用作用域、调整代码顺序或拷贝 `Copy` 字段，不随手 `.clone()`；非 `Copy` 且确实需要独立副本或共享时除外。
- **生命周期从简**：利用编译器省略规则（如 `fn first_word(s: &str) -> &str`），仅在多引用返回歧义或结构体持有引用字段时显式标注 `'a`。
- **`clone_from()` 复用容量**：向已有容量的 `String`/`Vec` 赋值优先 `target.clone_from(&source)` 复用分配。
- **小 `Copy` 类型传值**：≤ 24 bytes 的纯数据 `Copy` 类型直接传值，避免间接寻址。
- **`Arc::clone(&x)` 语义化**：多线程共享显式写 `Arc::clone(&shared)` 表示增加引用计数，可变共享用 `Arc<Mutex<T>>`；fire-and-forget `spawn` 用 `move` 闭包传 owned 数据。
