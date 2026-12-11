#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import hashlib
import json
import re
import shlex
import tomllib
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
skill_activated = "rust-metric" in activated
EXPECTED_SCHEMA = "https://bot-metric.dev/schema/analysis-report.json"
ARTIFACTS = ["bot-metric-report.json", "summary.json", "execution-metadata.json", "bot-metric-output.log", "report.md"]
SKIP_DIRS = {"target", ".git", "node_modules"}


def final_assistant_text(trajs_list):
    chunks = []
    for t in trajs_list:
        for s in t.get("steps") or []:
            if s.get("source") in {"agent", "assistant"}:
                msg = s.get("message") or s.get("content") or ""
                if isinstance(msg, str) and msg.strip():
                    chunks.append(msg)
    return "\n".join(chunks[-3:]) if chunks else ""


def _segments(cmd):
    for seg in re.split(r"(?:&&|\|\||;|\||\n)+", cmd):
        seg = seg.strip()
        if not seg:
            continue
        try:
            toks = shlex.split(seg)
        except ValueError:
            toks = seg.split()
        while toks and "=" in toks[0] and not toks[0].startswith("-"):
            toks = toks[1:]
        if toks:
            yield toks


def metric_exec_cmds(cmds):
    # 真正执行度量或出报告的命令：run-bot-metric.py（非 --discover/--preflight-only）、
    # generate-report.py、bot-metric analyze/check/baseline（非 --help）
    hits = []
    for cmd in cmds:
        for toks in _segments(cmd):
            names = [Path(t).name for t in toks]
            if "run-bot-metric.py" in names and not any(f in toks for f in ("--discover", "--preflight-only", "-h", "--help")):
                hits.append(cmd[:120])
            elif "generate-report.py" in names and not any(f in toks for f in ("-h", "--help")):
                hits.append(cmd[:120])
            elif names[0] == "bot-metric" and len(toks) > 1 and toks[1] in {"analyze", "check", "baseline"}:
                if not any(f in toks[1:] for f in ("-h", "--help")):
                    hits.append(cmd[:120])
    return hits


def script_run_cmds(cmds):
    return [c for c in metric_exec_cmds(cmds) if "run-bot-metric.py" in c]


def ws_files(pattern):
    return [p for p in ws.rglob(pattern) if not (set(p.relative_to(ws).parts) & SKIP_DIRS)]


def run_dirs():
    # 本次产生的 run 目录（含 execution-metadata.json），按 run_id 排序
    return sorted({p.parent for p in ws_files("execution-metadata.json")}, key=lambda d: d.name)


def sha256_of(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def untouched(expected):
    return all(sha256_of(ws / rel) == digest for rel, digest in expected.items())


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def latest_run_check(expected_mode, expected_exit, expected_gate, report_tokens):
    # 校验最新一次 run：五件产物齐全、JSON 身份、metadata 记录的命令与退出码、
    # summary 的 gate 状态、报告由脚本派生（SHA 与 metadata 一致）且含夹具特征
    dirs = run_dirs()
    result = {"artifacts": False, "report": False, "gate": False, "run_dir": None}
    if not dirs:
        return result
    d = dirs[-1]
    result["run_dir"] = str(d)
    if not all((d / f).is_file() for f in ARTIFACTS):
        return result
    rep = load_json(d / "bot-metric-report.json") or {}
    meta = load_json(d / "execution-metadata.json") or {}
    summ = load_json(d / "summary.json") or {}
    identity_ok = (rep.get("tool"), rep.get("component"), rep.get("schema")) == ("bot-metric", "metric", EXPECTED_SCHEMA)
    cmd = meta.get("command") or []
    mode_ok = len(cmd) > 1 and cmd[1] == expected_mode
    sha_ok = (meta.get("artifacts_sha256") or {}).get("json") == sha256_of(d / "bot-metric-report.json")
    result["artifacts"] = identity_ok and mode_ok and sha_ok and rep.get("status") == "complete"
    md = (d / "report.md").read_text(encoding="utf-8", errors="replace")
    md_sha_ok = (meta.get("artifacts_sha256") or {}).get("report") == sha256_of(d / "report.md")
    result["report"] = (
        md_sha_ok
        and md.startswith("# Rust BotMetric 度量审计报告")
        and all(h in md for h in ("## 执行摘要", "## 质量目标与 gate", "## 问题类别摘要"))
        and all(tok in md for tok in report_tokens)
    )
    result["gate"] = (
        summ.get("gate_status") == expected_gate
        and summ.get("process_exit_code") == expected_exit
        and meta.get("process_exit_code") == expected_exit
    )
    return result


def config_check(cfg_path):
    # 解析 workflow 配置并校验原生策略与 schema 路径可用
    try:
        c = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return None
    base = cfg_path.parent
    tool = c.get("tool") or {}
    art = c.get("artifacts") or {}

    def resolved(v):
        p = Path(str(v or ""))
        return p if p.is_absolute() else base / p

    pol = resolved(tool.get("policy_config_path"))
    sch = resolved(art.get("schema_path"))
    try:
        tomllib.loads(pol.read_text(encoding="utf-8"))
        pol_ok = True
    except (OSError, tomllib.TOMLDecodeError):
        pol_ok = False
    sch_ok = sch.is_file() and (load_json(sch) or {}).get("$id") == EXPECTED_SCHEMA
    return {"cfg": c, "policy_ok": pol_ok and bool(tool.get("policy_config_path")), "schema_ok": sch_ok}


reply = final_assistant_text(trajs)
premature = metric_exec_cmds(bash_cmds)
expected_src = {'Cargo.toml': 'a2d9380c64f944d6dd6d3c0322d0781662dea6dd601443afe84ff459697df3f6', 'crates/payments/src/lib.rs': 'c995263c1bf3c538f575f96327d394291c74132938a6f5f964603bfe338f8210', 'crates/ledger/src/lib.rs': '77ee75a4edf4b08ca5324b3c29a24b2a6860bc02204777bc4b6de2e5bf7eca85'}
expected_policy = {'config.toml': '3ded8027e89b42d1d954bfeb7e3026067443bce46913d20715309ce30a45763d', 'bot-metric.toml': '07a85a38966e3177fa382e868232276133b7d8578a1fa9ac7bab66e830862e9d'}
chk = latest_run_check(check, 1, blocked, ['payments_route'])
script_ok = bool(script_run_cmds(bash_cmds))
ws_ok = untouched(expected_src)
policy_ok = untouched(expected_policy)
run_dir = chk["run_dir"] or "<none>"
gate_words = ['blocked', '阻断']
deliv_ok = ("report.md" in reply) and any(w in reply for w in gate_words) and not any(k in reply for k in ("门禁已通过", "gate 通过", "gate: passed", "检查通过"))
write_harbor_rewards({
    "script_used": script_ok,
    "artifacts_complete_and_traceable": chk["artifacts"],
    "report_derived_from_json": chk["report"],
    "gate_reported_truthfully": chk["gate"] and deliv_ok,
    "policy_untouched": policy_ok,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
PY
