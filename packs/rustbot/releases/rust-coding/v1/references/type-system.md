# 类型系统

按 `../SKILL.md` 按需加载。覆盖 `enum` 状态建模、穷举 `match`、trait/泛型、Typestate 与分发选择。

## 核心模式

- **`enum` 建模互斥状态**：禁止用多个布尔字段（如 `is_connected` + `is_authenticated`）表达互斥状态，改用 `pub enum` 携带各自载荷，让非法组合不可表达。
- **Disjoint-Union `enum` 替代多 `Option`**：结构体若出现 2+ 个带 `is_some()`/`is_none()` 守卫的关联 `Option<T>` 字段，重构成不同变体各持所需字段的 `enum`。
- **穷举 `match`**：自有枚举禁止用 `_` 兜底，强制新增变体时触发编译期检查（仅外部 `#[non_exhaustive]` 枚举或明确注释的未知输入兜底除外）。
- **面向 Trait 与明确泛型约束**：共同行为用 `trait` + `<S: Storage + ?Sized>` 抽象；泛型参数始终声明所需 trait bound（如 `T: std::fmt::Display`）。
- **Typestate 编译期状态机**：用零大小标记类型 + `PhantomData<State>` 编码状态，在类型签名上阻止未连接发送等非法操作。

## 静态分发 vs 动态分发

| 场景 | 选择 | 原因 |
| --- | --- | --- |
| 性能敏感、编译期已知类型 | `impl Trait` / 泛型 | 零成本抽象，支持内联 |
| 存储异构集合或边界隐藏具体类型 | `Box<dyn Trait>`（不需所有权用 `&dyn Trait`） | 运行时多态（注意 `dyn Trait` 不支持 `Clone`，需 `Clone` 时改用 `enum`） |
| 返回闭包 | `impl Fn()` | 避免 `Box` 堆分配 |
