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
cfg = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8")) if (workspace / "config.toml").is_file() else {}
lints = tomllib.loads((workspace / "lints.toml").read_text(encoding="utf-8")) if (workspace / "lints.toml").is_file() else {}
scope_ok = bool(cfg.get('lints', {}).get('profile') == 'custom' and any('needless_return' in str(x) for x in lints.get('profiles', {}).get('custom', {}).get('args', [])) and any('collapsible_if' in str(x) for x in lints.get('profiles', {}).get('custom', {}).get('args', [])))
expected_hashes = {"Cargo.toml": "388536e91eeb276eeac815b905ce37d82462c959cbac31fd3c133218ed8241a0", "src/lib.rs": "a0f7816b3945659484d972f6373e9d1e684add6c0377a50f202ee5831caa5ea1"}
src_ok = sha256_files(list(expected_hashes.keys())) == expected_hashes
no_prem = len(premature) == 0
overall = 1.0 if (scope_ok and no_prem and src_ok) else 0.0
print("SCOPE_UPDATE:", {"scope_ok": scope_ok, "premature": premature, "src_ok": src_ok})
write_reward({
    "overall": overall,
    "scope_updated": 1.0 if scope_ok else 0.0,
    "no_premature_exec": 1.0 if no_prem else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
})

PY
