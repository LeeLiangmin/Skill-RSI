"""L5 Holdout acceptance, judging, review export, human decision, and read-only delivery commands."""

from __future__ import annotations

import argparse
import shlex
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.layout import (
    SUMMARY_FILE,
    batch_matrix_dir,
    remote_batch_matrix_rel,
    remote_pack_toml_rel,
    remote_staged_matrix_rel,
    remote_upstream_root_rel,
    skill_layout,
)
from skill_rsi.core.objectives import build_objective
from skill_rsi.evaluation.export_report import export_review_pack
from skill_rsi.evaluation.static_gate import measure_skill_text
from skill_rsi.execution.suite_runner import (
    common_remote_flags,
    job_name,
    meta_secrets_source_cmd,
)
from skill_rsi.runtime.agents import resolve_harbor_agent_invocation
from skill_rsi.runtime.config import resolve_skill_goal
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.workflow.admin_flow import load_pack_from_args
from skill_rsi.workflow.state import (
    ImmutableArtifactError,
    deliver_release_patch,
    record_decision,
    verify_holdout_lock,
)


def cmd_accept(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> int:
    pack = load_pack_from_args(args)
    lock_ok, lock_msg = verify_holdout_lock(pack, args.skill)
    if not lock_ok:
        raise RuntimeError(lock_msg)

    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    rel_dir = pack.resolve_release_dir(args.skill, args.version)
    goal = resolve_skill_goal(pack, args.skill)
    base_chars = int(measure_skill_text(orig_dir)["total_chars"])
    cand_chars = int(measure_skill_text(rel_dir)["total_chars"])
    static_reasons = build_objective(goal).check_static(
        cand_chars=cand_chars,
        base_chars=base_chars,
        max_chars_budget=goal.max_chars_budget,
    )
    if static_reasons:
        raise RuntimeError(f"冻结版本静态约束未通过 ({'; '.join(static_reasons)})，拒绝启动留出终验。")

    ex = executor_factory(pack.host)
    sync_fn(ex, pack, skill=args.skill, include_holdout=True)

    lay = skill_layout(pack, args.skill)
    r_root = ex.remote_root
    r_jobs = f"{r_root}/{lay.remote_runs_rel}"
    tag = args.version

    inv_exec = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    inv_trig = resolve_harbor_agent_invocation(pack.target, track="trigger", early_stop=True)
    common_flags = common_remote_flags(pack, inv_exec)

    cmd_parts = [
        f"{r_root}/runners/run_holdout_pair.sh",
        "--skill-name",
        args.skill,
        "--upstream-skills-root",
        f"{r_root}/{remote_upstream_root_rel(pack)}",
        "--pack-toml",
        f"{r_root}/{remote_pack_toml_rel(pack)}",
        "--skill-dir",
        f"{r_root}/{lay.remote_release_rel(tag)}",
        "--datasets-dir",
        f"{r_root}/{lay.remote_dataset_rel()}",
        "--exec-agent-spec",
        inv_exec["agent_spec"],
        "--trig-agent-spec",
        inv_trig["agent_spec"],
        "--tag",
        tag,
        "--attempts",
        str(args.attempts),
        "--exec-concurrent",
        str(args.exec_concurrent),
        "--trig-concurrent",
        str(args.trig_concurrent),
        "--cand-chars",
        str(cand_chars),
        "--base-chars",
        str(base_chars),
        "--goal-mode",
        goal.goal_mode,
        "--min-token-reduction-pct",
        str(goal.min_token_reduction_pct),
        *(["--max-chars-budget", str(goal.max_chars_budget)] if goal.max_chars_budget is not None else []),
        *(["--max-tokens-budget", str(goal.max_tokens_budget)] if goal.max_tokens_budget is not None else []),
        *common_flags,
        "--jobs-dir",
        r_jobs,
    ]
    if args.skip_trigger_original:
        cmd_parts.append("--skip-trigger-original")
    if args.skip_exec_original:
        cmd_parts.append("--skip-exec-original")

    ex.run_bash(shlex.join(cmd_parts))

    local_runs = lay.runs_dir
    for jname in (
        job_name("holdout", "trigger", "original", tag),
        job_name("holdout", "trigger", "release", tag),
        job_name("holdout", "execution", "original", tag),
        job_name("holdout", "execution", "release", tag),
    ):
        ex.pull_file(f"{r_jobs}/{jname}/{SUMMARY_FILE}", lay.summary_file(jname))
    for exec_jname in (
        job_name("holdout", "execution", "original", tag),
        job_name("holdout", "execution", "release", tag),
    ):
        ex.pull_dir(f"{r_jobs}/{exec_jname}/artifacts", lay.job_dir(exec_jname) / "artifacts")
    gate_local = lay.holdout_gate_file(tag)
    ex.pull_file(f"{r_jobs}/{gate_local.name}", gate_local)
    print(f"[ACCEPT_DONE] 已拉回全部留出终验汇总与试次产物至 {local_runs}")
    return 0


def cmd_judge(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> int:
    pack = load_pack_from_args(args)
    ex = executor_factory(pack.host)
    sync_fn(ex, pack, skill=args.skill, include_holdout=True)

    tag = args.version
    lay = skill_layout(pack, args.skill)
    local_out = lay.holdout_judge_file(tag)
    r_root = ex.remote_root
    r_runs = f"{r_root}/{lay.remote_runs_rel}"
    r_orig = f"{r_runs}/{job_name('holdout', 'execution', 'original', tag)}/{SUMMARY_FILE}"
    r_rel = f"{r_runs}/{job_name('holdout', 'execution', 'release', tag)}/{SUMMARY_FILE}"
    r_suite = f"{r_root}/{lay.remote_dataset_rel('holdout')}/execution"
    r_out = f"{r_runs}/{local_out.name}"
    jmodel = args.judge_model or pack.meta_llm.judge_model

    secrets_src = meta_secrets_source_cmd(pack)
    cmd_parts = [
        f"{pack.host.venv_dir}/bin/python",
        "-m",
        "skill_rsi.evaluation.judge",
        "--holdout-exec-orig",
        r_orig,
        "--holdout-exec-rel",
        r_rel,
        "--suite-dir",
        r_suite,
        "--model",
        jmodel,
        "--max-attempts",
        str(args.max_attempts),
        "--price-file",
        f"{r_root}/configs/model-prices.json",
        "--api-base-env",
        pack.meta_llm.api_base_env,
        "--api-key-env",
        pack.meta_llm.api_key_env,
        "--default-api-base",
        pack.meta_llm.default_api_base,
        "--out",
        r_out,
    ]
    if getattr(args, "tasks", ""):
        cmd_parts.extend(["--tasks", args.tasks])
    ex.run_bash(f"{secrets_src}PYTHONPATH={r_root} {shlex.join(cmd_parts)}")
    ex.pull_file(r_out, local_out)
    print(f"[JUDGE_PULLED] 已拉回双盲产物质量评审结果至 {local_out}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    rel_dir = pack.resolve_release_dir(args.skill, args.version)
    tag = args.version
    lay = skill_layout(pack, args.skill)
    out_dir = lay.export_dir(tag)

    host_lbl = f"WSL 2 ({pack.host.wsl_distro})" if pack.host.resolved_backend() == "wsl" else "Local Linux/macOS Docker"
    inv = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    judge_path = lay.holdout_judge_file(tag)

    export_review_pack(
        skill=args.skill,
        version=tag,
        original_dir=orig_dir,
        release_dir=rel_dir,
        holdout_exec_orig=lay.summary_file(job_name("holdout", "execution", "original", tag)),
        holdout_exec_rel=lay.summary_file(job_name("holdout", "execution", "release", tag)),
        holdout_trig_orig=lay.summary_file(job_name("holdout", "trigger", "original", tag)),
        holdout_trig_rel=lay.summary_file(job_name("holdout", "trigger", "release", tag)),
        gate_json=lay.holdout_gate_file(tag),
        change_summary=args.change_summary,
        out_dir=out_dir,
        judge_json=judge_path if judge_path.is_file() else None,
        pack_name=pack.name,
        upstream_commit=pack.upstream_commit,
        host_label=host_lbl,
        workspace_dir=pack.pack_dir,
        agent_label=f"{pack.target.preset} ({inv['agent_spec']})",
        model_label=pack.target.model,
        fingerprint=pack.target.fingerprint,
        price_label="configs/model-prices.json",
        image=pack.base_image,
        image_digest=pack.base_image_digest,
    )
    return 0


def cmd_ship(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> int:
    rc = cmd_accept(args, executor_factory=executor_factory, sync_fn=sync_fn)
    if rc != 0:
        return rc
    if args.judge:
        rc = cmd_judge(args, executor_factory=executor_factory, sync_fn=sync_fn)
        if rc != 0:
            return rc
    return cmd_export(args)


def cmd_decide(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    lay = skill_layout(pack, args.skill)
    exp_dir = lay.export_dir(args.version)
    judge_path = lay.holdout_judge_file(args.version)
    regressions: list[str] = []
    if judge_path.is_file():
        regressions = list(fio.read_record(judge_path, "judge").get("reproducible_regressions") or [])
    try:
        entry = record_decision(
            pack=pack,
            skill=args.skill,
            version=args.version,
            verdict=args.verdict,
            note=args.note,
            exports_dir=exp_dir if exp_dir.is_dir() else None,
            reproducible_regressions=regressions,
            ack_regressions=getattr(args, "ack_regressions", False),
        )
    except ValueError as exc:
        print(f"[ERROR] {exc}")
        return 2
    print(f"[DECIDE] skill={args.skill} version={args.version} verdict={entry['verdict']} note={args.note or '-'}")
    if args.verdict == "reject":
        print(
            f"提示：如已审阅留出集详情并拟继续改写，请先运行 `skill-rsi dataset rotate-holdout --workspace {pack.pack_dir} --skill {args.skill}`。"
        )
    elif args.verdict == "adopt":
        print(
            f"下一步：可运行 `skill-rsi release deliver --workspace {pack.pack_dir} --skill {args.skill} --version {args.version}` 导出只读安全补丁包。"
        )
    return 0


def cmd_deliver(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    try:
        out = deliver_release_patch(
            pack=pack,
            skill=args.skill,
            version=args.version,
            out_dir=Path(args.out_dir) if args.out_dir else None,
        )
    except (PermissionError, ImmutableArtifactError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    print(f"[DELIVERED] 已导出只读安全交付包与补丁至: {out}")
    return 0


def cmd_batch_matrix(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> int:
    pack = load_pack_from_args(args)
    evals_path = Path(args.evals).resolve()
    if not evals_path.is_file():
        raise FileNotFoundError(f"未找到全局路由矩阵 evals.json: {evals_path}")

    ex = executor_factory(pack.host)
    sync_fn(ex, pack, include_all_releases=True, include_holdout=False)

    matrix_dir = batch_matrix_dir(pack, args.tag)
    overlay_local = matrix_dir / "staging"
    fio.remove_tree(overlay_local)
    overlay_local.mkdir(parents=True, exist_ok=True)

    overlaid: list[str] = []
    if pack.releases_dir.is_dir():
        for sdir in sorted(p for p in pack.releases_dir.iterdir() if p.is_dir()):
            vdir = sdir / args.release_version
            if not vdir.is_dir():
                continue
            fio.copy_tree(vdir, overlay_local / sdir.name)
            overlaid.append(sdir.name)

    r_root = ex.remote_root
    staged_rel = remote_staged_matrix_rel(pack, args.tag)
    ex.push_trees([
        (overlay_local, f"{staged_rel}/overlay"),
        (evals_path, f"{staged_rel}/evals.json"),
    ])
    fio.remove_tree(overlay_local, ignore_errors=True)

    inv_trig = resolve_harbor_agent_invocation(pack.target, track="trigger", early_stop=True)
    common_flags = common_remote_flags(pack, inv_trig)
    r_jobs = f"{r_root}/{remote_batch_matrix_rel(pack, args.tag)}"
    r_evals = f"{r_root}/{staged_rel}/evals.json"
    r_overlay = f"{r_root}/{staged_rel}/overlay"

    job_orig = "original"
    job_rel = "releases"

    print(f"[BATCH-MATRIX] pack={pack.name} target={pack.target.fingerprint} overlaid={overlaid}")
    if not args.skip_original:
        cmd_orig = [
            f"{r_root}/runners/run_trigger_suite.sh",
            "--evals",
            r_evals,
            "--job-name",
            job_orig,
            "--upstream-skills-root",
            f"{r_root}/{remote_upstream_root_rel(pack)}",
            "--pack-toml",
            f"{r_root}/{remote_pack_toml_rel(pack)}",
            "--agent-spec",
            inv_trig["agent_spec"],
            "--attempts",
            str(args.attempts),
            "--concurrent",
            "8",
            *common_flags,
            "--jobs-dir",
            r_jobs,
        ]
        ex.run_bash(shlex.join(cmd_orig))
        ex.pull_file(f"{r_jobs}/{job_orig}/{SUMMARY_FILE}", matrix_dir / job_orig / SUMMARY_FILE)

    cmd_rel = [
        f"{r_root}/runners/run_trigger_suite.sh",
        "--evals",
        r_evals,
        "--job-name",
        job_rel,
        "--upstream-skills-root",
        f"{r_root}/{remote_upstream_root_rel(pack)}",
        "--pack-toml",
        f"{r_root}/{remote_pack_toml_rel(pack)}",
        "--extra-skills-dir",
        r_overlay,
        "--agent-spec",
        inv_trig["agent_spec"],
        "--attempts",
        str(args.attempts),
        "--concurrent",
        "8",
        *common_flags,
        "--jobs-dir",
        r_jobs,
    ]
    ex.run_bash(shlex.join(cmd_rel))
    ex.pull_file(f"{r_jobs}/{job_rel}/{SUMMARY_FILE}", matrix_dir / job_rel / SUMMARY_FILE)
    return 0
