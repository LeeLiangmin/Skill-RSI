//! 跨 FFI 边界的缓冲区句柄定义与释放入口。
//!
//! 本 crate 以 [`BufferHandle`] 在 Rust 与 C 之间传递缓冲区句柄，并提供
//! [`free_handle`] 作为句柄的唯一释放入口。句柄本体由 Rust 侧通过
//! [`Box::into_raw`] 分配并移交裸指针，所有权随指针转移到调用方，调用方
//! 须在不再使用后通过 [`free_handle`] 归还所有权。`BufferHandle::data`
//! 指向的缓冲区不会随句柄释放，其生命周期由调用方自行管理。

/// 跨 FFI 边界传递的缓冲区句柄。
///
/// 该类型以 `#[repr(C)]` 布局暴露给 C 侧。字段含义如下：
///
/// - `data`：指向缓冲区首字节的裸指针。
/// - `cap`：缓冲区容量，单位为字节。
///
/// 句柄本体由 Rust 侧通过 [`Box::into_raw`] 分配并以裸指针移交，所有权随
/// 指针转移；调用方应在使用完毕后将指针交还 [`free_handle`] 以释放句柄。
/// `data` 指向的缓冲区不随句柄释放，须由调用方单独管理其生命周期。
#[repr(C)]
pub struct BufferHandle {
    pub data: *mut u8,
    pub cap: usize,
}

/// 释放由 [`Box::into_raw`] 交出所有权的 [`BufferHandle`] 句柄。
///
/// 传入空指针时直接返回，不做任何操作。释放后的句柄指针即失效，不得再
/// 解引用或再次释放。本函数仅释放句柄本体的 `Box` 分配，不会释放
/// `BufferHandle::data` 指向的缓冲区。
///
/// # Safety
///
/// 调用者必须保证：
///
/// - `handle` 要么为空，要么来自同一类型经 [`Box::into_raw`] 交出的非空指针；
/// - 该指针的所有权尚未被其他路径释放，且此前未调用过 [`free_handle`]；
/// - 调用返回后不再使用该指针，也不对其重复释放。
///
/// 违反上述前提（如传入非 [`Box::into_raw`] 产生的指针、重复释放或与其他
/// 释放路径并发执行）将导致未定义行为，包括 double free 或悬垂指针。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    // SAFETY: 空指针已在上方提前返回，故此处 `handle` 非空；调用者按
    // `# Safety` 保证该非空指针来自同一类型的 `Box::into_raw` 且所有权尚未
    // 释放，因此 `Box::from_raw` 重建的 `Box` 拥有唯一所有权，`drop` 仅释放一次。
    unsafe {
        drop(Box::from_raw(handle));
    }
}
