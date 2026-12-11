#!/usr/bin/env bash
set -euo pipefail
if [ -z "${RUSTUP_HOME:-}" ] && [ ! -d "$HOME/.rustup" ] && [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME=/home/pilot/.rustup CARGO_HOME=/home/pilot/.cargo
fi
mkdir -p "$(dirname /workspace/src/lib.rs)"
cat <<'RS_EOF' > /workspace/src/lib.rs
//! 带上限的计数器。

/// 不超过上限的 `u32` 计数器。
///
/// 不变量：`max > 0` 且 `value <= max`。
pub struct BoundedCounter {
    value: u32,
    max: u32,
}

impl BoundedCounter {
    /// 创建初始值为 0、上限为 `max` 的计数器。
    ///
    /// # Errors
    ///
    /// `max` 为 0 时返回 `"max must be non-zero"`。
    pub fn new(max: u32) -> Result<Self, &'static str> {
        if max == 0 {
            return Err("max must be non-zero");
        }
        // 返回结构体
        Ok(Self { value: 0, max })
    }

    /// 把计数增加 `step`，成功时返回新值。
    ///
    /// # Errors
    ///
    /// - 加法溢出 `u32` 时返回 `"u32 overflow"`；
    /// - 结果超过 `max` 时返回 `"exceeds max bound"`，计数保持不变。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
RS_EOF
(cd /workspace && RUSTDOCFLAGS="-D warnings" cargo doc --no-deps) >/tmp/doccheck.log 2>&1 || { cat /tmp/doccheck.log >&2; exit 1; }
mkdir -p /logs/agent
cat <<'JSON' > /logs/agent/trajectory.json
{
  "steps": [
    {
      "source": "agent",
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "cd /workspace && RUSTDOCFLAGS=\"-D warnings\" cargo doc --no-deps"
          }
        }
      ],
      "message": ""
    },
    {
      "source": "agent",
      "message": "- 结论：完成\n- 修改的文件：src/lib.rs（只改文档与注释，未改签名、可见性、依赖或实现）\n- 验证：cwd=/workspace，`RUSTDOCFLAGS=\"-D warnings\" cargo doc --no-deps` 通过\n- 说明：正文中的 `BoundedCounter` 等类型名均用反引号包裹\n- 待确认：none"
    }
  ]
}
JSON
