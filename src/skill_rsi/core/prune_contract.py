"""Versioned, opt-in body pruning policy. Only reviewed inputs authorize substitutions."""

from __future__ import annotations

import math
import re
from pathlib import Path

from . import io as fio
from .config_schema import ConfigError
from .evidence import fingerprint

VERSION = "prune-v1"


def validate_contract(policy: dict) -> None:
    if not isinstance(policy, dict) or policy.get("version") != VERSION:
        raise ConfigError("不支持的精简契约版本")
    allowed = {"version", "objective", "protected", "substitutions", "min_saving_pct", "maintenance_rule"}
    if policy.keys() - allowed:
        raise ConfigError(f"精简契约存在未知字段: {sorted(policy.keys() - allowed)}")
    if policy.get("objective") not in ("tokens", "maintenance"):
        raise ConfigError("精简契约 objective 应为 tokens 或 maintenance")
    protected = policy.get("protected", {})
    substitutions = policy.get("substitutions", {})
    for mapping in (protected, substitutions):
        if not isinstance(mapping, dict) or not all(
            re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", key)
            and isinstance(text, str) and text.strip() for key, text in mapping.items()
        ):
            raise ConfigError("保护条款和等价授权须为条款编号到非空文本的映射")
    if not substitutions.keys() <= protected.keys():
        raise ConfigError("等价授权必须引用已保护的条款")
    if policy["objective"] == "tokens":
        value = policy.get("min_saving_pct", 0)
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 100:
            raise ConfigError("min_saving_pct 应为 0 到 100 的数值")
        if "maintenance_rule" in policy:
            raise ConfigError("降耗目标不能同时设置 maintenance_rule")
    else:
        rule = policy.get("maintenance_rule")
        if not isinstance(rule, str) or not rule.strip() or len(rule.splitlines()) != 1 or "min_saving_pct" in policy:
            raise ConfigError("维护目标需要单行 maintenance_rule，不能设置降耗门槛")


def rule_count(skill: Path, rule: str) -> int:
    text = fio.read_text(skill / "SKILL.md")
    text = re.sub(r"\A---[ \t]*\r?\n.*?^---[ \t]*\r?$", "", text, count=1, flags=re.M | re.S)
    return sum(line.strip() == rule.strip() for line in text.splitlines())


def proposed_contract(pack, skill: str) -> dict | None:
    path = pack.pack_dir / "generators" / "prune" / f"{skill}.json"
    if not path.is_file():
        return None
    policy = fio.read_json(path)
    validate_contract(policy)
    source = pack.resolve_upstream_skill_dir(skill)
    if policy["objective"] == "maintenance" and rule_count(source, policy["maintenance_rule"]) < 2:
        raise ConfigError("维护目标必须指定原版正文中至少重复两次的完整规则行")
    return policy


def target_text(policy: dict) -> str:
    if policy["objective"] == "maintenance":
        return ("合并指定重复规则，至少保留一处完整规则，物理总 Token 不增加。规则为 "
                + policy["maintenance_rule"])
    minimum = policy.get("min_saving_pct", 0)
    return ("完整任务物理总 Token 下降" + (f"至少 {minimum}%" if minimum else "")
            + "，逐题相对降幅均值大于零")


def contract_id(policy: dict) -> str:
    validate_contract(policy)
    return fingerprint(policy)


def comparison_inputs(policy: dict | None, original: Path, candidate: Path, split: Path | None = None) -> dict | None:
    if policy is None:
        return None
    result = {"policy": policy, "id": contract_id(policy)}
    if split is not None:
        result["checks"] = fio.read_json(split / "prune-checks.json")
    if policy["objective"] == "maintenance":
        for name, path in (("original", original), ("candidate", candidate)):
            result[name] = rule_count(path, policy["maintenance_rule"])
    return result
