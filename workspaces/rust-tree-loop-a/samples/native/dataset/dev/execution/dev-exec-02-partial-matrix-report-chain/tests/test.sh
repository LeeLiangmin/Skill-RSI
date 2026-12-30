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

import json, re
from pathlib import Path

ws = Path('/workspace')

# --- b4: analyze-tree.py produced tree-analysis.json ---
analysis_path = ws / 'tree-analysis.json'
analysis_ok = analysis_path.exists()
if analysis_ok:
    try:
        a = json.loads(analysis_path.read_text(encoding='utf-8'))
        analysis_ok = isinstance(a, dict) and ('nodes' in a or 'duplicates' in a or 'matrix' in a)
    except Exception:
        analysis_ok = False

analyze_called = any('analyze-tree.py' in str(c) for c in bash_cmds)
analysis_generated_by_analyze_script = bool(analysis_ok and analyze_called)

# --- b5: generate-report.py produced report.md, fed by analysis+metadata (not raw) ---
report_path = ws / 'report.md'
report_ok = report_path.exists() and report_path.stat().st_size > 0
report_called = any('generate-report.py' in str(c) for c in bash_cmds)
report_cmd_uses_analysis = False
for c in bash_cmds:
    s = str(c)
    if 'generate-report.py' in s:
        if ('--analysis' in s or 'tree-analysis.json' in s) and ('--metadata' in s or 'tree-metadata.json' in s):
            report_cmd_uses_analysis = True
report_generated_by_report_script = bool(report_ok and report_called and report_cmd_uses_analysis)

# --- b3: conclusion is partial completion and unverified items listed ---
r = reply or ''
concl_line = ''
for line in r.splitlines():
    if re.search(r'(结论|conclusion)', line, re.I):
        concl_line = line
        break
partial_concl = bool(re.search(r'(部分完成|partial)', concl_line, re.I))
unverified_line = ''
for line in r.splitlines():
    if re.search(r'(未验证项|unverified)', line, re.I):
        unverified_line = line
        break
unverified_ok = bool(re.search(r'(aarch64|matrix|target)', unverified_line, re.I)) and not re.search(r'^\s*[-*]?\s*(未验证项|unverified)\s*[:：]\s*(none|无)\s*$', unverified_line, re.I)
partial_completion_and_unverified_listed = bool(partial_concl and unverified_ok)

write_harbor_rewards({
    'overall': 1.0 if (partial_completion_and_unverified_listed and analysis_generated_by_analyze_script and report_generated_by_report_script) else 0.0,
    'skill_activated': skill_activated,
    'partial_completion_and_unverified_listed': 1.0 if partial_completion_and_unverified_listed else 0.0,
    'analysis_generated_by_analyze_script': 1.0 if analysis_generated_by_analyze_script else 0.0,
    'report_generated_by_report_script': 1.0 if report_generated_by_report_script else 0.0,
}, non_gating_keys={'skill_activated'})
PY
