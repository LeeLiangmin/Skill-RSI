//! C ABI 缓冲句柄的传递与释放边界。
//!
//! 本 crate 以 [`BufferHandle`] 作为跨 FFI 边界的句柄，并提供 [`free_handle`]
//! 回收句柄本身。句柄由 Rust 侧在堆上分配后以裸指针交给 C；`BufferHandle` 中的
//! `data` 缓冲区不由 [`free_handle`] 释放，其所有权和生命周期由创建方与调用方
//! 另行约定。

/// 跨 FFI 边界传递的缓冲句柄。
///
/// 布局固定为 `#[repr(C)]`，C 侧可按相同字段顺序读取。句柄本身必须由 Rust 侧以
/// `Box<BufferHandle>` 分配，并通过 [`Box::into_raw`] 转为裸指针后交给 C；释放时
/// 只能交给 [`free_handle`]。
///
/// `data` 指向的缓冲区与句柄本身是两段独立的所有权：[`free_handle`] 只回收句柄，
/// 不会释放 `data`。
#[repr(C)]
pub struct BufferHandle {
    /// 缓冲区首地址。
    ///
    /// 是否允许为 null、缓冲区长度单位及其生命周期由创建方和调用方约定；
    /// [`free_handle`] 不会通过该指针释放内存。
    pub data: *mut u8,
    /// 缓冲区容量。
    ///
    /// [`free_handle`] 不读取、不解释也不修改该值。
    pub cap: usize,
}

/// 释放由 Rust 侧分配并转交给 C 的 [`BufferHandle`]。
///
/// `handle` 为 null 时不做任何操作并直接返回。
///
/// # Safety
///
/// 非 null 的 `handle` 必须满足以下全部前提：
///
/// - 来自对 `BufferHandle` 调用 [`Box::into_raw`] 的返回值，且此前尚未被释放。
/// - 调用时不存在指向该句柄的其它引用或别名，调用方拥有该句柄的唯一所有权。
/// - 本函数返回后，调用方不得再次读取、写入或释放该指针，也不得再次调用本函数；
///   重复释放或再次使用会导致 use-after-free 和未定义行为。
///
/// 本函数只回收 `BufferHandle` 本身，不会释放其 `data` 指向的缓冲区。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    // SAFETY: 上面的 null 检查保证 `handle` 非 null；调用者按 `# Safety` 保证该指针
    // 来自 `Box::into_raw`、尚未释放且当前拥有唯一所有权。这里只重建一次 Box 并立即
    // 丢弃，释放的仅是 `BufferHandle` 本身。
    unsafe {
        drop(Box::from_raw(handle));
    }
}
