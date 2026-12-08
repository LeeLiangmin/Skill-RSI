"""L5 Holdout acceptance, judging, review export, human decision, and read-only delivery commands."""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
from pathlib import Path
from typing import Any, Callable

from skill_rsi.core.objectives import build_objective
from skill_rsi.evaluation.export_report import export_review_pack
from skill_rsi.evaluation.static_gate import measure_skill_text
from skill_rsi.execution.suite_runner import (
    common_remote_flags,
    job_name,
    local_skill_exports_dir,
    local_skill_runs_dir,
    meta_secrets_source_cmd,
    skill_runs_rel,
)
from skill_rsi.runtime.agents import resolve_harbor_agent_invocation
from skill_rsi.runtime.config import resolve_skill_goal
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.workflow.admin_flow import load_pack_from_args
from skill_rsi.workflow.state import deliver_release_patch, record_decision, verify_holdout_lock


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

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    r_jobs = f"{r_root}/{skill_runs_rel(pack, args.skill)}"
    tag = args.version

    inv_exec = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    inv_trig = resolve_harbor_agent_invocation(pack.target, track="trigger", early_stop=True)
    common_flags = common_remote_flags(pack, inv_exec)

    cmd_parts = [
        f"{r_root}/runners/run_holdout_pair.sh",
        "--skill-name",
        args.skill,
        "--upstream-skills-root",
        f"{r_pack}/upstream-skills",
        "--pack-toml",
        f"{r_pack}/pack.toml",
        "--skill-dir",
        f"{r_pack}/releases/{args.skill}/{tag}",
        "--datasets-dir",
        f"{r_pack}/datasets/{args.skill}",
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

    local_runs = local_skill_runs_dir(pack, args.skill)
    for jname in (
        job_name("holdout", "trigger", "original", tag),
        job_name("holdout", "trigger", "release", tag),
        job_name("holdout", "execution", "original", tag),
        job_name("holdout", "execution", "release", tag),
    ):
        ex.pull_file(f"{r_jobs}/{jname}/summary.json", local_runs / jname / "summary.json")
    for exec_jname in (
        job_name("holdout", "execution", "original", tag),
        job_name("holdout", "execution", "release", tag),
    ):
        ex.pull_dir(f"{r_jobs}/{exec_jname}/artifacts", local_runs / exec_jname / "artifacts")
    ex.pull_file(f"{r_jobs}/holdout-gate-{tag}.json", local_runs / f"holdout-gate-{tag}.json")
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
    r_root = ex.remote_root
    r_runs = f"{r_root}/{skill_runs_rel(pack, args.skill)}"
    r_orig = f"{r_runs}/holdout-execution-original-{tag}/summary.json"
    r_rel = f"{r_runs}/holdout-execution-release-{tag}/summary.json"
    r_suite = f"{r_root}/packs/{pack.name}/datasets/{args.skill}/holdout/execution"
    r_out = f"{r_runs}/holdout-judge-{tag}.json"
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
    local_out = local_skill_runs_dir(pack, args.skill) / f"holdout-judge-{tag}.json"
    ex.pull_file(r_out, local_out)
    print(f"[JUDGE_PULLED] 已拉回双盲产物质量评审结果至 {local_out}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    rel_dir = pack.resolve_release_dir(args.skill, args.version)
    tag = args.version
    runs_dir = local_skill_runs_dir(pack, args.skill)
    out_dir = local_skill_exports_dir(pack, args.skill) / tag

    host_lbl = f"WSL 2 ({pack.host.wsl_distro})" if pack.host.resolved_backend() == "wsl" else "Local Linux/macOS Docker"
    inv = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    judge_path = runs_dir / f"holdout-judge-{tag}.json"

    export_review_pack(
        skill=args.skill,
        version=tag,
        original_dir=orig_dir,
        release_dir=rel_dir,
        holdout_exec_orig=runs_dir / job_name("holdout", "execution", "original", tag) / "summary.json",
        holdout_exec_rel=runs_dir / job_name("holdout", "execution", "release", tag) / "summary.json",
        holdout_trig_orig=runs_dir / job_name("holdout", "trigger", "original", tag) / "summary.json",
        holdout_trig_rel=runs_dir / job_name("holdout", "trigger", "release", tag) / "summary.json",
        gate_json=runs_dir / f"holdout-gate-{tag}.json",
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
    exp_dir = local_skill_exports_dir(pack, args.skill) / args.version
    judge_path = local_skill_runs_dir(pack, args.skill) / f"holdout-judge-{args.version}.json"
    regressions: list[str] = []
    if judge_path.is_file():
        regressions = list(json.loads(judge_path.read_text(encoding="utf-8-sig")).get("reproducible_regressions") or [])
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
            f"下一步：可运行 `skill-rsi deliver --workspace {pack.pack_dir} --skill {args.skill} --version {args.version}` 导出只读安全补丁包。"
        )
    return 0


def cmd_deliver(args: argparse.Namespace) -> int:
    pack = load_pack_from_args(args)
    out = deliver_release_patch(
        pack=pack,
        skill=args.skill,
        version=args.version,
        out_dir=Path(args.out_dir) if args.out_dir else None,
    )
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

    overlay_local = pack.runs_dir / "_batch_matrix_staging" / args.tag
    if overlay_local.exists():
        shutil.rmtree(overlay_local)
    overlay_local.mkdir(parents=True, exist_ok=True)

    overlaid: list[str] = []
    if pack.releases_dir.is_dir():
        for sdir in sorted(p for p in pack.releases_dir.iterdir() if p.is_dir()):
            vdir = sdir / args.release_version
            if not vdir.is_dir():
                continue
            shutil.copytree(vdir, overlay_local / sdir.name)
            overlaid.append(sdir.name)

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    ex.push_trees([
        (overlay_local, f"packs/{pack.name}/_staged_matrix/overlay-{args.tag}"),
        (evals_path, f"packs/{pack.name}/_staged_matrix/evals-{args.tag}.json"),
    ])
    shutil.rmtree(pack.runs_dir / "_batch_matrix_staging", ignore_errors=True)

    inv_trig = resolve_harbor_agent_invocation(pack.target, track="trigger", early_stop=True)
    common_flags = common_remote_flags(pack, inv_trig)
    r_jobs = f"{r_pack}/runs/_batch-matrix/{pack.target.fingerprint}"
    r_evals = f"{r_pack}/_staged_matrix/evals-{args.tag}.json"
    r_overlay = f"{r_pack}/_staged_matrix/overlay-{args.tag}"

    job_orig = f"batch-matrix-original-{args.tag}"
    job_rel = f"batch-matrix-releases-{args.tag}"
    local_matrix_root = pack.runs_dir / "_batch-matrix" / pack.target.fingerprint

    print(f"[BATCH-MATRIX] pack={pack.name} target={pack.target.fingerprint} overlaid={overlaid}")
    if not args.skip_original:
        cmd_orig = [
            f"{r_root}/runners/run_trigger_suite.sh",
            "--evals",
            r_evals,
            "--job-name",
            job_orig,
            "--upstream-skills-root",
            f"{r_pack}/upstream-skills",
            "--pack-toml",
            f"{r_pack}/pack.toml",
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
        ex.pull_file(f"{r_jobs}/{job_orig}/summary.json", local_matrix_root / job_orig / "summary.json")

    cmd_rel = [
        f"{r_root}/runners/run_trigger_suite.sh",
        "--evals",
        r_evals,
        "--job-name",
        job_rel,
        "--upstream-skills-root",
        f"{r_pack}/upstream-skills",
        "--pack-toml",
        f"{r_pack}/pack.toml",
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
    ex.pull_file(f"{r_jobs}/{job_rel}/summary.json", local_matrix_root / job_rel / "summary.json")
    return 0
