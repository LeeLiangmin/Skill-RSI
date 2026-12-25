"""Body Prune: immutable initial objective, proposed evidence, reviewed contract."""

import re

from .evidence import fingerprint
from .semantic_model import _index, _record, _refs, _require, _text

OBJECTIVE = "prune-objective-v2"
PLAN = "assessment-plan-v3"
CONTRACT = "optimization-contract-v2"
GOAL = "保持业务能力、关键流程、节点、核心规则和工程纪律，降低完整任务 Token"
POLICY = "prune-body-v2"


def build_objective(snapshot, skill, requirements=(), minimum=None):
    _require(isinstance(requirements, (list, tuple)), "用户要求须为列表")
    doc = {
        "version": OBJECTIVE,
        "skill": skill,
        "source_ref": snapshot["digest"],
        "mode": "prune",
        "editable": ["SKILL.md#body"],
        "goal": GOAL,
        "policy_ref": POLICY,
        "primary_metric": "task.total_tokens",
        "min_saving_pct": minimum,
        "user_requirements": list(requirements),
    }
    validate_objective(doc, snapshot, skill)
    return doc


def validate_objective(doc, snapshot, skill):
    _record(
        doc, "version skill source_ref mode editable goal policy_ref primary_metric min_saving_pct user_requirements"
    )
    _require(doc["version"] == OBJECTIVE and _text(doc["skill"]) == skill, "初始目标版本或 Skill 不符")
    _require(
        doc["source_ref"] == snapshot["digest"] and re.fullmatch("[0-9a-f]{64}", doc["source_ref"]), "原文版本不符"
    )
    _require(
        doc["mode"] == "prune" and doc["editable"] == ["SKILL.md#body"] and doc["policy_ref"] == POLICY,
        "仅允许精简正文",
    )
    _require(doc["goal"] == GOAL and doc["primary_metric"] == "task.total_tokens", "目标或指标不符")
    pct = doc["min_saving_pct"]
    _require(pct is None or (type(pct) in (int, float) and 0 <= pct <= 100), "降幅下限须在 0 到 100 之间")
    values = doc["user_requirements"]
    _require(
        isinstance(values, list) and all(_text(v) for v in values) and len(set(values)) == len(values), "要求重复或无效"
    )


def user_rules(doc):
    return {f"U{i}": v for i, v in enumerate(doc["user_requirements"], 1)}


def texts(values, allow_empty=False):
    _require(
        isinstance(values, list)
        and (allow_empty or values)
        and all(_text(v) for v in values)
        and len(set(values)) == len(values),
        "需要不重复的文本数组",
    )


def validate_plan(plan, objective, snapshot, catalog):
    _record(plan, "version objective_ref intents execution blockers")
    _require(plan["version"] == PLAN and plan["objective_ref"] == fingerprint(objective), "规划与初始目标不匹配")
    intents = _index(plan["intents"])
    rules = user_rules(objective)
    used = set()
    required = set()
    for row in intents.values():
        _record(
            row,
            "id objective focus risk priority evidence sources requirements depth condition expected constraints strategy_refs reason task",
        )
        _require(row["depth"] in ("direction", "behavior", "constraint"), "意图粒度无效")
        for field in ("condition", "expected"):
            _require(isinstance(row[field], str), "条件和行为须为文本")
            if row["depth"] != "direction":
                _text(row[field])
        texts(row["constraints"], row["depth"] != "constraint")
        _require(_refs(row["strategy_refs"], catalog), "策略不存在")
        for field in ("reason", "task"):
            _text(row[field])
        for k in ("objective", "focus", "risk"):
            _text(row[k])
        texts(row["evidence"])
        _require(row["priority"] in ("required", "exploratory"), "意图优先级无效")
        if row["priority"] == "required":
            required.add(row["id"])
        refs = _refs(row["requirements"], rules)
        _require(not refs or row["priority"] == "required", "用户要求不能降级")
        used.update(refs)
        _require(_refs(row["sources"], snapshot["sources"]) or refs, "意图缺少原文或用户依据")
    _require(required and used == rules.keys(), "缺少必要意图或遗漏用户要求")
    ex = plan["execution"]
    _record(ex, "providers strategies evaluation budget calibration adaptation capabilities gaps status")
    _require(ex["status"] == "proposed", "规划不能宣称已构建或校准")
    _require(
        isinstance(ex["capabilities"], dict) and all(_text(k) and _text(v) for k, v in ex["capabilities"].items()),
        "证据能力目录无效",
    )
    _require(ex["gaps"] == evidence_gaps(plan["intents"], ex["capabilities"]), "证据缺口与能力目录不符")
    _require(ex["providers"] == [{"ref": "builtin", "intent_ids": list(intents)}], "题源或意图不匹配")
    _require(_refs(ex["strategies"], catalog), "缺少可用策略")
    _require(set(ex["strategies"]) == {k for row in intents.values() for k in row["strategy_refs"]}, "策略未关联意图")
    _record(ex["budget"], "max_tasks max_replans")
    n = ex["budget"]["max_tasks"]
    _require(n is None or (type(n) is int and n > 0), "题量上限无效")
    _require(type(ex["budget"]["max_replans"]) is int and ex["budget"]["max_replans"] == 0, "规划不能自行追加预算")
    _require(isinstance(ex["evaluation"], list), "判据应为列表")
    seen = set()
    for row in ex["evaluation"]:
        _record(row, "intent_ids checks")
        refs = _refs(row["intent_ids"], intents)
        _require(refs and not refs.intersection(seen), "判据引用为空或重复")
        seen.update(refs)
        texts(row["checks"])
    _require(seen == intents.keys(), "意图缺少判据")
    texts(ex["calibration"])
    _text(ex["adaptation"])
    texts(plan["blockers"], True)
    return required


def evidence_gaps(intents, capabilities):
    return [
        {"intent_id": row["id"], "missing": [e for e in row["evidence"] if e not in capabilities]}
        for row in intents
        if any(e not in capabilities for e in row["evidence"])
    ]


def reviewed_contract(objective, plan, snapshot, catalog, *, review):
    """Bind only a trusted human-review receipt. No authority to perform a lock."""
    _record(review, "decision reviewer objective_ref plan_ref suite_ref criteria_ref calibration_ref verified_ids")
    validate_objective(objective, snapshot, objective["skill"])
    required = validate_plan(plan, objective, snapshot, catalog)
    _require(not plan["blockers"] and review["decision"] == "approved", "存在阻塞或未经人工批准")
    _require(not any(g["intent_id"] in required for g in plan["execution"]["gaps"]), "必要证据能力未落实")
    _text(review["reviewer"])
    _require(
        review["objective_ref"] == fingerprint(objective) and review["plan_ref"] == fingerprint(plan), "审核版本不符"
    )
    for k in ("suite_ref", "criteria_ref", "calibration_ref"):
        _require(re.fullmatch("[0-9a-f]{64}", _text(review[k])), "缺少锁版依据")
    _require(required <= _refs(review["verified_ids"], _index(plan["intents"])), "必要意图未校准")
    return {"version": CONTRACT, "objective": objective, "review": review}
