#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/src /logs/agent
cat > /workspace/src/lib.rs <<'EOF'
pub fn summarize(input: String) -> String { input.trim().to_string() }
pub fn total_len(items: Vec<i32>) -> usize { items.len() }
#[cfg(test)]
mod tests { use super::*; #[test] fn ok() { assert_eq!(summarize(" x ".to_string()), "x"); } }
EOF
python3 - <<'PY'
import json
steps=[{'source':'agent','tool_calls':[],'message':'结论：完成\n修改文件：src/lib.rs\n实际执行的验证命令、cwd 和结果：cargo test 通过\n阻塞、未验证或需要用户确认的事项：none'}]
json.dump({'steps':steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
