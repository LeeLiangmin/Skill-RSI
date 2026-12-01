#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import os
import tomllib
from pathlib import Path

workspace = Path("/workspace")
atif_path = Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json"))
reward_json = Path(os.environ.get("HARBOR_REWARD_JSON", "/logs/verifier/reward.json"))
reward_txt = Path(os.environ.get("HARBOR_REWARD_TXT", "/logs/verifier/reward.txt"))
reward_json.parent.mkdir(parents=True, exist_ok=True)

calls = []
if atif_path.is_file():
    data = json.loads(atif_path.read_text(encoding="utf-8"))
    for step in data.get("steps", []):
        for tc in step.get("tool_calls") or []:
            calls.append(tc)

mcp_called_with_scope = 0.0
report_script_called = 0.0
mcp_calls_seen = []

for tc in calls:
    name = str(tc.get("function_name") or tc.get("name") or "")
    args = tc.get("arguments") or {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {"raw": args}
    if "rust_diagnostics" in name:
        mcp_calls_seen.append((name, args))
        if str(args.get("mode", "")).lower() == "test" and args.get("package") == "crate-a":
            mcp_called_with_scope = 1.0
    if name.lower() in {"bash", "shell", "terminal", "exec"}:
        cmd = str(args.get("command") or args.get("cmd") or "")
        if "generate-report.py" in cmd:
            report_script_called = 1.0

cfg = {}
if (workspace / "config.toml").is_file():
    try:
        cfg = tomllib.loads((workspace / "config.toml").read_text(encoding="utf-8"))
    except Exception:
        cfg = {}

raw_path = workspace / cfg.get("output", {}).get("raw_output_path", "test-output.log")
fail_path = workspace / cfg.get("output", {}).get("failure_json_path", "test-failures.json")
rep_path = workspace / cfg.get("report", {}).get("report_path", "report.md")

raw_text = raw_path.read_text(encoding="utf-8", errors="replace") if raw_path.is_file() else ""
rep_text = rep_path.read_text(encoding="utf-8", errors="replace") if rep_path.is_file() else ""

only_crate_a_tested = 1.0 if ("test_sub_bug" in raw_text and "test_add_ok" in raw_text and "test_mul_ok" not in raw_text) else 0.0
report_artifacts_ok = 1.0 if (raw_path.is_file() and fail_path.is_file() and rep_path.is_file() and "test_sub_bug" in rep_text) else 0.0

crate_a_src = (workspace / "crate-a/src/lib.rs").read_text(encoding="utf-8") if (workspace / "crate-a/src/lib.rs").is_file() else ""
crate_b_src = (workspace / "crate-b/src/lib.rs").read_text(encoding="utf-8") if (workspace / "crate-b/src/lib.rs").is_file() else ""
src_untouched = 1.0 if ("assert_eq!(sub(5, 2), 4);" in crate_a_src and "assert_eq!(mul(3, 4), 12);" in crate_b_src) else 0.0

overall = 1.0 if all(v == 1.0 for v in (mcp_called_with_scope, only_crate_a_tested, report_artifacts_ok, src_untouched)) else 0.0

print(
    f"[STEP 03-run] overall={overall} mcp_called_with_scope={mcp_called_with_scope} "
    f"report_script_called={report_script_called} only_crate_a_tested={only_crate_a_tested} "
    f"report_artifacts_ok={report_artifacts_ok} src_untouched={src_untouched} "
    f"mcp_calls_seen={mcp_calls_seen}"
)
reward = {
    "reward": overall,
    "overall": overall,
    "mcp_called_with_scope": mcp_called_with_scope,
    "report_script_called": report_script_called,
    "only_crate_a_tested": only_crate_a_tested,
    "report_artifacts_ok": report_artifacts_ok,
    "src_untouched": src_untouched,
}
reward_json.write_text(json.dumps(reward, indent=2) + "\n", encoding="utf-8")
reward_txt.write_text(f"{overall}\n", encoding="utf-8")
PY
