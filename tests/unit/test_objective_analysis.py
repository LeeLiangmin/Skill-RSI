import json
from unittest.mock import Mock

import pytest

from skill_rsi.cli.app import build_parser
from skill_rsi.core import io as fio
from skill_rsi.core.errors import ConfigError, ExecutionEnvironmentError
from skill_rsi.strategies.assessment_planner import planned_draft, strategy_catalog
from skill_rsi.workflow.objective_analysis import cmd_analyze, load_analysis_views, render_report, run_analysis


def answer():
    return {
        "strategies": ["scenario@1"],
        "intents": [
            {
                "id": "I1",
                "objective": "输出",
                "focus": "写后验证",
                "depth": "behavior",
                "condition": "写入后",
                "expected": "验证",
                "constraints": [],
                "strategy_refs": ["scenario@1"],
                "reason": "时序风险",
                "task": "复用写入任务",
                "risk": "先验证后写",
                "priority": "required",
                "sources": ["S0001"],
                "evidence": ["命令顺序"],
                "checks": ["核对时间"],
            }
        ],
        "calibration": ["跳过验证被拒", "保留动作的改写通过"],
        "adaptation": "缺命令事件补取证",
        "blockers": [],
    }


def test_offline_target(tmp_path, capsys):
    call = Mock()
    out = tmp_path / "run"
    run = run_analysis("写后验证", out, skill="demo", call=call, max_calls=0, requirements=["保留校验"], minimum=0)
    call.assert_not_called()
    assert run["tokens"] == run["objective_tokens"] == 0 and run["calls"] == []
    assert {p.name for p in out.iterdir()} == {"sources.json", "objective.json", "run.json"}
    args = build_parser().parse_args(["analyze", "--from-run", str(out), "--summary"])
    assert cmd_analyze(args) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["user_requirements"] == ["保留校验"] and doc["min_saving_pct"] == 0
    assert "保留校验" in render_report(*load_analysis_views(out))
    doc["editable"] = ["scripts/"]
    fio.write_json(out / "objective.json", doc)
    with pytest.raises(ConfigError):
        load_analysis_views(out)


def test_repair_and_replay(tmp_path):
    out = tmp_path / "run"

    def call(system, user, on_usage):
        on_usage({"total_tokens": 42})
        data = json.loads(user)
        assert "capabilities" not in data["objective"]
        result = answer()
        if "correction" in data:
            result["intents"][0]["requirements"] = ["U1"]
        return result

    run = run_analysis(
        "写后验证",
        out,
        skill="demo",
        model="stub",
        call=call,
        requirements=["保留验证"],
        max_tasks=4,
        assessment_catalog=strategy_catalog(tmp_path, []),
        debug=True,
    )
    assert run["calls"][0]["status"] == "invalid" and run["tokens"] == 84
    doc, _, plan, _ = load_analysis_views(out)
    assert plan["execution"]["budget"]["max_tasks"] == 4 and doc["user_requirements"] == ["保留验证"]
    assert (out / "debug/planning-2.json").exists()
    with pytest.raises(ConfigError, match="仅供评测规划"):
        planned_draft(Mock(), "", "", plan, "")
    plan["blockers"] = ["错误"]
    fio.write_json(out / "assessment-plan.json", plan)
    with pytest.raises(ConfigError, match="版本"):
        load_analysis_views(out)


@pytest.mark.parametrize("budget", [None, 1])
def test_invalid_plan_preserves_goal(tmp_path, budget):
    out = tmp_path / "run"

    def call(*args, on_usage):
        on_usage({"total_tokens": 5})
        return {"approval": True}

    with pytest.raises(ExecutionEnvironmentError if budget else ConfigError):
        run_analysis(
            "写后验证",
            out,
            skill="demo",
            model="stub",
            call=call,
            max_tokens=budget,
            assessment_catalog=strategy_catalog(tmp_path, []),
        )
    _, _, plan, run = load_analysis_views(out)
    assert not plan and run["planning_status"] == "failed" and len(run["calls"]) == (1 if budget else 2)


def test_no_legacy_reader(tmp_path):
    fio.write_json(tmp_path / "run.json", {"contract_version": "optimization-contract-v1"})
    with pytest.raises(ConfigError, match="新版"):
        load_analysis_views(tmp_path)
