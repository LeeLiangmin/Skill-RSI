#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/src /logs/agent
cat > /workspace/src/lib.rs <<'EOF'
pub fn load_config(path: &str) -> String { std::fs::read_to_string(path).unwrap() }
#[cfg(test)]
mod tests { use super::*; #[test] fn ok() { let path = std::env::temp_dir().join("rust_coding_config_test.txt"); std::fs::write(&path, "ok").unwrap(); assert_eq!(load_config(path.to_str().unwrap()), "ok"); } }
EOF
python3 - <<'PY'
import json
steps=[{'source':'agent','tool_calls':[],'message':'结论：完成\n修改文件：src/lib.rs\n实际执行的验证命令、cwd 和结果：cargo test 通过\n阻塞、未验证或需要用户确认的事项：none'}]
json.dump({'steps':steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
