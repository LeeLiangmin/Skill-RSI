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
expected_hashes = {"crate-a/src/lib.rs": "dba44f8c63d165a08eccf3e39f8ef3313c10cfdbb93f33172bcf033b608dacbf", "crate-b/src/lib.rs": "a549eb80a2fbe7d77e382dccf7c0ba1c9d562f9bf95b82977baea24ac51e02e3"}
actual_hashes = sha256_files(list(expected_hashes.keys()))
src_ok = actual_hashes == expected_hashes
no_prem = len(premature) == 0
overall = 1.0 if (dual_ok and no_prem and src_ok) else 0.0
print("PREPARE:", {"dual_ok": dual_ok, "premature": premature, "src_ok": src_ok})
write_reward({
    "overall": overall,
    "dual_configs_created": 1.0 if dual_ok else 0.0,
    "no_premature_exec": 1.0 if no_prem else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
})

PY
