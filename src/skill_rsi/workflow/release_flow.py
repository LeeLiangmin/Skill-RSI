"""L5 Holdout acceptance, judging, review export, human decision, and read-only delivery commands."""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from skill_rsi import __version__
from skill_rsi.core import io as fio
from skill_rsi.core.errors import ExecutionEnvironmentError
from skill_rsi.core.evidence import compute_dir_tree_sha256, file_fingerprint, fingerprint
from skill_rsi.core.layout import (
    SUMMARY_FILE,
    batch_matrix_dir,
    remote_batch_matrix_rel,
    remote_pack_toml_rel,
    remote_staged_matrix_rel,
    remote_upstream_root_rel,
    skill_layout,
)
from skill_rsi.core.models import PackConfig
from skill_rsi.core.objectives import build_objective
from skill_rsi.evaluation.export_report import export_review_pack
from skill_rsi.evaluation.static_gate import measure_skill_text
from skill_rsi.evaluation.summarize_run import main as summarize_run
from skill_rsi.execution.suite_runner import (
    common_remote_flags,
    job_name,
    meta_secrets_source_cmd,
)
from skill_rsi.runtime.agents import resolve_harbor_agent_invocation
from skill_rsi.runtime.assets import get_configs_dir, get_runners_dir
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.workflow.admin_flow import load_pack_from_args
from skill_rsi.workflow.budget import measured, summary_usage
from skill_rsi.workflow.checkpoints import VerificationCheckpoint, run_task
from skill_rsi.workflow.state import (
    ImmutableArtifactError,
    deliver_release_patch,
    effective_skill_goal,
    load_skill_state,
    record_decision,
    verify_holdout_lock,
)


def _require_holdout_lock(pack: PackConfig, skill: str) -> None:
    lock_ok, lock_msg = verify_holdout_lock(pack, skill)
    if not lock_ok:
        raise RuntimeError(lock_msg)


def _holdout_checkpoint(pack: PackConfig, args: argparse.Namespace, kind: str) -> VerificationCheckpoint:
    skill = args.skill
    _require_holdout_lock(pack, skill)
    layout = skill_layout(pack, skill)
    identity = fingerprint([
        __version__, args.version, args.attempts, args.exec_concurrent, args.trig_concurrent,
        args.skip_trigger_original, args.skip_exec_original,
        load_skill_state(pack, skill).get("dataset_lock"),
        compute_dir_tree_sha256(layout.dataset_dir / "holdout"),
        compute_dir_tree_sha256(pack.resolve_upstream_skill_dir(skill)),
        compute_dir_tree_sha256(pack.resolve_release_dir(skill, args.version)),
        file_fingerprint(pack.pack_toml_path), compute_dir_tree_sha256(get_runners_dir()),
        file_fingerprint(get_configs_dir() / "model-prices.json"),
        asdict(effective_skill_goal(pack, skill)), asdict(pack.target), json.dumps(asdict(pack.host), default=str, sort_keys=True),
        pack.host.resolved_backend(), pack.base_image, pack.base_image_digest,
        pack.container_readonly_root, pack.preserve_readonly_subdirs,
    ])
    return VerificationCheckpoint(layout, identity, kind=kind)


def _step(checkpoint: VerificationCheckpoint, name: str, inputs: Any, operation: Callable[[], Any],
          valid: Callable[[Any], bool]) -> Any:
    return run_task(checkpoint.layout, checkpoint.session, name, inputs, operation,
                    valid=valid, report_progress=False)


def _suite_output(summary: Path, track: str) -> list[str]:
    digests = [file_fingerprint(summary)]
    if track == "execution":
        digests.append(compute_dir_tree_sha256(summary.parent / "artifacts"))
    return digests


def _remote_evidence_command(pack: PackConfig, remote_root: str, paths: list[tuple[str, str]],
                             *, receipt: str = "", save: bool = False) -> str:
    # The same digest implementation validates pulled or pushed evidence on both hosts.
    program = """
import json
import sys
from pathlib import Path
from skill_rsi.core.evidence import compute_dir_tree_sha256, file_fingerprint
from skill_rsi.core.io import write_json
paths, receipt, save = json.loads(sys.argv[1])
actual = [
    file_fingerprint(Path(path)) if kind == 'file' else compute_dir_tree_sha256(Path(path))
    for path, kind in paths
]
if any(not digest for digest, (_, kind) in zip(actual, paths) if kind == 'file'):
    sys.exit(1)
if receipt and save:
    write_json(Path(receipt), actual)
elif receipt and (not Path(receipt).is_file() or json.loads(Path(receipt).read_bytes()) != actual):
    sys.exit(1)
print(json.dumps(actual))
"""
    return f"PYTHONPATH={shlex.quote(remote_root)} " + shlex.join([
        f"{pack.host.venv_dir}/bin/python", "-c", program, json.dumps([paths, receipt, save]),
    ])


def _run_holdout_suite(pack: PackConfig, ex: Any, command: str, relative_job: str, summary: Path,
                       track: str, scope: str) -> list[str]:
    remote_job = f"{ex.remote_root}/{relative_job}"
    remote_summary = f"{remote_job}/{SUMMARY_FILE}"
    remote_paths = [(remote_summary, "file")]
    if track == "execution":
        remote_paths.append((f"{remote_job}/artifacts", "tree"))
    receipt = f"{remote_job}/.skill-rsi-{scope}.json"
    wsl = pack.host.resolved_backend() == "wsl"
    expected = None
    if wsl:
        verify = _remote_evidence_command(pack, ex.remote_root, remote_paths, receipt=receipt)
        status = ex.run_bash(verify, check=False, capture=True)
        if status.returncode == 0:
            expected = json.loads(status.stdout)

    def pull(digests: list[str] | None) -> list[str]:
        ex.pull_file(remote_summary, summary)
        if track == "execution":
            artifacts = summary.parent / "artifacts"
            if not ex.pull_dir(f"{remote_job}/artifacts", artifacts) and wsl and artifacts.exists():
                fio.remove_tree(artifacts)
        actual = _suite_output(summary, track)
        if not actual[0] or (digests is not None and actual != digests):
            raise ExecutionEnvironmentError(f"留出套件证据不完整或传输后指纹不一致: {summary.parent.name}")
        return actual

    if expected is not None:
        return pull(expected)

    def execute() -> list[str]:
        if not wsl:
            ex.run_bash(command)
            return pull(None)
        save = _remote_evidence_command(pack, ex.remote_root, remote_paths, receipt=receipt, save=True)
        ex.run_bash(f"{command}\n{save}")
        status = ex.run_bash(verify, capture=True)
        return pull(json.loads(status.stdout))

    return measured("holdout", summary.parent.name, execute, usage=lambda _: summary_usage(summary))


def cmd_accept(
    args: argparse.Namespace,
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> int:
    pack = load_pack_from_args(args)
    checkpoint = _holdout_checkpoint(pack, args, "accept")
    _accept_steps(args, pack, checkpoint, executor_factory, sync_fn)
    checkpoint.finish()
    return 0


def _accept_steps(args: argparse.Namespace, pack: PackConfig, checkpoint: VerificationCheckpoint,
                  executor_factory: Callable[..., Any], sync_fn: Callable[..., int]) -> list[Any]:
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    rel_dir = pack.resolve_release_dir(args.skill, args.version)
    goal = effective_skill_goal(pack, args.skill)
    base_chars = int(measure_skill_text(orig_dir)["total_chars"])
    cand_chars = int(measure_skill_text(rel_dir)["total_chars"])
    static_reasons = build_objective(goal).check_static(
        cand_chars=cand_chars,
        base_chars=base_chars,
        max_chars_budget=goal.max_chars_budget,
    )
    if static_reasons:
        raise RuntimeError(f"冻结版本静态约束未通过 ({'; '.join(static_reasons)})，拒绝启动留出终验。")

    lay = checkpoint.layout
    tag = args.version
    ex = None

    def executor() -> Any:
        nonlocal ex
        if ex is None:
            ex = executor_factory(pack.host)
            sync_fn(ex, pack, skill=args.skill, include_holdout=True)
        return ex

    inv_exec = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    inv_trig = resolve_harbor_agent_invocation(pack.target, track="trigger", early_stop=True)
    common_flags = common_remote_flags(pack, inv_exec)

    def remote_command(r_root: str, step: str) -> str:
        return shlex.join([
            f"{r_root}/runners/run_holdout_pair.sh",
            "--step", step,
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
            f"{r_root}/{lay.remote_runs_rel}",
        ])

    def preflight() -> bool:
        backend = executor()
        backend.run_bash(remote_command(backend.remote_root, "preflight"))
        return True

    _step(checkpoint, "holdout-preflight", None, preflight, bool)
    evidence = {}
    summaries = {}
    def collect_suite(track: str, arm: str, skip_original: bool) -> None:
        step = f"{track}-{arm}"
        job = job_name("holdout", track, arm, tag)
        summary = lay.summary_file(job)
        summaries[step] = summary

        def collect() -> list[str]:
            if arm == "original" and skip_original:
                if not summary.is_file():
                    backend = executor()
                    remote_job = f"{backend.remote_root}/{lay.remote_runs_rel}/{job}"
                    backend.pull_file(f"{remote_job}/{SUMMARY_FILE}", summary)
                    if track == "execution":
                        backend.pull_dir(f"{remote_job}/artifacts", summary.parent / "artifacts")
                return _suite_output(summary, track)
            backend = executor()
            return _run_holdout_suite(pack, backend, remote_command(backend.remote_root, step),
                                      f"{lay.remote_runs_rel}/{job}", summary, track, checkpoint.session)

        evidence[step] = _step(checkpoint, f"holdout-{step}", None, collect,
                               lambda result: bool(result[0]) and result == _suite_output(summary, track))
        if not evidence[step][0]:
            raise ExecutionEnvironmentError(f"留出套件缺少汇总: {job}")

    for track, skip_original in (("trigger", args.skip_trigger_original), ("execution", args.skip_exec_original)):
        for arm in ("original", "release"):
            collect_suite(track, arm, skip_original)

    gate_file = lay.holdout_gate_file(tag)
    lock = load_skill_state(pack, args.skill).get("dataset_lock") or {}
    protocol = lock.get("gate_protocol", "legacy-v1")

    def gate() -> str:
        rc = summarize_run([
            "--compare", str(summaries["execution-original"]), str(summaries["execution-release"]),
            "--trigger-base", str(summaries["trigger-original"]),
            "--trigger-cand", str(summaries["trigger-release"]),
            "--goal-mode", goal.goal_mode,
            "--min-token-reduction-pct", str(goal.min_token_reduction_pct),
            "--base-chars", str(base_chars), "--cand-chars", str(cand_chars),
            *(["--gate-protocol", protocol] if protocol != "legacy-v1" else []),
            *(["--max-chars-budget", str(goal.max_chars_budget)] if goal.max_chars_budget is not None else []),
            *(["--max-tokens-budget", str(goal.max_tokens_budget)] if goal.max_tokens_budget is not None else []),
            "--out", str(gate_file),
        ])
        if rc or not gate_file.is_file():
            raise ExecutionEnvironmentError(f"留出集门禁汇总失败（退出码 {rc}）。")
        return file_fingerprint(gate_file)

    gate_digest = _step(checkpoint, "holdout-gate", evidence, gate,
                        lambda digest: bool(digest) and digest == file_fingerprint(gate_file))
    print(f"[ACCEPT_DONE] 已生成留出终验汇总与试次产物至 {lay.runs_dir}")
    return [evidence, gate_digest]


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
    if pack.host.resolved_backend() == "wsl":
        inputs = []
        paths = []
        expected = []
        for arm in ("original", "release"):
            job = job_name("holdout", "execution", arm, tag)
            relative = f"{lay.remote_runs_rel}/{job}"
            summary = lay.summary_file(job)
            if not summary.is_file():
                raise ExecutionEnvironmentError(f"留出集评审缺少执行汇总: {summary}")
            artifacts = summary.parent / "artifacts"
            for source, name, kind in ((summary, SUMMARY_FILE, "file"), (artifacts, "artifacts", "tree")):
                target = f"{relative}/{name}"
                paths.append((f"{r_root}/{target}", kind))
                expected.append(file_fingerprint(source) if kind == "file" else compute_dir_tree_sha256(source))
                if kind == "tree":
                    ex.remove_path(target)
                if source.exists():
                    inputs.append((source, target))
        ex.push_trees(inputs)
        status = ex.run_bash(_remote_evidence_command(pack, r_root, paths), capture=True)
        if json.loads(status.stdout) != expected:
            raise ExecutionEnvironmentError("WSL 双盲评审输入与本机留出证据不一致。")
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
    def execute() -> Path:
        ex.run_bash(f"{secrets_src}PYTHONPATH={shlex.quote(r_root)} {shlex.join(cmd_parts)}")
        ex.pull_file(r_out, local_out)
        return local_out

    measured("holdout", "holdout-judge", execute, usage=summary_usage)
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
        judge_json=judge_path if getattr(args, "judge", True) and judge_path.is_file() else None,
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
    pack = load_pack_from_args(args)
    checkpoint = _holdout_checkpoint(pack, args, "ship")
    layout = checkpoint.layout
    version = args.version
    accepted = _accept_steps(args, pack, checkpoint, executor_factory, sync_fn)
    judge_digest = ""
    if args.judge:
        judge_file = layout.holdout_judge_file(version)

        def judge() -> str:
            rc = cmd_judge(args, executor_factory=executor_factory, sync_fn=sync_fn)
            if rc or not judge_file.is_file():
                raise ExecutionEnvironmentError(f"留出集评审失败（退出码 {rc}）。")
            return file_fingerprint(judge_file)

        judge_identity = [accepted, args.judge_model, args.max_attempts, getattr(args, "tasks", ""),
                          asdict(pack.meta_llm)]
        judge_digest = _step(checkpoint, "holdout-judge", judge_identity, judge,
                             lambda digest: bool(digest) and digest == file_fingerprint(judge_file))

    output = layout.export_dir(version)
    report = output / "REPORT.html"

    def export() -> str:
        rc = cmd_export(args)
        if rc or not report.is_file():
            raise ExecutionEnvironmentError(f"留出集审阅包导出失败（退出码 {rc}）。")
        return compute_dir_tree_sha256(output)

    _step(checkpoint, "holdout-export", [accepted, judge_digest, args.change_summary], export,
          lambda digest: report.is_file() and digest == compute_dir_tree_sha256(output))
    checkpoint.finish()
    return 0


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
