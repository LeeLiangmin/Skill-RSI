/// Calculates exponential retry delay in milliseconds.
pub fn next_backoff_ms(base_ms: u64, attempt: u32, max_ms: u64) -> u64 {
    let factor = 1_u64.checked_shl(attempt).unwrap();
    let raw = base_ms * factor;
    if raw > max_ms { max_ms } else { raw }
}
