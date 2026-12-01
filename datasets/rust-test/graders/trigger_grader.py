#!/usr/bin/env python3
"""Deterministic custom_only grader for rust-test trigger cases (Spec S-5).

Checks whether the agent activated the expected skill (`rust-test` for positive
cases, or did NOT activate `rust-test` for negative cases) by inspecting ATIF
tool calls (skill loader / SKILL.md reads).
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path


def detect_activated_skills(atif_path: Path) -> set[str]:
    activated: set[str] = set()
    if not atif_path.is_file():
        return activated
    data = json.loads(atif_path.read_text(encoding="utf-8"))
    for step in data.get("steps", []):
        for tc in step.get("tool_calls") or []:
            name = str(tc.get("function_name") or tc.get("name") or "").lower()
            args = tc.get("arguments") or {}
            if isinstance(args, str):
                args_str = args
                try:
                    args_dict = json.loads(args)
                except Exception:
                    args_dict = {}
            else:
                args_dict = args if isinstance(args, dict) else {}
                args_str = json.dumps(args_dict, ensure_ascii=False)

            # OpenCode native skill tool invocation
            if name in {"skill", "load_skill", "use_skill"}:
                sname = str(args_dict.get("name") or args_dict.get("skill") or "").strip()
                if sname:
                    activated.add(sname)

            # Direct SKILL.md read fallback
            for match in re.finditer(r"skills[/\\]([a-zA-Z0-9_-]+)[/\\]SKILL\.md", args_str):
                activated.add(match.group(1))
    return activated


def main() -> None:
    atif_path = Path(os.environ.get("HARBOR_ATIF_PATH", "/logs/agent/trajectory.json"))
    entry_path = Path(os.environ.get("HARBOR_ENTRY_JSON", "/tests/entry.json"))
    reward_json = Path(os.environ.get("HARBOR_REWARD_JSON", "/logs/verifier/reward.json"))
    reward_txt = Path(os.environ.get("HARBOR_REWARD_TXT", "/logs/verifier/reward.txt"))
    reward_json.parent.mkdir(parents=True, exist_ok=True)

    entry = json.loads(entry_path.read_text(encoding="utf-8")) if entry_path.is_file() else {}
    expected_skill = entry.get("expected_skill")
    activated = detect_activated_skills(atif_path)
    target_activated = "rust-test" in activated

    if expected_skill == "rust-test":
        trigger_ok = 1.0 if target_activated else 0.0
        false_negative = 0.0 if target_activated else 1.0
        false_positive = 0.0
    else:
        trigger_ok = 1.0 if not target_activated else 0.0
        false_negative = 0.0
        false_positive = 1.0 if target_activated else 0.0

    payload = {
        "overall": trigger_ok,
        "custom_metrics": {
            "trigger_ok": trigger_ok,
            "false_negative": false_negative,
            "false_positive": false_positive,
        },
        "details": {
            "trigger_ok": {
                "score": trigger_ok,
                "reason": f"expected={expected_skill!r}, activated={sorted(activated)}",
            }
        },
    }
    reward_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    reward_txt.write_text(f"{trigger_ok}\n", encoding="utf-8")
    print(f"[TRIGGER] id={entry.get('id')} expected={expected_skill!r} activated={sorted(activated)} score={trigger_ok}")


if __name__ == "__main__":
    main()
