#!/usr/bin/env python3
"""Static gate checker for skill-prune-harness (Spec S-2).

Counts UTF-8 LF-normalized Unicode code points and bytes for SKILL.md and all
supporting text assets (excluding executable scripts/), enforces length <= baseline,
and checks required contract anchor keywords.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EXCLUDED_DIRS = {"scripts", "evals", "__pycache__", ".git"}


def measure_skill_text(skill_dir: Path) -> dict[str, object]:
    files: dict[str, dict[str, int]] = {}
    total_chars = 0
    total_bytes = 0
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(skill_dir)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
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
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        corpus_parts.append(path.read_text(encoding="utf-8"))
    corpus = "\n".join(corpus_parts)
    return [a for a in anchors if a not in corpus]


def main() -> int:
    parser = argparse.ArgumentParser(description="Check skill text length and contract anchors.")
    parser.add_argument("candidate", type=Path, help="Skill directory to measure.")
    parser.add_argument("--baseline", type=Path, help="Original skill directory to compare against.")
    parser.add_argument("--anchor", action="append", default=[], help="Required literal anchor string (repeatable).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args()

    cand = measure_skill_text(args.candidate)
    missing_anchors = check_anchors(args.candidate, args.anchor)
    passed = not missing_anchors
    delta_chars: int | None = None
    delta_pct: float | None = None
    base = None

    if args.baseline is not None:
        base = measure_skill_text(args.baseline)
        delta_chars = int(cand["total_chars"]) - int(base["total_chars"])
        delta_pct = (delta_chars / int(base["total_chars"]) * 100.0) if base["total_chars"] else 0.0
        if delta_chars > 0:
            passed = False

    result = {
        "passed": passed,
        "candidate": cand,
        "baseline": base,
        "delta_chars": delta_chars,
        "delta_pct": round(delta_pct, 2) if delta_pct is not None else None,
        "missing_anchors": missing_anchors,
    }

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
                f"Delta: {delta_chars:+d} chars ({delta_pct:+.2f}%)"
            )
        if missing_anchors:
            print(f"MISSING ANCHORS: {missing_anchors}")
        print(f"STATIC_GATE={'PASS' if passed else 'FAIL'}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
