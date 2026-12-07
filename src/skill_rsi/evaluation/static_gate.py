#!/usr/bin/env python3
"""Static gate checker for skill-prune-harness.

Counts UTF-8 LF-normalized Unicode code points and bytes for SKILL.md and all
supporting text assets (excluding executable scripts/), enforces length constraints,
and checks required contract anchor keywords.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from skill_rsi.core.models import GoalSpec
from skill_rsi.core.objectives import SUPPORTED_GOAL_MODES, build_objective

EXCLUDED_DIRS = {"scripts", "evals", "__pycache__", ".git"}
EXCLUDED_FILES = {"CHANGELOG.md"}


def extract_frontmatter(md_text: str) -> str | None:
    """Return normalized YAML frontmatter block body (excluding `---`), or None if absent."""
    norm = md_text.replace("\r\n", "\n").replace("\r", "\n")
    m = re.match(r"^---\n(.*?)\n---(?:\n|$)", norm, re.DOTALL)
    if not m:
        return None
    lines = [ln.rstrip() for ln in m.group(1).strip().splitlines()]
    return "\n".join(lines).strip()


def has_frontmatter_changed(base_skill_dir: Path, cand_skill_dir: Path) -> bool:
    """Compare YAML frontmatter between baseline and candidate SKILL.md (ignoring trailing whitespace)."""
    b_p = base_skill_dir / "SKILL.md"
    c_p = cand_skill_dir / "SKILL.md"
    if not b_p.is_file() or not c_p.is_file():
        return True
    b_fm = extract_frontmatter(b_p.read_text(encoding="utf-8", errors="replace"))
    c_fm = extract_frontmatter(c_p.read_text(encoding="utf-8", errors="replace"))
    return b_fm != c_fm


def measure_skill_text(skill_dir: Path) -> dict[str, Any]:
    files: dict[str, dict[str, int]] = {}
    total_chars = 0
    total_bytes = 0
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(skill_dir)
        if any(part in EXCLUDED_DIRS for part in rel.parts) or rel.as_posix() in EXCLUDED_FILES:
            continue
        raw = path.read_text(encoding="utf-8")
        normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
        chars = len(normalized)
        nbytes = len(normalized.encode("utf-8"))
        files[rel.as_posix()] = {"chars": chars, "bytes": nbytes}
        total_chars += chars
        total_bytes += nbytes
    return {
        "skill_dir": str(skill_dir),
        "total_chars": total_chars,
        "total_bytes": total_bytes,
        "files": files,
    }


def check_anchors(skill_dir: Path, anchors: list[str]) -> list[str]:
    if not anchors:
        return []
    corpus_parts: list[str] = []
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(skill_dir)
        if any(part in EXCLUDED_DIRS for part in rel.parts) or rel.as_posix() in EXCLUDED_FILES:
            continue
        corpus_parts.append(path.read_text(encoding="utf-8"))
    corpus = "\n".join(corpus_parts)
    return [a for a in anchors if a not in corpus]


def evaluate_static_gate(
    candidate_dir: Path,
    baseline_dir: Path | None = None,
    anchors: list[str] | None = None,
    goal_mode: str = "prune",
    max_chars_budget: int | None = None,
) -> dict[str, Any]:
    cand = measure_skill_text(candidate_dir)
    missing_anchors = check_anchors(candidate_dir, list(anchors or []))
    passed = not missing_anchors
    delta_chars: int | None = None
    delta_pct: float | None = None
    base = None

    cand_chars = int(cand["total_chars"])
    base_chars: int | None = None
    if baseline_dir is not None and baseline_dir.is_dir():
        base = measure_skill_text(baseline_dir)
        base_chars = int(base["total_chars"])
        delta_chars = cand_chars - base_chars
        delta_pct = (delta_chars / base_chars * 100.0) if base_chars else 0.0

    objective = build_objective(GoalSpec(goal_mode=goal_mode, max_chars_budget=max_chars_budget))
    static_reasons = objective.check_static(
        cand_chars=cand_chars,
        base_chars=base_chars,
        max_chars_budget=max_chars_budget,
    )
    if static_reasons:
        passed = False

    return {
        "passed": passed,
        "goal_mode": objective.mode,
        "max_chars_budget": max_chars_budget,
        "candidate": cand,
        "baseline": base,
        "delta_chars": delta_chars,
        "delta_pct": round(delta_pct, 2) if delta_pct is not None else None,
        "missing_anchors": missing_anchors,
        "static_reasons": static_reasons,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check skill text length and contract anchors.")
    parser.add_argument("candidate", type=Path, help="Skill directory to measure.")
    parser.add_argument("--baseline", type=Path, help="Original skill directory to compare against.")
    parser.add_argument("--anchor", action="append", default=[], help="Required literal anchor string (repeatable).")
    parser.add_argument("--goal-mode", choices=list(SUPPORTED_GOAL_MODES), default="prune")
    parser.add_argument("--max-chars-budget", type=int, default=None)
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    result = evaluate_static_gate(
        candidate_dir=args.candidate,
        baseline_dir=args.baseline,
        anchors=args.anchor,
        goal_mode=args.goal_mode,
        max_chars_budget=args.max_chars_budget,
    )
    cand = result["candidate"]
    base = result["baseline"]
    passed = bool(result["passed"])
    missing_anchors = result["missing_anchors"]

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Candidate: {cand['skill_dir']}")
        for fname, stats in cand["files"].items():
            print(f"  {fname}: {stats['chars']} chars ({stats['bytes']} bytes)")
        print(f"Total: {cand['total_chars']} chars ({cand['total_bytes']} bytes)")
        if base is not None:
            print(
                f"Baseline: {base['total_chars']} chars | "
                f"Delta: {result['delta_chars']:+d} chars ({result['delta_pct']:+.2f}%)"
            )
        if args.max_chars_budget is not None:
            print(f"Budget ({args.goal_mode}): max_chars_budget={args.max_chars_budget}")
        if missing_anchors:
            print(f"MISSING ANCHORS: {missing_anchors}")
        print(f"STATIC_GATE={'PASS' if passed else 'FAIL'}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
