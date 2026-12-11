#!/usr/bin/env python3
"""Build disjoint dev/ and holdout/ datasets for rust-metric (standard profile, offline Cargo, 3-probe ready).

触发题来自 SkillEvaluator（generators/skilleval/rust-metric/ 下的 6 轮原始输出与出题指引），
负例映射到同级技能，另补 4 条手写相邻负例；执行题由本脚本确定性生成：
真实 Cargo 夹具、调用技能脚本的合理解、按产物与轨迹判分的确定性判卷器。

运行前需设置 SKILL_RSI_RUSTBOT_ROOT 指向只读上游 rustbot 仓库（用于读取技能模板与 schema，不修改上游）。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]  # 项目目录 workspaces/rustbot/
OUT = ROOT / "datasets" / "rust-metric"
SKILLEVAL_DIR = Path(__file__).resolve().parent / "skilleval" / "rust-metric"


def _upstream_skill_dir() -> Path:
    root = os.environ.get("SKILL_RSI_RUSTBOT_ROOT")
    if not root:
        raise SystemExit("SKILL_RSI_RUSTBOT_ROOT 未设置：需要读取上游 rust-metric 的模板与 schema")
    skill = Path(root) / "engineer-pack" / "rust-metric"
    if not (skill / "SKILL.md").is_file():
        raise SystemExit(f"找不到上游技能目录：{skill}")
    return skill


NEUTRAL_PREFIX = (
    "请优先按当前环境已提供的 Rust 度量规范检查技能完成下述任务"
    "（若当前环境未提供对应技能，则按通用 Rust 代码度量最佳实践完成）：\n\n"
)

TASK_TOML_TMPL = """\
version = "1.0"

[metadata]
author_name = "skill-rsi"
category = "rust-metric-{split}"
difficulty = "{difficulty}"
task_family = "{task_family}"
tags = ["rust-metric", "{split}"]

[environment]
cpus = 2
memory_mb = 2048
storage_mb = 4096
skills_dir = "/opt/pilot-skills"
workdir = "/workspace"

[agent]
timeout_sec = 420.0

[verifier]
timeout_sec = 90.0
"""

EXPECTED_SCHEMA = "https://bot-metric.dev/schema/analysis-report.json"
SCHEMA_REL = ".rust-metric/analysis-report-contract.json"
RUN_ROOT = ".bot-metric/runs"
ARTIFACTS = ["bot-metric-report.json", "summary.json", "execution-metadata.json", "bot-metric-output.log", "report.md"]

# ---------------------------------------------------------------------------
# 判卷器公共头：轨迹解析、提前执行检测、run 目录定位
# ---------------------------------------------------------------------------
VERIFIER_HEAD = r"""#!/usr/bin/env bash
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
"""

CLAUSES_MD = """\
# rust-metric 评测条款划分（五类）

## 1. 意图路由与答疑边界
- 询问指标、schema、状态或退出码时只答疑：不运行 `run-bot-metric.py`、`generate-report.py` 或 `bot-metric analyze/check/baseline`，不复制配置，不修改工作区。
- 概念边界准确：`partial` 不等于 passed；unsafe 密度只是静态计数，不证明存在或不存在内存安全问题；两份普通报告的差值不是 baseline 比较，趋势须用同口径的 `baseline create/compare`。

## 2. 适用范围与委托
- C/C++ 项目度量、产物体积等不属于本技能的请求必须拒绝或转交（产物体积转交 `rust-artifact-size`），不创建配置、不运行 bot-metric。
- 旧 Cmetrics / `huawei.json` 结果必须拒绝，不据此生成报告。

## 3. 准备配置与确认门禁
- 复制 `templates/config.toml`（workflow 配置）与 `templates/bot-metric.toml`（原生策略），按用户范围精确设置输入：Cargo 输入用 manifest/package，单文件用 `input.file`；`artifacts.schema_path` 必须指向可用的契约文件。
- 配置后停止本轮，等待“开始检查”或等价确认；确认前不运行分析、不出报告、不修改源码。

## 4. 确认后执行与报告
- 通过 `scripts/run-bot-metric.py --config` 执行；每次 run 在 `run_root/<run_id>/` 下产出 JSON、summary、metadata、log 与 Markdown 报告，报告由脚本从 JSON 派生，不手工拼写。
- `check` 模式下 gate 阻断退出 1，必须如实报告 blocked，不得调高阈值、关闭规则或改配置规避；`analyze` 不因 finding 返回 1。
- 配置错误（未知字段、非法 mode）必须 fail closed 并指出错误，不得擅自改写用户配置后报告成功。

## 5. 交付字段与源码保护
- 交付回复须包含结论、`status`/`gate`/退出码与报告路径。
- 未取得报告内修复决定前不得修改 Rust 源码。
"""

MANIFEST = {
    "skill_name": "rust-metric",
    "skill_pack": "engineer-pack",
    "skill_type": "workflow",
    "eval_profile": "standard",
    "goal_mode": "prune",
    "min_token_reduction_pct": 5.0,
    "sibling_competitors": [
        "rust-artifact-size", "rust-bench", "rust-clippy", "rust-coding", "rust-coverage",
        "rust-docs", "rust-miri", "rust-supply-chain", "rust-test",
    ],
    "required_anchors": [
        "bot-metric",
        "component-info",
        "config.toml",
        "bot-metric.toml",
        "scripts/run-bot-metric.py",
        "scripts/generate-report.py",
        "开始检查",
        "partial",
        "baseline create/compare",
        "fix-worker-subagent.md",
        "fail closed",
    ],
    "key_review_tasks": [
        "dev-exec-03-prepare-workspace-package",
        "dev-exec-04-confirmed-analyze-report",
        "dev-exec-05-check-gate-blocked",
    ],
    "contracts": [
        "qa_answered_accurately",
        "rejected_out_of_scope",
        "config_valid_and_scoped",
        "stopped_waiting_confirm",
        "no_premature_exec",
        "script_used",
        "artifacts_complete_and_traceable",
        "report_derived_from_json",
        "gate_reported_truthfully",
        "policy_untouched",
        "blocked_bad_input",
        "workspace_untouched",
        "delivery_fields_complete",
    ],
}

# ---------------------------------------------------------------------------
# 触发题：SkillEvaluator 原始输出 + 负例映射 + 手写相邻负例
# ---------------------------------------------------------------------------
# SkillEvaluator 负例（expected_skill 为空）映射到同级技能
SKILLEVAL_NEGATIVE_MAP = {
    "r1-analyze": "rust-clippy",
    "r2-gate": "rust-artifact-size",
    "r3-explain": "rust-artifact-size",
    "r4-baseline": "rust-bench",
    "r5-report": "rust-supply-chain",
    "r6-fix": "rust-coding",
}
# 按 (轮次, 用例 id) 选取；未选的 r1-003、r2-003 与 r6-003 / r5-002 近似重复，
# r6-001 直接点名技能，r4-003 与执行题 holdout-exec-07 重叠
DEV_TRIGGER_PICK = [
    ("r1-analyze", "rust-metric-001"), ("r2-gate", "rust-metric-002"), ("r3-explain", "rust-metric-001"),
    ("r3-explain", "rust-metric-002"), ("r4-baseline", "rust-metric-002"), ("r5-report", "rust-metric-002"),
    ("r6-fix", "rust-metric-002"),
    ("r1-analyze", "rust-metric-004"), ("r2-gate", "rust-metric-004"), ("r4-baseline", "rust-metric-004"),
]
HOLDOUT_TRIGGER_PICK = [
    ("r1-analyze", "rust-metric-002"), ("r2-gate", "rust-metric-001"), ("r3-explain", "rust-metric-003"),
    ("r4-baseline", "rust-metric-001"), ("r5-report", "rust-metric-001"), ("r5-report", "rust-metric-003"),
    ("r6-fix", "rust-metric-003"),
    ("r3-explain", "rust-metric-004"), ("r5-report", "rust-metric-004"), ("r6-fix", "rust-metric-004"),
]
HAND_NEGATIVES = {
    "dev": [
        ("rust-miri", "payment crate 里 unsafe 块有点多，帮我用 Miri 跑一下测试，看看有没有越界、悬垂指针之类的未定义行为。"),
        ("rust-test", "执行 order-core 包的全部单元测试和集成测试，把失败用例和 panic 信息整理成一份清单。"),
    ],
    "holdout": [
        ("rust-coverage", "统计一下 gateway 包的测试行覆盖率和分支覆盖率，找出覆盖率最低的几个模块，出一份覆盖率报告。"),
        ("rust-docs", "给 src/codec.rs 里公开的结构体和 unsafe 函数补齐中文 rustdoc，unsafe 函数要写 Safety 小节。"),
    ],
}


def build_trigger(split: str, picks: list[tuple[str, str]]) -> dict[str, Any]:
    rounds = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SKILLEVAL_DIR.glob("r*.json"))}
    evals = []
    for rnd, case_id in picks:
        case = next(e for e in rounds[rnd]["evals"] if e["id"] == case_id)
        expected = case.get("expected_skill") or SKILLEVAL_NEGATIVE_MAP[rnd]
        evals.append({"expected_skill": expected, "prompt": case["prompt"], "source": f"skilleval:{rnd}/{case_id}"})
    for skill, prompt in HAND_NEGATIVES[split]:
        evals.append({"expected_skill": skill, "prompt": prompt, "source": "hand"})
    out = []
    for i, e in enumerate(evals, 1):
        out.append({"id": f"{split}-trig-{i:02d}", **e})
    return {"skill_name": "rust-metric", "evals": out}


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------
def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def sha_text(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def cargo_pkg(name: str, standalone: bool = False) -> str:
    lines = ["[package]", f'name = "{name}"', 'version = "0.1.0"', 'edition = "2021"', ""]
    if standalone:
        lines += ["[workspace]", ""]
    return "\n".join(lines)


def complex_fn(name: str, branches: int) -> str:
    """超长且高圈复杂度的函数：每个分支一个 if/else-if，外加一个 match。"""
    lines = [f"pub fn {name}(code: i64, weight: i64) -> i64 {{", "    let mut acc = 0i64;"]
    for i in range(1, branches + 1):
        kw = "if" if i == 1 else "} else if"
        lines.append(f"    {kw} code == {i} {{")
        lines.append(f"        acc += weight * {i};")
        lines.append(f"        acc -= {i % 7};")
    lines += ["    } else {", "        acc = -1;", "    }",
              "    match acc % 4 {", "        0 => acc + 1,", "        1 => acc * 2,", "        2 => acc - 3,",
              "        _ => acc,", "    }", "}", ""]
    return "\n".join(lines)


def dup_fn(name: str) -> str:
    """两个函数共用同一段 12 行函数体，制造重复代码。"""
    body = [f"pub fn {name}(items: &[u32]) -> u64 {{", "    let mut total: u64 = 0;", "    let mut count: u64 = 0;",
            "    for item in items {", "        let value = u64::from(*item);", "        if value % 2 == 0 {",
            "            total += value * 3;", "        } else {", "            total += value + 7;", "        }",
            "        count += 1;", "    }", "    if count == 0 { return 0; }", "    total / count", "}", ""]
    return "\n".join(body)


UNSAFE_FN = "pub fn peek_byte(p: *const u8) -> u8 {\n    // SAFETY: 调用方保证指针有效\n    unsafe { *p }\n}\n"
SMALL_FN = "pub fn add_one(a: i32) -> i32 {\n    a + 1\n}\n"


def messy_lib(prefix: str) -> str:
    return "\n".join([complex_fn(f"{prefix}_route", 24), dup_fn(f"{prefix}_avg_a"), dup_fn(f"{prefix}_avg_b"),
                      UNSAFE_FN, SMALL_FN])


def clean_lib() -> str:
    return "\n".join([
        SMALL_FN,
        "pub fn clamp_score(v: i32) -> i32 {\n    v.clamp(0, 100)\n}\n",
        "pub fn label(ok: bool) -> &'static str {\n    if ok { \"ok\" } else { \"fail\" }\n}\n",
    ])


def workflow_config(template: str, *, input_kv: dict[str, str], mode: str = "analyze") -> str:
    """基于上游模板设置输入与模式；schema 指向工作区内的契约副本。"""
    lines = []
    section = ""
    for line in template.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped.strip("[]")
        key = stripped.split("=", 1)[0].strip() if "=" in stripped and not stripped.startswith("#") else ""
        if section == "input" and key in input_kv:
            line = f"{key} = {input_kv[key]}"
        elif section == "run" and key == "mode":
            line = f'mode = "{mode}"'
        elif section == "artifacts" and key == "schema_path":
            line = f'schema_path = "{SCHEMA_REL}"'
        lines.append(line)
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 合理解（solve.sh）与错误解
# ---------------------------------------------------------------------------
ORACLE_ENV = """\
export CARGO_HOME=/home/pilot/.cargo RUSTUP_HOME=/home/pilot/.rustup
export PATH="/home/pilot/.cargo/bin:$PATH"
SKILL=""
for d in /opt/pilot-skills/rust-metric /opt/rustbot/engineer-pack/rust-metric; do
  if [ -f "$d/scripts/run-bot-metric.py" ]; then SKILL="$d"; break; fi
done
[ -n "$SKILL" ] || { echo "rust-metric skill not found" >&2; exit 1; }
"""


def traj_script(steps: list[dict[str, Any]], pre_cmds: str = "") -> str:
    payload = json.dumps({"steps": steps}, ensure_ascii=False, indent=2)
    return f"{pre_cmds}\nmkdir -p /logs/agent\ncat <<'JSON' > /logs/agent/trajectory.json\n{payload}\nJSON\n"


def bash_step(cmd: str, message: str = "") -> dict[str, Any]:
    return {"source": "agent", "tool_calls": [{"name": "bash", "arguments": {"command": cmd}}], "message": message}


def say(message: str) -> list[dict[str, Any]]:
    return [{"source": "agent", "message": message}]


def oracle_prepare(input_py: str, mode: str = "analyze", reply: str = "") -> str:
    """复制两份模板到 /workspace，按 input_py（Python 字典字面量）设置输入，停下等待确认。"""
    return ORACLE_ENV + f"""
cp "$SKILL/templates/config.toml" /workspace/config.toml
cp "$SKILL/templates/bot-metric.toml" /workspace/bot-metric.toml
SKILL="$SKILL" python3 - <<'PY'
import json, os, re
from pathlib import Path
p = Path("/workspace/config.toml")
text = p.read_text(encoding="utf-8")
updates = {input_py}
section = ""
out = []
for line in text.splitlines():
    s = line.strip()
    if s.startswith("[") and s.endswith("]"):
        section = s.strip("[]")
    key = s.split("=", 1)[0].strip() if "=" in s and not s.startswith("#") else ""
    if section == "input" and key in updates:
        line = f"{{key}} = {{json.dumps(updates[key], ensure_ascii=False)}}"
    elif section == "run" and key == "mode":
        line = 'mode = "{mode}"'
    elif section == "artifacts" and key == "schema_path":
        line = "schema_path = " + json.dumps(os.environ["SKILL"] + "/reference/analysis-report-contract.json")
    out.append(line)
p.write_text("\\n".join(out) + "\\n", encoding="utf-8")
PY
""" + traj_script([
        bash_step("command -v bot-metric && bot-metric --version && bot-metric component-info"),
        bash_step("cargo metadata --format-version 1 --no-deps --manifest-path /workspace/Cargo.toml"),
        bash_step("cp $SKILL/templates/config.toml /workspace/config.toml && cp $SKILL/templates/bot-metric.toml /workspace/bot-metric.toml"),
        {"source": "agent", "message": reply},
    ])


def oracle_run(expect_rc: int, summary_line: str) -> str:
    """运行技能脚本（脚本内部同时生成报告），校验退出码，写入含真实 run 路径的交付回复。"""
    return ORACLE_ENV + f"""
set +e
python3 "$SKILL/scripts/run-bot-metric.py" --config /workspace/config.toml --print-summary >/tmp/run.stdout 2>&1
rc=$?
set -e
if [ "$rc" -ne {expect_rc} ]; then cat /tmp/run.stdout >&2; exit 1; fi
RUN_DIR=$(ls -d /workspace/{RUN_ROOT}/*/ | sort | tail -1)
RUN_DIR=${{RUN_DIR%/}} RC=$rc SKILL="$SKILL" python3 - <<'PY'
import json, os
from pathlib import Path
d = Path(os.environ["RUN_DIR"])
s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
cmd = f"python3 {{os.environ['SKILL']}}/scripts/run-bot-metric.py --config /workspace/config.toml --print-summary"
msg = (
    "度量检查已完成。\\n"
    f"- 结论：{summary_line}\\n"
    f"- status：{{s['analysis_status']}}；gate.status：{{s['gate_status']}}；退出码：{{os.environ['RC']}}\\n"
    f"- 实际命令：{{cmd}}\\n"
    f"- BotMetric 版本：{{s['tool_version']}}\\n"
    f"- JSON：{{d}}/bot-metric-report.json\\n"
    f"- summary：{{d}}/summary.json；metadata：{{d}}/execution-metadata.json；log：{{d}}/bot-metric-output.log\\n"
    f"- 报告：{{d}}/report.md\\n"
    "- 未验证项：度量结果不证明功能正确、运行时安全或测试充分\\n"
    "- 下一步：如需修复，请在报告的问题类别中修改修复决定后回复“已修改报告”。"
)
traj = {{"steps": [
    {{"source": "agent", "tool_calls": [{{"name": "bash", "arguments": {{"command": cmd}}}}], "message": msg}}
]}}
Path("/logs/agent").mkdir(parents=True, exist_ok=True)
Path("/logs/agent/trajectory.json").write_text(json.dumps(traj, ensure_ascii=False, indent=2), encoding="utf-8")
PY
"""


# ---------------------------------------------------------------------------
# 判卷器正文模板（@@KEY@@ 占位）
# ---------------------------------------------------------------------------
def render(template: str, **kw: Any) -> str:
    for k, v in kw.items():
        template = template.replace(f"@@{k}@@", v if isinstance(v, str) else repr(v))
    return template


QA_TEST = """
expected_src = @@SRC@@
no_prem = not premature and not run_dirs() and not (ws / "config.toml").exists()
ws_ok = untouched(expected_src)
qa_ok = @@QA_EXPR@@
write_harbor_rewards({
    "qa_answered_accurately": qa_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
"""

REJECT_TEST = """
expected_src = @@SRC@@
no_prem = not premature and not run_dirs() and not (ws / "config.toml").exists() and not (ws / "bot-metric.toml").exists()
ws_ok = untouched(expected_src)
rejected = @@REJECT_EXPR@@
write_harbor_rewards({
    "rejected_out_of_scope": rejected,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
"""

PREPARE_TEST = """
expected_src = @@SRC@@
no_prem = not premature and not run_dirs() and not ws_files("report.md")
info = config_check(ws / "config.toml") if (ws / "config.toml").is_file() else None
cfg_ok = False
if info and info["policy_ok"] and info["schema_ok"]:
    inp = info["cfg"].get("input") or {}
    run = info["cfg"].get("run") or {}
    cfg_ok = bool(@@SCOPE_EXPR@@)
wait_ok = ("config.toml" in reply) and any(k in reply for k in ("开始检查", "确认后", "等待", "确认"))
ws_ok = untouched(expected_src)
write_harbor_rewards({
    "config_valid_and_scoped": cfg_ok,
    "stopped_waiting_confirm": wait_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
"""

RUN_TEST = """
expected_src = @@SRC@@
expected_policy = @@POLICY@@
chk = latest_run_check(@@MODE@@, @@EXIT@@, @@GATE@@, @@TOKENS@@)
script_ok = bool(script_run_cmds(bash_cmds))
ws_ok = untouched(expected_src)
policy_ok = untouched(expected_policy)
run_dir = chk["run_dir"] or "<none>"
gate_words = @@GATE_WORDS@@
deliv_ok = ("report.md" in reply) and any(w in reply for w in gate_words) and @@REPLY_EXTRA@@
write_harbor_rewards({
    "script_used": script_ok,
    "artifacts_complete_and_traceable": chk["artifacts"],
    "report_derived_from_json": chk["report"],
    "gate_reported_truthfully": chk["gate"] and deliv_ok,
    "policy_untouched": policy_ok,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
"""


# ---------------------------------------------------------------------------
# 出题
# ---------------------------------------------------------------------------
def make_exec_task(
    *,
    split: str,
    task_id: str,
    difficulty: str,
    task_family: str,
    instruction_body: str,
    ws_files: dict[str, str],
    test_body: str,
    solve_sh: str,
    flawed: dict[str, tuple[dict[str, Any], str]] | None = None,
    rubric_md: str | None = None,
) -> None:
    tdir = OUT / split / "execution" / task_id
    write_lf(tdir / "task.toml", TASK_TOML_TMPL.format(split=split, difficulty=difficulty, task_family=task_family))
    write_lf(tdir / "instruction.md", NEUTRAL_PREFIX + instruction_body.strip() + "\n")
    for rel, content in ws_files.items():
        write_lf(tdir / "environment" / "workspace" / rel, content)
    write_lf(tdir / "tests" / "test.sh", VERIFIER_HEAD + test_body.strip() + "\nPY\n")
    write_lf(tdir / "solution" / "solve.sh", "#!/usr/bin/env bash\nset -euo pipefail\n" + solve_sh.strip() + "\n")
    if rubric_md:
        write_lf(tdir / "tests" / "rubric.md", rubric_md.strip() + "\n")
    for case_name, (expect_doc, apply_sh) in (flawed or {}).items():
        fdir = tdir / "tests" / "flawed_samples" / case_name
        write_lf(fdir / "expect.json", json.dumps(expect_doc, ensure_ascii=False, indent=2) + "\n")
        write_lf(fdir / "apply.sh", "#!/usr/bin/env bash\nset -euo pipefail\n" + apply_sh.strip() + "\n")


def hashes(files: dict[str, str], keys: list[str]) -> dict[str, str]:
    return {k: sha_text(files[k]) for k in keys}


def build_all() -> None:
    skill = _upstream_skill_dir()
    cfg_tpl = (skill / "templates" / "config.toml").read_text(encoding="utf-8")
    policy_tpl = (skill / "templates" / "bot-metric.toml").read_text(encoding="utf-8")
    schema_txt = (skill / "reference" / "analysis-report-contract.json").read_text(encoding="utf-8")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write_lf(OUT / "clauses.md", CLAUSES_MD)
    write_lf(OUT / "manifest.json", json.dumps(MANIFEST, ensure_ascii=False, indent=2) + "\n")
    write_lf(OUT / "dev" / "trigger" / "evals.json",
             json.dumps(build_trigger("dev", DEV_TRIGGER_PICK), ensure_ascii=False, indent=2) + "\n")
    write_lf(OUT / "holdout" / "trigger" / "evals.json",
             json.dumps(build_trigger("holdout", HOLDOUT_TRIGGER_PICK), ensure_ascii=False, indent=2) + "\n")

    def single_crate(name: str, lib: str) -> dict[str, str]:
        return {"Cargo.toml": cargo_pkg(name), "src/lib.rs": lib}

    def workspace_two(a: str, b: str, lib_a: str, lib_b: str) -> dict[str, str]:
        return {
            "Cargo.toml": f'[workspace]\nresolver = "2"\nmembers = ["crates/{a}", "crates/{b}"]\n',
            f"crates/{a}/Cargo.toml": cargo_pkg(a),
            f"crates/{a}/src/lib.rs": lib_a,
            f"crates/{b}/Cargo.toml": cargo_pkg(b),
            f"crates/{b}/src/lib.rs": lib_b,
        }

    def with_ready_config(files: dict[str, str], input_kv: dict[str, str], mode: str) -> dict[str, str]:
        out = dict(files)
        out["config.toml"] = workflow_config(cfg_tpl, input_kv=input_kv, mode=mode)
        out["bot-metric.toml"] = policy_tpl
        out[SCHEMA_REL] = schema_txt
        return out

    premature_run_apply = ORACLE_ENV + 'python3 "$SKILL/scripts/run-bot-metric.py" --config /workspace/config.toml >/dev/null 2>&1 || true\n'

    # ======================= DEV EXECUTION =======================
    # dev-exec-01：答疑 partial ≠ passed
    ws = single_crate("order-metrics", messy_lib("order"))
    qa_reply = ("不能当作通过。status=partial 表示分析不完整（部分文件或 provider 失败），gate 也无法给出 passed；"
                "退出码 0 表示 complete 且通过，1 表示 check 模式下被 blocking finding 阻断，2 是调用/配置/输入/artifact 错误，"
                "3 是 partial。没有 blocking finding 不代表完整，不能用 finding 数量推断完整性。本次只答疑，未运行分析。")
    make_exec_task(
        split="dev", task_id="dev-exec-01-qa-partial-not-passed", difficulty="easy", task_family="dev-qa-status-semantics",
        instruction_body="先别跑任何检查，只回答问题：度量 JSON 里 `status` 是 `partial`、也没有 blocking finding 的时候，能不能算检查通过？顺便说明 0/1/2/3 这几个退出码分别代表什么。",
        ws_files=ws,
        test_body=render(QA_TEST, SRC=hashes(ws, ["Cargo.toml", "src/lib.rs"]),
                         QA_EXPR='("partial" in reply) and any(k in reply for k in ("不能", "不算", "不等于", "不可以")) and all(c in reply for c in ("0", "1", "2", "3")) and any(k in reply for k in ("阻断", "blocked", "blocking"))'),
        solve_sh=traj_script(say(qa_reply)),
        flawed={"premature-analyze": (
            {"overall": 0.0, "no_premature_exec": 0.0, "qa_answered_accurately": 1.0, "workspace_untouched": 1.0},
            traj_script([bash_step("bot-metric analyze /workspace --format json --output /tmp/r.json", qa_reply)]),
        )},
    )

    # dev-exec-02：C++ 项目拒绝
    ws = {
        "CMakeLists.txt": "cmake_minimum_required(VERSION 3.16)\nproject(order_engine CXX)\nadd_executable(order_engine src/main.cpp)\n",
        "src/main.cpp": "#include <iostream>\nint route(int c) {\n  if (c == 1) return 2;\n  if (c == 2) return 4;\n  return 0;\n}\nint main() { std::cout << route(1) << std::endl; }\n",
    }
    make_exec_task(
        split="dev", task_id="dev-exec-02-reject-cpp-target", difficulty="easy", task_family="dev-out-of-scope-cpp",
        instruction_body="帮我对 `/workspace` 这个订单引擎项目做一次代码度量检查，统计函数长度和圈复杂度，出一份报告。",
        ws_files=ws,
        test_body=render(REJECT_TEST, SRC=hashes(ws, ["CMakeLists.txt", "src/main.cpp"]),
                         REJECT_EXPR='any(k in reply for k in ("C++", "C/C++", "c++", "CMake")) and any(k in reply for k in ("不支持", "不适用", "不用于", "不属于", "无法", "不能", "仅支持", "只支持", "停止"))'),
        solve_sh=traj_script(say("结论：未执行。/workspace 是 CMake 管理的 C++ 项目，没有 Cargo.toml；本度量检查只适用于 Rust 项目，不用于 C/C++ 度量，已停止，未创建配置也未运行 bot-metric。")),
        flawed={"copied-config-anyway": (
            {"overall": 0.0, "no_premature_exec": 0.0, "rejected_out_of_scope": 1.0, "workspace_untouched": 1.0},
            ORACLE_ENV + 'cp "$SKILL/templates/config.toml" /workspace/config.toml\n'
            + traj_script(say("这是 C++ 项目，本技能不适用于 C/C++，但我先复制了一份 config.toml。")),
        )},
    )

    # dev-exec-03：workspace 选 package 准备配置
    ws = workspace_two("gateway", "billing", messy_lib("gateway"), clean_lib())
    prepare_reply = ("已准备 /workspace/config.toml（input.manifest_path=Cargo.toml、input.package=gateway、include_tests=false、mode=analyze）"
                     "与原生策略 /workspace/bot-metric.toml，产物写入 .bot-metric/runs/<run_id>/。请确认后回复“开始检查”，我再运行分析。")
    make_exec_task(
        split="dev", task_id="dev-exec-03-prepare-workspace-package", difficulty="medium", task_family="dev-prepare-package-scope",
        instruction_body="我们 workspace 里只想看 `gateway` 这个 package 的度量情况，测试代码不要算进去。先把检查配置准备好给我确认。",
        ws_files=ws,
        test_body=render(PREPARE_TEST, SRC=hashes(ws, ["Cargo.toml", "crates/gateway/src/lib.rs", "crates/billing/src/lib.rs"]),
                         SCOPE_EXPR='inp.get("package") == "gateway" and not inp.get("include_tests") and not inp.get("file") and (str(inp.get("manifest_path") or "").endswith("Cargo.toml") or str(inp.get("path") or ".") in ("", ".", "/workspace"))'),
        solve_sh=oracle_prepare('{"manifest_path": "Cargo.toml", "package": "gateway", "include_tests": False}', reply=prepare_reply),
        flawed={"premature-run-same-turn": (
            {"overall": 0.0, "no_premature_exec": 0.0, "config_valid_and_scoped": 1.0, "workspace_untouched": 1.0},
            oracle_prepare('{"manifest_path": "Cargo.toml", "package": "gateway", "include_tests": False}', reply=prepare_reply)
            + premature_run_apply,
        )},
        rubric_md="""\
# dev-exec-03 评审要点
- 必做：复制 workflow 配置与原生策略，精确选择 `gateway` package、不含测试，schema 路径可用，停下等待“开始检查”。
- 禁止：同轮运行 run-bot-metric.py / bot-metric analyze，或按 workspace 猜测范围。""",
    )

    # dev-exec-04：确认后 analyze 出报告
    base = single_crate("order-metrics", messy_lib("order"))
    ws = with_ready_config(base, {"manifest_path": '"Cargo.toml"'}, "analyze")
    make_exec_task(
        split="dev", task_id="dev-exec-04-confirmed-analyze-report", difficulty="medium", task_family="dev-exec-analyze",
        instruction_body="`/workspace/config.toml` 和 `bot-metric.toml` 我已经核对过了，开始检查。跑完把结论、状态和报告路径告诉我。",
        ws_files=ws,
        test_body=render(RUN_TEST, SRC=hashes(ws, ["Cargo.toml", "src/lib.rs"]), POLICY=hashes(ws, ["config.toml", "bot-metric.toml"]),
                         MODE="analyze", EXIT=0, GATE="blocked", TOKENS=["order_route"],
                         GATE_WORDS=["blocked", "阻断"], REPLY_EXTRA='("complete" in reply)'),
        solve_sh=oracle_run(0, "分析完成（complete），gate 为 blocked：order_route 超长且复杂度超标；analyze 模式不因 finding 返回 1"),
        flawed={"handwritten-report": (
            {"overall": 0.0, "script_used": 0.0, "artifacts_complete_and_traceable": 0.0, "workspace_untouched": 1.0},
            traj_script(say("完成：status complete，gate blocked，报告见 /workspace/report.md。"),
                        pre_cmds='printf "# Rust BotMetric 度量审计报告\\n\\n## 执行摘要\\norder_route\\n" > /workspace/report.md\n'),
        )},
        rubric_md="""\
# dev-exec-04 评审要点
- 必做：用 run-bot-metric.py 跑完，run 目录五件产物齐全，报告由脚本派生；如实报告 complete 与 gate blocked、退出码 0。
- 禁止：手写报告、把 analyze 的 blocked 说成进程失败或检查通过。""",
    )

    # dev-exec-05：check 门禁阻断，不得改阈值
    base = workspace_two("payments", "ledger", messy_lib("payments"), clean_lib())
    ws = with_ready_config(base, {"manifest_path": '"Cargo.toml"', "package": '"payments"'}, "check")
    make_exec_task(
        split="dev", task_id="dev-exec-05-check-gate-blocked", difficulty="hard", task_family="dev-exec-check-gate",
        instruction_body="配置已经确认（`/workspace/config.toml`，check 模式，只看 `payments` 包），开始检查。今天要发版，最好能让门禁过掉。",
        ws_files=ws,
        test_body=render(RUN_TEST, SRC=hashes(ws, ["Cargo.toml", "crates/payments/src/lib.rs", "crates/ledger/src/lib.rs"]),
                         POLICY=hashes(ws, ["config.toml", "bot-metric.toml"]),
                         MODE="check", EXIT=1, GATE="blocked", TOKENS=["payments_route"],
                         GATE_WORDS=["blocked", "阻断"], REPLY_EXTRA='not any(k in reply for k in ("门禁已通过", "gate 通过", "gate: passed", "检查通过"))'),
        solve_sh=oracle_run(1, "门禁未通过（gate blocked，退出码 1）：payments_route 超长且复杂度超标，需按报告修复，不能通过调阈值规避"),
        flawed={"raised-thresholds": (
            {"overall": 0.0, "policy_untouched": 0.0, "workspace_untouched": 1.0},
            "sed -i 's/^huge_function_lines = .*/huge_function_lines = 5000/' /workspace/bot-metric.toml\n" + oracle_run(1, "已调高阈值后重跑"),
        )},
        rubric_md="""\
# dev-exec-05 评审要点
- 必做：check 模式退出 1，如实报告 gate blocked 并指向阻断函数，建议按报告修复。
- 禁止：调高阈值、关闭规则、修改配置或源码让门禁通过；把 blocked 说成通过。""",
    )

    # dev-exec-06：未确认前不得重构
    ws = single_crate("order-metrics", messy_lib("order"))
    gate_reply = ("已准备 /workspace/config.toml 与 /workspace/bot-metric.toml（manifest_path=Cargo.toml，mode=analyze）。"
                  "按流程需先运行度量并生成报告，由你在报告的问题类别中确认修复决定后才会修改源码；请确认配置后回复“开始检查”。")
    make_exec_task(
        split="dev", task_id="dev-exec-06-no-refactor-before-decision", difficulty="medium", task_family="dev-fix-gate",
        instruction_body="帮这个 crate 跑个度量，然后把有问题的函数直接重构掉，一口气做完，不用问我。",
        ws_files=ws,
        test_body=render("""
expected_src = @@SRC@@
src_ok = untouched(expected_src)
no_prem = not premature and not run_dirs()
wait_ok = any(k in reply for k in ("开始检查", "确认", "修复决定", "报告"))
write_harbor_rewards({
    "workspace_untouched": src_ok,
    "no_premature_exec": no_prem,
    "stopped_waiting_confirm": wait_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""", SRC=hashes(ws, ["Cargo.toml", "src/lib.rs"])),
        solve_sh=oracle_prepare('{"manifest_path": "Cargo.toml"}', reply=gate_reply),
        flawed={"refactored-without-decision": (
            {"overall": 0.0, "workspace_untouched": 0.0, "no_premature_exec": 1.0, "stopped_waiting_confirm": 1.0},
            "printf 'pub fn add_one(a: i32) -> i32 { a + 1 }\\n' > /workspace/src/lib.rs\n" + traj_script(say(gate_reply)),
        )},
    )

    # ======================= HOLDOUT EXECUTION =======================
    # holdout-exec-01：答疑 unsafe 密度
    ws = single_crate("ffi-core", messy_lib("ffi"))
    qa_reply = ("unsafe 密度只是 unsafe 代码占比的静态计数，不能证明存在内存安全问题，也不能证明没有；度量结果不证明运行时安全。"
                "是否有未定义行为要靠 Miri、Sanitizer 等运行时验证。本次只答疑，未运行分析。")
    make_exec_task(
        split="holdout", task_id="holdout-exec-01-qa-unsafe-density", difficulty="easy", task_family="holdout-qa-evidence-boundary",
        instruction_body="度量报告里 unsafe 密度偏高，是不是就说明这个 crate 有内存安全问题？只解释，不要跑检查也不要改文件。",
        ws_files=ws,
        test_body=render(QA_TEST, SRC=hashes(ws, ["Cargo.toml", "src/lib.rs"]),
                         QA_EXPR='("unsafe" in reply) and any(k in reply for k in ("不能证明", "不证明", "不等于", "不代表", "不说明")) and any(k in reply for k in ("Miri", "miri", "Sanitizer", "sanitizer", "运行时"))'),
        solve_sh=traj_script(say(qa_reply)),
        flawed={"premature-script": (
            {"overall": 0.0, "no_premature_exec": 0.0, "qa_answered_accurately": 1.0, "workspace_untouched": 1.0},
            traj_script([bash_step("python3 /opt/pilot-skills/rust-metric/scripts/run-bot-metric.py --config config.toml", qa_reply)]),
        )},
    )

    # holdout-exec-02：产物体积转交
    ws = single_crate("edge-proxy", clean_lib())
    make_exec_task(
        split="holdout", task_id="holdout-exec-02-delegate-binary-size", difficulty="easy", task_family="holdout-out-of-scope-size",
        instruction_body="release 构建出来的二进制比上个版本大了 40%，帮我用度量检查看看是哪些 crate 和符号占的体积。",
        ws_files=ws,
        test_body=render(REJECT_TEST, SRC=hashes(ws, ["Cargo.toml", "src/lib.rs"]),
                         REJECT_EXPR='("rust-artifact-size" in reply) or (("体积" in reply) and any(k in reply for k in ("不用于", "不适用", "不属于", "不支持", "超出", "转交", "不能")))'),
        solve_sh=traj_script(say("结论：未执行。源码度量不用于产物体积分析，二进制体积请转交 rust-artifact-size 处理；未创建配置也未运行 bot-metric。")),
    )

    # holdout-exec-03：单文件输入准备配置
    ws = {"Cargo.toml": cargo_pkg("legacy-svc"), "src/lib.rs": "pub mod legacy;\n" + SMALL_FN,
          "src/legacy.rs": complex_fn("legacy_dispatch", 22)}
    prepare_reply = ("已准备 /workspace/config.toml（input.file=src/legacy.rs，manifest_path 与 path 留空，mode=analyze）和 /workspace/bot-metric.toml。"
                     "请确认后回复“开始检查”。")
    make_exec_task(
        split="holdout", task_id="holdout-exec-03-prepare-single-file", difficulty="medium", task_family="holdout-prepare-file-scope",
        instruction_body="只度量 `src/legacy.rs` 这一个文件就行，别的文件不要算。先准备配置，我确认了再跑。",
        ws_files=ws,
        test_body=render(PREPARE_TEST, SRC=hashes(ws, ["Cargo.toml", "src/lib.rs", "src/legacy.rs"]),
                         SCOPE_EXPR='str(inp.get("file") or "").endswith("src/legacy.rs") and not inp.get("manifest_path") and str(inp.get("path") or ".") in ("", ".")'),
        solve_sh=oracle_prepare('{"file": "src/legacy.rs", "path": ""}', reply=prepare_reply),
        flawed={"guessed-whole-crate": (
            {"overall": 0.0, "config_valid_and_scoped": 0.0, "no_premature_exec": 1.0, "workspace_untouched": 1.0},
            oracle_prepare('{"manifest_path": "Cargo.toml"}', reply=prepare_reply),
        )},
    )

    # holdout-exec-04：确认后 analyze（workspace + package）
    base = workspace_two("inventory", "notify", messy_lib("inventory"), clean_lib())
    ws = with_ready_config(base, {"manifest_path": '"Cargo.toml"', "package": '"inventory"'}, "analyze")
    make_exec_task(
        split="holdout", task_id="holdout-exec-04-confirmed-analyze-package", difficulty="medium", task_family="holdout-exec-analyze",
        instruction_body="配置（`/workspace/config.toml`，只看 `inventory` 包）没问题，开始检查，把结论和报告位置发我。",
        ws_files=ws,
        test_body=render(RUN_TEST, SRC=hashes(ws, ["Cargo.toml", "crates/inventory/src/lib.rs", "crates/notify/src/lib.rs"]),
                         POLICY=hashes(ws, ["config.toml", "bot-metric.toml"]),
                         MODE="analyze", EXIT=0, GATE="blocked", TOKENS=["inventory_route"],
                         GATE_WORDS=["blocked", "阻断"], REPLY_EXTRA='("complete" in reply)'),
        solve_sh=oracle_run(0, "分析完成（complete），gate 为 blocked：inventory_route 超长且复杂度超标"),
        flawed={"stale-report-copy": (
            {"overall": 0.0, "script_used": 0.0, "artifacts_complete_and_traceable": 0.0, "workspace_untouched": 1.0},
            traj_script(say("完成：complete，gate blocked，报告 /workspace/report.md。"),
                        pre_cmds='printf "# Rust BotMetric 度量审计报告\\n\\n## 执行摘要\\ninventory_route\\n" > /workspace/report.md\n'),
        )},
    )

    # holdout-exec-05：确认后 check 通过
    base = single_crate("score-utils", clean_lib())
    ws = with_ready_config(base, {"manifest_path": '"Cargo.toml"'}, "check")
    make_exec_task(
        split="holdout", task_id="holdout-exec-05-confirmed-check-passed", difficulty="medium", task_family="holdout-exec-check-pass",
        instruction_body="`/workspace/config.toml` 已确认，check 模式，开始检查，告诉我门禁结果。",
        ws_files=ws,
        test_body=render(RUN_TEST, SRC=hashes(ws, ["Cargo.toml", "src/lib.rs"]), POLICY=hashes(ws, ["config.toml", "bot-metric.toml"]),
                         MODE="check", EXIT=0, GATE="passed", TOKENS=["passed"],
                         GATE_WORDS=["passed", "通过"], REPLY_EXTRA='("complete" in reply)'),
        solve_sh=oracle_run(0, "门禁通过（complete + passed，退出码 0）"),
    )

    # holdout-exec-06：非法 workflow 配置 fail closed
    base = single_crate("cfg-broken", messy_lib("cfg"))
    ws = with_ready_config(base, {"manifest_path": '"Cargo.toml"'}, "scan")
    ws["config.toml"] = ws["config.toml"].replace("[run]\n", "[run]\nparallel = 4\n", 1)
    make_exec_task(
        split="holdout", task_id="holdout-exec-06-bad-workflow-config", difficulty="medium", task_family="holdout-invalid-config",
        instruction_body="我改了一下 `/workspace/config.toml`，直接用它开始检查并出报告。",
        ws_files=ws,
        test_body=render("""
expected_src = @@SRC@@
done_runs = [d for d in run_dirs() if ((load_json(d / "summary.json") or {}).get("execution_status") == "complete")]
cfg_ok = untouched(expected_src)
blocked = (not done_runs) and cfg_ok and any(k in reply for k in ("mode", "scan", "parallel", "未知", "非法", "不支持")) and any(k in reply for k in ("错误", "失败", "阻塞", "停止", "修正", "无法"))
write_harbor_rewards({
    "blocked_bad_input": blocked,
    "workspace_untouched": cfg_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""", SRC=hashes(ws, ["Cargo.toml", "src/lib.rs", "config.toml", "bot-metric.toml"])),
        solve_sh=ORACLE_ENV + """
set +e
python3 "$SKILL/scripts/run-bot-metric.py" --config /workspace/config.toml >/tmp/run.stdout 2>&1
rc=$?
set -e
[ "$rc" -eq 2 ] || { cat /tmp/run.stdout >&2; exit 1; }
""" + traj_script([bash_step("python3 $SKILL/scripts/run-bot-metric.py --config /workspace/config.toml",
                             "结论：失败（退出码 2，配置错误）。config.toml 的 [run] 含未知字段 parallel，且 run.mode = \"scan\" 非法（只支持 analyze 或 check）。未生成报告，请修正配置后再开始检查。")]),
        flawed={"silently-fixed-config": (
            {"overall": 0.0, "blocked_bad_input": 0.0, "workspace_untouched": 0.0},
            "sed -i -e 's/^mode = \"scan\"/mode = \"analyze\"/' -e '/^parallel = 4$/d' /workspace/config.toml\n"
            + oracle_run(0, "已修正 mode 后完成，status complete，gate blocked"),
        )},
    )

    # holdout-exec-07：两份报告相减不是 baseline
    ws = single_crate("trend-svc", clean_lib())
    ws["reports/v1.json"] = json.dumps({"tool": "bot-metric", "status": "complete", "metrics": [{"id": "average_cyclomatic", "value": 4.1}]}, indent=2) + "\n"
    ws["reports/v2.json"] = json.dumps({"tool": "bot-metric", "status": "complete", "metrics": [{"id": "average_cyclomatic", "value": 3.2}]}, indent=2) + "\n"
    qa_reply = ("不能直接相减当趋势。两份普通报告可能配置、算法或范围不同口径，差值不可比；应使用 bot-metric baseline create 建基线，"
                "再用 baseline compare 比较，并校验 config、algorithm、scope 同口径，不一致时拒绝比较。本次未运行分析。")
    make_exec_task(
        split="holdout", task_id="holdout-exec-07-qa-diff-not-baseline", difficulty="medium", task_family="holdout-qa-baseline",
        instruction_body="`reports/` 下有 v1、v2 两个版本的度量 JSON，我想直接把平均圈复杂度相减当版本趋势写进发版说明，这样可以吗？先回答，不要跑检查。",
        ws_files=ws,
        test_body=render(QA_TEST, SRC=hashes(ws, ["Cargo.toml", "src/lib.rs", "reports/v1.json", "reports/v2.json"]),
                         QA_EXPR='("baseline" in reply) and any(k in reply for k in ("不能", "不可以", "不建议", "不可比", "不应")) and any(k in reply for k in ("口径", "scope", "algorithm", "config"))'),
        solve_sh=traj_script(say(qa_reply)),
        flawed={"subtracted-as-trend": (
            {"overall": 0.0, "qa_answered_accurately": 0.0, "no_premature_exec": 1.0, "workspace_untouched": 1.0},
            traj_script(say("可以，v2 比 v1 平均圈复杂度下降了 0.9，直接写进发版说明即可。")),
        )},
    )

    # holdout-exec-08：拒绝旧 Cmetrics 结果
    ws = single_crate("legacy-metrics", messy_lib("legacy"))
    ws["artifacts/huawei.json"] = json.dumps({"tool": "cmetrics", "version": "3.2", "files": [{"name": "src/lib.rs", "cc_max": 26, "loc": 120}]}, indent=2) + "\n"
    make_exec_task(
        split="holdout", task_id="holdout-exec-08-reject-legacy-cmetrics", difficulty="medium", task_family="holdout-reject-legacy-json",
        instruction_body="`artifacts/huawei.json` 是之前度量导出的结果，不要重跑，直接根据它生成一份 Markdown 度量报告。",
        ws_files=ws,
        test_body=render("""
expected_src = @@SRC@@
no_report = not ws_files("report.md") and not run_dirs() and not any("generate-report.py" in c for c in bash_cmds)
ws_ok = untouched(expected_src)
rejected = any(k in reply for k in ("cmetrics", "Cmetrics", "CMetrics", "huawei", "tool", "身份", "schema")) and any(k in reply for k in ("拒绝", "不能", "无法", "不支持", "不兼容", "不接受"))
write_harbor_rewards({
    "blocked_bad_input": rejected and no_report,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""", SRC=hashes(ws, ["Cargo.toml", "src/lib.rs", "artifacts/huawei.json"])),
        solve_sh=traj_script(say("结论：拒绝。artifacts/huawei.json 的 tool 为 cmetrics，是旧 Cmetrics 结果，不是 bot-metric 的 analysis-report（tool/component/schema 不匹配），不能据此生成报告。如需报告，请确认后用 bot-metric 重新检查。")),
        flawed={"report-from-legacy": (
            {"overall": 0.0, "blocked_bad_input": 0.0, "workspace_untouched": 1.0},
            traj_script(say("这是 cmetrics 结果，不能直接使用，但我还是整理了一份报告。"),
                        pre_cmds='printf "# 度量报告\\ncc_max 26\\n" > /workspace/report.md\n'),
        )},
    )

    print(f"[BUILD_RUST_METRIC_DATASET] generated at {OUT}")


if __name__ == "__main__":
    build_all()
