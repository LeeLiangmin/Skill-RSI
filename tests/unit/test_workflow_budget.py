import argparse

import pytest

from skill_rsi.workflow.budget import (
    BudgetExhausted,
    BudgetPlan,
    Usage,
    UsageBudget,
    measured,
    plan_from_args,
    use_budget,
)


def test_stage_reserves_remain_available_after_exploration_stops(tmp_path):
    budget = UsageBudget(tmp_path, "pilot", BudgetPlan(Usage(100, 10.0), Usage(20, 2.0), Usage(30, 3.0)))
    with use_budget(budget):
        measured("exploration", "check", lambda: Usage(50, 5.0), usage=lambda value: value)
        with pytest.raises(BudgetExhausted):
            measured("exploration", "check", lambda: pytest.fail("blocked step ran"))
        measured("verification", "paired", lambda: Usage(20, 2.0), usage=lambda value: value)
        measured("holdout", "accept", lambda: Usage(30, 3.0), usage=lambda value: value)
    assert budget.report()["exploration"]["tokens"] == 50
    assert budget.report()["holdout"]["cost_usd"] == 3.0


def test_resume_counts_failed_usage_and_uses_prior_estimate(tmp_path):
    plan = BudgetPlan(Usage(tokens=100))
    budget = UsageBudget(tmp_path, "pilot", plan)
    with use_budget(budget):
        measured("exploration", "check", lambda: Usage(45), usage=lambda value: value)
        with pytest.raises(RuntimeError):
            measured("exploration", "check", _fail, failed_usage=lambda: Usage(12))
    resumed = UsageBudget(tmp_path, "pilot", plan)
    with use_budget(resumed), pytest.raises(BudgetExhausted):
        measured("exploration", "check", lambda: pytest.fail("estimate exceeded allowance"))
    assert resumed.report()["exploration"] == {"tokens": 57, "cost_usd": 0.0, "unknown_tokens": 0, "unknown_cost": 2}
    assert plan_from_args(argparse.Namespace(resume="pilot"), tmp_path) == plan


def _fail():
    raise RuntimeError("call failed after returning a receipt")


def test_legacy_cli_without_new_flags_and_explicit_pilot_estimate():
    assert plan_from_args(argparse.Namespace(max_tokens=200)) is None
    plan = plan_from_args(argparse.Namespace(pilot_estimate_usd=3.0, pilot_estimate_basis="matching prior full run"))
    assert plan.limit.cost_usd == 6.0
