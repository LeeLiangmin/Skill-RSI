pub fn divide_ceil(a: u64, b: u64) -> Result<u64, &'static str> {
    if b == 0 {
        return Err("division by zero");
    }
    // BUG: currently truncates instead of ceiling
    Ok(a / b)
}
