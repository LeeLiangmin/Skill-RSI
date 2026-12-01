pub struct RetryPolicy {
    max_retries: u32,
    base_ms: u64,
}

impl RetryPolicy {
    pub fn new(max_retries: u32, base_ms: u64) -> Self {
        Self { max_retries, base_ms }
    }

    pub fn delay_for(&self, attempt: u32) -> Option<u64> {
        if attempt >= self.max_retries {
            return None;
        }
        self.base_ms.checked_shl(attempt)
    }
}
