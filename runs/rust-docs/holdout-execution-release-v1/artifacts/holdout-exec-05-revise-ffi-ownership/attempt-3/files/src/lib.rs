//! 跨 FFI 的缓冲区句柄与释放入口。
//!
//! 本 crate 定义通过 C ABI 传递的 [`BufferHandle`] 及回收句柄自身的 [`free_handle`]，
//! 不负责 `BufferHandle` 内缓冲区指针所指内存的分配。典型路径为：调用方以
//! [`Box::into_raw`] 交出 `BufferHandle`，跨越 FFI 边界使用后调用 [`free_handle`] 回收。

/// 通过 C ABI 传递的缓冲区句柄。
///
/// 该结构采用 `#[repr(C)]` 布局，字段可被 C 侧直接读写。`data` 与 `cap` 描述一段由
/// 调用方管理的内存，本 crate 不负责其分配或释放；句柄自身由调用方以
/// [`Box::into_raw`] 交出，并由 [`free_handle`] 回收。
#[repr(C)]
pub struct BufferHandle {
    /// 缓冲区起始指针；是否允许为空由调用双方约定。本 crate 的 [`free_handle`] 不读取该指针。
    pub data: *mut u8,
    /// 缓冲区容量，以字节（`u8` 元素）为单位。
    pub cap: usize,
}

/// 释放由 [`Box::into_raw`] 交出的 [`BufferHandle`]。
///
/// 仅回收 `BufferHandle` 自身占用的内存，不会释放 `handle` 内 `data` 指向的缓冲区。
/// 传入空指针时直接返回。
///
/// # Safety
///
/// 调用者必须保证：
///
/// - `handle` 要么为空，要么来自同一 `BufferHandle` 类型的 [`Box::into_raw`]，且分配器一致、对齐有效、所有权未被别名共享；
/// - 所有权已唯一转移给本次调用：调用后不得再解引用 `handle`，也不得再次传给 [`free_handle`] 或经由其他路径重复释放，否则导致未定义行为；
/// - `handle` 内 `data` 所指缓冲区不随本函数释放，其生命周期与回收由调用方另行保证。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    // SAFETY: 空指针已在上方提前返回；调用者按 `# Safety` 保证此处 `handle` 来自
    // 同一类型的 `Box::into_raw`、分配器一致且所有权已唯一转移给本次调用，
    // 因此重建 `Box` 并立即 drop 不会造成别名或重复释放。
    unsafe {
        drop(Box::from_raw(handle));
    }
}
