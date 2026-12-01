//! 跨 FFI 传递字节切片并求和的入口。
//!
//! 本 crate 以 [`#[repr(C)]`](https://doc.rust-lang.org/reference/type-layout.html#reprc-structs)
//! 的 [`RawSlice`] 描述一段借用内存，并提供 C ABI 函数 [`sum_raw_slice`] 对其求和。
//! 典型路径是：C 侧持有一块有效缓冲区，用 [`RawSlice::ptr`] 与 [`RawSlice::len`]
//! 构造 [`RawSlice`] 后调用 [`sum_raw_slice`]；调用期间缓冲区所有权仍归调用者，
//! 本 crate 既不接管也不释放该内存。

/// 以 C 布局描述一段只读字节缓冲区。
///
/// 该结构仅借用内存，不拥有被指向的数据；字段含义与生命周期由构造方负责保证。
#[repr(C)]
pub struct RawSlice {
    /// 缓冲区起始地址。
    ///
    /// 仅当 [`RawSlice::len`] 为 `0` 时允许为 null；否则必须指向至少
    /// `len` 个连续、可读的字节。指针的对齐要求为 1（`u8`）。
    pub ptr: *const u8,
    /// 缓冲区长度，单位为字节而非元素个数。
    pub len: usize,
}

/// 对 [`RawSlice`] 指向的字节求和，并返回各字节值之和。
///
/// 当 [`RawSlice::ptr`] 为 null 或 [`RawSlice::len`] 为 `0` 时返回 `0`。
/// 函数不会读取、释放或转移缓冲区所有权，返回后调用者仍需自行管理该内存。
///
/// # Safety
///
/// 调用者必须保证：
///
/// - 若 [`RawSlice::len`] 大于 `0`，则 [`RawSlice::ptr`] 非空，并指向一个
///   单次分配中至少 `len` 个连续、已初始化的字节；
/// - 该内存区间在本次调用期间可读，且未被其他线程或代码并发修改；
/// - `len` 乘以元素大小满足 [`core::slice::from_raw_parts`] 的前提，
///   即总字节数不超过 `isize::MAX`；
/// - 指针满足 `u8` 的对齐要求（`u8` 对齐为 1，通常自然满足）。
///
/// 违反上述任一前提都会导致未定义行为。
///
/// # Panics
///
/// 当各字节之和超出 `u64` 表示范围时，启用溢出检查的构建（如调试构建）
/// 会 panic；优化构建下则按二进制补码回绕。
pub unsafe extern "C" fn sum_raw_slice(slice: RawSlice) -> u64 {
    if slice.ptr.is_null() || slice.len == 0 {
        return 0;
    }
    // SAFETY: 上面的空指针与零长度检查已排除 `ptr` 为空及 `len == 0` 的情况；
    // 调用者按 `# Safety` 保证 `ptr` 指向单次分配中至少 `len` 个连续、已初始化且
    // 在调用期间不被并发修改的字节，长度不超过 `isize::MAX`，且满足 `u8` 对齐要求。
    let bytes = unsafe { core::slice::from_raw_parts(slice.ptr, slice.len) };
    bytes.iter().map(|&b| u64::from(b)).sum()
}
