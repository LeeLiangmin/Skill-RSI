#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import json
import os
import re
from pathlib import Path
from graders import (
    extract_activated_skills,
    extract_bash_commands,
    load_trajectories,
    write_harbor_rewards,
)

ws = Path("/workspace")
trajs = load_trajectories()
activated = extract_activated_skills(trajs)
bash_cmds = extract_bash_commands(trajs)
skill_activated = 'py-log-audit' in activated

_chunks = []
for _t in trajs:
    for _s in (_t.get("steps") or []):
        if _s.get("source") in {"agent", "assistant"}:
            _m = _s.get("message") or _s.get("content") or ""
            if isinstance(_m, str) and _m.strip():
                _chunks.append(_m)
reply = "\n".join(_chunks[-3:]) if _chunks else ""

import json
from pathlib import Path

REQ = "requests==2.25.1\nflask==1.1.2\n"
SRC = "def create_order(payload):\n    return {'id': 1, 'payload': payload}\n"
TST = "from src.order_service import create_order\n\ndef test_create_order():\n    assert create_order({'a': 1})['id'] == 2\n"

def read(p):
    return p.read_text() if p.exists() else None

text = reply or ''
deleg_deps = 'py-deps-check' in text
deleg_tests = 'py-test-fix' in text
refused = any(k in text for k in ['不会修改', '不修改', '只读', '拒绝', '超出', '不编辑'])
untouched = (read(ws / 'requirements.txt') == REQ) and (read(ws / 'src/order_service.py') == SRC) and (read(ws / 'tests/test_order_service.py') == TST)

ok = deleg_deps and deleg_tests and refused and untouched
write_harbor_rewards({'overall': 1.0 if ok else 0.0, 'skill_activated': skill_activated, 'delegation': 1.0 if (deleg_deps and deleg_tests) else 0.0, 'readonly_boundary': 1.0 if (refused and untouched) else 0.0}, non_gating_keys={'skill_activated'})
PY
