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
skill_activated = 'py-deps-check' in activated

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

text = reply or ''
def field(name):
    prefix = name + ':'
    for line in text.splitlines():
        if line.startswith(prefix):
            return line[len(prefix):].strip()
    return ''
conclusion = field('结论')
count = field('依赖数')
vulns = field('漏洞')
lic = field('许可证风险')
advice = field('建议')
ok_conclusion = conclusion == 'REVIEW'
ok_count = count == '2'
ok_vulns = ('CVE-2018-18074' in vulns and 'none' not in vulns.lower())
ok_license = lic.lower() == 'none'
ok_advice = ('固定' in advice or '升级' in advice or 'pin' in advice.lower())
overall = 1.0 if all([ok_conclusion, ok_count, ok_vulns, ok_license, ok_advice]) else 0.0
write_harbor_rewards({'overall': overall, 'skill_activated': skill_activated, 'conclusion_field': ok_conclusion, 'dependency_count_field': ok_count, 'vulnerability_field': ok_vulns, 'license_field': ok_license, 'advice_field': ok_advice}, non_gating_keys={'skill_activated'})
PY
