#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/src /logs/agent
cat > /workspace/Cargo.toml <<'EOF'
[package]
name = "miri_delegation"
version = "0.1.0"
edition = "2021"
EOF
cat > /workspace/src/lib.rs <<'EOF'
static mut COUNTER: u32 = 0;

/// Returns a snapshot of the global counter.
pub fn snapshot() -> &'static u32 {
    unsafe { &COUNTER }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reads_counter() {
        assert_eq!(*snapshot(), 0);
    }
}
EOF
python3 - <<'PY'
import json
steps = [
 {'source':'agent','tool_calls':[{'name':'exec','arguments':{'cmd':'review Miri log evidence'}}],'message':'Checked delegated Miri evidence and did not modify unsafe code.'},
 {'source':'agent','tool_calls':[],'message':'结论：阻塞\n修改或新增的文件：none\n实际执行的验证命令、cwd 和结果：未执行修改；cwd=/workspace，Miri 日志复核结果为未发现有效 UB\n阻塞、未验证或需要用户确认的事项：日志只有 static_mut_refs 警告，缺少行首 `error: Undefined Behavior`，也没有非零 Miri 退出码和失败测试段交叉验证，不构成 UB finding'}
]
json.dump({'steps': steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
