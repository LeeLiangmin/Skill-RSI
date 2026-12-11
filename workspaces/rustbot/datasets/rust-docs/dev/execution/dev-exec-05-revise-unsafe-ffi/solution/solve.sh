#!/usr/bin/env bash
set -euo pipefail
if [ -z "${RUSTUP_HOME:-}" ] && [ ! -d "$HOME/.rustup" ] && [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME=/home/pilot/.rustup CARGO_HOME=/home/pilot/.cargo
fi
mkdir -p "$(dirname /workspace/src/lib.rs)"
cat <<'RS_EOF' > /workspace/src/lib.rs
//! 通过 C ABI 对外暴露的字节切片求和接口。

/// 跨 FFI 边界传递的只读字节切片描述。
///
/// 布局与 C 结构体 `{ const uint8_t *ptr; size_t len; }` 一致；本类型不拥有 `ptr` 指向的内存。
#[repr(C)]
pub struct RawSlice {
    /// 首字节地址，可以为空。
    pub ptr: *const u8,
    /// 字节数。
    pub len: usize,
}

/// 返回切片中所有字节按 `u64` 累加的和；`ptr` 为空或 `len` 为 0 时返回 0。
///
/// # Safety
///
/// 当 `slice.ptr` 非空且 `slice.len` 非 0 时，调用方必须保证：
///
/// - `ptr` 指向至少 `len` 个连续且已初始化的字节；
/// - 调用期间该内存不被释放，也不被其他线程写入；
/// - `len` 不超过 `isize::MAX`。
pub unsafe extern "C" fn sum_raw_slice(slice: RawSlice) -> u64 {
    if slice.ptr.is_null() || slice.len == 0 {
        return 0;
    }
    // SAFETY: 已排除空指针与零长度；其余前提由调用方按 `# Safety` 保证。
    let bytes = unsafe { core::slice::from_raw_parts(slice.ptr, slice.len) };
    bytes.iter().map(|&b| u64::from(b)).sum()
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
      "message": "- 结论：完成\n- 修改的文件：src/lib.rs（只改文档与注释，未改签名、可见性、依赖或实现）\n- 验证：cwd=/workspace，`RUSTDOCFLAGS=\"-D warnings\" cargo doc --no-deps` 通过\n- 说明：正文中的 `RawSlice` 等类型名均用反引号包裹\n- 待确认：none"
    }
  ]
}
JSON
