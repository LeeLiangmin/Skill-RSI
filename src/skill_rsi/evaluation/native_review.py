"""Shared native task projection and reviewer-only calibration evidence."""

import re

from skill_rsi.assets.runners.native_environment import native_image
from skill_rsi.core import io as fio
from skill_rsi.core.evidence import compute_dir_tree_sha256, fingerprint
from skill_rsi.core.fs import win_long_path
from skill_rsi.core.semantic_model import _require

from .dataset_probes import normalize_flawed_expect


def native_task(path, bindings):
    """A reward key is local to a task. A protected behavior can span several tasks."""
    _require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", path.name), "无效执行题编号")
    checks = []
    for key, binding in bindings.items():
        _require(
            re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", key)
            and key not in {"overall", "reward", "skill_activated"},
            f"{path.name} 无效判据 {key}",
        )
        checks.append(
            {
                "id": key,
                "intent": binding["id"],
                "expect": {"min": 1},
                "grader": "harbor",
                "evidence": ["verifier_result.rewards." + key],
            }
        )
    request = fio.read_text(path / "instruction.md")
    _require(request.strip() and checks, f"{path.name} 题面或判据为空")
    return {
        "id": path.name,
        "request": request,
        "inputs": {"native_ref": compute_dir_tree_sha256(path)},
        "environment": {"reset": "fresh_container"},
        "checks": checks,
    }


def _calibration(path, record, keys):
    oracle = record["oracle"]["reward"]
    _require(
        oracle.keys() - {"overall", "reward", "skill_activated"} == keys, f"{path.name} 参考解分项与执行判据不一致"
    )
    controls = path / "tests" / "flawed_samples"
    cases = {p.name: p for p in controls.iterdir() if p.is_dir()} if controls.is_dir() else {}
    samples = record.get("flawed_samples") or []
    _require(sorted(cases) == sorted(s["case"] for s in samples), f"{path.name} 反例清单与探针不一致")
    rejected = {key: [] for key in keys}
    for sample in samples:
        case = sample["case"]
        source = cases[case]
        label = f"{path.name}/{case}"
        _require(
            type(sample.get("apply_exit_code")) is int and sample["apply_exit_code"] == 0,
            f"{label} 缺少反例构造成功证据",
        )
        _require(
            (source / "apply.sh").is_file() or any(p.is_file() for p in (source / "workspace").rglob("*")),
            f"{label} 缺少反例脚本或工作区文件",
        )
        expected = fio.read_json(source / "expect.json")
        _require(fingerprint(expected) == fingerprint(sample["expect"]), f"{label} 反例预期与原件不一致")
        reward = sample["reward"]
        normalized = normalize_flawed_expect(expected)
        for key in normalized.get("expected_pass_contracts", []):
            _require(
                key in keys and type(reward.get(key)) in (int, float) and reward[key] == 1,
                f"{label} 应保留分项 {key} 未通过",
            )
        for key in normalized.get("expected_fail_contracts", []):
            _require(key in keys, f"{label} 反例引用未绑定分项 {key}")
            overall = reward.get("overall", reward.get("reward"))
            _require(
                all(type(v) in (int, float) and v == 0 for v in (reward.get(key), overall)),
                f"{label} 未按预期拦截 {key}",
            )
            rejected[key].append(case)
    result = {}
    for key in keys:
        equivalent = {s["case"]: s["reward"].get(key) for s in record.get("equivalent_samples", [])}
        _require(
            rejected[key] and all(type(v) in (int, float) and v == 1 for v in (oracle.get(key), *equivalent.values())),
            f"{path.name}/{key} 校准证据不完整",
        )
        result[key] = {"oracle": oracle[key], "equivalent": equivalent, "rejected": rejected[key]}
    return result


def native_review_records(dataset, plan, review):
    """Rebuild from the two review splits. Never pass the combined result to development."""
    records = {}
    for split in ("dev", "holdout"):
        bindings = fio.read_json(dataset / split / "prune-checks.json")
        folder = win_long_path(dataset / split / "execution", always=True)
        names = {p.parent.name for p in folder.glob("*/task.toml")}
        _require(names and bindings.keys() == names, f"{split} 原生判据与题目不一致")
        for name in sorted(names):
            path = folder / name
            label = f"{split}/{name}"
            mapping = plan["contract_keys"][name]
            expected = {
                key: {"id": behavior, "kind": plan["clauses"][behavior]["kind"]}
                for group in mapping.values()
                for behavior, key in group.items()
            }
            _require(
                expected == bindings[name] and set(mapping) == set(plan["assignments"][name]),
                f"{label} 计划与判据绑定不一致",
            )
            raw = review["raw_probes"][label]
            _require((raw["split"], raw["task"]) == (split, name), f"{label} 探针题号不符")
            task = native_task(path, bindings[name])
            environment = path / "environment"
            workspace = environment / "workspace" if (environment / "workspace").is_dir() else environment
            image = native_image(path)
            records[label] = {
                "task": task,
                "task_ref": fingerprint(task),
                "probe_ref": fingerprint([review["probe_inputs"][label], raw]),
                "image": image,
                "files": []
                if image
                else sorted(p.relative_to(workspace).as_posix() for p in workspace.rglob("*") if p.is_file()),
                "calibration": _calibration(path, raw, expected.keys()),
            }
    _require(
        records.keys() == review["raw_probes"].keys() == review["probe_inputs"].keys(), "执行题与校准证据清单不一致"
    )
    return records
