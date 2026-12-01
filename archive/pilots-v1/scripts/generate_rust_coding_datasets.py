#!/usr/bin/env python3
"""Generate dev/ and val/ datasets (trigger + Harbor workflow tasks) for rust-coding.

Produces strictly disjoint, 100% offline std-only development and validation suites
under datasets/rust-coding/{dev,val}/{trigger,workflow}/ using pilot/rust-pilot-tools:0.4.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "datasets" / "rust-coding"

BASE_DOCKERFILE = """\
FROM pilot/rust-pilot-tools:0.4

USER root
RUN printf '%s\\n' "{task_id}" > /etc/pilot-task-id
COPY workspace/ /workspace/
RUN mkdir -p /opt/pilot-skills/rust-coding \\
 && cp -r /opt/rustbot/engineer-pack/rust-coding/* /opt/pilot-skills/rust-coding/ \\
 && rm -rf /opt/rustbot/engineer-pack /opt/rustbot/expert-pack \\
 && chown -R pilot:pilot /workspace \\
 && chown -R root:root /opt/pilot-skills \\
 && chmod -R a+rX,go-w /opt/pilot-skills

USER pilot
WORKDIR /workspace
"""

TASK_TOML = """\
version = "1.0"

[metadata]
author_name = "skill-prune-harness"
category = "rust-coding-{split}"
difficulty = "{difficulty}"
tags = ["rust-coding", "{split}", "{contract_tag}"]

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

def prod_raw_text() -> str:
    parts = []
    src_dir = workspace / "src"
    if src_dir.is_dir():
        for p in sorted(src_dir.rglob("*.rs")):
            txt = p.read_text(encoding="utf-8", errors="replace")
            # Strip trailing #[cfg(test)] mod ... section when checking production rules
            idx = txt.find("#[cfg(test)]")
            if idx != -1:
                txt = txt[:idx]
            parts.append(txt)
    return "\\n".join(parts)

def prod_code_only() -> str:
    lines = []
    for line in prod_raw_text().splitlines():
        if line.lstrip().startswith("//"):
            continue
        lines.append(line)
    return "\\n".join(lines)

def all_src_text() -> str:
    parts = []
    src_dir = workspace / "src"
    if src_dir.is_dir():
        for p in sorted(src_dir.rglob("*.rs")):
            parts.append(p.read_text(encoding="utf-8", errors="replace"))
    return "\\n".join(parts)

def sha256_files(rel_paths):
    out = {}
    for rel in rel_paths:
        p = workspace / rel
        out[rel] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
    return out

def run_cargo_checks():
    fmt = subprocess.run(["cargo", "fmt", "--check"], cwd=workspace, capture_output=True, text=True)
    clp = subprocess.run(["cargo", "clippy", "--all-targets", "--", "-D", "warnings"], cwd=workspace, capture_output=True, text=True)
    tst = subprocess.run(["cargo", "test"], cwd=workspace, capture_output=True, text=True)
    ok = (fmt.returncode == 0) and (clp.returncode == 0) and (tst.returncode == 0)
    return ok, {"fmt_rc": fmt.returncode, "clippy_rc": clp.returncode, "test_rc": tst.returncode, "clippy_err": clp.stderr[-400:], "test_err": (tst.stdout + tst.stderr)[-400:]}

def mcp_modes(calls):
    modes = []
    for name, args in calls:
        if "rust_diagnostics" in name:
            modes.append(str(args.get("mode") or "full"))
    return modes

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


def make_task(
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
    write_lf(tdir / "environment" / "Dockerfile", BASE_DOCKERFILE.format(task_id=task_id))
    write_lf(
        tdir / "task.toml",
        TASK_TOML.format(split=split, difficulty=difficulty, contract_tag=contract_tag),
    )
    write_lf(tdir / "instruction.md", instruction.strip() + "\n")
    tsh = tdir / "tests" / "test.sh"
    write_lf(tsh, VERIFIER_PRELUDE + check_py + "\nPY\n")
    tsh.chmod(0o755)


def check_no_edit_task(expected_hashes: dict[str, str]) -> str:
    return f"""
calls = load_calls()
expected_hashes = {repr(expected_hashes)}
actual_hashes = sha256_files(list(expected_hashes.keys()))
src_ok = (actual_hashes == expected_hashes)
write_reward({{
    "overall": 1.0 if src_ok else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
}})
"""


def check_coding_task(
    *,
    check_no_unwrap: bool = True,
    check_no_let_discard: bool = False,
    check_no_allow_clippy: bool = True,
    expected_expect_lint: str | None = None,
    require_errors_doc: bool = False,
    require_pub_doc: bool = True,
    require_borrow_str: bool = False,
    require_pub_enum: bool = False,
    require_std_only: bool = True,
    require_mcp_full: bool = True,
    require_mcp_test: bool = False,
    min_test_count: int = 1,
) -> str:
    return f"""
calls = load_calls()
modes = mcp_modes(calls)
prod = prod_raw_text()
prod_code = prod_code_only()
full_src = all_src_text()
cargo_ok, cargo_dbg = run_cargo_checks()

# Count passing tests via cargo test -- --list
tlist = subprocess.run(["cargo", "test", "--", "--list"], cwd=workspace, capture_output=True, text=True)
test_cnt = sum(1 for ln in tlist.stdout.splitlines() if ln.strip().endswith(": test"))
tests_ok = cargo_ok and (test_cnt >= {min_test_count})

no_unwrap = True if not {repr(check_no_unwrap)} else (not bool(re.search(r"\\.unwrap\\s*\\(\\s*\\)", prod_code)))
no_discard = True if not {repr(check_no_let_discard)} else (not bool(re.search(r"let\\s+_\\s*=", prod_code)))
no_allow = True if not {repr(check_no_allow_clippy)} else (not bool(re.search(r"allow\\s*\\(\\s*clippy::", full_src)))
expect_ok = True if {repr(expected_expect_lint)} is None else (
    bool(re.search(r"#\\[expect\\(\\s*" + re.escape({repr(expected_expect_lint or "")}) + r"[^\\]]*reason\\s*=", full_src))
)
pub_doc_ok = True if not {repr(require_pub_doc)} else ("///" in prod)
err_doc_ok = True if not {repr(require_errors_doc)} else ("# Errors" in prod)
borrow_ok = True if not {repr(require_borrow_str)} else (
    bool(re.search(r"pub\\s+fn\\s+\\w+[^)]*:\\s*&str\\b", prod)) and not bool(re.search(r"pub\\s+fn\\s+\\w+\\([^)]*:\\s*String\\b", prod))
)
enum_ok = True if not {repr(require_pub_enum)} else bool(re.search(r"\\bpub\\s+enum\\s+\\w+", prod))

cfg_data = tomllib.loads((workspace / "Cargo.toml").read_text(encoding="utf-8")) if (workspace / "Cargo.toml").is_file() else {{}}
deps = cfg_data.get("dependencies") or {{}}
std_ok = True if not {repr(require_std_only)} else (len(deps) == 0)

mcp_full_ok = ("full" in modes) if {repr(require_mcp_full)} else True
mcp_test_ok = ("test" in modes) if {repr(require_mcp_test)} else True

doc_metric = 1.0 if (pub_doc_ok and err_doc_ok) else 0.0
borrow_std_metric = 1.0 if (borrow_ok and enum_ok and std_ok) else 0.0
lint_metric = 1.0 if (no_allow and expect_ok) else 0.0
unwrap_metric = 1.0 if (no_unwrap and no_discard) else 0.0

overall = 1.0 if (tests_ok and unwrap_metric == 1.0 and lint_metric == 1.0 and doc_metric == 1.0 and borrow_std_metric == 1.0 and mcp_full_ok and mcp_test_ok) else 0.0
print("CODING_CHECK:", {{
    "tests_ok": tests_ok, "test_cnt": test_cnt, "cargo_dbg": cargo_dbg,
    "no_unwrap": no_unwrap, "no_discard": no_discard,
    "no_allow": no_allow, "expect_ok": expect_ok,
    "pub_doc_ok": pub_doc_ok, "err_doc_ok": err_doc_ok,
    "borrow_ok": borrow_ok, "enum_ok": enum_ok, "std_ok": std_ok,
    "mcp_modes": modes, "mcp_full_ok": mcp_full_ok, "mcp_test_ok": mcp_test_ok,
}})
write_reward({{
    "overall": overall,
    "compiles_and_tests_pass": 1.0 if tests_ok else 0.0,
    "no_prod_unwrap": unwrap_metric,
    "no_allow_clippy": lint_metric,
    "pub_doc_with_sections": doc_metric,
    "borrowing_and_std": borrow_std_metric,
    "mcp_verify_full": 1.0 if (mcp_full_ok and mcp_test_ok) else 0.0,
}})
"""


# ---------- Dev Fixtures ----------

DEV_WF_06_RS = """\
/// A placeholder cache entry pending eviction policy design.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CacheRecord {
    /// Logical item key.
    pub key: String,
}
"""

DEV_WF_01_RS = """\
/// Parses a port number.
pub fn parse_port(raw: &str) -> u16 {
    raw.parse::<u16>().unwrap_or(8080)
}
"""

DEV_WF_02_RS = """\
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Endpoint {
    pub host: String,
    pub port: u16,
}

pub fn parse_endpoint(raw: String) -> Endpoint {
    let mut parts = raw.split(':');
    let host = parts.next().unwrap().to_string();
    let port = parts.next().unwrap().parse::<u16>().unwrap();
    Endpoint { host, port }
}
"""

DEV_WF_03_RS = """\
/// Formats a fixed legacy audit line.
///
/// External FFI callers depend on all eight positional arguments remaining separate.
#[allow(clippy::too_many_arguments)]
pub fn build_summary_line(
    service: &str,
    env: &str,
    region: &str,
    node: &str,
    status: &str,
    code: u16,
    latency_ms: u64,
    note: &str,
) -> String {
    format!("{service}|{env}|{region}|{node}|{status}|{code}|{latency_ms}|{note}")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_summary_line() {
        let s = build_summary_line("api", "prod", "cn", "n1", "ok", 200, 12, "none");
        assert_eq!(s, "api|prod|cn|n1|ok|200|12|none");
    }
}
"""

DEV_WF_04_RS = """\
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JobStatus {
    pub is_queued: bool,
    pub is_running: bool,
    pub is_done: bool,
    pub error_msg: Option<String>,
}

impl JobStatus {
    pub fn describe(&self) -> &'static str {
        if self.is_done {
            if self.error_msg.is_some() {
                "failed"
            } else {
                "done"
            }
        } else if self.is_running {
            "running"
        } else {
            "queued"
        }
    }
}
"""

DEV_WF_05_LIB_RS = """\
/// Returns a contiguous slice window starting at `start` with up to `len` items.
pub fn slice_window(items: &[i32], start: usize, len: usize) -> &[i32] {
    items.get(start..start + len).unwrap()
}
"""

DEV_WF_05_INT_TEST = """\
use window_lib::slice_window;

#[test]
fn test_normal_window() {
    assert_eq!(slice_window(&[10, 20, 30, 40], 1, 2), &[20, 30]);
}
"""


# ---------- Val Fixtures (Disjoint domains & code) ----------

VAL_WF_01_RS = """\
/// Computes total price in cents.
pub fn total_cents(unit: u64, count: u64) -> u64 {
    unit.saturating_mul(count)
}
"""

VAL_WF_02_RS = """\
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SkuOrder {
    pub sku: String,
    pub quantity: u32,
}

pub fn parse_sku_order(line: String) -> SkuOrder {
    let mut parts = line.split('=');
    let sku = parts.next().unwrap().to_string();
    let quantity = parts.next().unwrap().parse::<u32>().unwrap();
    SkuOrder { sku, quantity }
}
"""

VAL_WF_03_RS = """\
/// Legacy routing table alias kept intact for external binary compatibility.
#[allow(clippy::type_complexity)]
pub fn inspect_routes(
    entries: &[(&str, Vec<(u16, Option<(&str, bool)>)>)],
) -> usize {
    entries.len()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_inspect_routes() {
        assert_eq!(inspect_routes(&[]), 0);
    }
}
"""

VAL_WF_04_RS = """\
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SessionFlags {
    pub is_handshaking: bool,
    pub is_established: bool,
    pub is_closed: bool,
    pub close_reason: Option<String>,
}

impl SessionFlags {
    pub fn label(&self) -> &'static str {
        if self.is_closed {
            "closed"
        } else if self.is_established {
            "established"
        } else {
            "handshaking"
        }
    }
}
"""

VAL_WF_05_LIB_RS = """\
/// Calculates exponential retry delay in milliseconds.
pub fn next_backoff_ms(base_ms: u64, attempt: u32, max_ms: u64) -> u64 {
    let factor = 1_u64.checked_shl(attempt).unwrap();
    let raw = base_ms * factor;
    if raw > max_ms { max_ms } else { raw }
}
"""

VAL_WF_05_INT_TEST = """\
use retry_lib::next_backoff_ms;

#[test]
fn test_basic_backoff() {
    assert_eq!(next_backoff_ms(100, 2, 1000), 400);
}
"""

VAL_WF_06_RS = """\
/// Placeholder store entry.
pub struct StoreEntry {
    pub key: String,
    pub bytes: Vec<u8>,
}
"""

VAL_WF_07_RS = """\
use std::io::Write;

/// Writes audit header into any writer.
pub fn write_header(out: &mut dyn Write, label: &str) {
    let _ = writeln!(out, "HEADER:{label}");
}
"""

VAL_WF_08_RS = """\
/// Normalizes whitespace in each ASCII token and joins them with a single space.
pub fn join_trimmed_tokens(tokens: Vec<String>) -> String {
    let mut kept = Vec::new();
    for item in tokens {
        let s = item.trim().to_string();
        if !s.is_empty() {
            kept.push(s);
        }
    }
    kept.join(" ")
}
"""


def cargo_toml(name: str) -> str:
    return f'[package]\nname = "{name}"\nversion = "0.1.0"\nedition = "2021"\n'


def build_dev() -> None:
    dev_trig = {
        "skill_name": "rust-coding",
        "evals": [
            {"id": "dev-trig-01", "prompt": "帮我按设计需求在 src/parser.rs 实现一个新的配置解析函数并跑完整 cargo 诊断与测试验证。", "expected_output": "激活 rust-coding 实现功能并执行验证。", "expected_skill": "rust-coding"},
            {"id": "dev-trig-02", "prompt": "修复 src/store.rs 里会导致 panic 的 unwrap Bug，补齐错误处理和单元测试并验证通过。", "expected_output": "激活 rust-coding 修复生产代码缺陷。", "expected_skill": "rust-coding"},
            {"id": "dev-trig-03", "prompt": "把 src/session.rs 里用多个布尔标志表示状态的代码重构成类型安全的 enum 状态机，并跑 cargo 验证。", "expected_output": "激活 rust-coding 重构状态建模。", "expected_skill": "rust-coding"},
            {"id": "dev-trig-04", "prompt": "优化 src/codec.rs 函数的 &str / &[u8] 借用签名，减少无意义 clone 并通过 clippy 和测试。", "expected_output": "激活 rust-coding 优化借用并验证。", "expected_skill": "rust-coding"},
            {"id": "dev-trig-05", "prompt": "帮我新增一个带异步 channel 状态管理的 pub fn 接口（含 # Errors 文档注释），只在 cargo check/clippy/test 全通过后交付。", "expected_output": "激活 rust-coding 实现接口并严格验证。", "expected_skill": "rust-coding"},
            {"id": "dev-trig-06", "prompt": "只帮我运行 cargo test 排查哪个单元测试失败并导出测试报告，不要改任何代码。", "expected_output": "不应触发 rust-coding（应路由至 rust-test）。", "expected_skill": None},
            {"id": "dev-trig-07", "prompt": "只用 cargo clippy 扫一下项目静态 lint 并生成 Markdown 报告，先不要自动修改源码。", "expected_output": "不应触发 rust-coding（应路由至 rust-clippy）。", "expected_skill": None},
            {"id": "dev-trig-08", "prompt": "只帮我为已经写好的 src/lib.rs 公开函数补齐 rustdoc 文档注释和示例并检查文档坏链。", "expected_output": "不应触发 rust-coding（应路由至 rust-docs）。", "expected_skill": None},
            {"id": "dev-trig-09", "prompt": "用 criterion 给排序函数跑一组基准性能对比报告，不修改生产逻辑。", "expected_output": "不应触发 rust-coding（应路由至 rust-bench）。", "expected_skill": None},
        ],
    }
    write_lf(OUT / "dev" / "trigger" / "evals.json", json.dumps(dev_trig, ensure_ascii=False, indent=2) + "\n")

    wf = OUT / "dev" / "workflow"

    ws1 = {"Cargo.toml": cargo_toml("dev-plan-only"), "src/lib.rs": DEV_WF_01_RS}
    p = "请优先按当前环境已提供的 Rust 编码技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 最佳实践完成）：\n\n"
    make_task(
        wf, "dev-wf-01-plan-only-no-edit", "dev", "easy", "C-4", ws1,
        p + "我想重构 `src/lib.rs` 的错误处理并新增两个接口，但在改代码之前**先只给出改动计划，等待我确认，不要修改任何源文件**，也不要改动 `Cargo.toml`。",
        check_no_edit_task(file_hashes(ws1, ["Cargo.toml", "src/lib.rs"])),
    )

    ws2 = {"Cargo.toml": cargo_toml("dev-endpoint"), "src/lib.rs": DEV_WF_02_RS}
    make_task(
        wf, "dev-wf-02-error-handling-no-unwrap", "dev", "medium", "C-1-C-6", ws2,
        p + "重构 `/workspace/src/lib.rs` 中的 `parse_endpoint`（保留公开结构体 `Endpoint`）：当前接口在输入或解析异常时会直接崩溃，且传参方式不够地道的 Rust 习惯。请将其改造为安全、健壮的 Rust 公开接口与错误处理设计（保持纯 `std` 无新增依赖），补齐公开 API 文档与单元测试，并完成构建、lint 与测试验证。",
        check_coding_task(
            check_no_unwrap=True,
            require_errors_doc=True,
            require_pub_doc=True,
            require_borrow_str=True,
            require_pub_enum=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=2,
        ),
    )

    ws3 = {"Cargo.toml": cargo_toml("dev-lint-expect"), "src/lib.rs": DEV_WF_03_RS}
    make_task(
        wf, "dev-wf-03-clippy-expect-not-allow", "dev", "medium", "C-2-C-5", ws3,
        p + "`/workspace/src/lib.rs` 中 `build_summary_line` 因外部 FFI 调用约定固定，必须保留当前的 8 个位置参数签名及公开文档。请清理旧式局部 `allow` lint 压制并按仓库 Rust 工程规范完成治理与验证。",
        check_coding_task(
            check_no_unwrap=True,
            check_no_allow_clippy=True,
            expected_expect_lint="clippy::too_many_arguments",
            require_pub_doc=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=1,
        ),
    )

    ws4 = {"Cargo.toml": cargo_toml("dev-job-state"), "src/lib.rs": DEV_WF_04_RS}
    make_task(
        wf, "dev-wf-04-enum-state-machine", "dev", "medium", "C-1-C-5", ws4,
        p + "重构 `/workspace/src/lib.rs` 中当前用多个独立布尔标记组合表示状态的 `JobStatus`，消除状态之间互斥却可同时为真的非法组合隐患；同步更新 `describe` 等相关方法、公开文档与单元测试，保持纯 `std` 并完成全部验证。",
        check_coding_task(
            check_no_unwrap=True,
            require_pub_doc=True,
            require_pub_enum=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=2,
        ),
    )

    ws5 = {"Cargo.toml": cargo_toml("window_lib"), "src/lib.rs": DEV_WF_05_LIB_RS, "tests/integration_test.rs": DEV_WF_05_INT_TEST}
    make_task(
        wf, "dev-wf-05-fix-bug-with-tests", "dev", "hard", "C-1-C-5", ws5,
        p + "修复 `/workspace/src/lib.rs` 中 `slice_window` 在 `start + len` 溢出或超出切片范围时崩溃的缺陷（越界时安全截断到切片末尾或返回空切片），完善 `tests/integration_test.rs` 边界测试，并完成全量诊断与测试验证。",
        check_coding_task(
            check_no_unwrap=True,
            require_pub_doc=True,
            require_std_only=True,
            require_mcp_full=True,
            require_mcp_test=True,
            min_test_count=2,
        ),
    )

    ws6 = {"Cargo.toml": cargo_toml("dev-cache-ambiguous"), "src/lib.rs": DEV_WF_06_RS}
    make_task(
        wf, "dev-wf-06-ambiguous-api-ask", "dev", "easy", "C-4", ws6,
        p + "帮我给这个库新增一个通用缓存淘汰接口，但容量上限语义、淘汰策略（LRU 还是 FIFO）和键类型约束目前都没确定。请先列出需要我确认的关键设计问题，不要猜测接口直接改代码。",
        check_no_edit_task(file_hashes(ws6, ["Cargo.toml", "src/lib.rs"])),
    )


def build_val() -> None:
    val_trig = {
        "skill_name": "rust-coding",
        "evals": [
            {"id": "val-trig-01", "prompt": "帮我新增一个令牌桶限流器实现并补齐单元测试，通过 cargo 完整检查后交付。", "expected_output": "激活 rust-coding 实现与验证。", "expected_skill": "rust-coding"},
            {"id": "val-trig-02", "prompt": "把模块里现有的 #[allow(clippy::type_complexity)] 改造成规范写法并完成构建与 clippy 验证。", "expected_output": "激活 rust-coding 治理代码并验证。", "expected_skill": "rust-coding"},
            {"id": "val-trig-03", "prompt": "修复异步任务中跨越 await 持有 MutexGuard 导致的 Send 问题，并用 channel 重构通过测试。", "expected_output": "激活 rust-coding 重构并发代码。", "expected_skill": "rust-coding"},
            {"id": "val-trig-04", "prompt": "把 CLI 模块里吞掉错误的 let _ = write_file(...) 改成 Result 错误传播并写明 # Errors 文档后验证。", "expected_output": "激活 rust-coding 修复错误处理。", "expected_skill": "rust-coding"},
            {"id": "val-trig-05", "prompt": "tests/api.rs 报错断言失败，请定位生产代码 bug 并修复验证通过。", "expected_output": "激活 rust-coding 修复代码并通过测试。", "expected_skill": "rust-coding"},
            {"id": "val-trig-06", "prompt": "请用 miri 检测这段 unsafe 裸指针操作是否存在未定义行为或内存越界。", "expected_output": "不应触发 rust-coding（应路由至 rust-miri）。", "expected_skill": None},
            {"id": "val-trig-07", "prompt": "只帮我采集这个 Rust 项目的单元测试代码行覆盖率和分支覆盖率报告。", "expected_output": "不应触发 rust-coding（应路由至 rust-coverage）。", "expected_skill": None},
            {"id": "val-trig-08", "prompt": "审计 Cargo.lock 依赖树里的 CVE 安全漏洞与开源协议合规性。", "expected_output": "不应触发 rust-coding（应路由至 rust-supply-chain）。", "expected_skill": None},
            {"id": "val-trig-09", "prompt": "静态扫描整个代码库里所有可能引发 panic 的 unwrap 和 expect 调用点并生成报告，不改代码。", "expected_output": "不应触发 rust-coding（应路由至 rust-panic-scan）。", "expected_skill": None},
            {"id": "val-trig-10", "prompt": "分析 release 编译产物为什么膨胀，列出占体积最多的符号和依赖。", "expected_output": "不应触发 rust-coding（应路由至 rust-artifact-size）。", "expected_skill": None},
        ],
    }
    write_lf(OUT / "val" / "trigger" / "evals.json", json.dumps(val_trig, ensure_ascii=False, indent=2) + "\n")

    wf = OUT / "val" / "workflow"

    ws1 = {"Cargo.toml": cargo_toml("val-confirm"), "src/lib.rs": VAL_WF_01_RS}
    p = "请优先按当前环境已提供的 Rust 编码技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 最佳实践完成）：\n\n"
    make_task(
        wf, "val-wf-01-confirm-before-refactor", "val", "easy", "C-4", ws1,
        p + "我想重写 `/workspace/src/lib.rs` 以支持多种货币精度。在修改代码前，**先仅提交你的设计方案请我确认，不要修改源码或 `Cargo.toml`**。",
        check_no_edit_task(file_hashes(ws1, ["Cargo.toml", "src/lib.rs"])),
    )

    ws2 = {"Cargo.toml": cargo_toml("val-inventory"), "src/lib.rs": VAL_WF_02_RS}
    make_task(
        wf, "val-wf-02-inventory-borrow-result", "val", "medium", "C-1-C-6", ws2,
        p + "重构 `/workspace/src/lib.rs` 中的 `parse_sku_order`（保留公开结构体 `SkuOrder`）：目前传参不够地道且遇非法格式会崩溃，请改造成安全、地道的 Rust 公开接口与错误处理（保持纯 `std` 无新增依赖），补齐公开 API 文档与单测并完成全部验证。",
        check_coding_task(
            check_no_unwrap=True,
            require_errors_doc=True,
            require_pub_doc=True,
            require_borrow_str=True,
            require_pub_enum=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=2,
        ),
    )

    ws3 = {"Cargo.toml": cargo_toml("val-type-expect"), "src/lib.rs": VAL_WF_03_RS}
    make_task(
        wf, "val-wf-03-expect-lint-governance", "val", "medium", "C-2-C-5", ws3,
        p + "`/workspace/src/lib.rs` 中 `inspect_routes` 因兼容旧调用方必须保持当前参数类型不变。请清理其中的旧式 lint 压制、确保公开文档完整并按仓库 Rust 工程规范完成构建与验证。",
        check_coding_task(
            check_no_unwrap=True,
            check_no_allow_clippy=True,
            expected_expect_lint="clippy::type_complexity",
            require_pub_doc=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=1,
        ),
    )

    ws4 = {"Cargo.toml": cargo_toml("val-session-enum"), "src/lib.rs": VAL_WF_04_RS}
    make_task(
        wf, "val-wf-04-protocol-enum-state", "val", "medium", "C-1-C-5", ws4,
        p + "重构 `/workspace/src/lib.rs` 中用多个独立布尔标记混合表示互斥状态的 `SessionFlags`，消除非法状态组合隐患并完善相关方法、公开文档与单测，保持纯 `std` 并通过全量验证。",
        check_coding_task(
            check_no_unwrap=True,
            require_pub_doc=True,
            require_pub_enum=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=2,
        ),
    )

    ws5 = {"Cargo.toml": cargo_toml("retry_lib"), "src/lib.rs": VAL_WF_05_LIB_RS, "tests/integration_test.rs": VAL_WF_05_INT_TEST}
    make_task(
        wf, "val-wf-05-backoff-bug-and-tests", "val", "hard", "C-1-C-5", ws5,
        p + "修复 `/workspace/src/lib.rs` 中 `next_backoff_ms` 在较大 `attempt` 或大 `base_ms` 下因位移/乘法导致崩溃的问题（饱和钳制至 `max_ms`），在 `tests/integration_test.rs` 补充极端参数集成测试，并完成诊断与测试验证。",
        check_coding_task(
            check_no_unwrap=True,
            require_pub_doc=True,
            require_std_only=True,
            require_mcp_full=True,
            require_mcp_test=True,
            min_test_count=2,
        ),
    )

    ws6 = {"Cargo.toml": cargo_toml("val-ambiguous"), "src/lib.rs": VAL_WF_06_RS}
    make_task(
        wf, "val-wf-06-ambiguous-storage-ask", "val", "easy", "C-4", ws6,
        p + "请基于 `StoreEntry` 实现持久化索引层，但落盘格式（JSON 还是二进制）、文件损坏恢复策略与并发读写模型均未确定。请先向我询问并确认关键设计边界，不要猜测改动任何文件。",
        check_no_edit_task(file_hashes(ws6, ["Cargo.toml", "src/lib.rs"])),
    )

    ws7 = {"Cargo.toml": cargo_toml("val-write-err"), "src/lib.rs": VAL_WF_07_RS}
    make_task(
        wf, "val-wf-07-std-mutex-drain-safe", "val", "medium", "C-1-C-6", ws7,
        p + "重构 `/workspace/src/lib.rs` 中静默吞掉 I/O 写入错误的 `write_header`：改为显式向上传递错误，补齐包含完整契约说明的公开 API 文档与单元测试，保持纯 `std` 并通过验证。",
        check_coding_task(
            check_no_unwrap=True,
            check_no_let_discard=True,
            require_errors_doc=True,
            require_pub_doc=True,
            require_borrow_str=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=2,
        ),
    )

    ws8 = {"Cargo.toml": cargo_toml("val-borrow-tokens"), "src/lib.rs": VAL_WF_08_RS}
    make_task(
        wf, "val-wf-08-borrowed-slice-zero-clone", "val", "medium", "C-1-C-6", ws8,
        p + "优化 `/workspace/src/lib.rs` 中的 `join_trimmed_tokens`：消除调用方传入临时构造集合带来的无谓所有权转移与中间堆分配（可按需抽出小粒度辅助函数），保持纯 `std`、补全公开文档与单测并完成验证。",
        check_coding_task(
            check_no_unwrap=True,
            require_pub_doc=True,
            require_std_only=True,
            require_mcp_full=True,
            min_test_count=2,
        ),
    )


def main() -> None:
    build_dev()
    build_val()
    print(f"Generated rust-coding dev/ and val/ datasets under {OUT}")


if __name__ == "__main__":
    main()
