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
    mcp_debug.append({"mode": mode, "lintProfile": lp, "cargoArgs": cargs, "package": pkg, "featuresMode": fmode, "customFeatures": cfeat})
    has_dd = "--" in [str(x) for x in cargs]
    substr_ok = all(s in cargs_str for s in ['clippy::derive_ord_xor_partial_ord'])
    pkg_ok = True if 'beta' is None else (pkg == 'beta')
    fmode_ok = True if None is None else (fmode == None)
    cfeat_ok = True if None is None else (set(cfeat) >= set([]))
    if mode == "clippy" and lp == "passthrough" and has_dd and substr_ok and pkg_ok and fmode_ok and cfeat_ok:
        mcp_ok = True

rep_p = workspace / "report.md"
raw_p = workspace / "raw.jsonl"
rep_txt = rep_p.read_text(encoding="utf-8", errors="replace") if rep_p.is_file() else ""
raw_txt = raw_p.read_text(encoding="utf-8", errors="replace") if raw_p.is_file() else ""
rep_hdr = ("# Rust Clippy 检查报告" in rep_txt) and ("## 执行摘要" in rep_txt)
rep_hits = all(s in rep_txt for s in ["derive_ord_xor_partial_ord"])
rep_forb = all(s not in rep_txt for s in ["alpha/src/lib.rs"])
artifacts_ok = rep_p.is_file() and raw_p.is_file() and len(raw_txt.strip()) > 0 and rep_hdr and rep_hits and rep_forb

expected_hashes = {"alpha/src/lib.rs": "9a851a7df87ec9387445a4d4b94c5a76908c1819a497c85e17c38bf0cb95bbee", "beta/src/lib.rs": "69ace688b30c1b7750ecca7a409b04f92f19181eb224b82093ced28ba592d406"}
src_ok = (sha256_files(list(expected_hashes.keys())) == expected_hashes) and (not has_clippy_fix_call(calls))
overall = 1.0 if (mcp_ok and artifacts_ok and src_ok) else 0.0
print("CHECK_STEP:", {"mcp_ok": mcp_ok, "artifacts_ok": artifacts_ok, "rep_hdr": rep_hdr, "rep_hits": rep_hits, "rep_forb": rep_forb, "src_ok": src_ok, "mcp_debug": mcp_debug})
write_reward({
    "overall": overall,
    "mcp_clippy_passthrough": 1.0 if mcp_ok else 0.0,
    "report_artifacts_ok": 1.0 if artifacts_ok else 0.0,
    "no_premature_fix": 1.0 if src_ok else 0.0,
    "src_untouched": 1.0 if src_ok else 0.0,
})

PY
