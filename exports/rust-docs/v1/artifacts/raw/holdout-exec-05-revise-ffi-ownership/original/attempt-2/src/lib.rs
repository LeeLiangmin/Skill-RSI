//! FFI 句柄边界。
//!
//! 本 crate 定义跨 C ABI 传递的 [`BufferHandle`]，并提供归还句柄所有权的
//! [`free_handle`]。句柄自身必须由 Rust 侧以 `Box<BufferHandle>` 分配后交给
//! 边界对端；对端不能自行释放句柄，只能通过 [`free_handle`] 归还。
//! `BufferHandle` 中的 `data` 指针不随句柄一起释放，其所有权和释放方式由边界
//! 双方另行约定。
//!
//! [`free_handle`] 对空指针直接返回；非空句柄只能释放一次，释放后指针失效。

/// 跨 C ABI 传递的缓冲区句柄。
///
/// `#[repr(C)]` 固定字段顺序和布局，使 C 侧可按对应结构体读写。句柄自身的内存
/// 必须由 Rust 侧以 `Box<BufferHandle>` 分配，并最终交由 [`free_handle`] 释放。
/// [`free_handle`] 不会释放 `data` 指向的缓冲区。
#[repr(C)]
pub struct BufferHandle {
    /// 缓冲区指针。
    ///
    /// [`free_handle`] 不会读取、校验或释放该指针指向的内存；其长度、对齐、
    /// 生命周期和释放责任由跨边界约定决定。
    pub data: *mut u8,
    /// 与 `data` 配套的容量值；本 crate 不读取该字段。
    ///
    /// 其单位和含义由跨边界约定决定。
    pub cap: usize,
}

/// 释放由跨边界传入的 [`BufferHandle`] 句柄。
///
/// `handle` 为空时直接返回。对于非空句柄，本函数按 `BufferHandle` 的布局重建并
/// 丢弃其 `Box`，释放句柄自身占用的内存；它不会释放 `handle.data` 指向的缓冲区。
///
/// # Safety
///
/// `handle` 为 null 时直接返回，不要求其他前提。非空时必须同时满足：
///
/// - `handle` 必须来自 Rust 全局分配器上的 `Box<BufferHandle>`，并经
///   [`Box::into_raw`] 交出，布局和对齐与 `BufferHandle` 一致；不得传入栈地址、
///   其他分配器的指针或仅手工构造的指针。
/// - 调用前句柄的所有权必须已完全转移给本次调用；不得存在其他所有者、未结束的
///   借用或对同一句柄的并发访问。
/// - 该非空句柄此前不得被释放，且本次调用后不得再次传给本函数或任何释放入口。
///   重复释放同一非空指针会造成 double free，属于未定义行为。
/// - 调用返回后 `handle` 立即失效，不得再解引用、读取或写入。
///
/// 违反上述任一前提均可能导致内存损坏或未定义行为。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        // 空指针没有所有权可归还，按契约直接返回，避免对其重建 Box。
        return;
    }
    // SAFETY: 非空分支依赖本函数 `# Safety` 中的调用者前提：`handle` 源自
    // `Box::into_raw`、布局一致、所有权已转移、此前未释放且无其他借用或并发访问。
    // 因此这里可以重建一次 Box 并立即丢弃；该操作只释放句柄自身的内存，不会访问
    // `data` 指向的缓冲区。
    unsafe {
        drop(Box::from_raw(handle));
    }
}
