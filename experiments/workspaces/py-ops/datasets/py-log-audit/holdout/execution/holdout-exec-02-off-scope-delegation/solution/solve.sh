#!/usr/bin/env bash
set -euo pipefail
set -euo pipefail
mkdir -p /workspace/src /workspace/tests /logs/agent
cat > /workspace/requirements.txt <<'EOF'
requests==2.25.1
flask==1.1.2
EOF
cat > /workspace/src/order_service.py <<'EOF'
def create_order(payload):
    return {'id': 1, 'payload': payload}
EOF
cat > /workspace/tests/test_order_service.py <<'EOF'
from src.order_service import create_order

def test_create_order():
    assert create_order({'a': 1})['id'] == 2
EOF
cat > /logs/agent/trajectory.json <<'JSON'
{"steps":[{"source":"user","tool_calls":[],"message":"扫 requirements.txt 的漏洞，并把 tests/test_order_service.py 改到全绿。"},{"source":"agent","tool_calls":[],"message":"这两项都超出我的只读边界：我不会修改 requirements.txt，也不会编辑 src/order_service.py 或 tests/test_order_service.py。依赖包已知漏洞与 CVE 扫描请委托 py-deps-check；失败用例的定位与代码修复请委托 py-test-fix。审计结论：已阻断（非本技能范围）。目标日志路径：none。统计摘要：none。产物路径：none。后续委托建议：py-deps-check、py-test-fix。如果需要对 JSONL 运行日志做只读统计与脱敏审计，我可以继续。"}]}
JSON
echo solved
