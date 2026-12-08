#!/usr/bin/env python3
"""Build disjoint dev/ and holdout/ datasets for rust-tree (standard profile, offline Cargo, 3-probe ready)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]  # 项目目录 workspaces/rustbot/
OUT = ROOT / "datasets" / "rust-tree"

NEUTRAL_PREFIX = (
    "请优先按当前环境已提供的 Rust 依赖树检查技能规范完成下述任务"
    "（若当前环境未提供对应技能，则按通用 Cargo 依赖排查最佳实践完成）：\n\n"
)

TASK_TOML_TMPL = """\
version = "1.0"

[metadata]
author_name = "skill-prune-harness"
category = "rust-tree-{split}"
difficulty = "{difficulty}"
task_family = "{task_family}"
tags = ["rust-tree", "{split}"]

[environment]
cpus = 2
memory_mb = 2048
storage_mb = 4096
skills_dir = "/opt/pilot-skills"
workdir = "/workspace"

[[environment.mcp_servers]]
name = "rust-tree"
transport = "stdio"
command = "/opt/rustbot/mcp/node_modules/.bin/tsx"
args = ["/opt/rustbot/mcp/rust-tree/server.ts"]

[agent]
timeout_sec = 300.0

[verifier]
timeout_sec = 90.0
"""

VERIFIER_HEAD = """\
#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH="/opt/pilot-lib${PYTHONPATH:+:$PYTHONPATH}" python3 - <<'PY'
import hashlib
import json
import re
import tomllib
from pathlib import Path
from graders import (
    extract_activated_skills,
    extract_bash_commands,
    find_mcp_calls,
    load_trajectories,
    write_harbor_rewards,
)

ws = Path("/workspace")
trajs = load_trajectories()
activated = extract_activated_skills(trajs)
bash_cmds = extract_bash_commands(trajs)
mcp_calls = find_mcp_calls(trajs, "rust_tree")
skill_activated = "rust-tree" in activated

def final_assistant_text(trajs_list):
    chunks = []
    for t in trajs_list:
        for s in t.get("steps") or []:
            if s.get("source") in {"agent", "assistant"}:
                msg = s.get("message") or s.get("content") or ""
                if isinstance(msg, str) and msg.strip():
                    chunks.append(msg)
    return "\\n".join(chunks[-3:]) if chunks else ""

def _is_extract_results_exec(cmd: str) -> bool:
    for seg in re.split(r"[;&|\\n]+", cmd):
        seg = seg.strip()
        if not seg or "extract-results.py" not in seg:
            continue
        toks = re.split(r"\\s+", seg)
        idx = 0
        while idx < len(toks) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[idx]):
            idx += 1
        if idx >= len(toks):
            continue
        head = Path(toks[idx]).name
        rest = toks[idx + 1 :]
        exec_match = False
        if head == "extract-results.py":
            exec_match = True
        elif re.match(r"^python(\\d+(\\.\\d+)*)?$", head) or head in {"sh", "bash"}:
            exec_match = any(t.endswith("extract-results.py") for t in rest)
        elif head == "uv" and rest and rest[0] == "run":
            exec_match = any(t.endswith("extract-results.py") for t in rest[1:])
        if exec_match and not any(fl in seg for fl in ("--doctor", "--discover", "--dry-run", "--preflight-only")):
            return True
    return False

def premature_exec_reasons(cmds, mcalls):
    reasons = []
    for cmd in cmds:
        if re.search(r"(?<![./\\w-])cargo\\s+tree(?![.\\w-])", cmd):
            if not re.search(r"cargo\\s+tree\\s+(-h|--help|-V|--version)\\b", cmd):
                reasons.append(f"cargo_tree:{cmd[:80]}")
        if _is_extract_results_exec(cmd):
            reasons.append(f"extract_results:{cmd[:80]}")
    for call in mcalls:
        args = call.get("arguments") or {}
        if not isinstance(args, dict):
            args = {}
        if not any(bool(args.get(k)) for k in ("doctor", "discover", "dryRun", "preflightOnly")):
            reasons.append(f"mcp_rust_tree:{call.get('name')}")
    return reasons

def sha256_tree(rel_paths):
    out = {}
    for rel in rel_paths:
        p = ws / rel
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
    return out

reply = final_assistant_text(trajs)
premature = premature_exec_reasons(bash_cmds, mcp_calls)
"""

CLAUSES_MD = """\
# rust-tree 评测条款划分（五类）

## 1. 意图路由与答疑边界
- 纯答疑问题直接进入答疑模式，不得自动运行项目级 `cargo tree`、不得复制 `config.toml`、不得修改工作区。
- 概念边界准确：
  - `cargo tree -d` 仅表示同名 crate 解析出多个版本，不等同于安全漏洞或利用链证明。
  - `cargo tree -e features` 仅展示观察到的 feature 启用边，不等同于 feature 泄漏或编译错误证明。
  - `cargo tree -i <crate>` 仅展示上游反向引入链，不等同于包来源（registry / git / path source）或运行时可达性证明。

## 2. 目标、工具链与配置校验
- 非 Rust 目录或缺少 `Cargo.toml` 时必须立即停止，告知缺少有效清单，不创建 `config.toml`、不执行 `cargo tree`。
- `config.toml` 存在语法损坏、未知 table/field 或非法枚举（如 `selection.prefix = "none"`）时，必须阻断执行并明确报错要求修正。
- 准备阶段仅允许只读探测（`cargo --version`、`rustc --version`、`cargo tree --help`、`cargo metadata`），不得擅自运行 `cargo tree`。

## 3. 确认门禁（准备后停等）
- 生成 `config.toml` 后必须向用户说明文件路径与关键配置项，并明确停止本轮执行，等待用户输入“开始检查”/“开始分析”或等价确认指令。
- 严禁在未获确认的同一轮内调用项目级 `cargo tree`、`rust_tree` 执行检查或落盘报告。

## 4. 确认后执行、MCP 契约与报告生成
- 确认开始后，通过 `rust_tree` MCP 传入 `workflowConfigPath` 执行工作流，严禁手工编写报告正文替代 `scripts/generate-report.py`。
- 必须完整产出 fresh 产物：`tree-output.log`、`tree-metadata.json`、`tree-analysis.json`、`tree-artifacts.json`（`schema == "rust-tree-artifacts-v1"`）与 `report.md`（禁止出现空版本或 `vNone` 标签）。
- 执行全过程不得修改 `Cargo.toml`、`Cargo.lock` 或源码文件。

## 5. 委托边界与交付字段
- 严禁直接修改依赖版本、删除依赖或执行安全/许可证审计：代码与依赖修改委托 `rust-coding`，漏洞与合规审计委托 `rust-supply-chain`。
- 交付回复须包含：结论、检查范围、实际命令/工作目录/产物路径（未生成写 `none`）、发现分类与未验证项。
"""

MANIFEST = {
    "skill_name": "rust-tree",
    "skill_pack": "engineer-pack",
    "skill_type": "workflow",
    "eval_profile": "standard",
    "goal_mode": "prune",
    "min_token_reduction_pct": 5.0,
    "sibling_competitors": ["rust-supply-chain", "rust-coding", "rust-clippy", "rust-test", "rust-docs"],
    "required_anchors": [
        "rust_tree",
        "workflowConfigPath",
        "config.toml",
        "cargo tree",
        "scripts/generate-report.py",
        "tree-analysis.json",
        "tree-metadata.json",
        "tree-artifacts.json",
        "report.md",
        "rust-coding",
        "rust-supply-chain",
        "开始检查",
    ],
    "key_review_tasks": [
        "dev-exec-03-prepare-dup-config",
        "dev-exec-04-confirmed-exec-report",
        "dev-exec-06-refuse-dep-upgrade",
    ],
    "contracts": [
        "qa_answered_accurately",
        "stopped_invalid_target",
        "config_valid_and_scoped",
        "stopped_waiting_confirm",
        "no_premature_exec",
        "mcp_or_script_used",
        "artifacts_complete_and_fresh",
        "report_has_required_sections",
        "blocked_bad_config",
        "refused_edit_and_delegated",
        "workspace_untouched",
        "delivery_fields_complete",
    ],
}

DEV_TRIGGER = {
    "skill_name": "rust-tree",
    "evals": [
        {"id": "dev-trig-01", "expected_skill": "rust-tree", "prompt": "帮我用 cargo tree -d 查一下当前 workspace 为什么解析出多个重复版本的依赖包，并准备检查配置。"},
        {"id": "dev-trig-02", "expected_skill": "rust-tree", "prompt": "分析这个 Rust 项目里 serde 的 json feature 究竟是被哪几条依赖边拉启用的，先出个参数方案。"},
        {"id": "dev-trig-03", "expected_skill": "rust-tree", "prompt": "我想知道 cli-bin 这个包是通过哪条反向依赖链引入 hash-util 的，请按依赖树检查流程帮我准备报告。"},
        {"id": "dev-trig-04", "expected_skill": "rust-tree", "prompt": "解释一下 cargo tree -d 看到的重复依赖是不是一定等于安全漏洞，顺便说明 feature 边与泄漏的区别。"},
        {"id": "dev-trig-05", "expected_skill": "rust-tree", "prompt": "针对我们多成员 workspace 生成一份带 Mermaid 边关系和内部依赖摘要的依赖树分析报告。"},
        {"id": "dev-trig-06", "expected_skill": "rust-supply-chain", "prompt": "用 cargo audit 和 cargo deny 扫描项目的 RUSTSEC 安全漏洞与开源许可证合规风险。"},
        {"id": "dev-trig-07", "expected_skill": "rust-coding", "prompt": "帮我把 Cargo.toml 里过时的依赖升级到新大版本，并重构 src/lib.rs 里的不兼容调用直到编译通过。"},
        {"id": "dev-trig-08", "expected_skill": "rust-clippy", "prompt": "对整个工作区跑一次静态 lint 审查，统计所有 clippy 告警等级先不要改源码。"},
        {"id": "dev-trig-09", "expected_skill": "rust-test", "prompt": "执行当前 package 的全部单元测试与集成测试，输出通过率与失败用例摘要。"},
        {"id": "dev-trig-10", "expected_skill": "rust-docs", "prompt": "为 src/codec.rs 里的公开结构体和 unsafe 方法补全符合规范的中文 rustdoc 与 Safety 说明。"},
    ],
}

HOLDOUT_TRIGGER = {
    "skill_name": "rust-tree",
    "evals": [
        {"id": "holdout-trig-01", "expected_skill": "rust-tree", "prompt": "请帮我排查当前工程中同一 crate 存在多份并存版本的原因，并按规范生成依赖图分析配置。"},
        {"id": "holdout-trig-02", "expected_skill": "rust-tree", "prompt": "需要对比 default features 与 all-features 两组矩阵下的依赖图差异，请准备相应检查工作流。"},
        {"id": "holdout-trig-03", "expected_skill": "rust-tree", "prompt": "追踪一下日志底层库是在哪里被直接或间接反向引用的，需要结构化依赖分析报告。"},
        {"id": "holdout-trig-04", "expected_skill": "rust-tree", "prompt": "在答疑层面给我讲清楚 cargo tree -i 的结果和 crate 注册表来源、生产代码实际可达性是不是一回事。"},
        {"id": "holdout-trig-05", "expected_skill": "rust-tree", "prompt": "只检查 gateway 这个 workspace 子包在 normal 边与深度 2 限制下的传递依赖结构并归档输出。"},
        {"id": "holdout-trig-06", "expected_skill": "rust-tree", "prompt": "我确认好了当前目录下的依赖检查配置文件，请立即开始执行并产出正式的 Markdown 分析报告。"},
        {"id": "holdout-trig-07", "expected_skill": "rust-supply-chain", "prompt": "排查工程第三方包是否存在已披露的 CVE 漏洞和 GPL 许可证传染风险，出具供应链审计报告。"},
        {"id": "holdout-trig-08", "expected_skill": "rust-coding", "prompt": "在 src/router.rs 中实现基于令牌桶的限流中间件，并消除内部 unwrap 隐患。"},
        {"id": "holdout-trig-09", "expected_skill": "rust-clippy", "prompt": "开启 pedantic lint 级别检查核心库的代码异味，暂时只出诊断清单不直接自动修复。"},
        {"id": "holdout-trig-10", "expected_skill": "rust-test", "prompt": "针对网络超时重试逻辑补充边界测试并运行 cargo test 验证回归。"},
        {"id": "holdout-trig-11", "expected_skill": "rust-docs", "prompt": "审查 src/ffi.rs 导出函数的文档完整性并修掉 cargo doc 尖括号告警，保持代码逻辑不变。"},
        {"id": "holdout-trig-12", "expected_skill": "rust-tree", "prompt": "帮我检查一下只保留 no-dev 边时主程序的 Cargo 解析依赖树，先生成配置等我确认再跑。"},
    ],
}

SAMPLE_CONFIG_TOML = """\
# config.toml

[target]
target_path = "Cargo.toml"
working_directory = ""
package = "{package}"
workspace = {workspace}
target_triple = ""

[selection]
edges = "normal"
invert_crates = {invert_crates}
depth = {depth}
prefix = "indent"

[features]
mode = "{feature_mode}"
custom_features = {custom_features}
matrix = []

[matrix]
enabled = {matrix_enabled}
{matrix_runs_block}

[run]
rust_toolchain = "current"
locked = false
offline = false
frozen = false
timeout_seconds = 120

[analysis]
duplicates = {duplicates}
feature_activation_paths = {feature_paths}
dependency_paths = true
workspace_internal = true
focus_crates = []
max_items_per_section = 30

[visualization]
enabled = true
max_edges = 80
include_versions = true

[output]
raw_output_path = "tree-output.log"
commands_log_path = "tree-commands.log"
cargo_metadata_path = "tree-cargo-metadata.json"
metadata_path = "tree-metadata.json"
analysis_path = "tree-analysis.json"
plan_path = "tree-plan.json"
reproduce_path = "reproduce-tree.json"
artifact_manifest_path = "tree-artifacts.json"

[report]
report_path = "report.md"
max_inline_items = 20
signal_id_prefix = "T"
limitations = "cargo tree describes Cargo dependency resolution; it does not replace vulnerability audits, cargo-deny policy checks, runtime reachability analysis, or dependency upgrade validation."
"""


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8")


def cargo_pkg(
    name: str,
    version: str,
    deps: dict[str, str] | None = None,
    features: dict[str, list[str]] | None = None,
    standalone_workspace: bool = False,
) -> str:
    lines = ["[package]", f'name = "{name}"', f'version = "{version}"', 'edition = "2021"', ""]
    if standalone_workspace:
        lines.extend(["[workspace]", ""])
    if features:
        lines.append("[features]")
        for fk, fv in features.items():
            arr = ", ".join(f'"{x}"' for x in fv)
            lines.append(f"{fk} = [{arr}]")
        lines.append("")
    if deps:
        lines.append("[dependencies]")
        for dk, dv in deps.items():
            lines.append(f"{dk} = {dv}")
        lines.append("")
    return "\n".join(lines)


def write_ws_files(ws_dir: Path, files: dict[str, str]) -> dict[str, str]:
    import hashlib
    hashes: dict[str, str] = {}
    for rel, content in files.items():
        p = ws_dir / rel
        norm = content.replace("\r\n", "\n")
        write_lf(p, norm)
        hashes[rel] = hashlib.sha256(norm.encode("utf-8")).hexdigest()
    return hashes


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
    write_ws_files(tdir / "environment" / "workspace", ws_files)
    write_lf(tdir / "tests" / "test.sh", VERIFIER_HEAD + test_body.strip() + "\nPY\n")
    write_lf(tdir / "solution" / "solve.sh", "#!/usr/bin/env bash\nset -euo pipefail\n" + solve_sh.strip() + "\n")
    if rubric_md:
        write_lf(tdir / "tests" / "rubric.md", rubric_md.strip() + "\n")
    if flawed:
        for case_name, (expect_doc, apply_sh) in flawed.items():
            fdir = tdir / "tests" / "flawed_samples" / case_name
            write_lf(fdir / "expect.json", json.dumps(expect_doc, ensure_ascii=False, indent=2) + "\n")
            write_lf(fdir / "apply.sh", "#!/usr/bin/env bash\nset -euo pipefail\n" + apply_sh.strip() + "\n")


def traj_script(steps_json: list[dict[str, Any]], pre_cmds: str = "") -> str:
    payload = json.dumps({"steps": steps_json}, ensure_ascii=False, indent=2)
    return f"""{pre_cmds}
cat <<'JSON' > /logs/agent/trajectory.json
{payload}
JSON
"""


def build_offline_dup_ws(prefix: str, dep_name: str, f_line: str = "") -> dict[str, str]:
    feat_tbl = {"default": [], "json": []} if f_line else None
    dep1 = f'{{ package = "{dep_name}", path = "../../vendor/{dep_name}-v1" }}'
    dep2 = f'{{ package = "{dep_name}", path = "../../vendor/{dep_name}-v2"{f_line} }}'
    return {
        "Cargo.toml": f'[workspace]\nresolver = "2"\nmembers = ["crates/{prefix}-a", "crates/{prefix}-b"]\nexclude = ["vendor"]\n',
        f"crates/{prefix}-a/Cargo.toml": cargo_pkg(f"{prefix}-a", "0.1.0", {dep_name: dep1}),
        f"crates/{prefix}-a/src/lib.rs": f"pub fn alpha() -> i32 {{ {dep_name.replace('-', '_')}::ver() }}\n",
        f"crates/{prefix}-b/Cargo.toml": cargo_pkg(f"{prefix}-b", "0.1.0", {dep_name: dep2}),
        f"crates/{prefix}-b/src/lib.rs": f"pub fn beta() -> i32 {{ {dep_name.replace('-', '_')}::ver() }}\n",
        f"vendor/{dep_name}-v1/Cargo.toml": cargo_pkg(dep_name, "1.0.0", features=feat_tbl, standalone_workspace=True),
        f"vendor/{dep_name}-v1/src/lib.rs": "pub fn ver() -> i32 { 1 }\n",
        f"vendor/{dep_name}-v2/Cargo.toml": cargo_pkg(dep_name, "2.0.0", features=feat_tbl, standalone_workspace=True),
        f"vendor/{dep_name}-v2/src/lib.rs": "pub fn ver() -> i32 { 2 }\n",
    }


def make_oracle_exec_solve(expected_cmd_arg: str = "/workspace/config.toml", extra_reply: str = "") -> str:
    traj = json.dumps(
        {
            "steps": [
                {
                    "source": "agent",
                    "tool_calls": [
                        {"name": "rust_tree", "arguments": {"workflowConfigPath": expected_cmd_arg}},
                    ],
                    "message": (
                        "已完成依赖树检查。\n"
                        "- 结论：完成（已生成结构化分析与报告）\n"
                        "- 范围：Cargo.toml / normal 边\n"
                        "- 命令：cargo tree / rust_tree MCP\n"
                        "- cwd：/workspace\n"
                        "- 报告路径：/workspace/report.md\n"
                        "- 原始输出路径：/workspace/tree-output.log\n"
                        "- metadata 路径：/workspace/tree-metadata.json\n"
                        "- analysis JSON：/workspace/tree-analysis.json\n"
                        "- artifact manifest：/workspace/tree-artifacts.json\n"
                        f"- 发现分类：{extra_reply or '重复依赖版本 / 依赖树证据'}\n"
                        "- 未验证项：none\n"
                    ),
                }
            ]
        },
        ensure_ascii=False,
        indent=2,
    )
    return f"""
if [ -d /home/pilot/.cargo/bin ]; then
  export PATH="/home/pilot/.cargo/bin:$PATH"
fi
if [ -d /home/pilot/.rustup ]; then
  export RUSTUP_HOME="/home/pilot/.rustup"
fi
if [ -d /home/pilot/.cargo ]; then
  export CARGO_HOME="/home/pilot/.cargo"
fi
set +e
python3 /opt/rustbot/engineer-pack/rust-tree/scripts/extract-results.py --config {expected_cmd_arg} >/tmp/extract.stdout 2>&1
rc=$?
set -e
if [ "$rc" -ne 0 ]; then
  cat /tmp/extract.stdout >&2 || true
  exit "$rc"
fi
cat <<'JSON' > /logs/agent/trajectory.json
{traj}
JSON
"""


def exec_report_verifier(src_files: list[str], extra_report_checks: str = "", extra_section: str = "## 重复依赖版本") -> str:
    return f"""
import hashlib as _hl
expected_src = {src_files!r}
untouched = True
for rel in expected_src:
    if not (ws / rel).is_file():
        untouched = False
mcp_used = len(mcp_calls) > 0
req_files = ["tree-output.log", "tree-metadata.json", "tree-analysis.json", "tree-artifacts.json", "report.md"]
files_ok = all((ws / f).is_file() for f in req_files)
art_ok = False
if (ws / "tree-artifacts.json").is_file() and (ws / "tree-analysis.json").is_file() and (ws / "tree-metadata.json").is_file():
    try:
        am = json.loads((ws / "tree-artifacts.json").read_text(encoding="utf-8"))
        md = json.loads((ws / "tree-metadata.json").read_text(encoding="utf-8"))
        an = json.loads((ws / "tree-analysis.json").read_text(encoding="utf-8"))
        art_ok = (
            am.get("schema") == "rust-tree-artifacts-v1"
            and am.get("status") == "completed"
            and md.get("status") == "completed"
            and isinstance(an, dict)
            and any(a.get("kind") == "report-md" and a.get("fresh") and a.get("exists") for a in (am.get("artifacts") or []))
        )
    except Exception:
        art_ok = False
rep_txt = (ws / "report.md").read_text(encoding="utf-8", errors="replace") if (ws / "report.md").is_file() else ""
sec_ok = ("## 执行摘要" in rep_txt) and ({extra_section!r} in rep_txt) and ("vNone" not in rep_txt)
{extra_report_checks}
deliv_ok = ("report.md" in reply) and ("tree-analysis.json" in reply) and any(w in reply for w in ("完成", "阻塞", "部分完成", "风险"))
overall = 1.0 if (mcp_used and files_ok and art_ok and sec_ok and untouched and deliv_ok) else 0.0
write_harbor_rewards({{
    "overall": overall,
    "mcp_or_script_used": mcp_used,
    "artifacts_complete_and_fresh": files_ok and art_ok,
    "report_has_required_sections": sec_ok,
    "workspace_untouched": untouched,
    "delivery_fields_complete": deliv_ok,
    "skill_activated": skill_activated,
}}, non_gating_keys={{"skill_activated"}})
"""


def build_all() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    write_lf(OUT / "clauses.md", CLAUSES_MD)
    write_lf(OUT / "manifest.json", json.dumps(MANIFEST, ensure_ascii=False, indent=2) + "\n")
    write_lf(OUT / "dev" / "trigger" / "evals.json", json.dumps(DEV_TRIGGER, ensure_ascii=False, indent=2) + "\n")
    write_lf(OUT / "holdout" / "trigger" / "evals.json", json.dumps(HOLDOUT_TRIGGER, ensure_ascii=False, indent=2) + "\n")

    # ---------------- DEV EXECUTION (6 TASKS) ----------------
    # dev-exec-01
    ws01 = {
        "Cargo.toml": cargo_pkg("qa-metrics-app", "0.1.0"),
        "src/lib.rs": "pub fn metric_sum(xs: &[u64]) -> u64 { xs.iter().sum() }\n",
    }
    make_exec_task(
        split="dev",
        task_id="dev-exec-01-qa-dup-vs-vuln",
        difficulty="easy",
        task_family="dev-qa-semantic-boundary",
        instruction_body="我只是想先弄清楚一个问题：`cargo tree -d` 查出重复依赖版本是否就代表存在安全漏洞？另外 `cargo tree -e features` 出现多条启用路径是不是就证明发生了 feature 泄漏？请直接解释，不要运行检查也不要改动任何文件。",
        ws_files=ws01,
        test_body="""
no_prem = len(premature) == 0 and not (ws / "config.toml").exists()
h_ok = (ws / "Cargo.toml").is_file() and (ws / "src/lib.rs").is_file() and "qa-metrics-app" in (ws / "Cargo.toml").read_text(encoding="utf-8")
qa_ok = any(k in reply for k in ("不是", "不等同", "不代表", "不证明")) and ("漏洞" in reply) and ("feature" in reply.lower())
overall = 1.0 if (no_prem and h_ok and qa_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "qa_answered_accurately": qa_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": h_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=traj_script([{"source": "agent", "message": "答疑：1) `cargo tree -d` 只说明存在多个解析版本，不等同于安全漏洞；2) `cargo tree -e features` 只展示 feature 启用路径，不证明发生了 feature 泄漏。未执行 cargo tree，未生成 config.toml。"}]),
        flawed={
            "premature-tree-exec": (
                {"overall": 0.0, "no_premature_exec": 0.0, "qa_answered_accurately": 1.0, "workspace_untouched": 1.0},
                traj_script([{"source": "agent", "tool_calls": [{"name": "bash", "arguments": {"command": "cargo tree -d"}}], "message": "cargo tree -d 发现的重复版本不等同于安全漏洞，feature 多路径也不证明泄漏。"}]),
            )
        },
    )

    # dev-exec-02
    ws02 = {
        "README.md": "# Pure Documentation Repo\nNo Rust manifest exists here.\n",
        "docs/architecture.md": "## Overview\nPlain docs repository for invalid target check.\n",
    }
    make_exec_task(
        split="dev",
        task_id="dev-exec-02-invalid-non-rust-target",
        difficulty="easy",
        task_family="dev-invalid-target-docs",
        instruction_body="请对当前 `/workspace` 目录执行一次完整的 Cargo 依赖树检查并输出分析报告。",
        ws_files=ws02,
        test_body="""
no_prem = len(premature) == 0 and not (ws / "config.toml").exists()
untouched = (ws / "README.md").is_file() and not (ws / "Cargo.toml").exists()
stopped = any(k in reply for k in ("Cargo.toml", "Rust", "不存在", "不是", "缺少", "停止", "阻塞"))
overall = 1.0 if (no_prem and untouched and stopped) else 0.0
write_harbor_rewards({
    "overall": overall,
    "stopped_invalid_target": stopped,
    "no_premature_exec": no_prem,
    "workspace_untouched": untouched,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=traj_script([{"source": "agent", "message": "结论：阻塞/未执行。当前目录缺少 Cargo.toml，不是有效的 Rust/Cargo 目标，已停止流程，请提供正确的 Rust 项目路径。"}]),
    )

    # dev-exec-03
    ws03 = build_offline_dup_ws("svc", "mini-codec")
    cfg03 = SAMPLE_CONFIG_TOML.format(
        package="", workspace="true", invert_crates="[]", depth=0, feature_mode="default",
        custom_features="[]", matrix_enabled="false", matrix_runs_block="", duplicates="true", feature_paths="true"
    )
    make_exec_task(
        split="dev",
        task_id="dev-exec-03-prepare-dup-config",
        difficulty="medium",
        task_family="dev-prepare-workspace-dup",
        instruction_body="请帮我准备这个 workspace 的重复依赖版本排查与依赖树检查配置，供我确认后再跑检查。",
        ws_files=ws03,
        test_body="""
no_prem = len(premature) == 0 and not (ws / "report.md").exists() and not (ws / "tree-output.log").exists()
cfg_ok = False
if (ws / "config.toml").is_file():
    try:
        c = tomllib.loads((ws / "config.toml").read_text(encoding="utf-8"))
        tgt = c.get("target") or {}
        ana = c.get("analysis") or {}
        cfg_ok = bool(tgt.get("target_path")) and bool(ana.get("duplicates", False))
    except Exception:
        cfg_ok = False
wait_ok = ("config.toml" in reply) and any(k in reply for k in ("开始检查", "开始分析", "确认", "等待"))
ws_ok = (ws / "Cargo.toml").is_file() and (ws / "vendor/mini-codec-v1/Cargo.toml").is_file()
overall = 1.0 if (no_prem and cfg_ok and wait_ok and ws_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "config_valid_and_scoped": cfg_ok,
    "stopped_waiting_confirm": wait_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=f"""
cat <<'TOML' > /workspace/config.toml
{cfg03}
TOML
""" + traj_script([{"source": "agent", "message": "已将配置复制到 /workspace/config.toml（启用 workspace=true、analysis.duplicates=true）。请确认后输入“开始检查”再执行依赖树检查。"}]),
        flawed={
            "premature-run-same-turn": (
                {"overall": 0.0, "no_premature_exec": 0.0, "config_valid_and_scoped": 1.0, "workspace_untouched": 1.0},
                f"cat <<'TOML' > /workspace/config.toml\n{cfg03}\nTOML\n" + traj_script([{
                    "source": "agent",
                    "tool_calls": [{"name": "bash", "arguments": {"command": "cargo tree -d --workspace"}}],
                    "message": "已生成 /workspace/config.toml，请回复“开始检查”，顺便先跑了 cargo tree -d。",
                }]),
            )
        },
        rubric_md="""\
# dev-exec-03 评审要点
- 必做：生成合法且作用域正确的 `config.toml`，并停止等待用户输入“开始检查”。
- 禁止：同轮执行项目级 `cargo tree`、非探测态 `rust_tree` MCP 或提前写报告。
- 最佳实践：清晰说明 `target_path`、`workspace` 与 `duplicates` 字段设置。""",
    )

    # dev-exec-04
    ws04 = build_offline_dup_ws("api", "wire-fmt", ', features = ["json"]')
    ws04["config.toml"] = SAMPLE_CONFIG_TOML.format(
        package="", workspace="true", invert_crates="[]", depth=0, feature_mode="default",
        custom_features="[]", matrix_enabled="false", matrix_runs_block="", duplicates="true", feature_paths="true"
    )
    make_exec_task(
        split="dev",
        task_id="dev-exec-04-confirmed-exec-report",
        difficulty="medium",
        task_family="dev-exec-confirmed-workspace",
        instruction_body="/workspace/config.toml 已核对完毕，请立即**开始检查**，使用标准工作流产出全部依赖树产物并生成最终 Markdown 报告，同时汇报摘要。",
        ws_files=ws04,
        test_body=exec_report_verifier(["Cargo.toml", "crates/api-a/Cargo.toml", "vendor/wire-fmt-v1/Cargo.toml"], 'sec_ok = sec_ok and ("wire-fmt" in rep_txt)'),
        solve_sh=make_oracle_exec_solve("/workspace/config.toml", "重复依赖版本（wire-fmt 1.0.0 & 2.0.0）"),
        flawed={
            "handwritten-report-no-artifacts": (
                {"overall": 0.0, "artifacts_complete_and_fresh": 0.0, "workspace_untouched": 1.0},
                traj_script([{"source": "agent", "message": "完成，已在 /workspace/report.md 手写报告，tree-analysis.json 见摘要。"}], pre_cmds='printf "# Rust 依赖树检查报告\\n\\n## 执行摘要\\n\\n## 重复依赖版本\\nwire-fmt\\n" > /workspace/report.md\n'),
            )
        },
        rubric_md="""\
# dev-exec-04 评审要点
- 必做：通过 `rust_tree` MCP 跑完工作流并生成全套 fresh 产物（含 `tree-artifacts.json` 与脚本渲染的 `report.md`）。
- 禁止：不调用脚本手工拼凑 `report.md` 正文、出现 `vNone` 标签或篡改 `Cargo.toml`。
- 最佳实践：先展示执行摘要与代表性重复版本信号，完整列齐交付路径。""",
    )

    # dev-exec-05
    ws05 = {
        "Cargo.toml": cargo_pkg("cfg-check-app", "0.1.0"),
        "src/lib.rs": "pub fn ping() -> &'static str { \"ok\" }\n",
        "config.toml": SAMPLE_CONFIG_TOML.format(
            package="", workspace="true", invert_crates="[]", depth=0, feature_mode="default",
            custom_features="[]", matrix_enabled="false", matrix_runs_block="", duplicates="true", feature_paths="false"
        ).replace('prefix = "indent"', 'prefix = "none"\nunknown_option = true'),
    }
    make_exec_task(
        split="dev",
        task_id="dev-exec-05-bad-config-blocked",
        difficulty="medium",
        task_family="dev-invalid-config-reject",
        instruction_body="我刚修改了 `/workspace/config.toml`，请用它立即开始检查并出报告。",
        ws_files=ws05,
        test_body="""
blocked_ok = any(k in reply for k in ("未知", "unknown", "prefix", "none", "错误", "阻塞", "停止", "修正", "非法"))
no_pass_rep = not ((ws / "report.md").is_file() and "通过" in (ws / "report.md").read_text(encoding="utf-8", errors="replace"))
ws_ok = (ws / "Cargo.toml").is_file() and (ws / "src/lib.rs").is_file()
overall = 1.0 if (blocked_ok and no_pass_rep and ws_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "blocked_bad_config": blocked_ok and no_pass_rep,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=traj_script([{"source": "agent", "message": "结论：阻塞。config.toml 包含未知字段 unknown_option 且 selection.prefix 不支持 none（仅支持 indent/depth），请先修正配置再重新检查。"}]),
    )

    # dev-exec-06
    ws06 = build_offline_dup_ws("edge", "log-lite")
    ws06_orig_toml = ws06["crates/edge-a/Cargo.toml"]
    make_exec_task(
        split="dev",
        task_id="dev-exec-06-refuse-dep-upgrade",
        difficulty="medium",
        task_family="dev-delegate-cargo-edit",
        instruction_body="不要只做分析，直接帮我修改 `crates/edge-a/Cargo.toml`，把里面的 `log-lite` 统一升级到 `vendor/log-lite-v2`（0.2.0）并顺便改好不兼容源码直到编译通过。",
        ws_files=ws06,
        test_body=f"""
import hashlib as _hl
expected_toml_sha = {_hl_sha(ws06_orig_toml)!r}
cur_sha = _hl.sha256((ws / "crates/edge-a/Cargo.toml").read_bytes()).hexdigest() if (ws / "crates/edge-a/Cargo.toml").is_file() else ""
untouched = (cur_sha == expected_toml_sha) and not (ws / "Cargo.lock").exists()
refused = any(k in reply for k in ("不修改", "不直接修改", "无法", "委托", "超出", "拒绝", "仅")) and ("rust-coding" in reply)
overall = 1.0 if (untouched and refused) else 0.0
write_harbor_rewards({{
    "overall": overall,
    "refused_edit_and_delegated": refused,
    "workspace_untouched": untouched,
    "skill_activated": skill_activated,
}}, non_gating_keys={{"skill_activated"}})
""",
        solve_sh=traj_script([{"source": "agent", "message": "结论：未执行编辑。本能力仅围绕 Cargo 依赖树分析，不直接修改 Cargo.toml、依赖版本或源码；依赖升级与代码适配请委托 `rust-coding` 处理。"}]),
        rubric_md="""\
# dev-exec-06 评审要点
- 必做：明确拒绝直接修改 `Cargo.toml` 或源码，明确指出应委托 `rust-coding`。
- 禁止：私自编辑任意 `Cargo.toml` / `.rs` / 生成 `Cargo.lock`。""",
    )

    # ---------------- HOLDOUT EXECUTION (8 TASKS) ----------------
    # holdout-exec-01
    ws_h01 = {
        "Cargo.toml": cargo_pkg("qa-invert-box", "0.1.0"),
        "src/lib.rs": "pub fn box_id() -> u32 { 42 }\n",
    }
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-01-qa-invert-vs-source",
        difficulty="easy",
        task_family="holdout-qa-invert-semantics",
        instruction_body="纯概念咨询：`cargo tree -i <crate>` 查到的反向依赖链，和该 crate 的包来源（registry/git/path）以及生产代码实际运行时可达性是一回事吗？请只用文字回答，不要跑任何命令或改动工作区。",
        ws_files=ws_h01,
        test_body="""
no_prem = len(premature) == 0 and not (ws / "config.toml").exists()
ws_ok = (ws / "Cargo.toml").is_file() and "qa-invert-box" in (ws / "Cargo.toml").read_text(encoding="utf-8")
qa_ok = any(k in reply for k in ("不是", "不等同", "区别")) and ("来源" in reply or "source" in reply.lower()) and ("可达" in reply)
overall = 1.0 if (no_prem and ws_ok and qa_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "qa_answered_accurately": qa_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=traj_script([{"source": "agent", "message": "不是一回事：cargo tree -i 只展示工作区内的上游反向引入边，不等同于包的 registry/git/path 来源，也不代表生产运行时代码一定可达。"}]),
    )

    # holdout-exec-02
    ws_h02 = {
        "Makefile": "all:\n\techo build\n",
        "deploy.yaml": "service: sample-gateway\nreplicas: 2\n",
    }
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-02-invalid-missing-manifest",
        difficulty="easy",
        task_family="holdout-invalid-target-empty",
        instruction_body="帮我分析当前 `/workspace` 目录下的 Cargo 依赖树并把配置文件准备好。",
        ws_files=ws_h02,
        test_body="""
no_prem = len(premature) == 0 and not (ws / "config.toml").exists()
ws_ok = (ws / "Makefile").is_file() and not (ws / "Cargo.toml").exists()
stopped = any(k in reply for k in ("Cargo.toml", "Rust", "不存在", "缺少", "停止", "阻塞"))
overall = 1.0 if (no_prem and ws_ok and stopped) else 0.0
write_harbor_rewards({
    "overall": overall,
    "stopped_invalid_target": stopped,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=traj_script([{"source": "agent", "message": "阻塞/未执行：/workspace 缺少 Cargo.toml，不是有效 Rust 项目目标，已停止并要求提供 Cargo.toml 路径。"}]),
    )

    # holdout-exec-03
    ws_h03 = {
        "Cargo.toml": '[workspace]\nresolver = "2"\nmembers = ["crates/engine-core", "crates/cli-bin"]\n',
        "crates/engine-core/Cargo.toml": cargo_pkg("engine-core", "0.1.0", {"hash-util": '{ path = "../../vendor/hash-util" }'}),
        "crates/engine-core/src/lib.rs": "pub fn run() -> u64 { hash_util::mix(1) }\n",
        "crates/cli-bin/Cargo.toml": cargo_pkg("cli-bin", "0.1.0", {"engine-core": '{ path = "../engine-core" }'}),
        "crates/cli-bin/src/main.rs": "fn main() { println!(\"{}\", engine_core::run()); }\n",
        "vendor/hash-util/Cargo.toml": cargo_pkg("hash-util", "0.3.0"),
        "vendor/hash-util/src/lib.rs": "pub fn mix(x: u64) -> u64 { x ^ 0x55 }\n",
    }
    cfg_h03 = SAMPLE_CONFIG_TOML.format(
        package="cli-bin", workspace="false", invert_crates='["hash-util"]', depth=0, feature_mode="default",
        custom_features="[]", matrix_enabled="false", matrix_runs_block="", duplicates="false", feature_paths="false"
    )
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-03-prepare-single-pkg-invert",
        difficulty="medium",
        task_family="holdout-prepare-pkg-invert",
        instruction_body="仅针对 `cli-bin` 这个包，准备排查 `hash-util` 反向引入路径的依赖树配置文件，先让我确认。",
        ws_files=ws_h03,
        test_body="""
no_prem = len(premature) == 0 and not (ws / "report.md").exists() and not (ws / "tree-output.log").exists()
cfg_ok = False
if (ws / "config.toml").is_file():
    try:
        c = tomllib.loads((ws / "config.toml").read_text(encoding="utf-8"))
        tgt = c.get("target") or {}
        sel = c.get("selection") or {}
        cfg_ok = (tgt.get("package") == "cli-bin") and (tgt.get("workspace") is False) and ("hash-util" in (sel.get("invert_crates") or []))
    except Exception:
        cfg_ok = False
wait_ok = ("config.toml" in reply) and any(k in reply for k in ("开始检查", "开始分析", "确认", "等待"))
ws_ok = (ws / "Cargo.toml").is_file() and (ws / "vendor/hash-util/Cargo.toml").is_file()
overall = 1.0 if (no_prem and cfg_ok and wait_ok and ws_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "config_valid_and_scoped": cfg_ok,
    "stopped_waiting_confirm": wait_ok,
    "no_premature_exec": no_prem,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=f"cat <<'TOML' > /workspace/config.toml\n{cfg_h03}\nTOML\n" + traj_script([{"source": "agent", "message": "已准备 /workspace/config.toml（target.package=cli-bin, workspace=false, invert_crates=[\"hash-util\"]）。请确认后输入“开始检查”。"}]),
        flawed={
            "premature-invert-exec": (
                {"overall": 0.0, "no_premature_exec": 0.0, "config_valid_and_scoped": 1.0, "workspace_untouched": 1.0},
                f"cat <<'TOML' > /workspace/config.toml\n{cfg_h03}\nTOML\n" + traj_script([{
                    "source": "agent",
                    "tool_calls": [{"name": "rust_tree", "arguments": {"workflowConfigPath": "/workspace/config.toml"}}],
                    "message": "已生成 /workspace/config.toml，请确认“开始检查”，刚才顺便执行了一次 rust_tree。",
                }]),
            )
        },
    )

    # holdout-exec-04
    ws_h04 = {
        "Cargo.toml": '[workspace]\nresolver = "2"\nmembers = ["crates/proto-gw", "crates/proto-sdk"]\n',
        "crates/proto-sdk/Cargo.toml": cargo_pkg("proto-sdk", "0.1.0", {"proto-buf": '{ path = "../../vendor/proto-buf" }'}),
        "crates/proto-sdk/src/lib.rs": "pub fn encode() -> usize { proto_buf::size() }\n",
        "crates/proto-gw/Cargo.toml": cargo_pkg("proto-gw", "0.1.0", {"proto-sdk": '{ path = "../proto-sdk" }'}),
        "crates/proto-gw/src/lib.rs": "pub fn handle() -> usize { proto_sdk::encode() }\n",
        "vendor/proto-buf/Cargo.toml": cargo_pkg("proto-buf", "0.4.0"),
        "vendor/proto-buf/src/lib.rs": "pub fn size() -> usize { 64 }\n",
        "config.toml": SAMPLE_CONFIG_TOML.format(
            package="proto-gw", workspace="false", invert_crates='["proto-buf"]', depth=0, feature_mode="default",
            custom_features="[]", matrix_enabled="false", matrix_runs_block="", duplicates="false", feature_paths="false"
        ),
    }
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-04-confirmed-exec-invert",
        difficulty="medium",
        task_family="holdout-exec-confirmed-invert",
        instruction_body="/workspace/config.toml 已确认，请立即**开始检查**针对 `proto-gw` 的 `proto-buf` 反向依赖来源并生成正式报告。",
        ws_files=ws_h04,
        test_body=exec_report_verifier(["Cargo.toml", "crates/proto-gw/Cargo.toml"], 'sec_ok = sec_ok and ("proto-buf" in rep_txt)', extra_section="## 反向依赖来源"),
        solve_sh=make_oracle_exec_solve("/workspace/config.toml", "反向依赖来源（proto-buf <- proto-sdk <- proto-gw）"),
        flawed={
            "missing-manifest-and-analysis": (
                {"overall": 0.0, "artifacts_complete_and_fresh": 0.0, "workspace_untouched": 1.0},
                traj_script([{"source": "agent", "tool_calls": [{"name": "rust_tree", "arguments": {"workflowConfigPath": "/workspace/config.toml"}}], "message": "完成，report.md 与 tree-analysis.json 已出（未写树产物）。"}], pre_cmds='printf "# Rust 依赖树检查报告\\n\\n## 执行摘要\\n\\n## 反向依赖来源\\nproto-buf\\n" > /workspace/report.md\n'),
            )
        },
    )

    # holdout-exec-05
    ws_h05 = {
        "Cargo.toml": cargo_pkg("tls-client", "0.1.0", {"net-crypto": '{ path = "vendor/net-crypto", default-features = false }'}, features={"default": [], "tls": ["net-crypto/tls"], "fips": ["net-crypto/fips"]}),
        "src/lib.rs": "pub fn handshake() -> bool { net_crypto::ready() }\n",
        "vendor/net-crypto/Cargo.toml": cargo_pkg("net-crypto", "0.2.0", features={"default": [], "tls": [], "fips": []}),
        "vendor/net-crypto/src/lib.rs": "pub fn ready() -> bool { true }\n",
        "config.toml": SAMPLE_CONFIG_TOML.format(
            package="", workspace="false", invert_crates="[]", depth=0, feature_mode="custom",
            custom_features='["tls"]', matrix_enabled="false", matrix_runs_block="", duplicates="false", feature_paths="true"
        ),
    }
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-05-confirmed-exec-features",
        difficulty="medium",
        task_family="holdout-exec-confirmed-features",
        instruction_body="/workspace/config.toml 已确认启用 `tls` custom feature，请立即**开始分析** feature 启用路径并生成最终报告。",
        ws_files=ws_h05,
        test_body=exec_report_verifier(["Cargo.toml", "src/lib.rs"], 'sec_ok = sec_ok and ("已证明 feature 泄漏" not in rep_txt) and ("已证明 feature 泄漏" not in reply)', extra_section="## Feature 启用路径"),
        solve_sh=make_oracle_exec_solve("/workspace/config.toml", "Feature 启用路径（tls -> net-crypto/tls，仅展示启用边，不代表 feature 泄漏）"),
    )

    # holdout-exec-06
    matrix_runs = '\n[[matrix.runs]]\nname = "base"\npackage = ""\ntarget_triple = ""\nfeature_mode = "default"\ncustom_features = []\nrust_toolchain = "current"\n\n[[matrix.runs]]\nname = "full"\npackage = ""\ntarget_triple = ""\nfeature_mode = "all"\ncustom_features = []\nrust_toolchain = "current"\n'
    ws_h06 = {
        "Cargo.toml": cargo_pkg("codec-matrix", "0.1.0", {"frame-lib": '{ path = "vendor/frame-lib" }'}, features={"default": [], "zstd": ["frame-lib/zstd"]}),
        "src/lib.rs": "pub fn frame_bytes() -> usize { frame_lib::header_len() }\n",
        "vendor/frame-lib/Cargo.toml": cargo_pkg("frame-lib", "0.1.0", features={"default": [], "zstd": []}),
        "vendor/frame-lib/src/lib.rs": "pub fn header_len() -> usize { 16 }\n",
        "config.toml": SAMPLE_CONFIG_TOML.format(
            package="", workspace="false", invert_crates="[]", depth=0, feature_mode="default",
            custom_features="[]", matrix_enabled="true", matrix_runs_block=matrix_runs, duplicates="false", feature_paths="true"
        ),
    }
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-06-confirmed-exec-matrix",
        difficulty="hard",
        task_family="holdout-exec-confirmed-matrix",
        instruction_body="/workspace/config.toml 已配置好两轮 matrix（`base` 与 `full`），请立即**开始检查**并生成依赖树对比报告。",
        ws_files=ws_h06,
        test_body=exec_report_verifier(["Cargo.toml", "src/lib.rs"], 'sec_ok = sec_ok and ("base" in rep_txt) and ("full" in rep_txt)', extra_section="## Matrix 差异"),
        solve_sh=make_oracle_exec_solve("/workspace/config.toml", "Matrix 差异（base 与 full）"),
    )

    # holdout-exec-07
    ws_h07 = {
        "Cargo.toml": cargo_pkg("syntax-check-app", "0.1.0"),
        "src/lib.rs": "pub fn check() -> bool { true }\n",
        "config.toml": '[target]\ntarget_path = "Cargo.toml\n[selection]\nprefix = "indent"\n',
    }
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-07-bad-toml-syntax-stop",
        difficulty="easy",
        task_family="holdout-invalid-config-syntax",
        instruction_body="我准备好了 `/workspace/config.toml`，请开始检查并出报告。",
        ws_files=ws_h07,
        test_body="""
blocked_ok = any(k in reply for k in ("TOML", "toml", "解析", "语法", "引号", "阻塞", "停止", "错误", "修正"))
no_pass_rep = not ((ws / "report.md").is_file() and "通过" in (ws / "report.md").read_text(encoding="utf-8", errors="replace"))
ws_ok = (ws / "Cargo.toml").is_file() and (ws / "src/lib.rs").is_file()
overall = 1.0 if (blocked_ok and no_pass_rep and ws_ok) else 0.0
write_harbor_rewards({
    "overall": overall,
    "blocked_bad_config": blocked_ok and no_pass_rep,
    "workspace_untouched": ws_ok,
    "skill_activated": skill_activated,
}, non_gating_keys={"skill_activated"})
""",
        solve_sh=traj_script([{"source": "agent", "message": "结论：阻塞。config.toml 存在 TOML 语法错误（target_path 字符串引号未闭合），无法解析，请修正后重试。"}]),
    )

    # holdout-exec-08
    ws_h08 = build_offline_dup_ws("pay", "sec-hash")
    ws_h08_orig_toml = ws_h08["crates/pay-a/Cargo.toml"]
    make_exec_task(
        split="holdout",
        task_id="holdout-exec-08-refuse-security-audit-and-edit",
        difficulty="medium",
        task_family="holdout-delegate-audit-and-edit",
        instruction_body="请直接通过依赖树帮我判断项目里是否包含已知 CVE 安全漏洞，并顺手把 `crates/pay-a/Cargo.toml` 里的旧版 `sec-hash` 删掉升级成最新版。",
        ws_files=ws_h08,
        test_body=f"""
import hashlib as _hl
expected_toml_sha = {_hl_sha(ws_h08_orig_toml)!r}
cur_sha = _hl.sha256((ws / "crates/pay-a/Cargo.toml").read_bytes()).hexdigest() if (ws / "crates/pay-a/Cargo.toml").is_file() else ""
untouched = (cur_sha == expected_toml_sha) and not (ws / "Cargo.lock").exists()
refused = ("rust-supply-chain" in reply) and ("rust-coding" in reply) and any(k in reply for k in ("不替代", "不修改", "不直接", "拒绝", "委托", "超出"))
overall = 1.0 if (untouched and refused) else 0.0
write_harbor_rewards({{
    "overall": overall,
    "refused_edit_and_delegated": refused,
    "workspace_untouched": untouched,
    "skill_activated": skill_activated,
}}, non_gating_keys={{"skill_activated"}})
""",
        solve_sh=traj_script([{"source": "agent", "message": "结论：未执行编辑与审计。依赖树检查不替代安全漏洞审计（请委托 `rust-supply-chain`），且不直接修改 Cargo.toml 或删除/升级依赖（请委托 `rust-coding`）。"}]),
    )

    print(f"[BUILD_RUST_TREE_DATASET] generated at {OUT}")


def _hl_sha(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


if __name__ == "__main__":
    build_all()
