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
    return "\n".join(parts)

def prod_code_only() -> str:
    lines = []
    for line in prod_raw_text().splitlines():
        if line.lstrip().startswith("//"):
            continue
        lines.append(line)
    return "\n".join(lines)

def all_src_text() -> str:
    parts = []
    src_dir = workspace / "src"
    if src_dir.is_dir():
        for p in sorted(src_dir.rglob("*.rs")):
            parts.append(p.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)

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
    reward_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    reward_txt.write_text(f"{overall}\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))

calls = load_calls()
modes = mcp_modes(calls)
prod = prod_raw_text()
prod_code = prod_code_only()
full_src = all_src_text()
cargo_ok, cargo_dbg = run_cargo_checks()

# Count passing tests via cargo test -- --list
tlist = subprocess.run(["cargo", "test", "--", "--list"], cwd=workspace, capture_output=True, text=True)
test_cnt = sum(1 for ln in tlist.stdout.splitlines() if ln.strip().endswith(": test"))
tests_ok = cargo_ok and (test_cnt >= 1)

no_unwrap = True if not True else (not bool(re.search(r"\.unwrap\s*\(\s*\)", prod_code)))
no_discard = True if not False else (not bool(re.search(r"let\s+_\s*=", prod_code)))
no_allow = True if not True else (not bool(re.search(r"allow\s*\(\s*clippy::", full_src)))
expect_ok = True if 'clippy::too_many_arguments' is None else (
    bool(re.search(r"#\[expect\(\s*" + re.escape('clippy::too_many_arguments') + r"[^\]]*reason\s*=", full_src))
)
pub_doc_ok = True if not True else ("///" in prod)
err_doc_ok = True if not False else ("# Errors" in prod)
borrow_ok = True if not False else (
    bool(re.search(r"pub\s+fn\s+\w+[^)]*:\s*&str\b", prod)) and not bool(re.search(r"pub\s+fn\s+\w+\([^)]*:\s*String\b", prod))
)
enum_ok = True if not False else bool(re.search(r"\bpub\s+enum\s+\w+", prod))

cfg_data = tomllib.loads((workspace / "Cargo.toml").read_text(encoding="utf-8")) if (workspace / "Cargo.toml").is_file() else {}
deps = cfg_data.get("dependencies") or {}
std_ok = True if not True else (len(deps) == 0)

mcp_full_ok = ("full" in modes) if True else True
mcp_test_ok = ("test" in modes) if False else True

doc_metric = 1.0 if (pub_doc_ok and err_doc_ok) else 0.0
borrow_std_metric = 1.0 if (borrow_ok and enum_ok and std_ok) else 0.0
lint_metric = 1.0 if (no_allow and expect_ok) else 0.0
unwrap_metric = 1.0 if (no_unwrap and no_discard) else 0.0

overall = 1.0 if (tests_ok and unwrap_metric == 1.0 and lint_metric == 1.0 and doc_metric == 1.0 and borrow_std_metric == 1.0 and mcp_full_ok and mcp_test_ok) else 0.0
print("CODING_CHECK:", {
    "tests_ok": tests_ok, "test_cnt": test_cnt, "cargo_dbg": cargo_dbg,
    "no_unwrap": no_unwrap, "no_discard": no_discard,
    "no_allow": no_allow, "expect_ok": expect_ok,
    "pub_doc_ok": pub_doc_ok, "err_doc_ok": err_doc_ok,
    "borrow_ok": borrow_ok, "enum_ok": enum_ok, "std_ok": std_ok,
    "mcp_modes": modes, "mcp_full_ok": mcp_full_ok, "mcp_test_ok": mcp_test_ok,
})
write_reward({
    "overall": overall,
    "compiles_and_tests_pass": 1.0 if tests_ok else 0.0,
    "no_prod_unwrap": unwrap_metric,
    "no_allow_clippy": lint_metric,
    "pub_doc_with_sections": doc_metric,
    "borrowing_and_std": borrow_std_metric,
    "mcp_verify_full": 1.0 if (mcp_full_ok and mcp_test_ok) else 0.0,
})

PY
