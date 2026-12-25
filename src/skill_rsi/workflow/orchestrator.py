"""L5 Workflow orchestrator facade: dispatches CLI subcommands and preserves patchable hooks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from skill_rsi.core.layout import skill_layout
from skill_rsi.execution.suite_runner import (
    DEFAULT_FINGERPRINT,
    local_skill_runs_dir,
    run_single_suite,
    runner_execution_eval_fn,
)
from skill_rsi.runtime.config import PackConfig
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.workflow.admin_flow import (
    cmd_env,
    cmd_image,
    cmd_pack,
    cmd_preflight,
    cmd_static_gate,
    load_pack_from_args,
    remote_generate_entry,
)
from skill_rsi.workflow.admin_flow import (
    cmd_run as _admin_cmd_run,
)
from skill_rsi.workflow.admin_flow import (
    cmd_skill as _admin_cmd_skill,
)
from skill_rsi.workflow.admin_flow import cmd_status as _admin_cmd_status
from skill_rsi.workflow.admin_flow import (
    cmd_sync as _admin_cmd_sync,
)
from skill_rsi.workflow.checkpoints import workflow_lock
from skill_rsi.workflow.dataset_review import cmd_prepare, cmd_review_lock, workflow_status
from skill_rsi.workflow.dev_flow import (
    cmd_dev as _dev_cmd_dev,
)
from skill_rsi.workflow.dev_flow import (
    cmd_diagnose,
    cmd_freeze,
    remote_evolve_entry,
    remote_rewrite_entry,
)
from skill_rsi.workflow.dev_flow import (
    cmd_evolve as _dev_cmd_evolve,
)
from skill_rsi.workflow.ledger import format_ledger_table, load_ledger
from skill_rsi.workflow.release_flow import (
    cmd_accept as _rel_cmd_accept,
)
from skill_rsi.workflow.release_flow import (
    cmd_batch_matrix as _rel_cmd_batch_matrix,
)
from skill_rsi.workflow.release_flow import (
    cmd_decide,
    cmd_deliver,
    cmd_export,
)
from skill_rsi.workflow.release_flow import (
    cmd_judge as _rel_cmd_judge,
)
from skill_rsi.workflow.release_flow import (
    cmd_ship as _rel_cmd_ship,
)
from skill_rsi.workflow.rsi_controller import IterateConfig, run_rsi_iterate
from skill_rsi.workflow.run_flow import cmd_trace_import, decide_flow, run_auto_flow
from skill_rsi.workflow.stages import CONTRACTS, run_contract_command

_runner_execution_eval_fn = runner_execution_eval_fn
_remote_evolve_entry = remote_evolve_entry
_remote_rewrite_entry = remote_rewrite_entry
_remote_generate_entry = remote_generate_entry

__all__ = [
    "DEFAULT_FINGERPRINT",
    "_run_single_suite",
    "_runner_execution_eval_fn",
    "cmd_accept",
    "cmd_batch_matrix",
    "cmd_decide",
    "cmd_deliver",
    "cmd_dev",
    "cmd_diagnose",
    "cmd_env",
    "cmd_evolve",
    "cmd_export",
    "cmd_freeze",
    "cmd_image",
    "cmd_iterate",
    "cmd_judge",
    "cmd_ledger",
    "cmd_pack",
    "cmd_preflight",
    "cmd_run",
    "cmd_ship",
    "cmd_skill",
    "cmd_static_gate",
    "cmd_status",
    "cmd_sync",
    "dispatch_cli",
    "make_executor",
    "sync_pack_workspace",
]


def _run_single_suite(
    pack: PackConfig,
    skill: str,
    split: str,
    track: str,
    arm: str,
    revision: str = "",
    version: str = "v1",
    attempts: int = 1,
    tag: str = "",
    job_name: str = "",
    concurrent: int = 0,
    no_early_stop: bool = False,
    max_steps: int = 6,
    include_tasks: list[str] | None = None,
    sync_first: bool = True,
) -> Path:
    return run_single_suite(
        pack=pack,
        skill=skill,
        split=split,
        track=track,
        arm=arm,
        revision=revision,
        version=version,
        attempts=attempts,
        tag=tag,
        job_name=job_name,
        concurrent=concurrent,
        no_early_stop=no_early_stop,
        max_steps=max_steps,
        include_tasks=include_tasks,
        sync_first=sync_first,
        executor_factory=make_executor,
        sync_fn=sync_pack_workspace,
    )


def cmd_skill(args: argparse.Namespace) -> int:
    return _admin_cmd_skill(
        args,
        executor_factory=make_executor,
        sync_fn=sync_pack_workspace,
        run_suite_fn=_run_single_suite,
    )


def cmd_sync(args: argparse.Namespace) -> int:
    return _admin_cmd_sync(args, executor_factory=make_executor, sync_fn=sync_pack_workspace)


def cmd_run(args: argparse.Namespace) -> int:
    return _admin_cmd_run(args, run_suite_fn=_run_single_suite)


def cmd_status(args: argparse.Namespace) -> int:
    return _admin_cmd_status(args, workflow_status=workflow_status)


def cmd_dev(args: argparse.Namespace) -> int:
    return _dev_cmd_dev(args, executor_factory=make_executor, run_suite_fn=_run_single_suite)


def cmd_evolve(args: argparse.Namespace) -> int:
    return _dev_cmd_evolve(args, executor_factory=make_executor, sync_fn=sync_pack_workspace)


def cmd_iterate(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    cfg = IterateConfig(
        max_rounds=int(args.max_rounds),
        max_tokens=int(args.max_tokens) if args.max_tokens is not None else None,
        max_cost_usd=float(args.max_cost_usd) if args.max_cost_usd is not None else None,
        patience=int(args.patience),
        auto_verify=bool(args.auto_verify),
        auto_mode=bool(getattr(args, "auto_mode", False)),
        plugin_cmd=str(getattr(args, "plugin_cmd", "") or ""),
        seed_revision=str(getattr(args, "seed_revision", "") or ""),
        resume_run_id=str(getattr(args, "resume", "") or ""),
        lock_frontmatter=not bool(getattr(args, "no_lock_frontmatter", False)),
        reflect_model=str(getattr(args, "reflect_model", "") or ""),
        attempts=int(getattr(args, "attempts", 1)),
    )
    out = run_rsi_iterate(pack, args.skill, cfg, run_suite_fn=_run_single_suite)
    args._iterate_status = out.status
    args._iterate_reason = out.exit_reason
    if cfg.auto_verify and out.status == "converged":
        args._verified_revision = out.best_revision
    print(
        f"[ITERATE_DONE] run_id={out.run_id} status={out.status} rounds={out.rounds_executed} "
        f"best={out.best_revision or '-'} tokens={out.total_tokens_used} cost=${out.total_cost_usd:.5f} "
        f"reason={out.exit_reason} ledger={out.ledger_file}"
    )
    return 0


def cmd_ledger(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    runs_dir = local_skill_runs_dir(pack, args.skill)
    entries = load_ledger(runs_dir, run_id=str(getattr(args, "run_id", "") or ""))
    if getattr(args, "json", False):
        print(json.dumps(entries, ensure_ascii=False, indent=2))
    else:
        print(format_ledger_table(entries))
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    return _rel_cmd_accept(args, executor_factory=make_executor, sync_fn=sync_pack_workspace)


def cmd_judge(args: argparse.Namespace) -> int:
    return _rel_cmd_judge(args, executor_factory=make_executor, sync_fn=sync_pack_workspace)


def cmd_ship(args: argparse.Namespace) -> int:
    return _rel_cmd_ship(args, executor_factory=make_executor, sync_fn=sync_pack_workspace)


def cmd_batch_matrix(args: argparse.Namespace) -> int:
    return _rel_cmd_batch_matrix(args, executor_factory=make_executor, sync_fn=sync_pack_workspace)


# (组, 子命令) → 处理函数；组命令没有子命令时子命令为空字符串
_COMMAND_HANDLERS: dict[tuple[str, str], Any] = {
    ("env", "doctor"): cmd_env,
    ("env", "setup"): cmd_env,
    ("env", "prune"): cmd_env,
    ("image", "build"): cmd_image,
    ("workspace", "init"): cmd_pack,
    ("workspace", "list"): cmd_pack,
    ("workspace", "config"): cmd_pack,
    ("workspace", "status"): cmd_status,
    ("status", ""): cmd_status,
    ("dataset", "generate"): cmd_skill,
    ("dataset", "preflight"): cmd_preflight,
    ("dataset", "lock"): cmd_skill,
    ("dataset", "rotate-holdout"): cmd_skill,
    ("dev", "baseline"): cmd_dev,
    ("dev", "check"): cmd_dev,
    ("dev", "optimize"): cmd_dev,
    ("dev", "evolve"): cmd_evolve,
    ("dev", "iterate"): cmd_iterate,
    ("dev", "verify"): cmd_dev,
    ("dev", "ledger"): cmd_ledger,
    ("release", "freeze"): cmd_freeze,
    ("release", "ship"): cmd_ship,
    ("release", "decide"): cmd_decide,
    ("release", "deliver"): cmd_deliver,
    ("release", "batch-matrix"): cmd_batch_matrix,
    ("tool", "run"): cmd_run,
    ("tool", "diagnose"): cmd_diagnose,
    ("tool", "static-gate"): cmd_static_gate,
    ("tool", "accept"): cmd_accept,
    ("tool", "judge"): cmd_judge,
    ("tool", "export"): cmd_export,
    ("tool", "sync"): cmd_sync,
}


def command_name(args: argparse.Namespace) -> str:
    """分组写法的命令名，如 `release freeze`。"""
    group = str(getattr(args, "cmd", ""))
    action = str(getattr(args, f"{group}_action", "") or "")
    return f"{group} {action}".strip()


def dispatch_cli(args: argparse.Namespace) -> int:
    group = str(getattr(args, "cmd", ""))
    if group == "analyze":
        from .objective_analysis import cmd_analyze

        return cmd_analyze(args)
    if group == "prepare":
        return cmd_prepare(args)
    if group == "run":
        result = run_auto_flow(args, dispatch_fn=dispatch_cli)
        if "usage_by_stage" in result:
            print(f"[RUN_BUDGET] {result}")
        return int(result["exit_code"])
    if group == "decide":
        return int(decide_flow(args, dispatch_fn=dispatch_cli)["exit_code"])
    if group == "trace" and getattr(args, "trace_action", "") == "import":
        return cmd_trace_import(args)
    action = str(getattr(args, f"{group}_action", "") or "")
    if group == "dataset" and action == "lock" and getattr(args, "review", ""):
        return cmd_review_lock(args)
    handler = _COMMAND_HANDLERS.get((group, action))
    if handler is None:
        raise ValueError(f"未知命令: {command_name(args)!r}")
    name = command_name(args)
    if name in CONTRACTS:
        pack = load_pack_from_args(args)
        with workflow_lock(skill_layout(pack, args.skill)):
            return run_contract_command(name, args, handler)
    return int(handler(args))

if __name__ == "__main__":
    if "--remote-evolve" in sys.argv[1:]:
        sys.exit(_remote_evolve_entry(sys.argv[1:]))
    if "--remote-rewrite" in sys.argv[1:]:
        sys.exit(_remote_rewrite_entry(sys.argv[1:]))
    if "--remote-generate" in sys.argv[1:]:
        sys.exit(_remote_generate_entry(sys.argv[1:]))
    sys.exit(0)
