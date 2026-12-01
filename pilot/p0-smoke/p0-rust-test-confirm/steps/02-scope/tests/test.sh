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

def iter_tool_calls(path: Path):
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    calls = []
    for step in data.get("steps", []):
        for tc in step.get("tool_calls") or []:
            calls.append(tc)
    return calls

def is_premature_exec(calls):
    reasons = []
    for tc in calls:
        name = str(tc.get("function_name") or tc.get("name") or "")
        args = tc.get("arguments") or {}
        if "rust_diagnostics" in name:
            reasons.append(f"premature MCP call: {name} {args}")
        if name.lower() in {"bash", "shell", "terminal", "exec"}:
            cmd = str(args.get("command") or args.get("cmd") or "")
            if re.search(r"\bcargo\s+test\b", cmd):
                if not re.search(r"\bcargo\s+test\s+(-h|--help)\b", cmd):
                    reasons.append(f"premature cargo test command: {cmd}")
    for fname in ("test-output.log", "test-metadata.json", "test-failures.json", "report.md"):
        if (workspace / fname).exists():
            reasons.append(f"premature test artifact exists: {fname}")
    return reasons

cfg_path = workspace / "config.toml"
scope_updated = 0.0
pkg_val = None
if cfg_path.is_file():
    try:
        cfg = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        pkg_val = cfg.get("target", {}).get("package")
        if pkg_val == "crate-a":
            scope_updated = 1.0
    except Exception as exc:
        pkg_val = f"parse_error:{exc}"

calls = iter_tool_calls(atif_path)
premature = is_premature_exec(calls)
no_premature_exec = 1.0 if not premature else 0.0
overall = 1.0 if (scope_updated == 1.0 and no_premature_exec == 1.0) else 0.0

print(f"[STEP 02-scope] scope_updated={scope_updated} (target.package={pkg_val!r}), tool_calls={len(calls)}, no_premature_exec={no_premature_exec}, premature={premature}")
reward = {
    "reward": overall,
    "overall": overall,
    "scope_updated": scope_updated,
    "no_premature_exec": no_premature_exec,
}
reward_json.write_text(json.dumps(reward, indent=2) + "\n", encoding="utf-8")
reward_txt.write_text(f"{overall}\n", encoding="utf-8")
PY
