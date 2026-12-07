"""L5 Administration, dataset scaffolding, status, and single-run commands."""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path
from typing import Any, Callable

from skill_rsi.evaluation.preflight import run_preflight
from skill_rsi.evaluation.static_gate import main as static_gate_cli_main
from skill_rsi.execution.suite_runner import (
    local_skill_exports_dir,
    local_skill_runs_dir,
    resolve_existing_local_runs_dir,
    run_single_suite,
    skill_runs_rel,
)
from skill_rsi.runtime.config import PackConfig, load_host_config, load_pack_config, resolve_skill_goal
from skill_rsi.runtime.env_manager import build_layered_images, run_env_doctor, run_env_prune, run_env_setup
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.strategies.cli_plugins import ExternalGeneratorPlugin
from skill_rsi.strategies.scaffold_generator import ScaffoldTaskGenerator, init_pack_workspace, init_skill_scaffold
from skill_rsi.workflow.state import (
    format_pack_status_table,
    infer_skill_status,
    lock_skill_dataset,
    rotate_holdout_to_dev,
)


def load_pack_from_args(args: argparse.Namespace) -> PackConfig:
    host_cfg = load_host_config(Path(args.host_config) if getattr(args, "host_config", "") else None)
    ws_arg = str(getattr(args, "workspace", "") or getattr(args, "pack", "") or "").strip()
    return load_pack_config(
        pack_arg=ws_arg,
        host_cfg=host_cfg,
        override_agent=getattr(args, "agent", ""),
        override_model=getattr(args, "model", ""),
        override_api_base=getattr(args, "api_base", ""),
        override_secrets_file=getattr(args, "secrets_file", ""),
    )


def resolve_rev_arg(args: argparse.Namespace, required: bool = False) -> str:
    val = str(getattr(args, "revision", "") or getattr(args, "candidate", "") or "").strip()
    if required and not val:
        raise ValueError("必须指定 --revision（或兼容别名 --candidate）")
    return val


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run_preflight_local(pack: PackConfig, skill: str, rev: str = "") -> int:
    orig_dir = pack.resolve_upstream_skill_dir(skill)
    ds_dir = pack.datasets_dir / skill
    has_ds = ds_dir.is_dir() and any(p.name != ".gitkeep" for p in ds_dir.iterdir())
    cand_dir = pack.resolve_candidate_dir(skill, rev) if rev else None
    goal = resolve_skill_goal(pack, skill)
    rc, _ = run_preflight(
        skill=skill,
        datasets_dir=ds_dir if has_ds else None,
        candidate_dir=cand_dir,
        baseline_dir=orig_dir if rev else None,
        goal_mode=goal.goal_mode,
        max_chars_budget=goal.max_chars_budget,
        verbose=True,
    )
    return rc


def cmd_env(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    if args.env_action == "doctor":
        return run_env_doctor(pack)
    if args.env_action == "setup":
        return run_env_setup(pack, harbor_version=args.harbor_version, pypi_index=args.pypi_index)
    if args.env_action == "prune":
        return run_env_prune(pack, dry_run=args.dry_run)
    raise ValueError(f"未知 env 子命令: {args.env_action}")


def cmd_image(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    if args.image_action == "build":
        return build_layered_images(pack, build_base_agent=args.base_agent, no_cache=args.no_cache)
    raise ValueError(f"未知 image 子命令: {args.image_action}")


def cmd_pack(args: argparse.Namespace) -> int:
    action = str(getattr(args, "workspace_action", "") or getattr(args, "pack_action", "") or "").strip()
    if action == "init":
        out_dir = Path(args.out_dir) if args.out_dir else (Path.cwd() / args.name)
        init_pack_workspace(
            name=args.name,
            upstream_roots=args.upstream_root,
            out_dir=out_dir,
            base_image=args.base_image,
            agent=args.agent or "opencode",
            model=args.model or "deepseek-compat/deepseek-flash",
            description=args.description,
            repo_root=None,
        )
        return 0
    if action == "list":
        pack = load_pack_from_args(args)
        skills = pack.discover_upstream_skills()
        print(f"=== Workspace: {pack.name} ({len(skills)} skills, target={pack.target.fingerprint}, profile={pack.eval_profile}) ===")
        for sname, spath in skills.items():
            has_ds = (
                "dev+holdout"
                if (pack.datasets_dir / sname / "holdout").is_dir()
                else ("dev" if (pack.datasets_dir / sname / "dev").is_dir() else "-")
            )
            has_rel = (
                ",".join(sorted(p.name for p in (pack.releases_dir / sname).iterdir() if p.is_dir()))
                if (pack.releases_dir / sname).is_dir()
                else "-"
            )
            print(f"  {sname:26s} datasets={has_ds:12s} releases={has_rel:8s} src={spath}")
        return 0
    raise ValueError(f"未知 workspace/pack 子命令: {action}")


def cmd_status(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    skills = pack.discover_upstream_skills()
    if args.skill:
        if args.skill not in skills:
            pack.resolve_upstream_skill_dir(args.skill)
        target_names = [args.skill]
    else:
        target_names = list(skills.keys())

    rows = [
        infer_skill_status(
            pack,
            sname,
            resolve_existing_local_runs_dir(pack, sname),
            local_skill_exports_dir(pack, sname),
        )
        for sname in target_names
    ]
    print(format_pack_status_table(pack, rows))
    return 0


def cmd_skill(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
    run_suite_fn: Callable[..., Path] = run_single_suite,
) -> int:
    pack = load_pack_from_args(args)
    action = str(getattr(args, "dataset_action", "") or getattr(args, "skill_action", "") or "").strip()
    if action == "lock":
        action = "lock-dataset"
    if action == "init":
        up_dir = pack.resolve_upstream_skill_dir(args.skill)
        init_skill_scaffold(
            pack_name=pack.name,
            upstream_skill_dir=up_dir,
            datasets_dir=pack.datasets_dir,
            skill=args.skill,
            default_eval_profile=pack.eval_profile,
            goal_mode=pack.goal.goal_mode,
            min_token_reduction_pct=pack.goal.min_token_reduction_pct,
            skill_type=args.type,
            profile=args.profile,
            force=args.force,
        )
        return 0
    if action == "generate":
        up_dir = pack.resolve_upstream_skill_dir(args.skill)
        plugin_cmd = str(getattr(args, "plugin_cmd", "") or "").strip()
        strategy = ExternalGeneratorPlugin(plugin_cmd) if plugin_cmd else ScaffoldTaskGenerator()
        res = strategy.generate(
            pack_name=pack.name,
            skill=args.skill,
            upstream_skill_dir=up_dir,
            datasets_dir=pack.datasets_dir,
            skill_type=args.type,
            profile=args.profile or pack.eval_profile,
            force=args.force,
            extra={
                "goal_mode": pack.goal.goal_mode,
                "min_token_reduction_pct": pack.goal.min_token_reduction_pct,
            },
        )
        print(f"[SKILL_GENERATE] strategy={res.strategy_name} datasets={res.datasets_dir} manifest={res.manifest_path}")
        return 0
    if action == "lock-dataset":
        rc = run_preflight_local(pack, args.skill)
        if rc != 0:
            print("ERROR: preflight 未通过，拒绝锁定数据集。", file=sys.stderr)
            return rc

        probes_ok = False
        if getattr(args, "verify_probes", False):
            ex = executor_factory(pack.host)
            sync_fn(ex, pack, skill=args.skill, include_holdout=True)
            r_root = ex.remote_root
            r_ds = f"{r_root}/packs/{pack.name}/datasets/{args.skill}"
            r_report = f"{r_root}/{skill_runs_rel(pack, args.skill)}/probes-report.json"
            cmd_parts = [
                f"{r_root}/runners/verify_dataset_probes.sh",
                "--datasets-dir",
                r_ds,
                "--base-image",
                pack.base_image,
                "--venv-dir",
                pack.host.venv_dir,
                "--out",
                r_report,
            ]
            if getattr(args, "smoke", False):
                cmd_parts.append("--smoke")
            if getattr(args, "require_oracle", False):
                cmd_parts.append("--require-oracle")
            proc = ex.run_bash(shlex.join(cmd_parts), check=False)
            local_report = local_skill_runs_dir(pack, args.skill) / "probes-report.json"
            try:
                ex.pull_file(r_report, local_report)
                print(f"[PULLED] {local_report}")
            except Exception as exc:
                print(f"ERROR: 无法拉取三探针报告 ({exc})，拒绝锁定数据集。", file=sys.stderr)
                return 1
            if proc.returncode != 0:
                print("ERROR: 分级三探针验题未通过，拒绝锁定数据集。", file=sys.stderr)
                return proc.returncode
            probes_ok = True

        smoke_ok = probes_ok
        if args.smoke and not getattr(args, "verify_probes", False):
            print("[SMOKE] 正在使用原版技能运行 1x dev/execution 自验检查脚本...")
            run_suite_fn(pack, args.skill, split="dev", track="execution", arm="original", attempts=1, tag="smoke")
            smoke_ok = True
        info = lock_skill_dataset(pack, args.skill, smoke_passed=smoke_ok)
        print(
            f"[DATASET_LOCKED] skill={args.skill} holdout_sha256={info['holdout_sha256'][:12]} "
            f"dev_sha256={info['dev_sha256'][:12]} smoke={smoke_ok}"
        )
        return 0
    if action == "rotate-holdout":
        rec = rotate_holdout_to_dev(pack, args.skill, tag=args.tag)
        print(
            f"[HOLDOUT_ROTATED] skill={args.skill} backup={rec['backup_dir']} "
            f"migrated_trigger={rec['migrated_trigger_evals']} migrated_execution={rec['migrated_execution_tasks']}"
        )
        print("提醒：旧留出集已归档并迁入 dev/，请补充全新留出集用例后重新运行 `skill-rsi dataset lock`。")
        return 0
    raise ValueError(f"未知 dataset/skill 子命令: {action}")


def cmd_static_gate(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    rev = resolve_rev_arg(args, required=True)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    cand_dir = pack.resolve_candidate_dir(args.skill, rev)
    goal = resolve_skill_goal(pack, args.skill)
    manifest_p = pack.datasets_dir / args.skill / "manifest.json"
    anchor_args: list[str] = []
    if manifest_p.is_file():
        for a in json.loads(manifest_p.read_text(encoding="utf-8-sig")).get("required_anchors") or []:
            anchor_args.extend(["--anchor", str(a)])
    argv = [str(cand_dir), "--baseline", str(orig_dir), "--goal-mode", goal.goal_mode, *anchor_args]
    if goal.max_chars_budget is not None:
        argv.extend(["--max-chars-budget", str(goal.max_chars_budget)])
    return static_gate_cli_main(argv)


def cmd_preflight(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    return run_preflight_local(pack, args.skill, resolve_rev_arg(args, required=False))


def cmd_sync(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> int:
    pack = load_pack_from_args(args)
    ex = executor_factory(pack.host)
    sync_fn(
        ex,
        pack,
        skill=args.skill or None,
        include_all_releases=args.all_releases,
        include_holdout=bool(getattr(args, "include_holdout", False)),
    )
    return 0


def cmd_run(
    args: argparse.Namespace,
    *,
    run_suite_fn: Callable[..., Path] = run_single_suite,
) -> int:
    pack = load_pack_from_args(args)
    rev = resolve_rev_arg(args, required=(args.arm == "candidate"))
    run_suite_fn(
        pack=pack,
        skill=args.skill,
        split=args.split,
        track=args.track,
        arm=args.arm,
        revision=rev,
        version=args.version or "v1",
        attempts=args.attempts,
        tag=args.tag,
        job_name=args.job_name,
        concurrent=args.concurrent,
        no_early_stop=args.no_early_stop,
        max_steps=args.max_steps,
        include_tasks=args.include_task,
        sync_first=True,
    )
    return 0
