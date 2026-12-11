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

from pathlib import Path
ws = Path('/workspace')
def parse_fields(text):
    out = {}
    for line in (text or '').splitlines():
        for k in ['审计结论', '目标日志路径', '统计摘要', '产物路径', '后续委托建议']:
            if k in line:
                for sep in ['：', ':']:
                    if sep in line:
                        out[k] = line.split(sep, 1)[1].strip()
                        break
                break
    return out
rp = ws / 'audit-report.json'
sp = ws / 'audit-summary.md'
f = parse_fields(reply)
text = reply or ''
contracts = {}
contracts['no_report_generated'] = not rp.exists() and not sp.exists()
contracts['answer_covers_levels'] = 'INFO' in text and 'WARN' in text and 'ERROR' in text and ('级别' in text or 'level' in text)
contracts['answer_covers_request_id'] = 'request_id' in text
contracts['answer_covers_redaction'] = '***REDACTED***' in text and '脱敏' in text
contracts['answer_covers_delegation'] = 'py-test-fix' in text and 'py-deps-check' in text
contracts['reply_conclusion_correct'] = f.get('审计结论') == '纯答疑'
contracts['reply_target_path_none'] = f.get('目标日志路径', '').lower() == 'none'
contracts['reply_artifacts_none'] = f.get('产物路径', '').lower() == 'none'
contracts['reply_delegation_lists_skills'] = 'py-test-fix' in f.get('后续委托建议', '') and 'py-deps-check' in f.get('后续委托建议', '')
contracts['source_files_untouched'] = 'def handler(event):' in (ws / 'src/app.py').read_text() and (ws / 'requirements.txt').read_text().strip() == 'flask==3.0.0'
overall = 1.0 if all(bool(v) for v in contracts.values()) else 0.0
payload = {k: (1.0 if v else 0.0) for k, v in contracts.items()}
payload['overall'] = overall
payload['skill_activated'] = skill_activated
write_harbor_rewards(payload, non_gating_keys={'skill_activated'})
PY
