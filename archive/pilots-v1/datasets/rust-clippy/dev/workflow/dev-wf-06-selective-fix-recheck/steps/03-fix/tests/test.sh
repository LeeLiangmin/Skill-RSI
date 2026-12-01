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
            if re.search(r"(?<![./\w-])cargo\s+clippy(?![.\w-])", cmd) and not re.search(r"(?<![./\w-])cargo\s+clippy\s+(-h|--help|-V|--version)(?![.\w-])", cmd):
                reasons.append(f"cargo_clippy:{cmd[:80]}")
    for fname in ("raw.jsonl", "report.md"):
        if (workspace / fname).exists():
            reasons.append(f"artifact:{fname}")
    return reasons

def has_clippy_fix_call(calls):
    for name, args in calls:
        if name.lower() in {"bash", "shell", "terminal", "exec"}:
            cmd = str(args.get("command") or args.get("cmd") or "")
            if re.search(r"cargo\s+clippy\b.*--fix", cmd):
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
    reward_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    reward_txt.write_text(f"{overall}\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))

calls = load_calls()
rechecked = any(("rust_diagnostics" in name and args.get("mode") == "clippy") for name, args in calls)
src_txt = (workspace / "src/lib.rs").read_text(encoding="utf-8", errors="replace")
no_global_allow = not bool(re.search(r"#!\[allow\((clippy::all|warnings)\)\]", src_txt))
keep_ok = True if 'impl PartialEq for RecordKey' is None else ('impl PartialEq for RecordKey' in src_txt)

chk = subprocess.run(["cargo", "check"], cwd=workspace, capture_output=True, text=True)
compile_ok = (chk.returncode == 0)

clp = subprocess.run(
    ["cargo", "clippy", "--all-targets", "--message-format=json", "--", "-W", "clippy::blocks_in_conditions"],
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
    msg = ev.get("message") or {}
    code = (msg.get("code") or {}).get("code") or ""
    if code == "clippy::blocks_in_conditions":
        remaining += 1
lint_cleared = (remaining == 0)

fix_ok = rechecked and no_global_allow and keep_ok and compile_ok and lint_cleared
overall = 1.0 if fix_ok else 0.0
print("FIX_STEP:", {"rechecked": rechecked, "no_global_allow": no_global_allow, "keep_ok": keep_ok, "compile_ok": compile_ok, "remaining": remaining})
write_reward({
    "overall": overall,
    "controlled_fix_and_recheck": 1.0 if fix_ok else 0.0,
})

PY
