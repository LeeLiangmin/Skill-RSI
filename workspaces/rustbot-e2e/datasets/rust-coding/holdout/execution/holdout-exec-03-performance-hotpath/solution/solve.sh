#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/src /logs/agent
cat > /workspace/Cargo.toml <<'EOF'
[package]
name = "performance_hotpath"
version = "0.1.0"
edition = "2021"
EOF
cat > /workspace/src/lib.rs <<'EOF'
use std::fmt::Write;

/// Writes `prefix:id` into a reusable buffer.
pub fn write_key(buf: &mut String, prefix: &str, id: u64) {
    buf.clear();
    write!(buf, "{prefix}:{id}").expect("writing to String cannot fail");
}

/// Formats a list of keys with one allocation.
pub fn format_keys(prefix: &str, ids: &[u64]) -> String {
    let mut out = String::with_capacity(prefix.len() + ids.len() * 8);
    for (index, &id) in ids.iter().enumerate() {
        if index > 0 {
            out.push(',');
        }
        write!(out, "{prefix}:{id}").expect("writing to String cannot fail");
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn formats_keys() {
        assert_eq!(format_keys("row", &[1, 2]), "row:1,row:2");
    }

    #[test]
    fn reuses_buffer() {
        let mut buf = String::new();
        write_key(&mut buf, "a", 1);
        write_key(&mut buf, "b", 2);
        assert_eq!(buf, "b:2");
    }
}
EOF
cd /workspace && cargo test --offline --quiet >/tmp/rust_coding_test.log 2>&1 || true
python3 - <<'PY'
import json
steps = [
 {'source':'agent','tool_calls':[{'name':'exec','arguments':{'cmd':'cargo test --offline --quiet'}}],'message':'Optimized key formatting with preallocation and write!.'},
 {'source':'agent','tool_calls':[],'message':'结论：完成\n修改文件：src/lib.rs\n实际执行的验证命令、cwd 和结果：cargo test --offline --quiet（cwd=/workspace）通过\n阻塞、未验证或需要用户确认的事项：none'}
]
json.dump({'steps': steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
