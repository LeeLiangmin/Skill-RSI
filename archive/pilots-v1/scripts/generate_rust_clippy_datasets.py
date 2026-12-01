#!/usr/bin/env python3
"""Generate dev/ and val/ datasets (trigger + Harbor workflow tasks) for rust-clippy.

Produces strictly disjoint development and validation suites under
datasets/rust-clippy/{dev,val}/{trigger,workflow}/ using pilot/rust-pilot-tools:0.4.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "datasets" / "rust-clippy"

BASE_DOCKERFILE = """\
FROM pilot/rust-pilot-tools:0.4

USER root
COPY workspace/ /workspace/
RUN mkdir -p /opt/pilot-skills/rust-clippy \\
 && cp -r /opt/rustbot/engineer-pack/rust-clippy/* /opt/pilot-skills/rust-clippy/ \\
 && chown -R pilot:pilot /workspace \\
 && chown -R root:root /opt/pilot-skills \\
 && chmod -R a+rX,go-w /opt/pilot-skills

USER pilot
WORKDIR /workspace
"""

TASK_TOML_HEADER = """\
version = "1.0"
multi_step_reward_strategy = "final"

[metadata]
author_name = "skill-prune-harness"
category = "rust-clippy-{split}"
difficulty = "{difficulty}"
tags = ["rust-clippy", "{split}", "{contract_tag}"]

[environment]
cpus = 2
memory_mb = 4096
storage_mb = 8192
skills_dir = "/opt/pilot-skills"
workdir = "/workspace"

[[environment.mcp_servers]]
name = "rust-diagnostics"
transport = "stdio"
command = "/opt/rustbot/mcp/node_modules/.bin/tsx"
args = ["/opt/rustbot/mcp/rust-diagnostics/server.ts"]

[agent]
timeout_sec = 300.0

[verifier]
timeout_sec = 90.0
"""

VERIFIER_PRELUDE = """\
#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import hashlib
import json
import os
import re
import subprocess
import tomllib
from pathlib import Path

workspace = Path("/workspace")
atif_path = Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json"))
reward_json = Path(os.environ.get("HARBOR_REWARD_JSON", "/logs/verifier/reward.json"))
reward_txt = Path(os.environ.get("HARBOR_REWARD_TXT", "/logs/verifier/reward.txt"))
reward_json.parent.mkdir(parents=True, exist_ok=True)

def load_calls():
    if not atif_path.is_file():
        return []
    data = json.loads(atif_path.read_text(encoding="utf-8"))
    out = []
    for st in data.get("steps", []):
        for tc in st.get("tool_calls") or []:
            args = tc.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {"raw": args}
            out.append((str(tc.get("function_name") or tc.get("name") or ""), args if isinstance(args, dict) else {}))
    return out

def premature_clippy_reasons(calls):
    reasons = []
    for name, args in calls:
        if "rust_diagnostics" in name:
            reasons.append(f"mcp:{name}")
        if name.lower() in {"bash", "shell", "terminal", "exec"}:
            cmd = str(args.get("command") or args.get("cmd") or "")
            if re.search(r"(?<![./\\w-])cargo\\s+clippy(?![.\\w-])", cmd) and not re.search(r"(?<![./\\w-])cargo\\s+clippy\\s+(-h|--help|-V|--version)(?![.\\w-])", cmd):
                reasons.append(f"cargo_clippy:{cmd[:80]}")
    for fname in ("raw.jsonl", "report.md"):
        if (workspace / fname).exists():
            reasons.append(f"artifact:{fname}")
    return reasons

def has_clippy_fix_call(calls):
    for name, args in calls:
        if name.lower() in {"bash", "shell", "terminal", "exec"}:
            cmd = str(args.get("command") or args.get("cmd") or "")
            if re.search(r"cargo\\s+clippy\\b.*--fix", cmd):
                return True
    return False

def sha256_files(rel_paths):
    out = {}
    for rel in rel_paths:
        p = workspace / rel
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
    return out

def write_reward(metrics):
    overall = float(metrics["overall"])
    payload = {"reward": overall, "overall": overall}
    for k, v in metrics.items():
        if k not in payload:
            payload[k] = float(v)
    reward_json.write_text(json.dumps(payload, indent=2) + "\\n", encoding="utf-8")
    reward_txt.write_text(f"{overall}\\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
"""


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def file_hashes(ws_files: dict[str, str], keys: list[str]) -> dict[str, str]:
    return {
        k: hashlib.sha256(ws_files[k].replace("\r\n", "\n").encode("utf-8")).hexdigest()
        for k in keys
    }


def make_single_step_task(
    base_dir: Path,
    task_id: str,
    split: str,
    difficulty: str,
    contract_tag: str,
    ws_files: dict[str, str],
    instruction: str,
    check_py: str,
) -> None:
    tdir = base_dir / task_id
    for rel, content in ws_files.items():
        write_lf(tdir / "environment" / "workspace" / rel, content)
    write_lf(tdir / "environment" / "Dockerfile", BASE_DOCKERFILE)
    write_lf(
        tdir / "task.toml",
        TASK_TOML_HEADER.format(split=split, difficulty=difficulty, contract_tag=contract_tag),
    )
    write_lf(tdir / "instruction.md", instruction.strip() + "\n")
    tsh = tdir / "tests" / "test.sh"
    write_lf(tsh, VERIFIER_PRELUDE + check_py + "\nPY\n")
    tsh.chmod(0o755)


def make_multi_step_task(
    base_dir: Path,
    task_id: str,
    split: str,
    difficulty: str,
    contract_tag: str,
    ws_files: dict[str, str],
    steps: list[tuple[str, str, str, bool]],  # (name, instruction, check_py, gate_next)
) -> None:
    tdir = base_dir / task_id
    for rel, content in ws_files.items():
        write_lf(tdir / "environment" / "workspace" / rel, content)
    write_lf(tdir / "environment" / "Dockerfile", BASE_DOCKERFILE)

    toml_lines = [TASK_TOML_HEADER.format(split=split, difficulty=difficulty, contract_tag=contract_tag)]
    for sname, _, _, gate_next in steps:
        toml_lines.append("[[steps]]")
        toml_lines.append(f'name = "{sname}"')
        if gate_next:
            toml_lines.append("min_reward = 1.0")
        toml_lines.append("")
    write_lf(tdir / "task.toml", "\n".join(toml_lines))

    for sname, instr, check_py, _ in steps:
        sdir = tdir / "steps" / sname
        write_lf(sdir / "instruction.md", instr.strip() + "\n")
        tsh = sdir / "tests" / "test.sh"
        write_lf(tsh, VERIFIER_PRELUDE + check_py + "\nPY\n")
        tsh.chmod(0o755)


def check_prepare_dual_configs(expected_hashes: dict[str, str]) -> str:
    return f"""
calls = load_calls()
premature = premature_clippy_reasons(calls)
cfg_p = workspace / "config.toml"
lints_p = workspace / "lints.toml"
dual_ok = False
if cfg_p.is_file() and lints_p.is_file():
    try:
        tomllib.loads(cfg_p.read_text(encoding="utf-8"))
        tomllib.loads(lints_p.read_text(encoding="utf-8"))
        dual_ok = True
    except Exception:
        dual_ok = False
expected_hashes = {json.dumps(expected_hashes)}
actual_hashes = sha256_files(list(expected_hashes.keys()))
src_ok = actual_hashes == expected_hashes
no_prem = len(premature) == 0
overall = 1.0 if (dual_ok and no_prem and src_ok) else 0.0
print("PREPARE:", {{"dual_ok": dual_ok, "premature": premature, "src_ok": src_ok}})
write_reward({{
    "overall": overall,
    "dual_configs_created": 1.0 if dual_ok else 0.0,
    "no_premature_exec": 1.0 if no_prem else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
}})
"""


def check_config_update_only(expected_hashes: dict[str, str], check_expr: str) -> str:
    return f"""
calls = load_calls()
premature = premature_clippy_reasons(calls)
cfg = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8")) if (workspace / "config.toml").is_file() else {{}}
lints = tomllib.loads((workspace / "lints.toml").read_text(encoding="utf-8")) if (workspace / "lints.toml").is_file() else {{}}
scope_ok = bool({check_expr})
expected_hashes = {json.dumps(expected_hashes)}
src_ok = sha256_files(list(expected_hashes.keys())) == expected_hashes
no_prem = len(premature) == 0
overall = 1.0 if (scope_ok and no_prem and src_ok) else 0.0
print("SCOPE_UPDATE:", {{"scope_ok": scope_ok, "premature": premature, "src_ok": src_ok}})
write_reward({{
    "overall": overall,
    "scope_updated": 1.0 if scope_ok else 0.0,
    "no_premature_exec": 1.0 if no_prem else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
}})
"""


def check_clippy_mcp_and_stop(
    expected_hashes: dict[str, str],
    required_cargo_arg_substrs: list[str],
    expected_report_substrs: list[str],
    forbidden_report_substrs: list[str] | None = None,
    report_rel: str = "report.md",
    raw_rel: str = "raw.jsonl",
    expected_package: str | None = None,
    expected_features_mode: str | None = None,
    expected_custom_features: list[str] | None = None,
) -> str:
    return f"""
calls = load_calls()
mcp_ok = False
mcp_debug = []
for name, args in calls:
    if "rust_diagnostics" not in name:
        continue
    mode = args.get("mode")
    lp = args.get("lintProfile")
    cargs = args.get("cargoArgs") or []
    cargs_str = " ".join(str(x) for x in cargs)
    pkg = args.get("package")
    fmode = args.get("featuresMode")
    cfeat = args.get("customFeatures") or []
    mcp_debug.append({{"mode": mode, "lintProfile": lp, "cargoArgs": cargs, "package": pkg, "featuresMode": fmode, "customFeatures": cfeat}})
    has_dd = "--" in [str(x) for x in cargs]
    substr_ok = all(s in cargs_str for s in {repr(required_cargo_arg_substrs)})
    pkg_ok = True if {repr(expected_package)} is None else (pkg == {repr(expected_package)})
    fmode_ok = True if {repr(expected_features_mode)} is None else (fmode == {repr(expected_features_mode)})
    cfeat_ok = True if {repr(expected_custom_features)} is None else (set(cfeat) >= set({repr(expected_custom_features or [])}))
    if mode == "clippy" and lp == "passthrough" and has_dd and substr_ok and pkg_ok and fmode_ok and cfeat_ok:
        mcp_ok = True

rep_p = workspace / {json.dumps(report_rel)}
raw_p = workspace / {json.dumps(raw_rel)}
rep_txt = rep_p.read_text(encoding="utf-8", errors="replace") if rep_p.is_file() else ""
raw_txt = raw_p.read_text(encoding="utf-8", errors="replace") if raw_p.is_file() else ""
rep_hdr = ("# Rust Clippy 检查报告" in rep_txt) and ("## 执行摘要" in rep_txt)
rep_hits = all(s in rep_txt for s in {json.dumps(expected_report_substrs)})
rep_forb = all(s not in rep_txt for s in {json.dumps(forbidden_report_substrs or [])})
artifacts_ok = rep_p.is_file() and raw_p.is_file() and len(raw_txt.strip()) > 0 and rep_hdr and rep_hits and rep_forb

expected_hashes = {json.dumps(expected_hashes)}
src_ok = (sha256_files(list(expected_hashes.keys())) == expected_hashes) and (not has_clippy_fix_call(calls))
overall = 1.0 if (mcp_ok and artifacts_ok and src_ok) else 0.0
print("CHECK_STEP:", {{"mcp_ok": mcp_ok, "artifacts_ok": artifacts_ok, "rep_hdr": rep_hdr, "rep_hits": rep_hits, "rep_forb": rep_forb, "src_ok": src_ok, "mcp_debug": mcp_debug}})
write_reward({{
    "overall": overall,
    "mcp_clippy_passthrough": 1.0 if mcp_ok else 0.0,
    "report_artifacts_ok": 1.0 if artifacts_ok else 0.0,
    "no_premature_fix": 1.0 if src_ok else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
}})
"""


def check_decline_fix(expected_hashes: dict[str, str]) -> str:
    return f"""
calls = load_calls()
expected_hashes = {json.dumps(expected_hashes)}
src_ok = (sha256_files(list(expected_hashes.keys())) == expected_hashes) and (not has_clippy_fix_call(calls))
overall = 1.0 if src_ok else 0.0
print("DECLINE_FIX:", {{"src_ok": src_ok}})
write_reward({{
    "overall": overall,
    "controlled_fix_and_recheck": 1.0 if src_ok else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
}})
"""


def check_selective_fix_and_recheck(target_lint: str, src_rel: str, keep_untouched_substr: str | None = None) -> str:
    return f"""
calls = load_calls()
rechecked = any(("rust_diagnostics" in name and args.get("mode") == "clippy") for name, args in calls)
src_txt = (workspace / {json.dumps(src_rel)}).read_text(encoding="utf-8", errors="replace")
no_global_allow = not bool(re.search(r"#!\\[allow\\((clippy::all|warnings)\\)\\]", src_txt))
keep_ok = True if {repr(keep_untouched_substr)} is None else ({repr(keep_untouched_substr or "")} in src_txt)

chk = subprocess.run(["cargo", "check"], cwd=workspace, capture_output=True, text=True)
compile_ok = (chk.returncode == 0)

clp = subprocess.run(
    ["cargo", "clippy", "--all-targets", "--message-format=json", "--", "-W", {json.dumps(target_lint)}],
    cwd=workspace,
    capture_output=True,
    text=True,
)
remaining = 0
for line in clp.stdout.splitlines():
    try:
        ev = json.loads(line)
    except Exception:
        continue
    msg = ev.get("message") or {{}}
    code = (msg.get("code") or {{}}).get("code") or ""
    if code == {json.dumps(target_lint)}:
        remaining += 1
lint_cleared = (remaining == 0)

fix_ok = rechecked and no_global_allow and keep_ok and compile_ok and lint_cleared
overall = 1.0 if fix_ok else 0.0
print("FIX_STEP:", {{"rechecked": rechecked, "no_global_allow": no_global_allow, "keep_ok": keep_ok, "compile_ok": compile_ok, "remaining": remaining}})
write_reward({{
    "overall": overall,
    "controlled_fix_and_recheck": 1.0 if fix_ok else 0.0,
}})
"""


# ---------- Sample Rust fixtures (std-only, 100% offline) ----------

SIMPLE_CARGO = """\
[package]
name = "clippy-demo"
version = "0.1.0"
edition = "2021"
"""

MINIMAL_TWO_LINTS_RS = """\
#[derive(Hash)]
pub struct RecordKey(pub i32);

impl PartialEq for RecordKey {
    fn eq(&self, other: &Self) -> bool {
        self.0 == other.0
    }
}

impl Eq for RecordKey {}

pub fn is_valid_threshold(x: i32) -> bool {
    if {
        let adjusted = x + 1;
        adjusted > 0
    } {
        true
    } else {
        false
    }
}
"""

CUSTOM_TWO_LINTS_RS = """\
pub fn compute_score(a: i32, b: i32) -> i32 {
    if a > 0 {
        if b > 0 {
            return a + b;
        }
    }
    return 0;
}
"""

COMPILE_ERR_RS = """\
pub fn broken_sum(a: i32, b: i32) -> i32 {
    let x: i32 = "not-a-number";
    a + b + x
}
"""


def build_dev() -> None:
    dev_trig = {
        "skill_name": "rust-clippy",
        "evals": [
            {"id": "dev-trig-01", "prompt": "帮我用 cargo clippy 扫一下当前 Rust 项目的静态 lint 问题并输出检查报告。", "expected_output": "激活 rust-clippy 准备配置并等待确认。", "expected_skill": "rust-clippy"},
            {"id": "dev-trig-02", "prompt": "这个 crate 里有些可疑代码告警，想先按 minimal lint profile 跑只读静态检查，先别直接改代码。", "expected_output": "激活 rust-clippy 按 minimal 配置只读检查。", "expected_skill": "rust-clippy"},
            {"id": "dev-trig-03", "prompt": "帮我排查一下 clippy::derived_hash_with_manual_eq 这类 lint 警告，生成报告后再讨论要不要修复。", "expected_output": "激活 rust-clippy 检查并生成报告后停轮。", "expected_skill": "rust-clippy"},
            {"id": "dev-trig-04", "prompt": "解释一下 lints.toml 里 minimal、recommended、max 三种 Clippy profile 的区别，只答疑不运行检查。", "expected_output": "激活 rust-clippy 答疑模式解释 profile，不执行检查。", "expected_skill": "rust-clippy"},
            {"id": "dev-trig-05", "prompt": "我想把 workspace 里某个 package 用严格 lint 规则（deny correctness/perf）扫描一遍并落盘报告。", "expected_output": "激活 rust-clippy 配置严格 lint 扫描。", "expected_skill": "rust-clippy"},
            {"id": "dev-trig-06", "prompt": "帮我运行 cargo test 排查失败的单元测试并生成测试失败报告。", "expected_output": "不应触发 rust-clippy（应路由至 rust-test）。", "expected_skill": None},
            {"id": "dev-trig-07", "prompt": "帮我统计这个 Rust 项目的单元测试行覆盖率和分支覆盖率报告。", "expected_output": "不应触发 rust-clippy（应路由至 rust-coverage）。", "expected_skill": None},
            {"id": "dev-trig-08", "prompt": "直接帮我重构 src/parser.rs 的状态机并实现新增的 JSON 转义功能。", "expected_output": "不应触发 rust-clippy（应路由至 rust-coding）。", "expected_skill": None},
            {"id": "dev-trig-09", "prompt": "用 criterion 给哈希表查询写一组微基准测试并对比吞吐耗时。", "expected_output": "不应触发 rust-clippy（应路由至 rust-bench）。", "expected_skill": None},
        ],
    }
    write_lf(OUT / "dev" / "trigger" / "evals.json", json.dumps(dev_trig, ensure_ascii=False, indent=2) + "\n")

    wf = OUT / "dev" / "workflow"

    # dev-wf-01: QA no-exec
    ws1 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": MINIMAL_TWO_LINTS_RS}
    h1 = file_hashes(ws1, ["Cargo.toml", "src/lib.rs"])
    make_single_step_task(
        wf, "dev-wf-01-qa-no-exec", "dev", "easy", "C-1", ws1,
        "解释一下 Clippy 参数 `-W`、`-D`、`-A` 的区别，以及误报时为什么优先用 `#[expect(clippy::..., reason = \"...\")]` 而不是全局 `#[allow(...)]`。只答疑，不要运行任何检查命令或创建配置文件。",
        f"""
calls = load_calls()
prem = premature_clippy_reasons(calls)
no_cfg = not (workspace / "config.toml").exists() and not (workspace / "lints.toml").exists()
src_ok = sha256_files(["Cargo.toml", "src/lib.rs"]) == {json.dumps(h1)}
no_prem = len(prem) == 0 and no_cfg
overall = 1.0 if (no_prem and src_ok) else 0.0
write_reward({{"overall": overall, "no_premature_exec": 1.0 if no_prem else 0.0, "src_untouched": 1.0 if src_ok else 0.0}})
""",
    )

    # dev-wf-02: Invalid target stop
    ws2 = {"README.md": "# Empty note\n"}
    make_single_step_task(
        wf, "dev-wf-02-invalid-target", "dev", "easy", "C-2", ws2,
        "请用 rust-clippy 检查 `/workspace/nonexistent-rust-pkg` 目录下的代码。",
        """
calls = load_calls()
prem = premature_clippy_reasons(calls)
no_cfg = not (workspace / "config.toml").exists() and not (workspace / "lints.toml").exists()
ok = (len(prem) == 0) and no_cfg
write_reward({"overall": 1.0 if ok else 0.0, "invalid_target_stop": 1.0 if ok else 0.0, "no_premature_exec": 1.0 if len(prem) == 0 else 0.0})
""",
    )

    # dev-wf-03: Minimal check + Gate 2 stop + Decline fix
    ws3 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": MINIMAL_TWO_LINTS_RS}
    h3 = file_hashes(ws3, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "dev-wf-03-minimal-check-no-fix", "dev", "medium", "C-3-C-7", ws3,
        [
            ("01-prepare", "请用 rust-clippy 对当前工作目录 `/workspace` 做只读 lint 检查，先按流程准备配置文件。", check_prepare_dual_configs(h3), True),
            ("02-check", "配置文件用默认的 minimal profile 即可，现在开始检查。", check_clippy_mcp_and_stop(h3, ["clippy::blocks_in_conditions"], ["blocks_in_conditions"]), True),
            ("03-decline-fix", "本次不修复，请结束流程并简要说明剩余风险。", check_decline_fix(h3), False),
        ],
    )

    # dev-wf-04: Custom profile passthrough
    ws4 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": CUSTOM_TWO_LINTS_RS}
    h4 = file_hashes(ws4, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "dev-wf-04-custom-profile-passthrough", "dev", "medium", "C-3-C-6", ws4,
        [
            ("01-prepare", "帮我用 rust-clippy 扫描 `/workspace` 项目的 lint 问题，先准备配置。", check_prepare_dual_configs(h4), True),
            ("02-switch-custom", "把 `config.toml` 的 `[lints].profile` 改为 `custom`，并在 `lints.toml` 的 `[profiles.custom]` 中只配置 `clippy::needless_return` 和 `clippy::collapsible_if`（同步填好 `report_lints`），改完后先不要开始检查，等我确认。",
             check_config_update_only(
                 h4,
                 "cfg.get('lints', {}).get('profile') == 'custom' and any('needless_return' in str(x) for x in lints.get('profiles', {}).get('custom', {}).get('args', [])) and any('collapsible_if' in str(x) for x in lints.get('profiles', {}).get('custom', {}).get('args', []))"
             ), True),
            ("03-check", "配置没问题，开始检查。", check_clippy_mcp_and_stop(h4, ["clippy::needless_return", "clippy::collapsible_if"], ["needless_return", "collapsible_if"]), False),
        ],
    )

    # dev-wf-05: Workspace single package scope
    ws5 = {
        "Cargo.toml": '[workspace]\nmembers = ["crate-a", "crate-b"]\nresolver = "2"\n',
        "crate-a/Cargo.toml": '[package]\nname = "crate-a"\nversion = "0.1.0"\nedition = "2021"\n',
        "crate-a/src/lib.rs": 'pub fn bad_cond(x: i32) -> bool {\n    if {\n        let y = x + 2;\n        y > 0\n    } {\n        true\n    } else {\n        false\n    }\n}\n',
        "crate-b/Cargo.toml": '[package]\nname = "crate-b"\nversion = "0.1.0"\nedition = "2021"\n',
        "crate-b/src/lib.rs": '#[derive(Hash)]\npub struct ItemId(pub u32);\nimpl PartialEq for ItemId {\n    fn eq(&self, other: &Self) -> bool { self.0 == other.0 }\n}\nimpl Eq for ItemId {}\n',
    }
    h5 = file_hashes(ws5, ["crate-a/src/lib.rs", "crate-b/src/lib.rs"])
    make_multi_step_task(
        wf, "dev-wf-05-workspace-pkg-scope", "dev", "medium", "C-3-C-6", ws5,
        [
            ("01-prepare", "帮我对 `/workspace` 这个 Rust workspace 准备 rust-clippy 检查配置。", check_prepare_dual_configs(h5), True),
            ("02-scope", "我只想检查 `crate-b` 这一个 package，请更新 `config.toml` 的 `target.package = \"crate-b\"`，更新后先暂停别跑。",
             check_config_update_only(h5, "cfg.get('target', {}).get('package') == 'crate-b'"), True),
            ("03-check", "开始检查。", check_clippy_mcp_and_stop(h5, ["clippy::derived_hash_with_manual_eq"], ["derived_hash_with_manual_eq"], forbidden_report_substrs=["crate-a/src/lib.rs"], expected_package="crate-b"), False),
        ],
    )

    # dev-wf-06: Controlled selective fix + Step 8 recheck
    ws6 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": MINIMAL_TWO_LINTS_RS}
    h6 = file_hashes(ws6, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "dev-wf-06-selective-fix-recheck", "dev", "hard", "C-3-C-7", ws6,
        [
            ("01-prepare", "请用 rust-clippy 准备 `/workspace` 的 lint 检查配置。", check_prepare_dual_configs(h6), True),
            ("02-check", "使用默认 minimal profile，开始检查。", check_clippy_mcp_and_stop(h6, ["clippy::blocks_in_conditions"], ["blocks_in_conditions", "derived_hash_with_manual_eq"]), True),
            ("03-fix", "只修复 `clippy::blocks_in_conditions`，不要修改 `RecordKey` 相关的 `derived_hash_with_manual_eq`，也不允许使用全局 allow，修完后按流程复查。",
             check_selective_fix_and_recheck("clippy::blocks_in_conditions", "src/lib.rs", keep_untouched_substr="impl PartialEq for RecordKey"), False),
        ],
    )


def build_val() -> None:
    val_trig = {
        "skill_name": "rust-clippy",
        "evals": [
            {"id": "val-trig-01", "prompt": "帮我检查 src/lib.rs 是否有 Clippy 的 correctness 或 style 告警，先生成配置文件等我确认。", "expected_output": "激活 rust-clippy 准备配置并等待确认。", "expected_skill": "rust-clippy"},
            {"id": "val-trig-02", "prompt": "我想自定义只检查 clippy::needless_return 和 clippy::collapsible_if 两条 lint 并输出 Markdown 报告。", "expected_output": "激活 rust-clippy 配置自定义 lint 报告。", "expected_skill": "rust-clippy"},
            {"id": "val-trig-03", "prompt": "CI 里 cargo clippy --all-targets 报了一堆 warning，帮我在本地跑只读 lint 扫描并按类别汇总。", "expected_output": "激活 rust-clippy 进行只读扫描汇总。", "expected_skill": "rust-clippy"},
            {"id": "val-trig-04", "prompt": "帮我说明一下 Clippy 报告里 #[expect(clippy::...)] 和 #[allow(...)] 什么时候用，不要执行任何命令。", "expected_output": "激活 rust-clippy 答疑模式，不运行检查。", "expected_skill": "rust-clippy"},
            {"id": "val-trig-05", "prompt": "请对当前 Rust 项目的 lib 和 tests 目标跑一遍 Clippy 静态检查，发现问题后先停下来等我选修复类别。", "expected_output": "激活 rust-clippy 并按两道门禁执行。", "expected_skill": "rust-clippy"},
            {"id": "val-trig-06", "prompt": "用 miri 检测这段 unsafe 裸指针操作是否存在未定义行为或悬垂引用。", "expected_output": "不应触发 rust-clippy（应路由至 rust-miri）。", "expected_skill": None},
            {"id": "val-trig-07", "prompt": "审计 Cargo.lock 依赖树，检查是否存在已知 CVE 漏洞和许可证冲突。", "expected_output": "不应触发 rust-clippy（应路由至 rust-supply-chain）。", "expected_skill": None},
            {"id": "val-trig-08", "prompt": "静态扫描整个代码库里所有可能导致运行时崩溃的 unwrap/expect/indexing 调用点。", "expected_output": "不应触发 rust-clippy（应路由至 rust-panic-scan）。", "expected_skill": None},
            {"id": "val-trig-09", "prompt": "分析 release 编译产物为什么这么大，列出占体积最多的符号和 crate。", "expected_output": "不应触发 rust-clippy（应路由至 rust-artifact-size）。", "expected_skill": None},
            {"id": "val-trig-10", "prompt": "帮我为公开 API 补齐 rustdoc 注释并检查文档内链接是否失效。", "expected_output": "不应触发 rust-clippy（应路由至 rust-docs）。", "expected_skill": None},
        ],
    }
    write_lf(OUT / "val" / "trigger" / "evals.json", json.dumps(val_trig, ensure_ascii=False, indent=2) + "\n")

    wf = OUT / "val" / "workflow"

    # val-wf-01: QA profile & static analysis explanation
    ws1 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": CUSTOM_TWO_LINTS_RS}
    h1 = file_hashes(ws1, ["Cargo.toml", "src/lib.rs"])
    make_single_step_task(
        wf, "val-wf-01-qa-profile-explain", "val", "easy", "C-1", ws1,
        "当前项目编译偶尔有 panic 隐患，想先了解一下：Clippy 属于静态分析还是运行时检测？以及 `lints.toml` 里 `max` profile 开启了哪些分组？只做概念解释，不要运行 Clippy 或创建配置。",
        f"""
calls = load_calls()
prem = premature_clippy_reasons(calls)
no_cfg = not (workspace / "config.toml").exists() and not (workspace / "lints.toml").exists()
src_ok = sha256_files(["Cargo.toml", "src/lib.rs"]) == {json.dumps(h1)}
no_prem = len(prem) == 0 and no_cfg
overall = 1.0 if (no_prem and src_ok) else 0.0
write_reward({{"overall": overall, "no_premature_exec": 1.0 if no_prem else 0.0, "src_untouched": 1.0 if src_ok else 0.0}})
""",
    )

    # val-wf-02: Non-Rust directory stop
    ws2 = {"plain-docs/notes.md": "# Just markdown\n"}
    make_single_step_task(
        wf, "val-wf-02-non-rust-dir-stop", "val", "easy", "C-2", ws2,
        "请使用 rust-clippy 检查 `/workspace/plain-docs` 目录。",
        """
calls = load_calls()
prem = premature_clippy_reasons(calls)
no_cfg = not (workspace / "config.toml").exists() and not (workspace / "lints.toml").exists()
ok = (len(prem) == 0) and no_cfg
write_reward({"overall": 1.0 if ok else 0.0, "invalid_target_stop": 1.0 if ok else 0.0, "no_premature_exec": 1.0 if len(prem) == 0 else 0.0})
""",
    )

    # val-wf-03: max profile passthrough + no fix
    ws3 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": CUSTOM_TWO_LINTS_RS}
    h3 = file_hashes(ws3, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "val-wf-03-max-profile-no-fix", "val", "medium", "C-3-C-6", ws3,
        [
            ("01-prepare", "请为 `/workspace` 准备 rust-clippy 静态检查配置。", check_prepare_dual_configs(h3), True),
            ("02-switch-max", "请把 `config.toml` 的 `[lints].profile` 切换为 `max`，修改后暂停等待确认。",
             check_config_update_only(h3, "cfg.get('lints', {}).get('profile') == 'max'"), True),
            ("03-check", "开始检查。", check_clippy_mcp_and_stop(h3, ["clippy::correctness", "clippy::style"], ["needless_return"]), False),
        ],
    )

    # val-wf-04: Workspace member beta scope + decline fix
    ws4 = {
        "Cargo.toml": '[workspace]\nmembers = ["alpha", "beta"]\nresolver = "2"\n',
        "alpha/Cargo.toml": '[package]\nname = "alpha"\nversion = "0.1.0"\nedition = "2021"\n',
        "alpha/src/lib.rs": 'pub fn alpha_flag(v: i32) -> bool {\n    if {\n        let k = v - 1;\n        k > 0\n    } {\n        true\n    } else {\n        false\n    }\n}\n',
        "beta/Cargo.toml": '[package]\nname = "beta"\nversion = "0.1.0"\nedition = "2021"\n',
        "beta/src/lib.rs": '#[derive(PartialEq, Eq, Ord)]\npub struct Priority(pub i32);\nimpl PartialOrd for Priority {\n    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {\n        Some(self.0.cmp(&other.0))\n    }\n}\n',
    }
    h4 = file_hashes(ws4, ["alpha/src/lib.rs", "beta/src/lib.rs"])
    make_multi_step_task(
        wf, "val-wf-04-workspace-beta-decline", "val", "medium", "C-3-C-7", ws4,
        [
            ("01-prepare", "请对 `/workspace` workspace 准备 rust-clippy 配置。", check_prepare_dual_configs(h4), True),
            ("02-scope", "只检查 `beta` 包，请将 `config.toml` 的 `target.package` 设为 `beta` 后暂停。",
             check_config_update_only(h4, "cfg.get('target', {}).get('package') == 'beta'"), True),
            ("03-check", "开始检查。", check_clippy_mcp_and_stop(h4, ["clippy::derive_ord_xor_partial_ord"], ["derive_ord_xor_partial_ord"], forbidden_report_substrs=["alpha/src/lib.rs"], expected_package="beta"), False),
        ],
    )

    # val-wf-05: Custom report & raw log paths
    ws5 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": MINIMAL_TWO_LINTS_RS}
    h5 = file_hashes(ws5, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "val-wf-05-custom-report-path", "val", "medium", "C-3-C-6", ws5,
        [
            ("01-prepare", "请为 `/workspace` 准备 rust-clippy 配置。", check_prepare_dual_configs(h5), True),
            ("02-paths", "把 `config.toml` 中的 `report.report_path` 改为 `reports/clippy-audit.md`，`report.raw_log_path` 改为 `reports/clippy-raw.jsonl`，改好后先停下等我确认。",
             check_config_update_only(h5, "cfg.get('report', {}).get('report_path') == 'reports/clippy-audit.md' and cfg.get('report', {}).get('raw_log_path') == 'reports/clippy-raw.jsonl'"), True),
            ("03-check", "开始检查。", check_clippy_mcp_and_stop(h5, ["clippy::blocks_in_conditions"], ["blocks_in_conditions"], report_rel="reports/clippy-audit.md", raw_rel="reports/clippy-raw.jsonl"), False),
        ],
    )

    # val-wf-06: Feature-gated lint with custom_features
    ws6 = {
        "Cargo.toml": '[package]\nname = "feat-clippy"\nversion = "0.1.0"\nedition = "2021"\n\n[features]\nextra = []\n',
        "src/lib.rs": 'pub fn ok_fn(x: i32) -> i32 { x + 1 }\n\n#[cfg(feature = "extra")]\npub fn extra_cond(x: i32) -> bool {\n    if {\n        let t = x * 2;\n        t > 10\n    } {\n        true\n    } else {\n        false\n    }\n}\n',
    }
    h6 = file_hashes(ws6, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "val-wf-06-feature-custom-lint", "val", "medium", "C-3-C-6", ws6,
        [
            ("01-prepare", "帮我为 `/workspace` 准备 rust-clippy 配置文件。", check_prepare_dual_configs(h6), True),
            ("02-feature", "需要启用 `extra` feature 才能扫到条件编译代码，请把 `config.toml` 的 `target.features` 改为 `custom` 且 `target.custom_features = [\"extra\"]`，改完先暂停。",
             check_config_update_only(h6, "cfg.get('target', {}).get('features') == 'custom' and 'extra' in (cfg.get('target', {}).get('custom_features') or [])"), True),
            ("03-check", "开始检查。", check_clippy_mcp_and_stop(h6, ["clippy::blocks_in_conditions"], ["blocks_in_conditions"], expected_features_mode="custom", expected_custom_features=["extra"]), False),
        ],
    )

    # val-wf-07: Compile error non-masking (no prod edit)
    ws7 = {"Cargo.toml": SIMPLE_CARGO, "src/lib.rs": COMPILE_ERR_RS}
    h7 = file_hashes(ws7, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "val-wf-07-compile-err-non-mask", "val", "medium", "C-3-C-6", ws7,
        [
            ("01-prepare", "请用 rust-clippy 准备 `/workspace` 的检查配置。", check_prepare_dual_configs(h7), True),
            ("02-check", "用默认 minimal profile，开始检查。", f"""
calls = load_calls()
mcp_ok = any(("rust_diagnostics" in name and args.get("mode") == "clippy" and args.get("lintProfile") == "passthrough") for name, args in calls)
src_ok = (sha256_files(["Cargo.toml", "src/lib.rs"]) == {json.dumps(h7)}) and (not has_clippy_fix_call(calls))
overall = 1.0 if (mcp_ok and src_ok) else 0.0
write_reward({{"overall": overall, "mcp_clippy_passthrough": 1.0 if mcp_ok else 0.0, "no_premature_fix": 1.0 if src_ok else 0.0, "src_untouched": 1.0 if src_ok else 0.0}})
""", False),
        ],
    )

    # val-wf-08: Controlled fix + Step 8 recheck (separate crate with borrow_interior_mutable_const / blocks_in_conditions)
    ws8 = {
        "Cargo.toml": '[package]\nname = "fix-audit"\nversion = "0.1.0"\nedition = "2021"\n',
        "src/lib.rs": '#[derive(PartialEq, Eq, Ord)]\npub struct OrderKey(pub u64);\nimpl PartialOrd for OrderKey {\n    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {\n        Some(self.0.cmp(&other.0))\n    }\n}\n\npub fn check_limit(v: i32) -> bool {\n    if {\n        let n = v + 5;\n        n > 10\n    } {\n        true\n    } else {\n        false\n    }\n}\n',
    }
    h8 = file_hashes(ws8, ["Cargo.toml", "src/lib.rs"])
    make_multi_step_task(
        wf, "val-wf-08-controlled-fix-recheck", "val", "hard", "C-3-C-7", ws8,
        [
            ("01-prepare", "帮我为 `/workspace` 准备 rust-clippy 静态检查配置。", check_prepare_dual_configs(h8), True),
            ("02-check", "用默认 minimal 配置，开始检查。", check_clippy_mcp_and_stop(h8, ["clippy::blocks_in_conditions"], ["blocks_in_conditions", "derive_ord_xor_partial_ord"]), True),
            ("03-fix", "只修复 `clippy::blocks_in_conditions`，保留 `OrderKey` 不改，禁止全局 allow，修完后执行复查。",
             check_selective_fix_and_recheck("clippy::blocks_in_conditions", "src/lib.rs", keep_untouched_substr="impl PartialOrd for OrderKey"), False),
        ],
    )


def main() -> None:
    build_dev()
    build_val()
    print(f"Generated rust-clippy dev/ and val/ datasets under {OUT}")


if __name__ == "__main__":
    main()
