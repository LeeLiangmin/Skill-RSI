# 风格与命名

按 `../SKILL.md` 按需加载。覆盖 RFC 430 命名、文档注释契约、可见性、模块拆分、import 排序、`Copy` 与 lint/rustfmt。

## 命名规范（RFC 430）

- 类型/Trait `CamelCase`；函数/方法/模块/crate `snake_case`；常量 `SCREAMING_SNAKE_CASE`；泛型单大写字母 `T`/`E`/`K`/`V`；生命周期短小写 `'a`/`'buf`。
- 方法前缀：`as_*` 零成本借用转换、`to_*` 有开销转换、`into_*` 消费 `self`、`is_*` 返回 `bool`、`try_*` 可失败操作。

## 文档注释契约

对外 `pub` API（函数、结构体、枚举、方法）必须有 `///` 一句话摘要，并按条件补充段落：
- `# Errors`：函数返回 `Result` 时**必须**说明错误条件与类型。
- `# Panics`：函数可能 panic 时**必须**说明触发条件。
- `# Examples`：建议提供；注意 doc-test 中同样可编译运行。

## 可见性、模块与 Import 排序

- 默认私有，最小暴露；crate 内共享 `pub(crate)`，父模块共享 `pub(super)`。
- 单文件控制在 ≤500 行，按主题拆分；`mod.rs` 只放 `pub mod` 与 `re-export`，不放业务逻辑。
- `use` 分 5 组按序排列、组间空行：`1. std/core/alloc` → `2. 外部 crate` → `3. workspace crate` → `4. super::` → `5. crate::`。

## `Copy` 策略与传参大小

- 纯数据、全字段为 `Copy`、大小 ≤ 24 bytes 时派生 `Copy` 并**传值**；含堆分配（`String`/`Vec`/`Box`）、> 24 bytes 或语义须 move 时不派生 `Copy`；只读大结构体（> 512 bytes）传 `&T`。

## Lint 治理与 `rustfmt`

- 禁止 `#[allow(clippy::*)]`；确需压制用 `#[expect(clippy::lint_name, reason = "说明原因")]`。
- 关注核心 clippy lint：`redundant_clone`（deny）、`large_enum_variant`、`needless_collect`、`clone_on_copy`、`unnecessary_wraps`。
- Cargo `[lints]` 推荐：`[lints.rust]` 开 `future-incompatible = "warn"`、`nonstandard_style = "deny"`；`[lints.clippy]` 设 `all = { level = "deny", priority = 10 }`、`redundant_clone = { level = "deny", priority = 9 }`、`pedantic = { level = "warn", priority = 3 }`。
- `rustfmt.toml` 推荐：`max_width = 100`、`tab_spaces = 4`、`edition = "2021"`、`reorder_imports = true`、`imports_granularity = "Crate"`、`group_imports = "StdExternalCrate"`。
