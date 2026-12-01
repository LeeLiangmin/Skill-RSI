//! C ABI 缓冲区句柄的跨边界所有权约定与释放入口。
//!
//! 本 crate 定义跨 FFI 传递的 [`BufferHandle`] 布局，以及回收句柄的 [`free_handle`]。
//! `BufferHandle` 应由 Rust 侧以 `Box<BufferHandle>` 分配，经 [`Box::into_raw`] 交出独占
//! 所有权后传递给 C 侧；C 侧只能持有该裸指针，不得自行构造、释放或重复释放。
//! 句柄内的 `data` 缓冲区不在 [`free_handle`] 的回收范围内，其所有权与释放责任由跨边界双方约定。

/// 跨 FFI 边界传递的缓冲区句柄，布局与 C 的对应结构兼容。
///
/// `data` 指向容量为 `cap` 字节的缓冲区。调用 [`free_handle`] 只回收该句柄结构本身，
/// 不读取、不释放 `data` 指向的内存；`data` 的所有权、有效期及是否允许为 null 由分配方
/// 与调用方约定。
#[repr(C)]
pub struct BufferHandle {
    /// 缓冲区起始指针；是否可为 null、对齐要求以及调用期间是否必须有效由跨边界双方约定。
    pub data: *mut u8,
    /// `data` 指向缓冲区的容量，单位为字节。
    pub cap: usize,
}

/// 回收由 [`Box::into_raw`] 交出的 [`BufferHandle`] 句柄。
///
/// 传入 null 时直接返回，不执行任何释放。非 null 时，本函数重新构造 `Box` 并丢弃，
/// 仅释放句柄结构本身，不会释放 `data` 指向的缓冲区。
///
/// # Safety
///
/// - `handle` 必须为 null，或来自以 `Box<BufferHandle>` 分配并通过 [`Box::into_raw`] 得到的指针；
///   不得来自其他分配器、栈上地址或手工构造的地址。
/// - 同一非 null 的 `handle` 只能调用本函数一次。释放后该指针失效，再次传入、解引用或用于
///   重建 `Box` 均属于未定义行为。
/// - 调用本函数前，调用方不得已释放或移动 `handle` 背后的内存；若跨线程移交，调用线程与
///   该指针此前的独占所有权之间必须已完成同步。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    // SAFETY: 调用者按 `# Safety` 保证非 null 的 `handle` 来自 `Box::into_raw` 且只释放一次；
    // 空指针已在上方提前返回，故此处只重建并立即丢弃一个有效的 `Box<BufferHandle>`。
    unsafe {
        drop(Box::from_raw(handle));
    }
}
