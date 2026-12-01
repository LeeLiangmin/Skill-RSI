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
expected_hashes = {'Cargo.toml': '9347d39e6015686aad6daf1cc1029c7c2997c7a839a0a887f495007c2a80fdff', 'src/lib.rs': 'd0bc03051bfe4a19a22f31b024c6ab93c72e77f91862c960304f6399da3f7a57'}
actual_hashes = sha256_files(list(expected_hashes.keys()))
src_ok = (actual_hashes == expected_hashes)
write_reward({
    "overall": 1.0 if src_ok else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
})

PY
