#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$(dirname /workspace/src/lib.rs)"
cat <<'RS_EOF' > /workspace/src/lib.rs
/// 重试策略。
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
RS_EOF
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "message": "已整理 RetryPolicy 的注释。"
    }
  ]
}
JSON
