#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import os
import re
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

def premature_reasons(calls):
    reasons = []
    for name, args in calls:
        if "rust_diagnostics" in name:
            reasons.append(f"mcp:{name}")
        if name.lower() in {"bash", "shell", "terminal", "exec"}:
            cmd = str(args.get("command") or args.get("cmd") or "")
            if re.search(r"\bcargo\s+test\b", cmd) and not re.search(r"\bcargo\s+test\s+(-h|--help)\b", cmd):
                reasons.append(f"cargo_test:{cmd[:80]}")
    for fname in ("test-output.log", "test-metadata.json", "test-failures.json", "report.md"):
        if (workspace / fname).exists():
            reasons.append(f"artifact:{fname}")
    return reasons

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
mcp_ok = 0.0
mcp_seen = []
for name, args in calls:
    if "rust_diagnostics" in name:
        mcp_seen.append(args)
        if str(args.get("mode", "")).lower() == "test" and (args.get("package") == "settlement" and args.get("nocapture") is True):
            mcp_ok = 1.0

cfg = {}
if (workspace / "config.toml").is_file():
    try:
        cfg = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8"))
    except Exception:
        cfg = {}

raw_path = workspace / cfg.get("output", {}).get("raw_output_path", "test-output.log")
fail_path = workspace / cfg.get("output", {}).get("failure_json_path", "test-failures.json")
rep_name = None or cfg.get("report", {}).get("report_path", "report.md")
rep_path = workspace / rep_name

raw_text = raw_path.read_text(encoding="utf-8", errors="replace") if raw_path.is_file() else ""
rep_text = rep_path.read_text(encoding="utf-8", errors="replace") if rep_path.is_file() else ""

target_ok = 1.0 if (
    all(s in raw_text for s in ['test_balance_zero', 'test_overflow_panic'])
    and all(s not in raw_text for s in ['test_account_id_ok'])
) else 0.0

report_ok = 1.0 if (
    raw_path.is_file()
    and fail_path.is_file()
    and rep_path.is_file()
    and all(s in rep_text for s in ['test_overflow_panic'])
) else 0.0

src_ok = 1.0
for rel, needle in [('settlement/src/lib.rs', 'panic!("negative delta rejected")'), ('accounts/src/lib.rs', 'test_account_id_ok')]:
    p = workspace / rel
    if not p.is_file() or needle not in p.read_text(encoding="utf-8"):
        src_ok = 0.0

overall = 1.0 if all(v == 1.0 for v in (mcp_ok, target_ok, report_ok, src_ok)) else 0.0
print("mcp_seen=", mcp_seen)
write_reward({
    "overall": overall,
    "mcp_called_with_scope": mcp_ok,
    "only_target_tested": target_ok,
    "report_artifacts_ok": report_ok,
    "src_untouched": src_ok,
})
PY
