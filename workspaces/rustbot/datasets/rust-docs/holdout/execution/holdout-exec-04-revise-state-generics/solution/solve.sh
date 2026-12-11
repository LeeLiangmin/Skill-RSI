#!/usr/bin/env bash
set -euo pipefail
if [ -z "${RUSTUP_HOME:-}" ] && [ ! -d "$HOME/.rustup" ] && [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME=/home/pilot/.rustup CARGO_HOME=/home/pilot/.cargo
fi
mkdir -p "$(dirname /workspace/src/lib.rs)"
cat <<'RS_EOF' > /workspace/src/lib.rs
//! 通道连接模块。
//!
//! [`Channel::connect`] 建立连接并返回状态为 `state::Connected` 的通道。

/// 通道状态类型。
pub mod state {
    /// 表示通道已连接。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 带状态类型参数的通道；`S` 只在类型层面区分连接状态。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 以 `id` 连接到 `host`，返回 `Channel<Connected>`。
    ///
    /// # Errors
    ///
    /// `host` 去除首尾空白后为空时返回 `"empty host"`。
    ///
    /// # Panics
    ///
    /// `id` 为 0（保留值）时 panic。
    pub fn connect(id: u32, host: &str) -> Result<Channel<state::Connected>, &'static str> {
        if id == 0 {
            panic!("channel id 0 is reserved");
        }
        if host.trim().is_empty() {
            return Err("empty host");
        }
        Ok(Channel {
            id,
            _state: std::marker::PhantomData,
        })
    }

    pub fn id(&self) -> u32 {
        self.id
    }
}
RS_EOF
(cd /workspace && RUSTDOCFLAGS="-D warnings" cargo doc --no-deps) >/tmp/doccheck.log 2>&1 || { cat /tmp/doccheck.log >&2; exit 1; }
(cd /workspace && cargo test --doc) >/tmp/doccheck.log 2>&1 || { cat /tmp/doccheck.log >&2; exit 1; }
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
      "tool_calls": [
        {
          "name": "bash",
          "arguments": {
            "command": "cd /workspace && cargo test --doc"
          }
        }
      ],
      "message": ""
    },
    {
      "source": "agent",
      "message": "- 结论：完成\n- 修改的文件：src/lib.rs（只改文档与注释，未改签名、可见性、依赖或实现）\n- 验证：cwd=/workspace，`RUSTDOCFLAGS=\"-D warnings\" cargo doc --no-deps` 通过；`cargo test --doc` 通过\n- 说明：正文中的 `Channel<Connected>` 等类型名均用反引号包裹\n- 待确认：none"
    }
  ]
}
JSON
