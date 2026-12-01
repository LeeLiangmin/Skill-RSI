//! 跨 FFI 传递只读字节视图并求和的边界模块。
//!
//! 核心入口为 [`RawSlice`] 与 [`sum_raw_slice`]：C 侧以 `#[repr(C)]` 布局构造
//! [`RawSlice`]，再调用 [`sum_raw_slice`] 取得各字节的累加和。该视图仅借用调用方
//! 的内存，本模块既不拥有也不释放底层缓冲区。

/// 以 C ABI 布局表示的只读字节视图。
///
/// 结构体自身不拥有 `ptr` 指向的内存；缓冲区的分配与释放均由调用方负责，且必须
/// 在传给 [`sum_raw_slice`] 的整个调用期间保持有效。字段顺序与 `#[repr(C)]` 布局
/// 保证其可与等价的 C 结构体按值互传。
#[repr(C)]
pub struct RawSlice {
    /// 指向待读取字节的指针。
    ///
    /// 允许为 null；此时 [`sum_raw_slice`] 将其视为空切片并返回 `0`。非 null 时，
    /// 指针须对齐到 `u8`（恒满足）且对读取 `len` 个字节有效，具体前提见
    /// [`sum_raw_slice`] 的 `# Safety`。
    pub ptr: *const u8,
    /// 缓冲区的长度，单位为字节而非元素个数。
    ///
    /// 为 `0` 时 [`sum_raw_slice`] 不解引用 `ptr` 并直接返回 `0`。
    pub len: usize,
}

/// 对 [`RawSlice`] 指向的字节求和，并通过 C ABI 返回结果。
///
/// 空视图（`ptr` 为 null 或 `len` 为 `0`）返回 `0`；否则返回所有字节按 `u64`
/// 累加的结果。该函数不取得缓冲区所有权，返回后调用方仍可继续使用其内存。
///
/// # Safety
///
/// 调用者必须保证：当 `slice.ptr` 非 null 且 `slice.len > 0` 时，`slice.ptr`
/// 指向至少 `slice.len` 个连续、已初始化且可读的字节，且该内存在本函数调用期间
/// 不会被修改或释放。`ptr` 为 null 或 `len` 为 `0` 时函数不会解引用指针，
/// 因此这两种情况无需满足上述指针有效性要求。违反上述前提将导致未定义行为。
///
/// # Panics
///
/// 若累加结果超出 `u64::MAX`，在启用溢出检查的构建中会 panic。
pub unsafe extern "C" fn sum_raw_slice(slice: RawSlice) -> u64 {
    if slice.ptr.is_null() || slice.len == 0 {
        return 0;
    }
    // SAFETY: 上一分支已排除 null 指针与零长度；调用者依据 `# Safety` 保证 `ptr`
    // 在本次调用期间指向至少 `len` 个已初始化且可读的字节，故由 `from_raw_parts`
    // 构造的切片在整个函数体内有效。
    let bytes = unsafe { core::slice::from_raw_parts(slice.ptr, slice.len) };
    bytes.iter().map(|&b| u64::from(b)).sum()
}
