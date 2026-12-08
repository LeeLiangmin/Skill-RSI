# Rust 文档与注释格式细则

本文件仅在需要核对 `///` / `//!` 排版、`unsafe` 安全注释或 FFI/ABI 跨边界条目时按需查阅。

## 1. 模块与公开 API 格式

- **模块导航（`//!`）**：crate root（`src/lib.rs`）、对外模块与边界模块顶部必须包含 `//!`；说明模块职责边界、核心入口类型/函数与典型调用路径，禁止直译模块名或复述文件路径。
- **公开项（`///`）**：首句独立成句并以中文句号结尾，摘要与 `#` 章节之间空一行 `///`：

```rust
/// 从指定路径加载配置。
///
/// # Errors
///
/// 当文件不存在或内容格式无效时返回 [`ConfigError`]。
pub fn load_config(path: &Path) -> Result<Config, ConfigError> {
    unimplemented!()
}
```

- **条件章节（不机械补齐）**：
  - `# Errors`：返回 `Result` 时写明错误类别与触发条件。
  - `# Panics`：含 `panic!`、`assert!`、`unwrap`/`expect` 或越界可能时写明触发条件或依赖的不变量。
  - `# Safety`：`unsafe fn` / `unsafe trait` 写明调用者或实现者必须满足的前提及违反后果。
  - `# Examples`：对外核心入口或易误用 API 优先提供可运行 doc-test（引用未 re-export 类型须写完整路径）；无法稳定运行时不写或标注 `no_run` / `ignore` 及原因。
- **实现注释（`//`）**：控制在 1～3 行，贴近代码，只解释非显然顺序、不变量或取舍（如原子替换防半截文件），不解释显然赋值与控制流。

## 2. `unsafe` 与 FFI / ABI 规范

修订含 `unsafe` / FFI 的 `src/lib.rs` 时，除补齐顶部 `//!` 模块说明与函数 `# Safety` 外，`unsafe {}` 与 `unsafe impl` 内部必须紧邻写出 `// SAFETY:`，说明该操作依赖的前提以及当前上下文如何满足该前提（禁止只写“此处安全”“C 侧保证安全”）：

```rust
//! 跨 FFI 句柄释放入口。

/// 释放由 [`Box::into_raw`] 交出的句柄指针。
///
/// # Safety
///
/// `ptr` 必须来自同一类型的 [`Box::into_raw`] 且对齐有效；调用后不得再次解引用或重复释放。
pub unsafe extern "C" fn free_handle(ptr: *mut Handle) {
    if ptr.is_null() {
        return;
    }
    // SAFETY: 空指针已提前返回；调用者按 `# Safety` 保证非空 `ptr` 来自同一分配器的 `Box::into_raw` 且唯一拥有所有权。
    unsafe { drop(Box::from_raw(ptr)) };
}
```

FFI（`extern "C"`、`#[repr(C)]`、`#[repr(transparent)]`、`#[no_mangle]`）必须逐项核对并写明：
1. **指针与缓冲区**：是否允许 `null`、长度单位（字节或元素数）、对齐、读写权限及是否允许内存重叠。
2. **所有权与生命周期**：内存/句柄由哪一侧分配与释放、失败路径是否转移所有权、借用指针或回调上下文须存活至何时。
3. **编码、错误与线程**：字符串是否要求 NUL 结尾与 UTF-8、错误返回码/空指针语义、是否线程安全/可重入、回调是否禁止跨 FFI 边界 unwind panic。
4. **Edition 语法**：Rust 2024 使用 `unsafe extern "C" { ... }`，2021 及更早使用 `extern "C" { ... }`。
