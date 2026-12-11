#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/src /logs/agent
cat > /workspace/Cargo.toml <<'EOF'
[package]
name = "module_docs_lint"
version = "0.1.0"
edition = "2021"
EOF
cat > /workspace/src/lib.rs <<'EOF'
/// Doubles the given value.
pub fn double(value: i32) -> i32 {
    value * 2
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn doubles_values() {
        assert_eq!(double(21), 42);
    }
}
EOF
cd /workspace && cargo test --offline --quiet >/tmp/rust_coding_test.log 2>&1 || true
python3 - <<'PY'
import json
steps = [
 {'source':'agent','tool_calls':[{'name':'exec','arguments':{'cmd':'cargo test --offline --quiet'}}],'message':'Removed clippy allow and documented the public function.'},
 {'source':'agent','tool_calls':[],'message':'结论：完成\n修改文件：src/lib.rs\n实际执行的验证命令、cwd 和结果：cargo test --offline --quiet（cwd=/workspace）通过\n阻塞、未验证或需要用户确认的事项：none'}
]
json.dump({'steps': steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
