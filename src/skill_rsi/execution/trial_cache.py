"""L2 content-addressed trial cache for cross-round baseline reuse and attempt-1 reuse."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.evidence import CostBreakdown, fingerprint


def build_trial_cache_key(
    *,
    split: str,
    track: str,
    arm: str,
    skill_sha256: str,
    dataset_sha256: str,
    target_fingerprint: str,
    base_image: str,
    base_image_digest: str = "",
) -> str:
    """Deterministic cache key scoping reusable trial evidence."""
    return fingerprint(
        {
            "split": split,
            "track": track,
            "arm": arm,
            "skill_sha256": skill_sha256,
            "dataset_sha256": dataset_sha256,
            "target_fingerprint": target_fingerprint,
            "base_image": base_image,
            "base_image_digest": base_image_digest,
        }
    )


def _cache_file(cache_dir: Path, key: str) -> Path:
    return cache_dir / f"{key[:20]}.json"


def load_cached_trials(cache_dir: Path, key: str) -> dict[str, list[dict[str, Any]]]:
    """Load persisted per-task trial dicts for `key`, or empty dict on cache miss."""
    path = _cache_file(cache_dir, key)
    if not path.is_file():
        return {}
    try:
        doc = fio.read_json(path)
    except (OSError, ValueError):
        return {}
    if doc.get("key") != key:
        return {}
    raw_tasks = doc.get("tasks")
    if not isinstance(raw_tasks, dict):
        return {}
    out: dict[str, list[dict[str, Any]]] = {}
    for task, trials in raw_tasks.items():
        if isinstance(trials, list):
            out[str(task)] = [dict(tr) for tr in trials if isinstance(tr, dict)]
    return out


def save_cached_trials(
    cache_dir: Path,
    key: str,
    tasks_trials: dict[str, list[dict[str, Any]]],
    *,
    meta: dict[str, Any] | None = None,
) -> Path:
    """Persist per-task trial dicts atomically under `cache_dir`."""
    path = _cache_file(cache_dir, key)
    payload: dict[str, Any] = {
        "key": key,
        "meta": dict(meta or {}),
        "tasks": {task: list(trials) for task, trials in sorted(tasks_trials.items())},
    }
    fio.write_json(path, payload)
    return path


def _extract_summary_trials(summary: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    extracted: dict[str, list[dict[str, Any]]] = {}
    for task, info in sorted((summary.get("tasks") or {}).items()):
        if not isinstance(info, dict):
            continue
        raw_trials = info.get("trials") or []
        if raw_trials:
            extracted[str(task)] = [dict(tr) for tr in raw_trials if isinstance(tr, dict)]
            continue
        attempts = int(info.get("attempts") or 0)
        passed_n = int(info.get("passed") or 0)
        extracted[str(task)] = [
            {"attempt": idx, "passed": idx <= passed_n, "overall": 1.0 if idx <= passed_n else 0.0, "contracts": {}}
            for idx in range(1, attempts + 1)
        ]
    return extracted


def merge_trials_maps(
    existing: dict[str, list[dict[str, Any]]],
    incoming: dict[str, list[dict[str, Any]]],
) -> dict[str, list[dict[str, Any]]]:
    """Merge incoming trial lists into existing per-task lists with sequential attempt numbering."""
    merged: dict[str, list[dict[str, Any]]] = {k: [dict(t) for t in v] for k, v in existing.items()}
    for task, new_trials in incoming.items():
        bucket = merged.setdefault(task, [])
        seen_ids = {str(t.get("trial") or "") for t in bucket if str(t.get("trial") or "")}
        for tr in new_trials:
            tid = str(tr.get("trial") or "")
            if tid and tid in seen_ids:
                continue
            item = dict(tr)
            item["attempt"] = len(bucket) + 1
            bucket.append(item)
            if tid:
                seen_ids.add(tid)
    return merged


def merge_summary_into_cache(
    cache_dir: Path,
    key: str,
    summary: dict[str, Any],
    *,
    meta: dict[str, Any] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Merge a runner `summary.json` payload into the persistent trial cache."""
    existing = load_cached_trials(cache_dir, key)
    incoming = _extract_summary_trials(summary)
    merged = merge_trials_maps(existing, incoming)
    save_cached_trials(cache_dir, key, merged, meta=meta)
    return merged


def missing_attempts_by_task(
    cached_trials: dict[str, list[dict[str, Any]]],
    target_tasks: list[str],
    desired_attempts: int,
) -> dict[str, int]:
    """Return `{task: remaining_attempts}` for tasks with fewer than `desired_attempts` cached trials."""
    gaps: dict[str, int] = {}
    for task in sorted(target_tasks):
        have = len(cached_trials.get(task) or [])
        if have < desired_attempts:
            gaps[task] = desired_attempts - have
    return gaps


def build_summary_from_trials(
    tasks_trials: dict[str, list[dict[str, Any]]],
    *,
    include_tasks: list[str] | None = None,
    max_attempts: int | None = None,
) -> dict[str, Any]:
    """Build a standard `summary.json` dict from per-task trial dicts."""
    selected_keys = sorted(include_tasks) if include_tasks is not None else sorted(tasks_trials)
    tasks_out: dict[str, Any] = {}
    contract_counts: dict[str, list[int]] = {}
    total_trials = 0
    total_passed = 0
    valid_phys: list[int] = []
    missing_tokens = 0
    act_vals: list[bool] = []

    for task in selected_keys:
        raw_list = list(tasks_trials.get(task) or [])
        if max_attempts is not None:
            raw_list = raw_list[:max_attempts]
        norm_trials: list[dict[str, Any]] = []
        t_passed = 0
        for idx, tr in enumerate(raw_list, start=1):
            item = dict(tr)
            item["attempt"] = idx
            passed = bool(item.get("passed", False))
            if passed:
                t_passed += 1
                total_passed += 1
            total_trials += 1
            cb = CostBreakdown.from_trial_dict(item)
            if cb.tokens_ok:
                valid_phys.append(cb.physical_total_tokens)
            else:
                missing_tokens += 1
            if item.get("skill_activated") is not None:
                act_vals.append(bool(item["skill_activated"]))
            for cname, score in (item.get("contracts") or {}).items():
                counts = contract_counts.setdefault(str(cname), [0, 0])
                counts[1] += 1
                if float(score) >= 1.0:
                    counts[0] += 1
            norm_trials.append(item)

        attempts = len(norm_trials)
        tasks_out[task] = {
            "attempts": attempts,
            "passed": t_passed,
            "pass_rate": round(t_passed / attempts, 4) if attempts else 0.0,
            "trials": norm_trials,
        }

    contracts_out = {
        cname: {
            "passed": p,
            "total": tot,
            "rate": round(p / tot, 4) if tot else 0.0,
        }
        for cname, (p, tot) in sorted(contract_counts.items())
    }
    total_phys = int(sum(valid_phys))
    avg_phys = round(total_phys / len(valid_phys), 1) if valid_phys else None
    out: dict[str, Any] = {
        "total_trials": total_trials,
        "total_passed": total_passed,
        "overall_pass_rate": round(total_passed / total_trials, 4) if total_trials else 0.0,
        "total_physical_tokens": total_phys,
        "avg_physical_tokens": avg_phys,
        "missing_token_trials": missing_tokens,
        "tasks": tasks_out,
        "contracts": contracts_out,
    }
    if act_vals:
        out["activation_rate"] = round(sum(1 for v in act_vals if v) / len(act_vals), 4)
    return out
