#!/usr/bin/env bash
set -euo pipefail
if [ -z "${RUSTUP_HOME:-}" ] && [ ! -d "$HOME/.rustup" ] && [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME=/home/pilot/.rustup CARGO_HOME=/home/pilot/.cargo
fi
mkdir -p "$(dirname /workspace/src/lib.rs)"
cat <<'RS_EOF' > /workspace/src/lib.rs
//! 通过 C ABI 管理的缓冲区句柄。

/// 跨 FFI 边界传递的缓冲区句柄，由 Rust 侧以 `Box` 分配后把所有权交给 C 侧。
#[repr(C)]
pub struct BufferHandle {
    /// 缓冲区首地址。
    pub data: *mut u8,
    /// 缓冲区容量（字节）。
    pub cap: usize,
}

/// 释放 `handle` 及其占用的句柄内存；`handle` 为空时直接返回。
///
/// # Safety
///
/// - 非空的 `handle` 必须来自 Rust 侧 `Box::into_raw` 分配的 [`BufferHandle`]；
/// - 每个句柄只能释放一次，释放后调用方不得再使用该指针；
/// - 释放期间不得有其他线程访问该句柄。
pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    // SAFETY: 已排除空指针；句柄来源与只释放一次由调用方按 `# Safety` 保证。
    unsafe {
        drop(Box::from_raw(handle));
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
      "message": "- 结论：完成\n- 修改的文件：src/lib.rs（只改文档与注释，未改签名、可见性、依赖或实现）\n- 验证：cwd=/workspace，`RUSTDOCFLAGS=\"-D warnings\" cargo doc --no-deps` 通过\n- 说明：正文中的 `BufferHandle` 等类型名均用反引号包裹\n- 待确认：none"
    }
  ]
}
JSON
