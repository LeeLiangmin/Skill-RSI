"""L3 development assessment entry point for L5 and L2."""

from __future__ import annotations

from collections.abc import Callable, Collection
from dataclasses import asdict
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.errors import PreconditionError
from skill_rsi.core.evidence import SuiteEvidence, compute_dir_tree_sha256, fingerprint
from skill_rsi.core.layout import job_name, skill_layout
from skill_rsi.core.models import PackConfig
from skill_rsi.evaluation.stats import check_safety_redlines, evaluate_layered_quality
from skill_rsi.execution.suite_runner import run_single_suite, run_suite_with_early_stop
from skill_rsi.execution.trial_cache import (
    build_summary_from_trials,
    build_trial_cache_key,
    load_cached_trials,
    merge_summary_into_cache,
    merge_trials_maps,
    missing_attempts_by_task,
)


def evaluate_dev_suite(pack: PackConfig, skill: str, *, execute: Callable[..., Path] = run_single_suite, **trial) -> Path:
    """Delegate a development trial to L2 with the development split fixed."""
    if trial.pop("split", "dev") != "dev" or trial.get("arm") == "release":
        raise PreconditionError("开发集评测仅接受原版、开发候选或无技能对照。")
    return execute(pack, skill, split="dev", **trial)


def collect_dev_comparison(
    pack: PackConfig, skill: str, revision: str, attempts: int, *,
    rerun_original: bool, evaluate: Callable[..., Path],
    checkpoint: Callable[[str, str, Callable[[], Path]], Path] | None = None,
) -> tuple[Path, Path, Path, Path]:
    """Collect matching trigger and execution trials for both arms."""
    layout = skill_layout(pack, skill)
    tag = f"{attempts}x"
    paths = {}
    synced = False
    for arm in ("original", "candidate"):
        for track in ("execution", "trigger"):
            path = layout.summary_file(job_name("dev", track, "original", tag))
            def execute(arm: str = arm, track: str = track) -> Path:
                nonlocal synced
                result = evaluate(pack, skill, split="dev", track=track, arm=arm,
                                  revision=revision if arm == "candidate" else "",
                                  attempts=attempts, tag=tag, sync_first=not synced)
                synced = True
                return result

            if checkpoint is not None:
                path = checkpoint(arm, track, execute)
            elif arm == "candidate" or rerun_original or not path.is_file():
                path = execute()
            paths[arm, track] = path
    return (paths["original", "execution"], paths["original", "trigger"],
            paths["candidate", "execution"], paths["candidate", "trigger"])


def _dev_task_ids(pack: PackConfig, skill: str, track: str) -> list[str]:
    ds_dir = skill_layout(pack, skill).dataset_dir / "dev" / track
    if track == "execution":
        return sorted(p.parent.name for p in ds_dir.glob("*/task.toml"))
    evals = ds_dir / "evals.json"
    if not evals.is_file():
        return []
    return sorted(str(item["id"]) for item in (fio.read_json(evals).get("evals") or []) if item.get("id"))


def _dataset_track_sha(pack: PackConfig, skill: str, track: str) -> str:
    ds_dir = skill_layout(pack, skill).dataset_dir / "dev" / track
    return compute_dir_tree_sha256(ds_dir)


def _skill_arm_sha(pack: PackConfig, skill: str, arm: str, revision: str) -> str:
    if arm == "original":
        return compute_dir_tree_sha256(pack.resolve_upstream_skill_dir(skill))
    if arm == "candidate":
        return compute_dir_tree_sha256(pack.resolve_candidate_dir(skill, revision))
    return fingerprint({"arm": arm, "target": asdict(pack.target)})


def collect_cached_dev_track(
    pack: PackConfig,
    skill: str,
    *,
    track: str,
    arm: str,
    revision: str = "",
    desired_attempts: int = 3,
    include_tasks: list[str] | None = None,
    rerun: bool = False,
    sync_first: bool = True,
    stop_if: Callable[[dict[str, Any]], str | None] | None = None,
    evaluate: Callable[..., Path] = run_single_suite,
) -> tuple[Path, dict[str, Any]]:
    """Collect trials for one dev track, reusing cached baseline or attempt-1 evidence when valid."""
    lay = skill_layout(pack, skill)
    tasks = sorted(include_tasks) if include_tasks is not None else _dev_task_ids(pack, skill, track)
    cache_key = build_trial_cache_key(
        split="dev",
        track=track,
        arm=arm,
        skill_sha256=_skill_arm_sha(pack, skill, arm, revision),
        dataset_sha256=_dataset_track_sha(pack, skill, track),
        target_fingerprint=pack.target.fingerprint,
        base_image=pack.base_image,
        base_image_digest=pack.base_image_digest,
    )
    cached = {} if rerun else load_cached_trials(lay.trial_cache_dir, cache_key)
    gaps = missing_attempts_by_task(cached, tasks, desired_attempts)

    executed_attempts = 0
    early_stop_reason = ""
    if gaps:
        # Group tasks with the same missing attempt count to minimize container invocations
        by_missing: dict[int, list[str]] = {}
        for tname, need in sorted(gaps.items()):
            by_missing.setdefault(need, []).append(tname)

        first_call = True
        for need, task_group in sorted(by_missing.items()):
            run_tag = f"cache-{desired_attempts}x-{need}a"
            use_tasks = None if set(task_group) == set(tasks) else task_group
            if stop_if is not None:
                step_path, reason = run_suite_with_early_stop(
                    pack,
                    skill,
                    split="dev",
                    track=track,
                    arm=arm,
                    revision=revision,
                    attempts=need,
                    tag=run_tag,
                    include_tasks=use_tasks,
                    sync_first=sync_first and first_call,
                    stop_if=stop_if,
                    run_suite_fn=evaluate,
                )
            else:
                step_path = evaluate(
                    pack,
                    skill,
                    split="dev",
                    track=track,
                    arm=arm,
                    revision=revision,
                    attempts=need,
                    tag=run_tag,
                    include_tasks=use_tasks,
                    sync_first=sync_first and first_call,
                )
                reason = ""
            first_call = False
            executed_attempts += need * len(task_group)
            cached = merge_summary_into_cache(
                lay.trial_cache_dir,
                cache_key,
                fio.read_json(step_path),
                meta={"skill": skill, "track": track, "arm": arm, "revision": revision},
            )
            if reason:
                early_stop_reason = reason
                break

    summary = build_summary_from_trials(cached, include_tasks=tasks, max_attempts=desired_attempts)
    if early_stop_reason:
        summary["early_stopped"] = True
        summary["early_stop_reason"] = early_stop_reason
    arm_tag = revision if arm == "candidate" else arm
    out_path = lay.summary_file(job_name("dev", track, arm_tag, f"{desired_attempts}x"))
    fio.write_json(out_path, summary)
    return out_path, {
        "cache_key": cache_key,
        "executed_task_attempts": executed_attempts,
        "early_stopped": bool(early_stop_reason),
        "early_stop_reason": early_stop_reason,
    }


def run_adaptive_dev_verification(
    pack: PackConfig,
    skill: str,
    revision: str,
    *,
    initial_attempts: int = 3,
    max_attempts: int = 7,
    safety_contracts: Collection[str] | None = None,
    key_tasks: Collection[str] | None = None,
    rerun_original: bool = False,
    evaluate: Callable[..., Path] = run_single_suite,
) -> dict[str, Any]:
    """Run cached dev execution comparison with redline early-stop and adaptive 5x/7x reruns on borderline tasks."""
    orig_path, orig_meta = collect_cached_dev_track(
        pack,
        skill,
        track="execution",
        arm="original",
        desired_attempts=initial_attempts,
        rerun=rerun_original,
        sync_first=True,
        evaluate=evaluate,
    )
    base_ev = SuiteEvidence.from_summary(fio.read_json(orig_path), split="dev", track="execution", arm="original")

    def _redline_stop_if(cand_summary: dict[str, Any]) -> str | None:
        cand_ev_partial = SuiteEvidence.from_summary(cand_summary, split="dev", track="execution", arm="candidate")
        red = check_safety_redlines(cand_ev_partial, base_ev, safety_contracts=safety_contracts)
        if not red["passed"]:
            v = red["violations"][0]
            return f"安全红线早停 ({v['contract']}): 失败题 {', '.join(v['failed_tasks'])}"
        return None

    cand_path, cand_meta = collect_cached_dev_track(
        pack,
        skill,
        track="execution",
        arm="candidate",
        revision=revision,
        desired_attempts=initial_attempts,
        sync_first=False,
        stop_if=_redline_stop_if,
        evaluate=evaluate,
    )
    cand_ev = SuiteEvidence.from_summary(fio.read_json(cand_path), split="dev", track="execution", arm="candidate")
    quality = evaluate_layered_quality(
        cand_ev,
        base_ev,
        safety_contracts=safety_contracts,
        key_tasks=key_tasks,
        max_attempts=max_attempts,
    )

    adaptive_rounds: list[dict[str, Any]] = []
    while quality["status"] == "needs_rerun" and not cand_meta["early_stopped"]:
        borderline = quality["borderline_tasks"]
        if not borderline:
            break
        target_attempts = max(int(b["recommended_attempts"]) for b in borderline)
        rerun_tasks = [str(b["task"]) for b in borderline]
        cand_path, step_meta = collect_cached_dev_track(
            pack,
            skill,
            track="execution",
            arm="candidate",
            revision=revision,
            desired_attempts=target_attempts,
            include_tasks=rerun_tasks,
            sync_first=False,
            stop_if=_redline_stop_if,
            evaluate=evaluate,
        )
        adaptive_rounds.append({"tasks": rerun_tasks, "target_attempts": target_attempts, **step_meta})
        # Rebuild full candidate summary from cache across all dev execution tasks
        all_tasks = _dev_task_ids(pack, skill, "execution")
        cache_key = cand_meta["cache_key"]
        full_cached = load_cached_trials(skill_layout(pack, skill).trial_cache_dir, cache_key)
        full_summary = build_summary_from_trials(full_cached, include_tasks=all_tasks)
        fio.write_json(cand_path, full_summary)
        cand_ev = SuiteEvidence.from_summary(full_summary, split="dev", track="execution", arm="candidate")
        quality = evaluate_layered_quality(
            cand_ev,
            base_ev,
            safety_contracts=safety_contracts,
            key_tasks=key_tasks,
            max_attempts=max_attempts,
        )
        if step_meta["early_stopped"]:
            cand_meta["early_stopped"] = True
            cand_meta["early_stop_reason"] = step_meta["early_stop_reason"]
            break

    return {
        "original_summary_path": orig_path,
        "candidate_summary_path": cand_path,
        "original_cache": orig_meta,
        "candidate_cache": cand_meta,
        "adaptive_rounds": adaptive_rounds,
        "quality": quality,
    }


def collect_paired_execution_batch(
    pack: PackConfig,
    skill: str,
    revision: str,
    original: dict[str, Any],
    candidate: dict[str, Any],
    *,
    tasks: list[str],
    batch: int,
    checkpoint: Callable[[str, str, Callable[[], Path]], Path],
    evaluate: Callable[..., Path],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, str]]:
    """Append the same task set and attempt count to both comparison arms."""
    tag = f"paired-{batch}-{fingerprint([tasks, original, candidate, revision])[:16]}"
    summaries = []
    sources = {}
    for arm, existing in (("original", original), ("candidate", candidate)):
        def execute(arm: str = arm) -> Path:
            return evaluate(pack, skill, split="dev", track="execution", arm=arm,
                            revision=revision if arm == "candidate" else "", attempts=2,
                            tag=tag, include_tasks=tasks, sync_first=arm == "original")

        path = checkpoint(arm, f"execution-{tag}", execute)
        additions = fio.read_json(path).get("tasks") or {}
        if set(additions) != set(tasks) or any(len(item.get("trials") or []) != 2 for item in additions.values()):
            raise PreconditionError("开发集配对补测缺少指定题目的完整试次。")
        previous = {name: values["trials"] for name, values in existing["tasks"].items()}
        incoming = {name: values["trials"] for name, values in additions.items()}
        merged = merge_trials_maps(previous, incoming)
        if any(len(merged[name]) != len(previous[name]) + 2 for name in tasks):
            raise PreconditionError("开发集配对补测出现重复试次。")
        summaries.append(build_summary_from_trials(merged))
        sources[arm] = str(path)
    return summaries[0], summaries[1], sources
