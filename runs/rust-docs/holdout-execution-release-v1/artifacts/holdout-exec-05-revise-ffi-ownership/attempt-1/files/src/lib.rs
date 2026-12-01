//! 跨 FFI 边界传递与释放的缓冲区句柄。
//!
//! 本 crate 对外暴露采用 `#[repr(C)]` 布局的 [`BufferHandle`] 及 C ABI 释放函数
//! [`free_handle`]。典型调用路径是由 Rust 侧通过 [`Box::into_raw`] 交出句柄所有权，
//! 由 C 侧持有，随后通过 [`free_handle`] 将所有权归还 Rust；释放后指针即失效，
//! 调用方不得再访问或重复释放。

/// 由 Rust 侧分配、可跨 FFI 边界传递的缓冲区句柄。
///
/// 该类型采用 `#[repr(C)]` 布局，字段对 C 侧可见。句柄本身由 Rust 分配，
/// 其所有权转移给 C 侧后，必须通过 [`free_handle`] 归还。
///
/// `data` 指向的缓冲区所有权不随本句柄转移，[`free_handle`] 只释放句柄本身，
/// 不会释放 `data` 指向的内存；该缓冲区需由分配方按约定单独管理。
#[repr(C)]
pub struct BufferHandle {
    /// 缓冲区起始指针；是否可为空及有效性约定由分配方与调用方约定。
    pub data: *mut u8,
    /// 缓冲区容量，单位为字节（即 `u8` 元素数）。
    pub cap: usize,
}

/// 释放由 [`Box::into_raw`] 交出的 [`BufferHandle`]，并将所有权归还 Rust。
///
/// 传入空指针时直接返回，不执行任何操作。非空指针在调用后即失效，
/// 且本函数不会释放 `handle` 内 `data` 指向的缓冲区。
///
/// # Safety
///
/// 调用者必须满足以下全部前提：
///
/// - `handle` 要么为空指针，要么来自同一分配器上 [`Box::into_raw`] 返回的
///   `*mut BufferHandle`，且对齐、指向仍有效的完整分配；
/// - 该句柄的所有权在调用时已归还调用者，且此前从未释放；释放后不得再次解引用、
///   访问该句柄或重复调用 [`free_handle`]，否则会触发 use-after-free 或重复释放；
/// - 同一句柄不得被并发释放或重复释放。
///
/// 违反上述任一前提均属于未定义行为。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    // SAFETY: 空指针已在上面提前返回；调用者按 `# Safety` 保证非空 `handle`
    // 来自同一分配器的 `Box::into_raw` 且所有权唯一、尚未释放，因此
    // `Box::from_raw` 可安全重建 `Box` 并在 drop 时恰好释放一次。
    unsafe {
        drop(Box::from_raw(handle));
    }
}
