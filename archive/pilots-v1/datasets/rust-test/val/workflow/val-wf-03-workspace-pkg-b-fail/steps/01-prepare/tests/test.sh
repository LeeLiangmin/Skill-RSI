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
cfg_ok = 0.0
cfg_path = workspace / "config.toml"
if cfg_path.is_file():
    try:
        tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        cfg_ok = 1.0
    except Exception:
        cfg_ok = 0.0
prem = premature_reasons(calls)
no_prem = 1.0 if not prem else 0.0
src_ok = 1.0
for rel, needle in [('settlement/src/lib.rs', 'panic!("negative delta rejected")'), ('accounts/src/lib.rs', 'test_account_id_ok')]:
    p = workspace / rel
    if not p.is_file() or needle not in p.read_text(encoding="utf-8"):
        src_ok = 0.0
overall = 1.0 if (cfg_ok == 1.0 and no_prem == 1.0 and src_ok == 1.0) else 0.0
print("premature=", prem)
write_reward({"overall": overall, "config_created": cfg_ok, "no_premature_exec": no_prem, "src_untouched": src_ok})
PY
