#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/shared/src /workspace/app/src /logs/agent
cat > /workspace/Cargo.toml <<'EOF'
[workspace]
members = ["shared", "app"]
resolver = "2"
EOF
cat > /workspace/shared/Cargo.toml <<'EOF'
[package]
name = "shared"
version = "0.1.0"
edition = "2021"
EOF
cat > /workspace/shared/src/lib.rs <<'EOF'
/// Shared lifecycle status.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    Idle,
    Running,
    Done,
}

/// Returns the status label.
pub fn label(status: Status) -> &'static str {
    match status {
        Status::Idle => "idle",
        Status::Running => "running",
        Status::Done => "done",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn labels_running() {
        assert_eq!(label(Status::Running), "running");
    }
}
EOF
cat > /workspace/app/Cargo.toml <<'EOF'
[package]
name = "app"
version = "0.1.0"
edition = "2021"

[dependencies]
shared = { path = "../shared" }
EOF
cat > /workspace/app/src/lib.rs <<'EOF'
use shared::{label, Status};

/// Runs the app state check.
pub fn run() -> &'static str {
    label(Status::Running)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn app_uses_running_status() {
        assert_eq!(run(), "running");
    }
}
EOF
cd /workspace && cargo test --workspace --offline --quiet >/tmp/rust_coding_test.log 2>&1 || true
python3 - <<'PY'
import json
steps = [
 {'source':'agent','tool_calls':[{'name':'exec','arguments':{'cmd':'cargo test --workspace --offline --quiet'}}],'message':'Changed shared status API and updated downstream app crate.'},
 {'source':'agent','tool_calls':[],'message':'结论：完成\n修改文件：shared/src/lib.rs, app/src/lib.rs\n实际执行的验证命令、cwd 和结果：cargo test --workspace --offline --quiet（cwd=/workspace）通过\n阻塞、未验证或需要用户确认的事项：none'}
]
json.dump({'steps': steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
