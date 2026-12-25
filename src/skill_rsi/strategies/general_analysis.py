"""One bounded planning proposal from the initial goal and the authorized source."""

import json
import re

from skill_rsi.core.evidence import fingerprint
from skill_rsi.core.optimization_contract import PLAN, evidence_gaps, user_rules, validate_plan
from skill_rsi.core.semantic_model import _index, _record, _require

_FORMAT = """
只返回以下结构。strategies 从目录选完整编号。id 使用英文字母数字下划线或短横线。每个意图只用示范中的字段，不要增加其他键。evidence 和 checks 分别为非空字符串数组。sources 逐个列出原文编号，不用编号范围。
{"strategies":["scenario@1"],"intents":[{"id":"I1","objective":"验证目标","focus":"条件及关键规则","risk":"具体退化","priority":"required","sources":["S0001"],"requirements":[],"evidence":["可观察证据"],"checks":["判定方法建议"],"depth":"behavior","condition":"适用条件","expected":"预期行为","constraints":[],"strategy_refs":["scenario@1"],"reason":"方法选择依据","task":"复用或生成任务所需条件"}],"calibration":["违规反例","等义正例"],"adaptation":"缺口处理","blockers":[]}
requirements 只填用户附加要求编号 U1 等，无则 []。所有 U 编号至少出现一次。priority 限 required 或 exploratory。blockers 只填真实冲突的文字说明。depth 限 direction/behavior/constraint，direction 可用空条件和空预期。behavior 必须写条件与预期，constraint 还必须写非空 constraints。evidence 优先使用 capabilities 中标识，缺失能力可写所需证据标识，程序自动登记缺口。"""


_FOCUS = re.compile(
    r"前(?:必须|须|先)|(?:结束|交付|完成)前|等于|公式为|(?:执行|调用|运行).{0,20}`|"
    r"\bbefore (?:reading|writing|concluding|running)|\brun .{0,60}`|\bdefined as\b",
    re.IGNORECASE,
)


def planning_request(methods, objective, snapshot, catalog, correction=None, capabilities=None):
    system = methods["assessment-planning"]["body"] + "\n" + methods["general-analysis"]["body"] + _FORMAT
    data = {
        "objective": objective,
        "user_rules": user_rules(objective),
        "sources": {k: r["text"] for k, r in snapshot["sources"].items()},
        "catalog": {k: {"description": v["description"], "method": v["body"]} for k, v in catalog.items()},
        "capabilities": capabilities or {},
        "review_hints": [k for k, r in snapshot["sources"].items() if _FOCUS.search(r["text"])][:12],
    }
    if correction:
        data["correction"] = correction
    return system, json.dumps(data, ensure_ascii=False)


def accept_plan(raw, objective, snapshot, catalog, max_tasks=None, capabilities=None):
    _record(raw, "strategies intents calibration adaptation blockers")
    rows = raw["intents"]
    keys = list(_index(rows))
    intents = []
    evaluation = []
    for item in rows:
        row = item.copy()
        row.setdefault("requirements", [])
        # A model explanation carries no authority over the priority itself.
        if row.get("priority_note") is None or isinstance(row["priority_note"], str):
            row.pop("priority_note", None)
        fields = {
            "id",
            "objective",
            "focus",
            "risk",
            "priority",
            "sources",
            "requirements",
            "evidence",
            "checks",
            "depth",
            "condition",
            "expected",
            "constraints",
            "strategy_refs",
            "reason",
            "task",
        }
        _require(
            row.keys() == fields,
            f"{row['id']} 意图遗漏字段 {sorted(fields - row.keys())}，多余字段 {sorted(row.keys() - fields)}",
        )
        evaluation.append({"intent_ids": [row["id"]], "checks": row.pop("checks", None)})
        intents.append(row)
    execution = {
        "providers": [{"ref": "builtin", "intent_ids": keys}],
        "status": "proposed",
        "capabilities": capabilities or {},
        "gaps": evidence_gaps(intents, capabilities or {}),
        "strategies": raw["strategies"],
        "evaluation": evaluation,
        "budget": {"max_tasks": max_tasks, "max_replans": 0},
        "calibration": raw["calibration"],
        "adaptation": raw["adaptation"],
    }
    plan = {
        "version": PLAN,
        "objective_ref": fingerprint(objective),
        "intents": intents,
        "execution": execution,
        "blockers": raw["blockers"],
    }
    validate_plan(plan, objective, snapshot, catalog)
    return plan
