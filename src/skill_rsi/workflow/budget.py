"""Cross-stage usage accounting at workflow boundaries."""

from __future__ import annotations

import argparse
import math
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from contextvars import ContextVar
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, TypeVar

from skill_rsi.core import io as fio
from skill_rsi.core.errors import ConfigError, PreconditionError
from skill_rsi.workflow.ledger import append_ledger_entry, load_ledger

T = TypeVar("T")
STAGES = ("exploration", "verification", "holdout")


class BudgetExhausted(PreconditionError):
    """An external step cannot start within its remaining allowance."""


@dataclass(frozen=True)
class Usage:
    tokens: int | None = None
    cost_usd: float | None = None


@dataclass(frozen=True)
class BudgetPlan:
    limit: Usage
    verification: Usage = Usage()
    holdout: Usage = Usage()
    pilot_estimate_usd: float | None = None
    estimate_basis: str = ""

    def __post_init__(self) -> None:
        for field in ("tokens", "cost_usd"):
            cap = getattr(self.limit, field)
            reserved = [getattr(self.verification, field), getattr(self.holdout, field)]
            if any(value is not None and (not math.isfinite(value) or value < 0) for value in [cap, *reserved]):
                raise ConfigError("预算上限和预留额度必须为有限非负数。")
            if any(value is not None for value in reserved) and cap is None:
                raise ConfigError("配置阶段预留时必须指定同一单位的总预算。")
            if cap is not None and sum(value or 0 for value in reserved) > cap:
                raise ConfigError("复核和留出集的预留额度之和不能超过总预算。")
        if self.pilot_estimate_usd is not None and (
            self.pilot_estimate_usd <= 0 or not math.isfinite(self.pilot_estimate_usd) or not self.estimate_basis.strip()
        ):
            raise ConfigError("试点费用估算必须为有限正数，并提供估算依据。")


def reported_usage(data: dict[str, Any]) -> Usage:
    tokens = data.get("total_physical_tokens", data.get("total_tokens"))
    if tokens is None:
        parts = [data.get("prompt_tokens"), data.get("completion_tokens")]
        if all(isinstance(value, (int, float)) for value in parts):
            tokens = sum(parts)
    if tokens is None and all(isinstance(data.get(key), (int, float)) for key in ("avg_physical_tokens", "total_trials")):
        tokens = round(data["avg_physical_tokens"] * data["total_trials"])
    cost = data.get("total_cost_usd", data.get("cost_usd"))
    return Usage(
        int(tokens) if isinstance(tokens, (int, float)) and math.isfinite(tokens) and tokens >= 0 else None,
        float(cost) if isinstance(cost, (int, float)) and math.isfinite(cost) and cost >= 0 else None,
    )


def summary_usage(summary: Path | dict[str, Any]) -> Usage:
    try:
        data = fio.read_json(summary) if isinstance(summary, Path) else summary
    except (OSError, ValueError):
        return Usage()
    if not isinstance(data, dict):
        return Usage()
    return reported_usage(data.get("usage") or data)


class UsageBudget:
    def __init__(self, runs_dir: Path, run_id: str, plan: BudgetPlan) -> None:
        self.runs_dir = runs_dir
        self.run_id = run_id
        self.plan = plan
        prior = next((row for row in load_ledger(runs_dir, run_id) if row.get("event") == "budget_planned"), None)
        if prior is None:
            self.record("budget_planned", budget_plan=asdict(plan))
        elif prior.get("budget_plan") != asdict(plan):
            raise ConfigError("续跑预算与已记录方案不一致，请使用原预算参数。")

    def record(self, event: str, **fields: object) -> None:
        append_ledger_entry(self.runs_dir, {"run_id": self.run_id, "event": event, **fields})

    def usage_rows(self) -> list[dict]:
        rows = load_ledger(self.runs_dir, self.run_id)
        settlements = {row.get("usage_id"): row for row in rows if row.get("event") == "usage_settled"}
        # Include interrupted operations as unknown even if the process never reached settlement.
        return [settlements.get(row.get("usage_id"), row) for row in rows if row.get("event") == "usage_started"]

    def report(self) -> dict:
        rows = self.usage_rows()
        breakdown = {}
        for stage in STAGES:
            records = [row.get("actual_usage", {}) for row in rows if row.get("usage_stage") == stage]
            breakdown[stage] = {
                "tokens": sum(usage.get("tokens") or 0 for usage in records),
                "cost_usd": sum(usage.get("cost_usd") or 0.0 for usage in records),
                "unknown_tokens": sum(usage.get("tokens") is None for usage in records),
                "unknown_cost": sum(usage.get("cost_usd") is None for usage in records),
            }
        return breakdown

    def blocked(self, stage: str, estimate: Usage | None = None) -> bool:
        estimate = estimate or Usage()
        stage_index = STAGES.index(stage)
        breakdown = self.report()
        for field in ("tokens", "cost_usd"):
            cap = getattr(self.plan.limit, field)
            if cap is None:
                continue
            reserved = sum(
                max(0, (getattr(getattr(self.plan, later), field) or 0) - breakdown[later][field])
                for later in STAGES[stage_index + 1:]
            )
            remaining = cap - reserved - sum(usage[field] for usage in breakdown.values())
            if remaining <= 0 or (getattr(estimate, field) or 0) > remaining:
                return True
        return False

    def measured(self, stage: str, step: str, operation: Callable[[], T], *,
                 usage: Callable[[T], Usage] | None, estimate: Usage | None, failed_usage: Callable[[], Usage] | None) -> T:
        if estimate is None:
            previous = next((row for row in reversed(self.usage_rows()) if row.get("usage_stage") == stage
                             and row.get("usage_step") == step and row.get("usage_status") == "completed"), {})
            estimate = Usage(**previous.get("actual_usage", {}))
        details = {"usage_stage": stage, "usage_step": step, "estimated_usage": asdict(estimate)}
        if self.blocked(stage, estimate):
            reason = f"{stage} 阶段剩余预算不足，未启动 {step}。"
            self.record("usage_blocked", **details, reason=reason)
            raise BudgetExhausted(reason)
        usage_id = uuid.uuid4().hex
        self.record("usage_started", **details, usage_id=usage_id)
        actual = Usage()
        status = "failed"
        try:
            result = operation()
            status = "completed"
            if usage is not None:
                with suppress(OSError, TypeError, ValueError):
                    actual = usage(result)
            return result
        except BaseException:
            if failed_usage is not None:
                with suppress(OSError, TypeError, ValueError):
                    actual = failed_usage()
            raise
        finally:
            self.record("usage_settled", **details, usage_id=usage_id, usage_status=status, actual_usage=asdict(actual))


_active: ContextVar[UsageBudget | None] = ContextVar("workflow_usage_budget", default=None)


def current_budget() -> UsageBudget | None:
    return _active.get()


@contextmanager
def use_budget(budget: UsageBudget) -> Iterator[None]:
    token = _active.set(budget)
    try:
        yield
    finally:
        _active.reset(token)


def measured(stage: str, step: str, operation: Callable[[], T], *,
             usage: Callable[[T], Usage] | None = None, estimate: Usage | None = None,
             failed_usage: Callable[[], Usage] | None = None) -> T:
    budget = current_budget()
    if budget is None:
        return operation()
    return budget.measured(stage, step, operation, usage=usage, estimate=estimate, failed_usage=failed_usage)


def add_budget_arguments(parser: argparse.ArgumentParser) -> None:
    for stage, label in (("verification", "独立复核"), ("holdout", "留出集终验")):
        parser.add_argument(f"--reserve-{stage}-tokens", type=int, help=f"{label}预留的物理 Token 额度")
        parser.add_argument(f"--reserve-{stage}-usd", type=float, help=f"{label}预留的费用额度（USD）")
    parser.add_argument("--pilot-estimate-usd", type=float, help="同配置完整流程的费用估算，默认以其两倍作为试点上限")
    parser.add_argument("--pilot-estimate-basis", help="同配置费用估算依据，与 --pilot-estimate-usd 一起提供")


def plan_from_args(args: argparse.Namespace, runs_dir: Path | None = None) -> BudgetPlan | None:
    verification = Usage(getattr(args, "reserve_verification_tokens", None), getattr(args, "reserve_verification_usd", None))
    holdout = Usage(getattr(args, "reserve_holdout_tokens", None), getattr(args, "reserve_holdout_usd", None))
    estimate = getattr(args, "pilot_estimate_usd", None)
    basis = getattr(args, "pilot_estimate_basis", None) or ""
    if estimate is None and basis:
        raise ConfigError("请同时指定 --pilot-estimate-usd 和 --pilot-estimate-basis。")
    if verification == holdout == Usage() and estimate is None:
        run_id = getattr(args, "resume", "")
        if runs_dir is not None and run_id:
            for row in load_ledger(runs_dir, run_id):
                if row.get("event") == "budget_planned":
                    plan = row["budget_plan"]
                    return BudgetPlan(
                        Usage(**plan["limit"]), Usage(**plan["verification"]), Usage(**plan["holdout"]),
                        plan.get("pilot_estimate_usd"), plan.get("estimate_basis", ""),
                    )
        return None
    cost = getattr(args, "max_cost_usd", None)
    if cost is None and estimate is not None:
        cost = 2 * estimate
    return BudgetPlan(Usage(getattr(args, "max_tokens", None), cost), verification, holdout, estimate, basis)
