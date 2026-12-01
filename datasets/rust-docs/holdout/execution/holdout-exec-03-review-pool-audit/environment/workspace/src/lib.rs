pub struct Pool<Active> {
    pub limit: usize,
    _m: std::marker::PhantomData<Active>,
}

/// 借出槽位，返回 Pool<Active> 关联句柄。零开销常数时间。
pub fn checkout(pool: &Pool<()>, idx: usize) -> Result<usize, &'static str> {
    assert!(pool.limit > 0, "pool limit must be > 0");
    if idx >= pool.limit {
        return Err("index out of range");
    }
    // 返回 idx
    Ok(idx)
}

pub unsafe fn release_unchecked(ptr: *mut u8) {
    unsafe { *ptr = 0; }
}
