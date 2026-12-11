"""L5 Administration, dataset scaffolding, status, and single-run commands."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.defaults import DEFAULT_API_BASE, DEFAULT_META_MODEL, DEFAULT_SUBJECT_MODEL
from skill_rsi.core.layout import remote_datasets_root_rel, remote_upstream_root_rel, skill_layout
from skill_rsi.evaluation.dataset_assessment import probe_dataset as _run_probes_via_executor
from skill_rsi.evaluation.preflight import run_preflight
from skill_rsi.evaluation.static_gate import main as static_gate_cli_main
from skill_rsi.execution.suite_runner import (
    meta_secrets_source_cmd,
    run_single_suite,
)
from skill_rsi.runtime.config import PackConfig, load_host_config, load_pack_config
from skill_rsi.runtime.effective_config import CLI_OVERRIDES, describe_effective_config, format_effective_config
from skill_rsi.runtime.env_manager import build_layered_images, run_env_doctor, run_env_prune, run_env_setup
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.strategies.cli_plugins import ExternalGeneratorPlugin
from skill_rsi.strategies.draft_generator import DraftTaskGenerator
from skill_rsi.strategies.scaffold_generator import ScaffoldTaskGenerator, init_pack_workspace, init_skill_scaffold
from skill_rsi.workflow.checkpoints import progress
from skill_rsi.workflow.state import (
    effective_skill_goal,
    format_pack_status_table,
    infer_skill_status,
    load_skill_state,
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
    return fio.read_json(path)


def validate_generated_dataset(skill: str, dataset: Path) -> None:
    rc, report = run_preflight(skill=skill, datasets_dir=dataset, verbose=False)
    if rc:
        raise ValueError(f"生成的草案未通过 preflight 静态预检: {report['errors']}")


def remote_generate_entry(argv: list[str] | None = None) -> int:
    """Remote L5 entry for DraftTaskGenerator running inside execution host (e.g., WSL2)."""
    parser = argparse.ArgumentParser(description="Remote L5 LLM draft dataset generator.")
    parser.add_argument("--remote-generate", action="store_true")
    parser.add_argument("--pack-name", required=True)
    parser.add_argument("--skill", required=True)
    parser.add_argument("--orig-dir", type=Path, required=True)
    parser.add_argument("--datasets-dir", type=Path, required=True)
    parser.add_argument("--type", default="workflow")
    parser.add_argument("--profile", default="standard")
    parser.add_argument("--goal-mode", default="prune")
    parser.add_argument("--min-token-reduction-pct", type=float, default=5.0)
    parser.add_argument("--sibling-skills", default="")
    parser.add_argument("--reflect-model", default=DEFAULT_META_MODEL)
    parser.add_argument("--meta-api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--meta-api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--meta-default-api-base", default=DEFAULT_API_BASE)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    base_url = (
        os.environ.get(args.meta_api_base_env)
        or os.environ.get("OPENAI_BASE_URL")
        or args.meta_default_api_base
    )
    api_key = os.environ.get(args.meta_api_key_env) or os.environ.get("OPENAI_API_KEY") or ""
    if not base_url or not api_key:
        print(f"错误：缺少出题模型 {args.meta_api_base_env} / {args.meta_api_key_env} 环境变量。", file=sys.stderr)
        return 2

    siblings = [s.strip() for s in args.sibling_skills.split(",") if s.strip()]
    gen = DraftTaskGenerator(reflect_model=args.reflect_model, base_url=base_url, api_key=api_key)
    res = gen.generate(
        pack_name=args.pack_name,
        skill=args.skill,
        upstream_skill_dir=args.orig_dir,
        datasets_dir=args.datasets_dir,
        skill_type=args.type,
        profile=args.profile,
        force=args.force,
        validate=lambda path: validate_generated_dataset(args.skill, path),
        extra={
            "goal_mode": args.goal_mode,
            "min_token_reduction_pct": args.min_token_reduction_pct,
            "sibling_skills": siblings,
        },
    )
    print(f"[REMOTE_GENERATE] strategy={res.strategy_name} datasets={res.datasets_dir}")
    return 0


def run_preflight_local(pack: PackConfig, skill: str, rev: str = "", *, dev_only: bool = False) -> int:
    orig_dir = pack.resolve_upstream_skill_dir(skill)
    ds_dir = pack.datasets_dir / skill
    has_ds = ds_dir.is_dir() and any(p.name != ".gitkeep" for p in ds_dir.iterdir())
    cand_dir = pack.resolve_candidate_dir(skill, rev) if rev else None
    goal = effective_skill_goal(pack, skill)
    rc, _ = run_preflight(
        skill=skill,
        datasets_dir=ds_dir if has_ds else None,
        candidate_dir=cand_dir,
        baseline_dir=orig_dir if rev else None,
        goal_mode=goal.goal_mode,
        max_chars_budget=goal.max_chars_budget,
        verbose=True,
        dev_only=dev_only,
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
        if args.out_dir:
            out_dir = Path(args.out_dir)
        elif (Path.cwd() / "workspaces").is_dir():
            out_dir = Path.cwd() / "workspaces" / args.name
        else:
            out_dir = Path.cwd() / args.name
        init_pack_workspace(
            name=args.name,
            upstream_roots=args.upstream_root,
            out_dir=out_dir,
            base_image=args.base_image,
            agent=args.agent or "opencode",
            model=args.model or DEFAULT_SUBJECT_MODEL,
            description=args.description,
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
    if action == "config":
        pack = load_pack_from_args(args)
        doc = describe_effective_config(
            pack,
            host_config_arg=str(getattr(args, "host_config", "") or ""),
            cli={k: str(getattr(args, k, "") or "") for k in CLI_OVERRIDES},
        )
        if args.json:
            print(fio.dumps_json(doc), end="")
        else:
            print(format_effective_config(doc))
        return 0
    raise ValueError(f"未知 workspace/pack 子命令: {action}")


def cmd_status(args: argparse.Namespace, *, workflow_status=None) -> int:
    pack = load_pack_from_args(args)
    skills = pack.discover_upstream_skills()
    if args.skill:
        if args.skill not in skills:
            pack.resolve_upstream_skill_dir(args.skill)
        target_names = [args.skill]
    else:
        # 上游技能与已有状态文件的技能（上游暂不可达时仍能看到已推进的技能）
        recorded = sorted(p.stem for p in pack.state_dir.glob("*.json")) if pack.state_dir.is_dir() else []
        target_names = list(dict.fromkeys([*skills.keys(), *recorded]))

    rows = [infer_skill_status(pack, sname) for sname in target_names]
    if workflow_status is not None:
        for sname, row in zip(target_names, rows, strict=True):
            info = workflow_status(skill_layout(pack, sname))
            if info:
                row["workflow"] = info
    if getattr(args, "json", False):
        print(fio.dumps_json({"pack": pack.name, "target_fingerprint": pack.target.fingerprint, "skills": rows}), end="")
    else:
        print(format_pack_status_table(pack, rows))
        for sname, row in zip(target_names, rows, strict=True):
            if info := row.get("workflow"):
                print(f"[WORKFLOW] {sname} phase={info['phase']} task={info['task'] or '-'}")
                for name in ("blocker", "review_path", "next_command"):
                    if info[name]:
                        print(f"  {name}: {info[name]}")
    if pack.unresolved_path_vars:
        print(
            f"[WARN] pack.toml 引用的路径变量未定义: {', '.join(pack.unresolved_path_vars)}；"
            "上游技能无法枚举。请设置同名环境变量，或在 ~/.config/skill-rsi/config.toml 的 [paths] 表中配置。",
            file=sys.stderr,
        )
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
    if action in {"init", "generate"} and (load_skill_state(pack, args.skill).get("dataset_lock") or {}):
        print(
            f"ERROR: {args.skill} 的题集已锁版，是不可变产物，拒绝重新生成；"
            "如需更换留出集请使用 skill-rsi dataset rotate-holdout。",
            file=sys.stderr,
        )
        return 3
    review_state = progress(skill_layout(pack, args.skill))
    if review_state and review_state.get("phase") != "dataset_locked" and action in {"generate", "lock-dataset"}:
        print("ERROR: 该题集已进入人工审阅流程，请用 prepare 修题，或用 dataset lock --review 批准当前审题单。", file=sys.stderr)
        return 3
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
        siblings = [s for s in sorted(pack.discover_upstream_skills().keys()) if s != args.skill]
        plugin_cmd = str(getattr(args, "plugin_cmd", "") or "").strip()
        mode = str(getattr(args, "mode", "scaffold") or "scaffold").strip()
        eff_profile = args.profile or pack.eval_profile

        if plugin_cmd:
            res = ExternalGeneratorPlugin(plugin_cmd).generate(
                pack_name=pack.name,
                skill=args.skill,
                upstream_skill_dir=up_dir,
                datasets_dir=pack.datasets_dir,
                skill_type=args.type,
                profile=eff_profile,
                force=args.force,
                extra={
                    "goal_mode": pack.goal.goal_mode,
                    "min_token_reduction_pct": pack.goal.min_token_reduction_pct,
                    "sibling_skills": siblings,
                },
            )
            validate_generated_dataset(args.skill, res.datasets_dir)
            print(f"[SKILL_GENERATE] strategy={res.strategy_name} datasets={res.datasets_dir} manifest={res.manifest_path}")
        elif mode == "llm":
            reflect_model = str(getattr(args, "reflect_model", "") or "") or pack.meta_llm.reflect_model
            meta_base = os.environ.get(pack.meta_llm.api_base_env, "").strip() or pack.meta_llm.default_api_base
            meta_key = os.environ.get(pack.meta_llm.api_key_env, "").strip() or os.environ.get("OPENAI_API_KEY", "").strip()
            if not meta_key and pack.host.resolved_backend() == "wsl":
                ex = executor_factory(pack.host)
                sync_fn(ex, pack, skill=None, include_holdout=False)
                lay = skill_layout(pack, args.skill)
                r_root = ex.remote_root
                r_ds_root = f"{r_root}/{remote_datasets_root_rel(pack)}"
                cmd_parts = [
                    f"{pack.host.venv_dir}/bin/python",
                    "-m",
                    "skill_rsi.workflow.orchestrator",
                    "--remote-generate",
                    "--pack-name",
                    pack.name,
                    "--skill",
                    args.skill,
                    "--orig-dir",
                    f"{r_root}/{remote_upstream_root_rel(pack)}/{args.skill}",
                    "--datasets-dir",
                    r_ds_root,
                    "--type",
                    args.type,
                    "--profile",
                    eff_profile,
                    "--goal-mode",
                    pack.goal.goal_mode,
                    "--min-token-reduction-pct",
                    str(pack.goal.min_token_reduction_pct),
                    "--sibling-skills",
                    ",".join(siblings),
                    "--reflect-model",
                    reflect_model,
                    "--meta-api-base-env",
                    pack.meta_llm.api_base_env,
                    "--meta-api-key-env",
                    pack.meta_llm.api_key_env,
                    "--meta-default-api-base",
                    pack.meta_llm.default_api_base,
                ]
                if args.force:
                    cmd_parts.append("--force")
                ex.run_bash(f"{meta_secrets_source_cmd(pack)}PYTHONPATH={r_root} {shlex.join(cmd_parts)}")
                local_ds = lay.dataset_dir
                if not ex.pull_dir(f"{r_root}/{lay.remote_dataset_rel()}", local_ds):
                    raise RuntimeError(f"无法从执行环境拉回生成的数据集草案: {r_root}/{lay.remote_dataset_rel()}")
                print(f"[SKILL_GENERATE] strategy=builtin-llm-draft datasets={local_ds} manifest={local_ds / 'manifest.json'}")
            else:
                res = DraftTaskGenerator(
                    reflect_model=reflect_model,
                    base_url=meta_base,
                    api_key=meta_key,
                ).generate(
                    validate=lambda path: validate_generated_dataset(args.skill, path),
                    pack_name=pack.name,
                    skill=args.skill,
                    upstream_skill_dir=up_dir,
                    datasets_dir=pack.datasets_dir,
                    skill_type=args.type,
                    profile=eff_profile,
                    force=args.force,
                    extra={
                        "goal_mode": pack.goal.goal_mode,
                        "min_token_reduction_pct": pack.goal.min_token_reduction_pct,
                        "sibling_skills": siblings,
                    },
                )
                print(f"[SKILL_GENERATE] strategy={res.strategy_name} datasets={res.datasets_dir} manifest={res.manifest_path}")
        else:
            res = ScaffoldTaskGenerator().generate(
                pack_name=pack.name,
                skill=args.skill,
                upstream_skill_dir=up_dir,
                datasets_dir=pack.datasets_dir,
                skill_type=args.type,
                profile=eff_profile,
                force=args.force,
                extra={
                    "goal_mode": pack.goal.goal_mode,
                    "min_token_reduction_pct": pack.goal.min_token_reduction_pct,
                },
            )
            print(f"[SKILL_GENERATE] strategy={res.strategy_name} datasets={res.datasets_dir} manifest={res.manifest_path}")

        if getattr(args, "verify_probes", False):
            rc_p, report_p = _run_probes_via_executor(
                pack=pack,
                skill=args.skill,
                executor_factory=executor_factory,
                sync_fn=sync_fn,
                require_oracle=True,
            )
            rep_doc = load_json(report_p)
            print(
                f"[DRAFT_PROBES] passed={rep_doc.get('passed_tasks')}/{rep_doc.get('total_tasks')} "
                f"failed={rep_doc.get('failed_tasks')} -> {report_p}"
            )
            if rc_p != 0:
                print("[WARN] 部分出题草案未通过容器三探针，请人工审阅并修正后再运行 `dataset lock`。")
        return 0
    if action == "lock-dataset":
        rc = run_preflight_local(pack, args.skill)
        if rc != 0:
            print("ERROR: preflight 未通过，拒绝锁定数据集。", file=sys.stderr)
            return rc

        probes_ok = False
        if getattr(args, "verify_probes", False):
            try:
                rc_p, _ = _run_probes_via_executor(
                    pack=pack,
                    skill=args.skill,
                    executor_factory=executor_factory,
                    sync_fn=sync_fn,
                    smoke=bool(getattr(args, "smoke", False)),
                    require_oracle=bool(getattr(args, "require_oracle", False)),
                )
            except (OSError, ValueError) as exc:
                print(f"ERROR: 无法拉取三探针报告 ({exc})，拒绝锁定数据集。", file=sys.stderr)
                return 1
            if rc_p != 0:
                print("ERROR: 分级三探针验题未通过，拒绝锁定数据集。", file=sys.stderr)
                return rc_p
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
    goal = effective_skill_goal(pack, args.skill)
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
