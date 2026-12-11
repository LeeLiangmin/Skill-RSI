"""L5 top-level v3 flow orchestration: `run`, `decide`, `trace import`, and bounded probe self-repair."""

from __future__ import annotations

import argparse
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.errors import ConfigError, PreconditionError
from skill_rsi.core.layout import skill_layout
from skill_rsi.core.models import PackConfig
from skill_rsi.strategies.benchmark.trace_importer import import_failure_trace
from skill_rsi.workflow.admin_flow import load_pack_from_args
from skill_rsi.workflow.budget import BudgetExhausted, UsageBudget, current_budget, plan_from_args, use_budget
from skill_rsi.workflow.ledger import generate_run_id, load_latest_checkpoint
from skill_rsi.workflow.state import infer_stage_from_disk, load_skill_state

_VER_RE = re.compile(r"^v(\d+)$")


def next_release_version(pack: PackConfig, skill: str) -> str:
    """Pick the next monotonically increasing release version (`v1`, `v2`, ...) for `skill`."""
    rel_dir = skill_layout(pack, skill).releases_dir
    max_v = 0
    if rel_dir.is_dir():
        for child in rel_dir.iterdir():
            if child.is_dir():
                m = _VER_RE.fullmatch(child.name)
                if m:
                    max_v = max(max_v, int(m.group(1)))
    return f"v{max_v + 1}"


def run_bounded_probe_self_repair(
    *,
    prepare_fn: Callable[[str, str], dict[str, Any]],
    initial_review: dict[str, Any],
    max_repair_rounds: int = 2,
) -> dict[str, Any]:
    """Automatically revise failing execution probe tasks up to `max_repair_rounds` before Human Gate 1."""
    review = initial_review
    rounds = 0
    while not review.get("ready") and rounds < max_repair_rounds:
        failing = [
            item
            for item in (review.get("probes") or {}).get("tasks", [])
            if isinstance(item, dict) and not item.get("passed")
        ]
        if not failing:
            break
        first = failing[0]
        selector = f"{first['split']}/execution/{first['task']}"
        reasons = "；".join(str(r) for r in (first.get("reasons") or [])) or "三探针验题未通过，请修复判据与样本。"
        review = prepare_fn(selector, f"自动探针自修（第 {rounds + 1} 轮）：{reasons}")
        rounds += 1
    return {
        "review": review,
        "repair_rounds": rounds,
        "ready": bool(review.get("ready")),
    }


def run_auto_flow(
    args: argparse.Namespace,
    *,
    dispatch_fn: Callable[[argparse.Namespace], int],
) -> dict[str, Any]:
    """Execute Gate 1 -> Gate 2 automated flow (`lock -> iterate/verify -> freeze -> ship`)."""
    pack = load_pack_from_args(args)
    skill = str(args.skill)
    runs_dir = skill_layout(pack, skill).runs_dir
    plan = plan_from_args(args, runs_dir)
    if plan is None:
        return _run_auto_flow(args, pack, skill, dispatch_fn)
    run_id = str(getattr(args, "resume", "") or "") or generate_run_id("run")
    budget = UsageBudget(runs_dir, run_id, plan)
    print(f"[RUN_BUDGET] run_id={run_id}，额度按步骤启动前检查，单步实际用量可能超出估算。")
    with use_budget(budget):
        try:
            result = _run_auto_flow(args, pack, skill, dispatch_fn)
        except BudgetExhausted as exc:
            state = load_skill_state(pack, skill)
            result = {
                "status": "budget_exhausted", "exit_code": 0,
                "stage": str(state.get("stage") or ""), "reason": str(exc),
            }
    checkpoint = load_latest_checkpoint(runs_dir, run_id) or {}
    result.setdefault("revision", str(checkpoint.get("best_revision") or ""))
    return {**result, "run_id": run_id, "usage_by_stage": budget.report()}


def _run_auto_flow(
    args: argparse.Namespace, pack: PackConfig, skill: str,
    dispatch_fn: Callable[[argparse.Namespace], int],
) -> dict[str, Any]:
    state = load_skill_state(pack, skill)
    stage = str(state.get("stage") or infer_stage_from_disk(pack, skill)["stage"])

    if getattr(args, "lock", False) and not state.get("dataset_lock"):
        lock_args = argparse.Namespace(
            workspace=args.workspace,
            host_config=getattr(args, "host_config", ""),
            agent=getattr(args, "agent", ""),
            model=getattr(args, "model", ""),
            api_base=getattr(args, "api_base", ""),
            secrets_file=getattr(args, "secrets_file", ""),
            cmd="dataset",
            dataset_action="lock",
            skill=skill,
            review=str(getattr(args, "review", "") or ""),
            verify_probes=not bool(getattr(args, "review", "")),
            require_oracle=True,
            smoke=False,
        )
        rc = dispatch_fn(lock_args)
        if rc != 0:
            return {"status": "lock_failed", "exit_code": rc, "stage": stage}
        state = load_skill_state(pack, skill)
        stage = str(state.get("stage") or "dataset_locked")

    iter_args = None
    if stage in {"dataset_locked", "baselined", "candidate_ready", "dev_checked", "rejected"}:
        budget = current_budget()
        resume = str(getattr(args, "resume", "") or "")
        if budget and not load_latest_checkpoint(budget.runs_dir, budget.run_id):
            resume = ""
        iter_args = argparse.Namespace(
            workspace=args.workspace,
            host_config=getattr(args, "host_config", ""),
            agent=getattr(args, "agent", ""),
            model=getattr(args, "model", ""),
            api_base=getattr(args, "api_base", ""),
            secrets_file=getattr(args, "secrets_file", ""),
            cmd="dev",
            dev_action="iterate",
            skill=skill,
            max_rounds=int(getattr(args, "max_rounds", 4)),
            max_tokens=getattr(args, "max_tokens", None),
            max_cost_usd=getattr(args, "max_cost_usd", None),
            patience=int(getattr(args, "patience", 2)),
            attempts=int(getattr(args, "attempts", 1)),
            auto_verify=True,
            auto_mode=bool(getattr(args, "auto_mode", True)),
            plugin_cmd=str(getattr(args, "plugin_cmd", "") or ""),
            seed_revision=str(getattr(args, "seed_revision", "") or ""),
            resume=resume,
            no_lock_frontmatter=bool(getattr(args, "no_lock_frontmatter", False)),
            reflect_model=str(getattr(args, "reflect_model", "") or ""),
        )
        rc = dispatch_fn(iter_args)
        if rc != 0:
            return {"status": "iterate_failed", "exit_code": rc, "stage": stage}
        state = load_skill_state(pack, skill)
        stage = str(state.get("stage") or stage)

    if stage != "dev_verified" and stage not in {"frozen", "holdout_done", "accepted"}:
        return {
            "status": (getattr(iter_args, "_iterate_status", "stopped_in_dev") if current_budget() else "stopped_in_dev"),
            **({"reason": getattr(iter_args, "_iterate_reason", "")} if current_budget() else {}),
            "exit_code": 0,
            "stage": stage,
            "revision": str(state.get("revision") or ""),
        }

    version = str(getattr(args, "version", "") or "") or str(state.get("version") or "") or next_release_version(pack, skill)
    revision = str(state.get("revision") or "")

    if stage == "dev_verified":
        freeze_args = argparse.Namespace(
            workspace=args.workspace,
            host_config=getattr(args, "host_config", ""),
            agent=getattr(args, "agent", ""),
            model=getattr(args, "model", ""),
            api_base=getattr(args, "api_base", ""),
            secrets_file=getattr(args, "secrets_file", ""),
            cmd="release",
            release_action="freeze",
            skill=skill,
            revision=revision,
            version=version,
            force=False,
            allow_unverified=False,
        )
        rc = dispatch_fn(freeze_args)
        if rc != 0:
            return {"status": "freeze_failed", "exit_code": rc, "stage": stage, "version": version}
        state = load_skill_state(pack, skill)
        stage = str(state.get("stage") or "frozen")

    if stage in {"frozen", "holdout_done"}:
        summary = str(getattr(args, "change_summary", "") or "") or f"自动迭代定稿 {version}（源自 {revision or 'dev'}）"
        ship_args = argparse.Namespace(
            workspace=args.workspace,
            host_config=getattr(args, "host_config", ""),
            agent=getattr(args, "agent", ""),
            model=getattr(args, "model", ""),
            api_base=getattr(args, "api_base", ""),
            secrets_file=getattr(args, "secrets_file", ""),
            cmd="release",
            release_action="ship",
            skill=skill,
            version=version,
            attempts=3,
            exec_concurrent=4,
            trig_concurrent=8,
            skip_trigger_original=False,
            skip_exec_original=False,
            judge=bool(getattr(args, "judge", True)),
            judge_model=str(getattr(args, "judge_model", "") or ""),
            max_attempts=3,
            change_summary=summary,
        )
        rc = dispatch_fn(ship_args)
        if rc != 0:
            return {"status": "ship_failed", "exit_code": rc, "stage": stage, "version": version}
        stage = str(load_skill_state(pack, skill).get("stage") or "accepted")

    return {"status": "ready_for_gate2", "exit_code": 0, "stage": stage, "version": version}


def decide_flow(
    args: argparse.Namespace,
    *,
    dispatch_fn: Callable[[argparse.Namespace], int],
) -> dict[str, Any]:
    """Execute Gate 2 verdict with auto-version inference, auto-deliver on adopt, and optional `--next-round` rotation."""
    pack = load_pack_from_args(args)
    skill = str(args.skill)
    state = load_skill_state(pack, skill)
    version = str(getattr(args, "version", "") or "") or str(state.get("version") or "")
    if not version:
        raise PreconditionError("无法推断待裁决版本号，请显式传入 --version。")

    verdict = str(getattr(args, "verdict", "") or "")
    if not verdict:
        chosen = [v for v in ("adopt", "reject", "retest") if getattr(args, v, False)]
        if len(chosen) != 1:
            raise ConfigError("请在 --adopt、--reject、--retest（或 --verdict）中指定唯一一项裁决。")
        verdict = chosen[0]

    decide_args = argparse.Namespace(
        workspace=args.workspace,
        host_config=getattr(args, "host_config", ""),
        agent=getattr(args, "agent", ""),
        model=getattr(args, "model", ""),
        api_base=getattr(args, "api_base", ""),
        secrets_file=getattr(args, "secrets_file", ""),
        cmd="release",
        release_action="decide",
        skill=skill,
        version=version,
        verdict=verdict,
        note=str(getattr(args, "note", "") or ""),
        ack_regressions=bool(getattr(args, "ack_regressions", False)),
    )
    rc = dispatch_fn(decide_args)
    if rc != 0:
        return {"status": "decide_failed", "exit_code": rc, "verdict": verdict, "version": version}

    if verdict == "adopt" and not getattr(args, "no_deliver", False):
        deliver_args = argparse.Namespace(
            workspace=args.workspace,
            host_config=getattr(args, "host_config", ""),
            agent=getattr(args, "agent", ""),
            model=getattr(args, "model", ""),
            api_base=getattr(args, "api_base", ""),
            secrets_file=getattr(args, "secrets_file", ""),
            cmd="release",
            release_action="deliver",
            skill=skill,
            version=version,
            out_dir=str(getattr(args, "out_dir", "") or ""),
        )
        drc = dispatch_fn(deliver_args)
        return {"status": "delivered" if drc == 0 else "deliver_failed", "exit_code": drc, "verdict": verdict, "version": version}

    if verdict == "reject" and getattr(args, "next_round", False):
        max_rotations = int(getattr(args, "max_rotations", 1))
        done_rotations = len(state.get("holdout_rotations") or [])
        if max_rotations >= 0 and done_rotations >= max_rotations:
            raise PreconditionError(
                f"已达到受控留出集轮转上限（已轮转 {done_rotations} 次，上限 {max_rotations} 次）；如需继续请显式提高 --max-rotations。"
            )
        rot_args = argparse.Namespace(
            workspace=args.workspace,
            host_config=getattr(args, "host_config", ""),
            agent=getattr(args, "agent", ""),
            model=getattr(args, "model", ""),
            api_base=getattr(args, "api_base", ""),
            secrets_file=getattr(args, "secrets_file", ""),
            cmd="dataset",
            dataset_action="rotate-holdout",
            skill=skill,
            tag=f"{version}-rejected",
        )
        rrc = dispatch_fn(rot_args)
        if rrc != 0:
            return {"status": "rotate_failed", "exit_code": rrc, "verdict": verdict, "version": version}
        prep_args = argparse.Namespace(
            workspace=args.workspace,
            host_config=getattr(args, "host_config", ""),
            agent=getattr(args, "agent", ""),
            model=getattr(args, "model", ""),
            api_base=getattr(args, "api_base", ""),
            secrets_file=getattr(args, "secrets_file", ""),
            cmd="prepare",
            skill=skill,
            revise="",
            note="",
            failure_example="",
            type="workflow",
            max_repair_rounds=2,
        )
        prc = dispatch_fn(prep_args)
        return {"status": "next_round_prepared" if prc == 0 else "prepare_needs_review", "exit_code": prc, "verdict": verdict, "version": version}

    return {"status": verdict, "exit_code": 0, "verdict": verdict, "version": version}


def cmd_trace_import(args: argparse.Namespace) -> int:
    """Import a sanitized real-session failure trace into the unlocked dataset draft."""
    pack = load_pack_from_args(args)
    skill = str(args.skill)
    if load_skill_state(pack, skill).get("dataset_lock"):
        raise PreconditionError("题集已锁版，禁止直接写入新轨迹题；请先执行 `dataset rotate-holdout` 后再导入。")

    if getattr(args, "from_json", ""):
        payload = fio.read_json(Path(args.from_json))
        task_id = str(payload.get("task_id") or args.task_id or "")
        prompt = str(payload.get("user_prompt") or "")
        expected = str(payload.get("expected_outcome") or "")
        observed = str(payload.get("observed_failure") or "")
        redline = str(payload.get("safety_redline") or args.safety_redline or "")
    else:
        task_id = str(args.task_id or "")
        prompt = str(args.prompt or "")
        expected = str(args.expected or "")
        observed = str(args.observed or "")
        redline = str(args.safety_redline or "")

    res = import_failure_trace(
        dataset_dir=skill_layout(pack, skill).dataset_dir,
        task_id=task_id,
        user_prompt=prompt,
        expected_outcome=expected,
        observed_failure=observed,
        split=str(getattr(args, "split", "dev") or "dev"),
        safety_redline=redline,
    )
    for w in res["sanitization_warnings"]:
        print(f"[TRACE_SANITIZE] {w}")
    print(f"[TRACE_IMPORTED] task={res['task_id']} split={res['split']} dir={res['task_dir']}（请经 prepare 审题并过门禁 1 锁版）")
    return 0
