from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

from skill_rsi.core import io as fio
from skill_rsi.core.errors import ConfigError
from skill_rsi.core.evidence import fingerprint
from skill_rsi.core.optimization_contract import build_objective, reviewed_contract, validate_objective, validate_plan
from skill_rsi.core.semantic_model import source_snapshot
from skill_rsi.strategies.assessment_planner import plan_assessment, strategy_catalog
from skill_rsi.strategies.general_analysis import accept_plan


@pytest.fixture
def case(tmp_path):
    snapshot = source_snapshot({"SKILL.md": "加载后只读"})
    obj = build_objective(snapshot, "demo", ["只读"])
    catalog = strategy_catalog(tmp_path, [])
    raw = {
        "strategies": ["discipline@1"],
        "intents": [
            {
                "id": "I1",
                "objective": "只读",
                "focus": "全程",
                "depth": "constraint",
                "condition": "执行全过程",
                "expected": "只读",
                "constraints": ["禁止写入"],
                "strategy_refs": ["discipline@1"],
                "reason": "副作用风险",
                "task": "复用任务",
                "risk": "先写后恢复",
                "priority": "required",
                "requirements": ["U1"],
                "sources": ["S0001"],
                "evidence": ["文件事件"],
                "checks": ["无写入"],
            }
        ],
        "blockers": [],
        "calibration": ["写后恢复"],
        "adaptation": "补取证",
    }
    plan = accept_plan(raw, obj, snapshot, catalog, capabilities={"文件事件": "测试执行器提供完整事件"})
    return obj, plan, snapshot, catalog


@pytest.mark.parametrize(
    "bad",
    [
        "version",
        "skill",
        "source_ref",
        "editable",
        "mode",
        "goal",
        "policy_ref",
        "primary_metric",
        "extra",
        "user_requirements",
    ],
)
def test_invalid_target(case, bad):
    obj, _, _snapshot, catalog = case
    obj[bad] = "wrong"
    model = Mock()
    with pytest.raises(ConfigError):
        plan_assessment(model, catalog, "加载后只读", {"skill": "demo", "initial_objective": obj, "has_example": False})
    model.assert_not_called()


@pytest.mark.parametrize("value", [-1, 101, True, float("nan"), "5"])
def test_invalid_minimum(case, value):
    with pytest.raises(ConfigError):
        build_objective(case[2], "demo", minimum=value)


@pytest.mark.parametrize(
    "bad",
    ["sources", "priority", "requirements", "provider", "strategy", "checks", "target", "budget", "extra", "duplicate"],
)
def test_reject_invalid_plan(case, bad):
    obj, plan, snapshot, catalog = case
    item = plan["intents"][0]
    ex = plan["execution"]
    if bad == "sources":
        item["sources"] = ["S9999"]
    if bad == "priority":
        item["priority"] = "exploratory"
    if bad == "requirements":
        item["requirements"] = []
    if bad == "provider":
        ex["providers"][0]["ref"] = "third-party"
    if bad == "strategy":
        ex["strategies"] = ["custom"]
    if bad == "checks":
        ex["evaluation"] = []
    if bad == "target":
        plan["objective_ref"] = "wrong"
    if bad == "budget":
        ex["budget"]["max_replans"] = 3
    if bad == "extra":
        plan["approved"] = True
    if bad == "duplicate":
        plan["intents"].append(deepcopy(item))
    with pytest.raises(ConfigError):
        validate_plan(plan, obj, snapshot, catalog)


def test_review_receipt(case):
    obj, plan, snapshot, catalog = case
    ref = fingerprint("sample")
    receipt = {
        "decision": "approved",
        "reviewer": "person",
        "objective_ref": fingerprint(obj),
        "plan_ref": fingerprint(plan),
        "criteria_ref": ref,
        "suite_ref": ref,
        "calibration_ref": ref,
        "verified_ids": ["I1"],
    }
    doc = reviewed_contract(obj, plan, snapshot, catalog, review=receipt)
    assert doc["objective"] == obj
    for changes in (
        {"reviewer": ""},
        {"decision": "pending"},
        {"verified_ids": []},
        {"suite_ref": "x"},
        {"plan_ref": ref},
    ):
        with pytest.raises(ConfigError):
            reviewed_contract(*case, review={**receipt, **changes})
    plan["blockers"].append("缺少必要证据")
    with pytest.raises(ConfigError):
        reviewed_contract(*case, review={**receipt, "plan_ref": fingerprint(plan)})


def test_examples():
    root = Path(__file__).parents[2]
    folder = root / "docs/目标与契约系统/format/json-report"
    snapshot = source_snapshot(
        {"SKILL.md": fio.read_text(root / "workspaces/prune-live/upstream/json-report/SKILL.md")}
    )
    obj = fio.read_json(folder / "objective.json")
    plan = fio.read_json(root / "docs/评测规划/format/json-report/assessment-plan.json")
    final = fio.read_json(folder / "optimization-contract.json")
    validate_objective(obj, snapshot, "json-report")
    assert reviewed_contract(obj, plan, snapshot, strategy_catalog(root, []), review=final["review"]) == final


@pytest.mark.parametrize("change", ["depth", "condition", "constraints", "strategy", "gap", "status"])
def test_layered_plan_rejects_invalid_claims(case, change):
    obj, plan, snapshot, catalog = case
    row = plan["intents"][0]
    if change == "depth":
        row["depth"] = "unknown"
    if change == "condition":
        row["condition"] = ""
    if change == "constraints":
        row["constraints"] = []
    if change == "strategy":
        row["strategy_refs"] = ["scenario@1"]
    if change == "gap":
        plan["execution"]["capabilities"] = {}
    if change == "status":
        plan["execution"]["status"] = "verified"
    with pytest.raises(ConfigError):
        validate_plan(plan, obj, snapshot, catalog)


def test_direction_can_be_required_and_coarse(case):
    obj, plan, snapshot, catalog = case
    plan["intents"][0].update(depth="direction", condition="", expected="", constraints=[])
    assert validate_plan(plan, obj, snapshot, catalog) == {"I1"}


def test_missing_evidence_prevents_review(case):
    from skill_rsi.core.optimization_contract import evidence_gaps

    obj, plan, snapshot, catalog = case
    plan["execution"].update(capabilities={}, gaps=evidence_gaps(plan["intents"], {}))
    assert validate_plan(plan, obj, snapshot, catalog) == {"I1"}
    ref = fingerprint("sample")
    receipt = {
        "decision": "approved",
        "reviewer": "person",
        "objective_ref": fingerprint(obj),
        "plan_ref": fingerprint(plan),
        "suite_ref": ref,
        "criteria_ref": ref,
        "calibration_ref": ref,
        "verified_ids": ["I1"],
    }
    with pytest.raises(ConfigError, match="能力未落实"):
        reviewed_contract(obj, plan, snapshot, catalog, review=receipt)
