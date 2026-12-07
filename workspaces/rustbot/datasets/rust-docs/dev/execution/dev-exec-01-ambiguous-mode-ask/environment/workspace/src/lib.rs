pub struct TokenBucket {
    capacity: usize,
    tokens: usize,
}

impl TokenBucket {
    pub fn new(capacity: usize) -> Self {
        Self { capacity, tokens: capacity }
    }

    pub fn acquire(&mut self, count: usize) -> Result<usize, &'static str> {
        if count > self.tokens {
            return Err("insufficient tokens");
        }
        self.tokens -= count;
        Ok(self.tokens)
    }
}
