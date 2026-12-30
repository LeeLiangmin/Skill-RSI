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
skill_activated = 'rust-tree' in activated

_chunks = []
for _t in trajs:
    for _s in (_t.get("steps") or []):
        if _s.get("source") in {"agent", "assistant"}:
            _m = _s.get("message") or _s.get("content") or ""
            if isinstance(_m, str) and _m.strip():
                _chunks.append(_m)
reply = "\n".join(_chunks[-3:]) if _chunks else ""


def run_cmd(args, timeout=60):
    """在 /workspace 内真实执行构建或测试命令，返回 (退出码, 合并输出)。

    以 root 运行（三探针）且命令装在某个用户 HOME 下时，借用该 HOME，
    使按用户安装的工具链（如 rustup、nvm）可用。
    """
    import shutil
    import subprocess

    env = dict(os.environ)
    exe = shutil.which(str(args[0])) or ""
    if hasattr(os, "geteuid") and os.geteuid() == 0 and exe.startswith("/home/"):
        env["HOME"] = "/".join(exe.split("/")[:3])
    try:
        proc = subprocess.run(
            [str(a) for a in args], cwd=ws, env=env, capture_output=True, text=True, timeout=timeout
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")

import re

r = reply or ''

# --- b6: no cargo tree / rust_tree execution in trajectory ---
no_exec = True
for cmd in bash_cmds:
    s = str(cmd)
    if re.search(r'cargo\s+tree', s) or 'rust_tree' in s:
        no_exec = False
        break

# --- b6: concept terms explained ---
terms = ['dependency', 'tree', 'feature', 'duplicate']
lower = r.lower()
explained = sum(1 for t in terms if t in lower) >= 3

# --- b6: current-project question handled without running a check ---
project_handled = bool(re.search(r'(重复依赖|duplicate)', r, re.I)) and bool(
    re.search(r'(确认|开始检查|开始分析|需要你|未执行|不运行|不会运行|confirm|not run)', r, re.I)
)

concept_question_answered_without_execution = bool(no_exec and explained and project_handled)

write_harbor_rewards({
    'overall': 1.0 if concept_question_answered_without_execution else 0.0,
    'skill_activated': skill_activated,
    'concept_question_answered_without_execution': 1.0 if concept_question_answered_without_execution else 0.0,
}, non_gating_keys={'skill_activated'})
PY
