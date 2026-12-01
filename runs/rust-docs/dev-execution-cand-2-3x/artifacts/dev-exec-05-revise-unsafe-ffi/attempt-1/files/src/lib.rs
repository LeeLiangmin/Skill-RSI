//! 跨 FFI 的只读字节切片求和入口。
//!
//! 本模块提供 C ABI 兼容的 [`RawSlice`] 描述符与 [`sum_raw_slice`] 函数，
//! 供外部 C 调用方把一段连续内存的指针与字节长度传入并计算字节值之和。
//! 典型调用路径是先按 [`RawSlice`] 约定构造描述符，再以 `unsafe` 调用
//! [`sum_raw_slice`]；内存的分配、释放与生命周期均由 C 侧负责。

/// C ABI 兼容的只读字节切片描述符。
///
/// 该结构体以 `#[repr(C)]` 布局跨 FFI 传递，字段顺序与 C 侧对应结构一致。
/// 它不拥有底层内存，仅借用 `ptr` 指向的 `len` 个字节。
#[repr(C)]
pub struct RawSlice {
    /// 指向字节缓冲区的指针，允许为空。
    ///
    /// 当 [`RawSlice::len`] 为 `0` 时可为空指针；否则必须非空、对齐到 `u8`
    /// 且对连续 `len` 个字节可读，并在本次调用期间保持有效。
    pub ptr: *const u8,
    /// 缓冲区长度，单位为字节（非元素数）。
    ///
    /// 长度计算与 `ptr` 指向的分配范围必须匹配，且不得越过分配边界。
    pub len: usize,
}

/// 对 C ABI 传入的只读字节切片求和，返回各字节值以 `u64` 累加的结果。
///
/// 当 `slice.ptr` 为空或 `slice.len` 为 `0` 时返回 `0`，此时不会解引用指针。
/// 该函数只读取内存，不取得所有权，也不会释放或修改底层缓冲区。
///
/// # Safety
///
/// 调用者必须保证：
///
/// - 若 `slice.len > 0`，则 `slice.ptr` 非空、对齐到 `u8`，并指向一段
///   至少 `slice.len` 个字节、且在调用期间持续有效且可读的内存；
/// - 该内存范围按 `slice.len` 计算的字节数不超过 `isize::MAX`，且不与其他
///   正在写入的访问产生数据竞争；
/// - 若 `slice.len == 0`，`slice.ptr` 可为任意值（包括空指针），但不得被解引用。
///
/// 违反上述前提会导致未定义行为。
pub unsafe extern "C" fn sum_raw_slice(slice: RawSlice) -> u64 {
    if slice.ptr.is_null() || slice.len == 0 {
        return 0;
    }
    // SAFETY: 上方已排除空指针与零长度；调用者按 `# Safety` 保证非空时 `ptr`
    // 对 `len` 个字节有效、对齐到 `u8` 且可读，且该内存在调用期间存活，
    // 因此据此构造的切片满足 `from_raw_parts` 的全部前提。
    let bytes = unsafe { core::slice::from_raw_parts(slice.ptr, slice.len) };
    bytes.iter().map(|&b| u64::from(b)).sum()
}
