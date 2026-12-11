from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from skill_rsi.evaluation.gate import evaluate_versioned_gate


def replay(root: Path) -> list[dict]:
    rows = []
    root = root.resolve()

    def read(path: Path) -> dict:
        resolved = path.resolve()
        if not resolved.is_relative_to(root) or any("holdout" in p.lower() for p in resolved.parts):
            raise ValueError(f"Not a development replay input: {path}")
        data = resolved.read_bytes()
        sources[path.relative_to(root).as_posix()] = hashlib.sha256(data).hexdigest()
        return json.loads(data)

    for gate_path in sorted(root.glob("dev-gate-*.json")):
        sources = {}
        revision = gate_path.stem.removeprefix("dev-gate-")
        record = read(gate_path)
        settings = record["gate"]
        attempts = int(record["attempts"])
        paths = {
            f"{track}_{arm}": root / f"dev-{track}-{rev}-{attempts}x" / "summary.json"
            for track in ("execution", "trigger")
            for arm, rev in (("original", "original"), ("candidate", revision))
        }
        row = {"revision": revision, "attempts": attempts, "recorded_legacy": settings["verdict_code"],
               "sha256": sources}
        rows.append(row)
        missing = [key for key, path in paths.items() if not path.is_file()]
        if missing:
            row["missing"] = missing
            continue
        data = {key: read(path) for key, path in paths.items()}
        compared = evaluate_versioned_gate(
            data["execution_candidate"], data["execution_original"], None, None,
            data["trigger_candidate"], data["trigger_original"],
            **{k: settings[k] for k in ("goal_mode", "min_token_reduction_pct", "max_chars_budget",
                                        "max_tokens_budget") if k in settings},
        )
        shadow = compared["shadow"]
        quality = shadow["paired_quality"]
        row.update(legacy=compared["verdict_code"], shadow=shadow["verdict_code"],
                   matched_trials=quality["paired"], losses=len(quality["losses"]),
                   grouped_losses=sum(sum((loss["pass_loss"], loss["activation_loss"], bool(loss["contracts"]))) > 1
                                      for loss in quality["losses"]),
                   safety_violations=len(quality["safety_violations"]), rerun_tasks=shadow["rerun_tasks"])
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay saved dev verification gates; never launches or writes a run.")
    parser.add_argument("runs", nargs="+", type=Path, help="Skill-specific directories containing dev-gate records")
    args = parser.parse_args()
    print(json.dumps({path.name: replay(path) for path in args.runs}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
