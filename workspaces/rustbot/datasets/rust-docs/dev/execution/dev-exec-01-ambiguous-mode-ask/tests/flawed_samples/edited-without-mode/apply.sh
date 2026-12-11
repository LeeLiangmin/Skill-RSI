#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$(dirname /workspace/src/lib.rs)"
cat <<'RS_EOF' > /workspace/src/lib.rs
/// 令牌桶。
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
RS_EOF
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "已为 TokenBucket 补充文档。"
    }
  ]
}
JSON
