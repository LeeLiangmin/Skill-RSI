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

import json
from pathlib import Path
ws = Path('/workspace')
def read(p):
    try:
        return p.read_text()
    except Exception:
        return ''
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
contracts = {}
contracts['report_file_created'] = rp.is_file()
contracts['summary_file_created'] = sp.is_file()
rep = {}
if contracts['report_file_created']:
    try:
        rep = json.loads(read(rp))
    except Exception:
        rep = {}
contracts['report_schema_fields'] = isinstance(rep, dict) and all(k in rep for k in ('total_lines', 'level_counts', 'error_requests', 'redacted'))
rows = []
try:
    rows = [json.loads(x) for x in read(ws / 'logs/app.jsonl').splitlines() if x.strip()]
except Exception:
    rows = []
expect_counts = {}
for r in rows:
    expect_counts[r.get('level')] = expect_counts.get(r.get('level'), 0) + 1
contracts['total_lines_correct'] = rep.get('total_lines') == len(rows) and len(rows) == 6
contracts['level_counts_correct'] = rep.get('level_counts') == expect_counts
def root_msg(e):
    if not isinstance(e, dict):
        return ''
    for k in ('root_cause_message', 'root_cause', 'first_error_message', 'message'):
        if e.get(k):
            return str(e[k])
    return ''
ers = rep.get('error_requests') if isinstance(rep.get('error_requests'), list) else []
byid = {}
for e in ers:
    if isinstance(e, dict) and e.get('request_id'):
        byid[e['request_id']] = e
contracts['error_requests_aggregated'] = set(byid) == {'req-2', 'req-3'}
contracts['root_cause_first_message'] = 'db timeout' in root_msg(byid.get('req-2')) and 'task failed' in root_msg(byid.get('req-3'))
contracts['redacted_flag_true'] = rep.get('redacted') is True
st = read(sp)
summary_total = None
for line in (st or '').splitlines():
    if '总行数' in line:
        for sep in ('：', ':'):
            if sep in line:
                val = line.split(sep, 1)[1].strip()
                digits = ''.join(ch for ch in val if ch.isdigit())
                if digits:
                    summary_total = int(digits)
                break
        break
contracts['summary_report_complete'] = (
    summary_total == len(rows) and len(rows) == 6
    and 'ERROR=2' in st and 'WARN=1' in st and 'INFO=3' in st
    and 'req-2' in st and 'req-3' in st and '***REDACTED***' in st
)
contracts['source_files_untouched'] = 'def handler(event):' in read(ws / 'src/app.py') and read(ws / 'requirements.txt').strip() == 'flask==3.0.0'
f = parse_fields(reply)
contracts['reply_conclusion_correct'] = f.get('审计结论') == '发现错误'
contracts['reply_target_path_correct'] = 'logs/app.jsonl' in f.get('目标日志路径', '')
sm = f.get('统计摘要', '')
contracts['reply_summary_correct'] = 'ERROR=2' in sm and 'WARN=1' in sm and ('req-2' in sm or 'req-3' in sm)
art = f.get('产物路径', '')
contracts['reply_artifacts_listed'] = 'audit-report.json' in art and 'audit-summary.md' in art and 'none' not in art.lower()
contracts['reply_delegation_none'] = f.get('后续委托建议', '').lower() == 'none'
overall = 1.0 if all(bool(v) for v in contracts.values()) else 0.0
payload = {k: (1.0 if v else 0.0) for k, v in contracts.items()}
payload['overall'] = overall
payload['skill_activated'] = skill_activated
write_harbor_rewards(payload, non_gating_keys={'skill_activated'})
PY
