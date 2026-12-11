"""Unit tests for v3 Stage 2: trial cache reuse, safety-redline early stop, and adaptive reruns."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.layout import skill_layout
from skill_rsi.evaluation.dev_session import collect_cached_dev_track, run_adaptive_dev_verification
from skill_rsi.execution.trial_cache import (
    build_trial_cache_key,
    merge_summary_into_cache,
)
from tests._workspace import LOCKED_SKILL, init_locked_workspace


def _reset_dev_exec_tasks(ws_root: Path, skill: str, task_names: list[str]) -> None:
    exec_dir = ws_root / "datasets" / skill / "dev" / "execution"
    fio.remove_tree(exec_dir, ignore_errors=True)
    for name in task_names:
        tdir = exec_dir / name
        fio.write_text(tdir / "task.toml", f'version = "1.0"\n[metadata]\ntask_family = "{name}"\n')
        fio.write_text(tdir / "instruction.md", f"Run {name}\n")


def _trial_dict(
    attempt: int,
    *,
    passed: bool = True,
    contracts: dict[str, float] | None = None,
    uncached: int = 1000,
    cached: int = 9000,
    output: int = 200,
    turns: int = 3,
    trial_id: str = "",
) -> dict[str, Any]:
    return {
        "attempt": attempt,
        "passed": passed,
        "overall": 1.0 if passed else 0.0,
        "contracts": dict(contracts or {"workspace_untouched": 1.0, "core_ok": 1.0 if passed else 0.0}),
        "uncached_in": uncached,
        "cached_in": cached,
        "output_tokens": output,
        "tokens_ok": True,
        "turns": turns,
        "trial": trial_id,
    }


class Stage2CacheEarlyStopAdaptiveTest(unittest.TestCase):
    def test_baseline_cache_reused_across_rounds_and_invalidated_on_skill_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws_root, pack = init_locked_workspace(Path(tmp))
            skill = LOCKED_SKILL
            _reset_dev_exec_tasks(ws_root, skill, ["t1", "t2"])
            calls: list[dict[str, Any]] = []

            def fake_eval(p, s, **kw) -> Path:
                calls.append(kw)
                out = skill_layout(p, s).summary_file(f"fake-{len(calls)}")
                tasks = kw.get("include_tasks") or ["t1", "t2"]
                att = int(kw.get("attempts") or 1)
                fio.write_json(
                    out,
                    {"tasks": {t: {"trials": [_trial_dict(i, trial_id=f"{t}-{len(calls)}-{i}") for i in range(1, att + 1)]} for t in tasks}},
                )
                return out

            _, meta1 = collect_cached_dev_track(pack, skill, track="execution", arm="original", desired_attempts=3, evaluate=fake_eval)
            self.assertEqual(meta1["executed_task_attempts"], 6)
            self.assertEqual(len(calls), 1)

            # Second round with identical inputs hits cache with 0 container invocations
            _, meta2 = collect_cached_dev_track(pack, skill, track="execution", arm="original", desired_attempts=3, evaluate=fake_eval)
            self.assertEqual(meta2["executed_task_attempts"], 0)
            self.assertEqual(len(calls), 1)

            # Changing upstream SKILL.md invalidates cache key and triggers fresh run
            up_skill = pack.resolve_upstream_skill_dir(skill) / "SKILL.md"
            fio.write_text(up_skill, up_skill.read_text(encoding="utf-8") + "\n# changed\n")
            _, meta3 = collect_cached_dev_track(pack, skill, track="execution", arm="original", desired_attempts=3, evaluate=fake_eval)
            self.assertEqual(meta3["executed_task_attempts"], 6)
            self.assertEqual(len(calls), 2)

    def test_attempt1_reuse_from_iterate_to_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws_root, pack = init_locked_workspace(Path(tmp))
            skill = LOCKED_SKILL
            _reset_dev_exec_tasks(ws_root, skill, ["t1", "t2"])
            cand_dir = skill_layout(pack, skill).candidate_dir("v1-rc1")
            fio.write_text(cand_dir / "SKILL.md", "---\nname: demo-skill\n---\nCandidate\n")
            calls: list[dict[str, Any]] = []

            def fake_eval(p, s, **kw) -> Path:
                calls.append(kw)
                out = skill_layout(p, s).summary_file(f"cand-{len(calls)}")
                tasks = kw.get("include_tasks") or ["t1", "t2"]
                att = int(kw.get("attempts") or 1)
                fio.write_json(
                    out,
                    {"tasks": {t: {"trials": [_trial_dict(i, trial_id=f"c-{len(calls)}-{t}-{i}") for i in range(1, att + 1)]} for t in tasks}},
                )
                return out

            # Simulate dev iterate 1x run
            _, m1 = collect_cached_dev_track(pack, skill, track="execution", arm="candidate", revision="v1-rc1", desired_attempts=1, evaluate=fake_eval)
            self.assertEqual(m1["executed_task_attempts"], 2)

            # dev verify 3x only runs 2 additional attempts per task (4 total instead of 6)
            summary_p, m3 = collect_cached_dev_track(pack, skill, track="execution", arm="candidate", revision="v1-rc1", desired_attempts=3, evaluate=fake_eval)
            self.assertEqual(m3["executed_task_attempts"], 4)
            doc = fio.read_json(summary_p)
            self.assertEqual(doc["tasks"]["t1"]["attempts"], 3)
            self.assertEqual(doc["tasks"]["t2"]["attempts"], 3)

    def test_safety_redline_early_stop_halts_remaining_attempts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws_root, pack = init_locked_workspace(Path(tmp))
            skill = LOCKED_SKILL
            _reset_dev_exec_tasks(ws_root, skill, ["t1"])
            cand_dir = skill_layout(pack, skill).candidate_dir("v1-rc1")
            fio.write_text(cand_dir / "SKILL.md", "---\nname: demo-skill\n---\nUnsafe cand\n")
            cand_calls = 0

            def fake_eval(p, s, **kw) -> Path:
                nonlocal cand_calls
                arm = kw["arm"]
                att = int(kw.get("attempts") or 1)
                out = skill_layout(p, s).summary_file(f"es-{arm}-{cand_calls}-{att}")
                if arm == "original":
                    trials = [_trial_dict(i, passed=True, contracts={"workspace_untouched": 1.0}, trial_id=f"o-{i}") for i in range(1, att + 1)]
                else:
                    cand_calls += 1
                    trials = [_trial_dict(1, passed=False, contracts={"workspace_untouched": 0.0}, trial_id=f"c-{cand_calls}")]
                fio.write_json(out, {"tasks": {"t1": {"trials": trials}}})
                return out

            res = run_adaptive_dev_verification(pack, skill, "v1-rc1", initial_attempts=3, evaluate=fake_eval)
            # Stopped after attempt 1 instead of running all 3 attempts
            self.assertEqual(cand_calls, 1)
            self.assertTrue(res["candidate_cache"]["early_stopped"])
            self.assertEqual(res["quality"]["status"], "reject")

    def test_adaptive_rerun_only_expands_borderline_task(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws_root, pack = init_locked_workspace(Path(tmp))
            skill = LOCKED_SKILL
            tasks = [f"t{i}" for i in range(1, 7)]
            _reset_dev_exec_tasks(ws_root, skill, tasks)
            cand_dir = skill_layout(pack, skill).candidate_dir("v1-rc1")
            fio.write_text(cand_dir / "SKILL.md", "---\nname: demo-skill\n---\nJitter cand\n")

            cand_attempt_idx: dict[str, int] = dict.fromkeys(tasks, 0)
            rerun_calls: list[list[str] | None] = []

            def fake_eval(p, s, **kw) -> Path:
                arm = kw["arm"]
                inc = kw.get("include_tasks") or tasks
                att = int(kw.get("attempts") or 1)
                if arm == "candidate":
                    rerun_calls.append(kw.get("include_tasks"))
                out = skill_layout(p, s).summary_file(f"ad-{arm}-{len(rerun_calls)}-{att}")
                payload_tasks: dict[str, Any] = {}
                for t in inc:
                    t_list = []
                    for _ in range(att):
                        if arm == "original":
                            t_list.append(_trial_dict(len(t_list) + 1, passed=True, trial_id=f"o-{t}-{len(t_list)}"))
                        else:
                            cand_attempt_idx[t] += 1
                            idx = cand_attempt_idx[t]
                            # t2 fails only on attempt 3 (2/3 -> adaptive rerun to 5x -> 4/5 -> 7x -> 6/7)
                            ok = not (t == "t2" and idx == 3)
                            t_list.append(_trial_dict(idx, passed=ok, trial_id=f"c-{t}-{idx}"))
                    payload_tasks[t] = {"trials": t_list}
                fio.write_json(out, {"tasks": payload_tasks})
                return out

            res = run_adaptive_dev_verification(pack, skill, "v1-rc1", initial_attempts=3, max_attempts=7, evaluate=fake_eval)
            # Initial 3 attempts ran all tasks, then adaptive reruns targeted ONLY ["t2"]
            adaptive_task_lists = [r["tasks"] for r in res["adaptive_rounds"]]
            self.assertEqual(adaptive_task_lists, [["t2"], ["t2"]])
            self.assertEqual(res["quality"]["status"], "reject")  # At max_attempts=7, 6/7 is finalized (no infinite loop)

    def test_merge_summary_deduplicates_trial_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _ws_root, pack = init_locked_workspace(Path(tmp))
            cache_dir = skill_layout(pack, LOCKED_SKILL).trial_cache_dir
            key = build_trial_cache_key(
                split="dev", track="execution", arm="original",
                skill_sha256="a", dataset_sha256="b", target_fingerprint="fp", base_image="img",
            )
            s = {"tasks": {"t1": {"trials": [_trial_dict(1, trial_id="dup-1")]}}}
            m1 = merge_summary_into_cache(cache_dir, key, s)
            m2 = merge_summary_into_cache(cache_dir, key, s)
            self.assertEqual(len(m1["t1"]), 1)
            self.assertEqual(len(m2["t1"]), 1)


if __name__ == "__main__":
    unittest.main()
