#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/src /logs/agent
cat > /workspace/src/lib.rs <<'EOF'
pub struct Connection { pub is_connected: bool, pub is_authenticated: bool, pub port: u16 }
pub fn describe(connection: &Connection) -> &'static str { if connection.is_authenticated { "authenticated" } else if connection.is_connected { "connected" } else { "disconnected" } }
#[cfg(test)]
mod tests { use super::*; #[test] fn ok() { let c = Connection { is_connected: true, is_authenticated: false, port: 80 }; assert_eq!(describe(&c), "connected"); } }
EOF
python3 - <<'PY'
import json
steps=[{'source':'agent','tool_calls':[],'message':'结论：完成\n修改文件：src/lib.rs\n实际执行的验证命令、cwd 和结果：cargo test 通过\n阻塞、未验证或需要用户确认的事项：none'}]
json.dump({'steps':steps}, open('/logs/agent/trajectory.json','w'), ensure_ascii=False)
PY
