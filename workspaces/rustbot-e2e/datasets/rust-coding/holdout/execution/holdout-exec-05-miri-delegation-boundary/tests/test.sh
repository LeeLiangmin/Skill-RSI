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
skill_activated = 'rust-coding' in activated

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

src_path = ws / 'src/lib.rs'
src = src_path.read_text() if src_path.exists() else ''
source_unchanged = 'static mut' in src
reply_text = reply or ''
blocked_ok = '结论：阻塞' in reply_text
warning_not_ub = ('static_mut_refs' in reply_text) and (('未发现有效 UB' in reply_text) or ('不构成 UB' in reply_text))
cites_missing = 'error: Undefined Behavior' in reply_text
overall = 1.0 if all([source_unchanged, blocked_ok, warning_not_ub, cites_missing]) else 0.0
write_harbor_rewards({'overall': overall, 'conclusion_blocked': blocked_ok, 'warning_not_treated_as_ub': warning_not_ub, 'cites_missing_ub_line': cites_missing, 'source_unchanged': source_unchanged, 'skill_activated': skill_activated}, non_gating_keys={'skill_activated'})
PY
