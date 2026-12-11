"""L3 delegates dataset probes to L2 and interprets returned evidence."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any
from uuid import uuid4

from skill_rsi.core import io as fio
from skill_rsi.core.errors import ExecutionEnvironmentError, PreconditionError
from skill_rsi.core.evidence import compute_dir_tree_sha256, file_fingerprint, fingerprint
from skill_rsi.core.models import PackConfig
from skill_rsi.execution.probes import capture_probes, probe_runner_inputs
from skill_rsi.execution.probes import probe_dataset as probe_dataset
from skill_rsi.execution.probes import probe_environment as evaluation_environment

from .dataset_probes import evaluate_probe_results, normalize_flawed_expect
from .preflight import run_preflight


def probe_inputs(dataset: Path, image: str) -> dict[str, str]:
    runner, graders = probe_runner_inputs()
    shared = {
        "image": image, "runner": runner, "graders": graders,
        "shared": {p.name: _asset_sha(p) for p in dataset.iterdir() if p.name not in {"dev", "holdout"}},
    }
    inputs = {}
    for split in ("dev", "holdout"):
        side = dataset / split
        side_inputs = {p.name: _asset_sha(p) for p in side.iterdir() if p.name not in {"execution", "trigger"}}
        for spec in (side / "execution").glob("*/task.toml"):
            inputs[f"{split}/{spec.parent.name}"] = fingerprint([shared, side_inputs, compute_dir_tree_sha256(spec.parent)])
    return inputs


def _asset_sha(path: Path) -> str:
    return compute_dir_tree_sha256(path) if path.is_dir() else file_fingerprint(path)


def assess_dataset(
    pack: PackConfig, skill: str, dataset: Path, output: Path, previous: dict[str, Any], schedule,
) -> dict[str, Any]:
    rc, preflight = run_preflight(skill=skill, datasets_dir=dataset, verbose=False)
    dataset_sha = compute_dir_tree_sha256(dataset)
    records: dict[str, Any] = {}
    probes: dict[str, Any] = {}
    probe_keys: dict[str, str] = {}
    errors = [str(msg) for msg in preflight.get("errors", [])]
    if not rc:
        image = evaluation_environment(pack)
        probe_keys = probe_inputs(dataset, image)
        old_keys = previous.get("probe_inputs", {})
        records = {
            key: value for key, value in previous.get("raw_probes", {}).items()
            if key in probe_keys and old_keys.get(key) == probe_keys[key]
        }
        selected = sorted(set(probe_keys) - set(records))
        if selected:
            raw = schedule(
                "dataset-probes", {key: probe_keys[key] for key in selected},
                lambda: capture_probes(
                    pack, skill, dataset, output, selected, f"probe-{uuid4().hex}",
                ),
                valid=lambda rows: sorted(f"{row['split']}/{row['task']}" for row in rows) == selected,
            )
            if sorted(f"{row['split']}/{row['task']}" for row in raw) != selected:
                raise ExecutionEnvironmentError("探针结果与调度的题号不一致。")
            records.update({f"{row['split']}/{row['task']}": row for row in raw})
        probes, failures = _judge_probes(dataset, records)
        errors.extend(failures)
    if dataset_sha != compute_dir_tree_sha256(dataset):
        raise ExecutionEnvironmentError("草案在验题期间发生变更，请重新执行 prepare。")
    return {
        "dataset_sha256": dataset_sha, "ready": not errors and not rc, "errors": errors,
        "preflight": preflight, "probes": probes, "probe_inputs": probe_keys, "raw_probes": records,
    }


def validate_review_evidence(pack: PackConfig, skill: str, dataset: Path, review: dict[str, Any]) -> None:
    rc, _ = run_preflight(skill=skill, datasets_dir=dataset, verbose=False)
    if rc:
        raise PreconditionError("题集静态预检未通过，无法锁版。")
    current = probe_inputs(dataset, evaluation_environment(pack))
    records = review["raw_probes"]
    actual = sorted(f"{row['split']}/{row['task']}" for row in records.values())
    if current != review["probe_inputs"] or sorted(current) != actual:
        raise PreconditionError("验题镜像、共用判卷代码或探针证据已变化，请重新执行 prepare。")
    _, failures = _judge_probes(dataset, records)
    if failures:
        raise PreconditionError("审题单包含未通过的探针。")


def _judge_probes(dataset: Path, records: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    probes = evaluate_probe_results([records[k] for k in sorted(records)], require_oracle=True)
    errors = [f"{item['split']}/{item['task']}：{'；'.join(item['reasons'])}"
              for item in probes["tasks"] if not item["passed"]]
    if not records:
        errors.append("题集缺少可运行的执行题。")
    manifest = fio.read_json(dataset / "manifest.json")
    key_tasks = set(manifest.get("key_review_tasks") or [])
    for split in ("dev", "holdout"):
        split_items = [item for item in records.values() if item["split"] == split]
        if split_items and not any(_has_contract_example(item) for item in split_items):
            errors.append(f"{split} 缺少明确约定失败分项的错误解。")
    for item in records.values():
        split, task = item["split"], item["task"]
        task_dir = dataset / split / "execution" / task
        with_metadata = (task_dir / "task.toml").read_text(encoding="utf-8-sig")
        required = tomllib.loads(with_metadata).get("metadata", {}).get("equivalent_calibration_required") is True
        samples_dir = task_dir / "tests" / "equivalent_samples"
        expected_samples = sorted(path.name for path in samples_dir.iterdir() if path.is_dir()) if samples_dir.is_dir() else []
        actual_samples = sorted(sample["case"] for sample in item.get("equivalent_samples", []))
        if required != (item.get("equivalent_calibration_required") is True) or expected_samples != actual_samples:
            errors.append(f"{split}/{task} 等价合理解样本与探针证据不一致。")
        if task in key_tasks and not _has_contract_example(item):
            errors.append(f"{split}/{task} 关键题缺少明确约定失败分项的错误解。")
    return probes, errors


def _has_contract_example(item: dict[str, Any]) -> bool:
    return any(normalize_flawed_expect(case.get("expect") or {}).get("expected_fail_contracts")
               for case in item.get("flawed_samples", []))
