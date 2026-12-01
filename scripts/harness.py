#!/usr/bin/env python3
"""Unified CLI for the generic Skill Pruning & Evaluation Harness.

Supports dual-mode execution backends (`local` Linux/macOS & `wsl` Windows),
configurable Agent + Model targets, layered Docker image building, and
isolated Skill Pack workspaces (`packs/<pack>/pack.toml`).
"""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from harness_core.agents import BUILTIN_AGENT_PRESETS, resolve_harbor_agent_invocation  # noqa: E402
from harness_core.config import PackConfig, load_host_config, load_pack_config  # noqa: E402
from harness_core.env_manager import build_layered_images, run_env_doctor, run_env_setup  # noqa: E402
from harness_core.executor import make_executor, sync_pack_workspace  # noqa: E402
from harness_core.pack_scaffold import init_pack_workspace  # noqa: E402


DEFAULT_FINGERPRINT = "opencode__deepseek-compat-deepseek-flash"


def _load_pack_from_args(args: argparse.Namespace) -> PackConfig:
    host_cfg = load_host_config(Path(args.host_config) if getattr(args, "host_config", "") else None)
    return load_pack_config(
        pack_arg=getattr(args, "pack", "rustbot"),
        host_cfg=host_cfg,
        override_agent=getattr(args, "agent", ""),
        override_model=getattr(args, "model", ""),
        override_api_base=getattr(args, "api_base", ""),
        override_secrets_file=getattr(args, "secrets_file", ""),
    )


def _skill_runs_rel(pack: PackConfig, skill: str) -> str:
    """Isolate runs by `<agent>__<model>` when non-default target is selected, while preserving default layout."""
    fp = pack.target.fingerprint
    if fp == DEFAULT_FINGERPRINT:
        return f"packs/{pack.name}/runs/{skill}"
    return f"packs/{pack.name}/runs/{fp}/{skill}"


def _local_skill_runs_dir(pack: PackConfig, skill: str) -> Path:
    fp = pack.target.fingerprint
    if fp == DEFAULT_FINGERPRINT:
        return pack.runs_dir / skill
    return pack.runs_dir / fp / skill


def _resolve_existing_local_runs_dir(pack: PackConfig, skill: str) -> Path:
    scoped = _local_skill_runs_dir(pack, skill)
    if scoped.is_dir():
        return scoped
    legacy = pack.runs_dir / skill
    return legacy


def _common_remote_flags(pack: PackConfig, inv: dict) -> list[str]:
    hc = pack.host
    preserve_csv = ",".join(pack.preserve_readonly_subdirs)
    flags = [
        "--base-image",
        pack.base_image,
        "--container-ro-root",
        pack.container_readonly_root,
        "--preserve-ro-subdirs",
        preserve_csv,
        "--model",
        inv["model"],
        "--api-base-env",
        inv["api_base_env"],
        "--api-key-env",
        inv["api_key_env"],
        "--default-api-base",
        pack.target.default_api_base,
        "--secrets-file",
        hc.secrets_env_file,
        "--venv-dir",
        hc.venv_dir,
        "--price-file",
        f"{hc.remote_root}/configs/model-prices.json",
        "--container-uid",
        str(hc.container_uid),
    ]
    for ak in inv["ak_flags"]:
        flags.extend(["--ak", ak])
    return flags


def cmd_env(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    if args.env_action == "doctor":
        return run_env_doctor(pack)
    if args.env_action == "setup":
        return run_env_setup(pack, harbor_version=args.harbor_version, pypi_index=args.pypi_index)
    raise ValueError(f"未知 env 子命令: {args.env_action}")


def cmd_image(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    if args.image_action == "build":
        return build_layered_images(pack, build_base_agent=args.base_agent, no_cache=args.no_cache)
    raise ValueError(f"未知 image 子命令: {args.image_action}")


def cmd_pack(args: argparse.Namespace) -> int:
    if args.pack_action == "init":
        init_pack_workspace(
            name=args.name,
            upstream_roots=args.upstream_root,
            base_image=args.base_image,
            agent=args.agent or "opencode",
            model=args.model or "deepseek-compat/deepseek-flash",
            description=args.description,
            out_dir=Path(args.out_dir) if args.out_dir else None,
        )
        return 0
    if args.pack_action == "list":
        pack = _load_pack_from_args(args)
        skills = pack.discover_upstream_skills()
        print(f"=== Skill Pack: {pack.name} ({len(skills)} skills, target={pack.target.fingerprint}) ===")
        for sname, spath in skills.items():
            has_ds = "dev+holdout" if (pack.datasets_dir / sname / "holdout").is_dir() else ("dev" if (pack.datasets_dir / sname / "dev").is_dir() else "-")
            has_rel = ",".join(sorted(p.name for p in (pack.releases_dir / sname).iterdir() if p.is_dir())) if (pack.releases_dir / sname).is_dir() else "-"
            print(f"  {sname:26s} datasets={has_ds:12s} releases={has_rel:8s} src={spath}")
        return 0
    raise ValueError(f"未知 pack 子命令: {args.pack_action}")


def cmd_static_gate(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    cand_dir = pack.resolve_candidate_dir(args.skill, args.candidate)
    manifest_p = pack.datasets_dir / args.skill / "manifest.json"
    anchor_args: list[str] = []
    if manifest_p.is_file():
        for a in json.loads(manifest_p.read_text(encoding="utf-8")).get("required_anchors") or []:
            anchor_args.extend(["--anchor", str(a)])
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "check_static_gate.py"), str(cand_dir), "--baseline", str(orig_dir), *anchor_args]
    return subprocess.call(cmd)


def cmd_preflight(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    ds_dir = pack.datasets_dir / args.skill
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "preflight_skill.py"), "--skill", args.skill]
    if ds_dir.is_dir() and any(p.name != ".gitkeep" for p in ds_dir.iterdir()):
        cmd.extend(["--datasets-dir", str(ds_dir)])
    if args.candidate:
        cpath = pack.resolve_candidate_dir(args.skill, args.candidate)
        cmd.extend(["--candidate", str(cpath), "--baseline", str(orig_dir)])
    return subprocess.call(cmd)


def cmd_sync(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, skill=args.skill or None, include_all_releases=args.all_releases)
    return 0


def cmd_freeze(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    cand_dir = pack.resolve_candidate_dir(args.skill, args.candidate)
    manifest_p = pack.datasets_dir / args.skill / "manifest.json"
    anchor_args: list[str] = []
    if manifest_p.is_file():
        for a in json.loads(manifest_p.read_text(encoding="utf-8")).get("required_anchors") or []:
            anchor_args.extend(["--anchor", str(a)])
    rc = subprocess.call(
        [sys.executable, str(REPO_ROOT / "scripts" / "check_static_gate.py"), str(cand_dir), "--baseline", str(orig_dir), *anchor_args]
    )
    if rc != 0:
        print("ERROR: 静态门未通过，禁止冻结。", file=sys.stderr)
        return rc
    if (cand_dir / "scripts").exists():
        print("ERROR: 候选目录包含 scripts/，禁止冻结。", file=sys.stderr)
        return 1

    dst = pack.releases_dir / args.skill / args.version
    if dst.exists():
        if not args.force:
            print(f"ERROR: 冻结目录已存在 ({dst})，如需覆盖请显式传 --force。", file=sys.stderr)
            return 1
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(cand_dir, dst)
    changelog_in_rel = dst / "CHANGELOG.md"
    if changelog_in_rel.is_file() and not (orig_dir / "CHANGELOG.md").is_file():
        changelog_in_rel.unlink()
    print(f"[FREEZE] pack={pack.name} 已锁定冻结版本: {dst}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    pack.resolve_upstream_skill_dir(args.skill)
    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, skill=args.skill)

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    r_up_root = f"{r_pack}/upstream-skills"

    arm_flags: list[str] = []
    arm_tag = args.arm
    if args.arm == "no-skill":
        if args.track == "trigger":
            raise ValueError("trigger 评测不支持 --arm no-skill")
        arm_flags = ["--no-skill"]
    elif args.arm == "candidate":
        if not args.candidate:
            raise ValueError("--arm candidate 必须指定 --candidate")
        cand_dir = pack.resolve_candidate_dir(args.skill, args.candidate)
        arm_tag = cand_dir.name
        arm_flags = ["--skill-dir", f"{r_pack}/candidates/{args.skill}/{cand_dir.name}"]
    elif args.arm == "release":
        ver = args.version or "v1"
        pack.resolve_release_dir(args.skill, ver)
        arm_tag = f"release-{ver}"
        arm_flags = ["--skill-dir", f"{r_pack}/releases/{args.skill}/{ver}"]

    job_name = args.job_name or f"{args.split}-{args.track}-{arm_tag}-{args.tag}"
    r_jobs_dir = f"{r_root}/{_skill_runs_rel(pack, args.skill)}"

    inv = resolve_harbor_agent_invocation(
        pack.target,
        track=args.track,
        early_stop=not args.no_early_stop,
    )
    common_flags = _common_remote_flags(pack, inv)

    if args.track == "trigger":
        conc = args.concurrent or 8
        cmd_parts = [
            f"{r_root}/scripts/run_trigger_suite.sh",
            "--evals",
            f"{r_pack}/datasets/{args.skill}/{args.split}/trigger/evals.json",
            "--job-name",
            job_name,
            "--upstream-skills-root",
            r_up_root,
            "--agent-spec",
            inv["agent_spec"],
            "--attempts",
            str(args.attempts),
            "--concurrent",
            str(conc),
            "--max-steps",
            str(args.max_steps),
            *arm_flags,
            *common_flags,
            "--jobs-dir",
            r_jobs_dir,
        ]
    else:
        conc = args.concurrent or 4
        inc_parts: list[str] = []
        for t in (args.include_task or []):
            inc_parts.extend(["--include-task", t])
        cmd_parts = [
            f"{r_root}/scripts/run_execution_suite.sh",
            "--suite",
            f"{r_pack}/datasets/{args.skill}/{args.split}/execution",
            "--job-name",
            job_name,
            "--skill-name",
            args.skill,
            "--upstream-skill-dir",
            f"{r_up_root}/{args.skill}",
            "--agent-spec",
            inv["agent_spec"],
            "--attempts",
            str(args.attempts),
            "--concurrent",
            str(conc),
            *arm_flags,
            *inc_parts,
            *common_flags,
            "--jobs-dir",
            r_jobs_dir,
        ]

    ex.run_bash(shlex.join(cmd_parts))
    local_job_dir = _local_skill_runs_dir(pack, args.skill) / job_name
    local_summary = local_job_dir / "summary.json"
    ex.pull_file(f"{r_jobs_dir}/{job_name}/summary.json", local_summary)
    if args.track == "execution":
        pulled_art = ex.pull_dir(f"{r_jobs_dir}/{job_name}/artifacts", local_job_dir / "artifacts")
        if pulled_art:
            print(f"[PULLED] {local_job_dir / 'artifacts'}")
    print(f"[PULLED] {local_summary}")
    return 0


def cmd_evolve(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    pack.resolve_upstream_skill_dir(args.skill)
    seed_cand_name = ""
    if args.seed_candidate:
        seed_cand_local = pack.resolve_candidate_dir(args.skill, args.seed_candidate)
        seed_cand_name = seed_cand_local.name
        if seed_cand_name == args.run_id:
            raise ValueError(f"--run-id ({args.run_id}) 不能与输入种子候选名 ({seed_cand_name}) 相同")

    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, skill=args.skill)

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    r_runs_base = f"{r_root}/{_skill_runs_rel(pack, args.skill)}"
    r_work = f"{r_runs_base}/{args.run_id}"
    r_out_cand = f"{r_pack}/candidates/{args.skill}/{args.run_id}"

    inv = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    reflect_model = args.reflect_model or pack.target.reflect_model

    cmd_parts = [
        f"{pack.host.venv_dir}/bin/python",
        f"{r_root}/scripts/evolve_gepa.py",
        "--skill",
        args.skill,
        "--orig-dir",
        f"{r_pack}/upstream-skills/{args.skill}",
        "--dev-exec-suite",
        f"{r_pack}/datasets/{args.skill}/dev/execution",
        "--manifest",
        f"{r_pack}/datasets/{args.skill}/manifest.json",
        "--work-dir",
        r_work,
        "--out-cand-dir",
        r_out_cand,
        "--run-id",
        args.run_id,
        "--reflect-model",
        reflect_model,
        "--max-rounds",
        str(args.max_rounds),
        "--minibatch-size",
        str(args.minibatch_size),
        "--concurrent",
        str(args.concurrent),
        "--base-image",
        pack.base_image,
        "--container-ro-root",
        pack.container_readonly_root,
        "--preserve-ro-subdirs",
        ",".join(pack.preserve_readonly_subdirs),
        "--agent-spec",
        inv["agent_spec"],
        "--eval-model",
        inv["model"],
        "--api-base-env",
        inv["api_base_env"],
        "--api-key-env",
        inv["api_key_env"],
        "--default-api-base",
        pack.target.default_api_base,
        "--secrets-file",
        pack.host.secrets_env_file,
        "--venv-dir",
        pack.host.venv_dir,
        "--price-file",
        f"{r_root}/configs/model-prices.json",
        "--container-uid",
        str(pack.host.container_uid),
    ]
    for ak in inv["ak_flags"]:
        cmd_parts.extend(["--ak", ak])
    if seed_cand_name:
        cmd_parts.extend(["--seed-cand-dir", f"{r_pack}/candidates/{args.skill}/{seed_cand_name}"])
    if args.reuse_seed_job:
        cmd_parts.extend(["--seed-summary", f"{r_runs_base}/{args.reuse_seed_job}/summary.json"])

    secrets_src = (
        f"if [ -f {pack.host.secrets_env_file!r} ]; then set -a && . {pack.host.secrets_env_file!r} && set +a; fi\n"
        if pack.host.secrets_env_file
        else ""
    )
    ex.run_bash(f"{secrets_src}PYTHONPATH={r_root}/scripts {shlex.join(cmd_parts)}")

    local_cand = pack.candidates_dir / args.skill / args.run_id
    local_work = _local_skill_runs_dir(pack, args.skill) / args.run_id
    ex.pull_dir(r_out_cand, local_cand)
    ex.pull_file(f"{r_work}/evolution_trace.json", local_work / "evolution_trace.json")
    ex.pull_file(f"{r_work}/winner.SKILL.md.diff", local_work / "winner.SKILL.md.diff")
    print(f"[EVOLVE_PULLED] 已拉回 GEPA 胜出候选至 {local_cand}，演化记录至 {local_work}")
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    from check_static_gate import measure_skill_text

    pack = _load_pack_from_args(args)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    rel_dir = pack.resolve_release_dir(args.skill, args.version)
    base_chars = int(measure_skill_text(orig_dir)["total_chars"])
    cand_chars = int(measure_skill_text(rel_dir)["total_chars"])
    if cand_chars > base_chars:
        raise RuntimeError(f"冻结版本字符数 ({cand_chars}) 超过原版 ({base_chars})，拒绝启动留出终验。")

    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, skill=args.skill)

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    r_jobs = f"{r_root}/{_skill_runs_rel(pack, args.skill)}"
    tag = args.version

    inv_exec = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    inv_trig = resolve_harbor_agent_invocation(pack.target, track="trigger", early_stop=True)
    common_flags = _common_remote_flags(pack, inv_exec)

    cmd_parts = [
        f"{r_root}/scripts/run_holdout_pair.sh",
        "--skill-name",
        args.skill,
        "--upstream-skills-root",
        f"{r_pack}/upstream-skills",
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
        *common_flags,
        "--jobs-dir",
        r_jobs,
    ]
    if args.skip_trigger_original:
        cmd_parts.append("--skip-trigger-original")
    if args.skip_exec_original:
        cmd_parts.append("--skip-exec-original")

    ex.run_bash(shlex.join(cmd_parts))

    local_runs = _local_skill_runs_dir(pack, args.skill)
    for jname in (
        f"holdout-trigger-original-{tag}",
        f"holdout-trigger-release-{tag}",
        f"holdout-execution-original-{tag}",
        f"holdout-execution-release-{tag}",
    ):
        ex.pull_file(f"{r_jobs}/{jname}/summary.json", local_runs / jname / "summary.json")
    for exec_jname in (
        f"holdout-execution-original-{tag}",
        f"holdout-execution-release-{tag}",
    ):
        ex.pull_dir(f"{r_jobs}/{exec_jname}/artifacts", local_runs / exec_jname / "artifacts")
    ex.pull_file(f"{r_jobs}/holdout-gate-{tag}.json", local_runs / f"holdout-gate-{tag}.json")
    print(f"[ACCEPT_DONE] 已拉回全部留出终验汇总与试次产物至 {local_runs}")
    return 0


def cmd_judge(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, skill=args.skill)

    tag = args.version
    r_root = ex.remote_root
    r_runs = f"{r_root}/{_skill_runs_rel(pack, args.skill)}"
    r_orig = f"{r_runs}/holdout-execution-original-{tag}/summary.json"
    r_rel = f"{r_runs}/holdout-execution-release-{tag}/summary.json"
    r_suite = f"{r_root}/packs/{pack.name}/datasets/{args.skill}/holdout/execution"
    r_out = f"{r_runs}/holdout-judge-{tag}.json"
    jmodel = args.judge_model or pack.target.judge_model

    secrets_src = (
        f"if [ -f {pack.host.secrets_env_file!r} ]; then set -a && . {pack.host.secrets_env_file!r} && set +a; fi\n"
        if pack.host.secrets_env_file
        else ""
    )
    cmd_parts = [
        f"{pack.host.venv_dir}/bin/python",
        f"{r_root}/scripts/judge_artifacts.py",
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
        "--out",
        r_out,
    ]
    ex.run_bash(f"{secrets_src}{shlex.join(cmd_parts)}")
    local_out = _local_skill_runs_dir(pack, args.skill) / f"holdout-judge-{tag}.json"
    ex.pull_file(r_out, local_out)
    print(f"[JUDGE_PULLED] 已拉回双盲产物质量评审结果至 {local_out}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    rel_dir = pack.resolve_release_dir(args.skill, args.version)
    tag = args.version
    runs_dir = _resolve_existing_local_runs_dir(pack, args.skill)

    fp = pack.target.fingerprint
    out_dir = (
        pack.exports_dir / args.skill / tag
        if fp == DEFAULT_FINGERPRINT
        else pack.exports_dir / fp / args.skill / tag
    )
    host_lbl = f"WSL 2 ({pack.host.wsl_distro})" if pack.host.resolved_backend() == "wsl" else "Local Linux/macOS Docker"
    inv = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)

    cmd = [
        sys.executable,
        str(REPO_ROOT / "scripts" / "export_review_pack.py"),
        "--pack-name",
        pack.name,
        "--upstream-commit",
        pack.upstream_commit,
        "--host-label",
        host_lbl,
        "--agent-label",
        f"{pack.target.preset} ({inv['agent_spec']})",
        "--model-label",
        pack.target.model,
        "--fingerprint",
        fp,
        "--price-label",
        "configs/model-prices.json",
        "--image",
        pack.base_image,
        "--image-digest",
        pack.base_image_digest,
        "--skill",
        args.skill,
        "--version",
        tag,
        "--original-dir",
        str(orig_dir),
        "--release-dir",
        str(rel_dir),
        "--holdout-exec-orig",
        str(runs_dir / f"holdout-execution-original-{tag}" / "summary.json"),
        "--holdout-exec-rel",
        str(runs_dir / f"holdout-execution-release-{tag}" / "summary.json"),
        "--holdout-trig-orig",
        str(runs_dir / f"holdout-trigger-original-{tag}" / "summary.json"),
        "--holdout-trig-rel",
        str(runs_dir / f"holdout-trigger-release-{tag}" / "summary.json"),
        "--gate-json",
        str(runs_dir / f"holdout-gate-{tag}.json"),
        "--change-summary",
        args.change_summary,
        "--out-dir",
        str(out_dir),
    ]
    judge_path = runs_dir / f"holdout-judge-{tag}.json"
    if judge_path.is_file():
        cmd.extend(["--judge-json", str(judge_path)])
    return subprocess.call(cmd)


def cmd_batch_matrix(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    evals_path = Path(args.evals).resolve()
    if not evals_path.is_file():
        raise FileNotFoundError(f"未找到全局路由矩阵 evals.json: {evals_path}")

    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, include_all_releases=True)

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
    common_flags = _common_remote_flags(pack, inv_trig)
    r_jobs = f"{r_pack}/runs/_batch-matrix/{pack.target.fingerprint}"
    r_evals = f"{r_pack}/_staged_matrix/evals-{args.tag}.json"
    r_overlay = f"{r_pack}/_staged_matrix/overlay-{args.tag}"

    job_orig = f"batch-matrix-original-{args.tag}"
    job_rel = f"batch-matrix-releases-{args.tag}"
    local_matrix_root = pack.runs_dir / "_batch-matrix" / pack.target.fingerprint

    print(f"[BATCH-MATRIX] pack={pack.name} target={pack.target.fingerprint} overlaid={overlaid}")
    if not args.skip_original:
        cmd_orig = [
            f"{r_root}/scripts/run_trigger_suite.sh",
            "--evals",
            r_evals,
            "--job-name",
            job_orig,
            "--upstream-skills-root",
            f"{r_pack}/upstream-skills",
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
        f"{r_root}/scripts/run_trigger_suite.sh",
        "--evals",
        r_evals,
        "--job-name",
        job_rel,
        "--upstream-skills-root",
        f"{r_pack}/upstream-skills",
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


def _add_global_target_flags(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("--pack", default="rustbot", help="技能包名称或 pack.toml 路径（默认 rustbot）")
    sp.add_argument("--host-config", default="", help="可选：宿主机 harness.toml 路径")
    sp.add_argument(
        "--agent",
        default="",
        help=f"覆盖被测 Agent 预设（内置：{', '.join(BUILTIN_AGENT_PRESETS)}，或传 custom）",
    )
    sp.add_argument("--model", default="", help="覆盖被测大模型（如 deepseek-compat/deepseek-flash、anthropic/claude-sonnet-4-5）")
    sp.add_argument("--api-base", default="", help="覆盖模型网关 Base URL")
    sp.add_argument("--secrets-file", default="", help="覆盖运行环境内的密钥文件路径")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="skill-prune-harness 通用技能精简与自动评测 CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    # env doctor / env setup
    sp_env = sub.add_parser("env", help="执行环境检查与一键初始化（支持 WSL2 与本地 Linux/macOS）")
    env_sub = sp_env.add_subparsers(dest="env_action", required=True)
    sp_doc = env_sub.add_parser("doctor", help="检查 Docker、Harbor venv、uid=1000 用户、密钥与基础镜像就绪状态")
    _add_global_target_flags(sp_doc)
    sp_env.set_defaults(func=cmd_env)

    sp_set = env_sub.add_parser("setup", help="在 WSL2 或本地 Linux 中自动创建运行目录、uid=1000 用户并安装 Harbor")
    _add_global_target_flags(sp_set)
    sp_set.add_argument("--harbor-version", default="0.25.0")
    sp_set.add_argument("--pypi-index", default="", help="可选 PyPI 镜像源（如 https://pypi.tuna.tsinghua.edu.cn/simple）")

    # image build
    sp_img = sub.add_parser("image", help="构建通用基础 Agent 镜像与技能包工具链镜像")
    img_sub = sp_img.add_subparsers(dest="image_action", required=True)
    sp_ib = img_sub.add_parser("build", help="按 Dockerfile 分层构建评测基础镜像")
    _add_global_target_flags(sp_ib)
    sp_ib.add_argument("--base-agent", action="store_true", help="同时构建底层通用 skill-harness/base-agent:latest 镜像")
    sp_ib.add_argument("--no-cache", action="store_true")
    sp_img.set_defaults(func=cmd_image)

    # pack init / pack list
    sp_pk = sub.add_parser("pack", help="管理技能包工作空间（初始化外部技能包、查看技能状态）")
    pk_sub = sp_pk.add_subparsers(dest="pack_action", required=True)
    sp_pi = pk_sub.add_parser("init", help="为任意外部技能目录初始化 packs/<name>/pack.toml 工作空间")
    sp_pi.add_argument("--name", required=True, help="新技能包标识名")
    sp_pi.add_argument("--upstream-root", action="append", required=True, help="包含 <skill>/SKILL.md 的上游路径（可多次传入）")
    sp_pi.add_argument("--base-image", default="skill-harness/base-agent:latest")
    sp_pi.add_argument("--agent", default="opencode")
    sp_pi.add_argument("--model", default="deepseek-compat/deepseek-flash")
    sp_pi.add_argument("--description", default="")
    sp_pi.add_argument("--out-dir", default="")
    sp_pl = pk_sub.add_parser("list", help="列出技能包中已发现的全部上游技能与当前评测进度")
    _add_global_target_flags(sp_pl)
    sp_pk.set_defaults(func=cmd_pack)

    # static-gate
    sp_sg = sub.add_parser("static-gate", help="检查候选字符数与必留词条")
    _add_global_target_flags(sp_sg)
    sp_sg.add_argument("--skill", required=True)
    sp_sg.add_argument("--candidate", required=True)
    sp_sg.set_defaults(func=cmd_static_gate)

    # preflight
    sp_pf = sub.add_parser("preflight", help="零成本静态检查与数据集结构、项目文件唯一性预检")
    _add_global_target_flags(sp_pf)
    sp_pf.add_argument("--skill", required=True)
    sp_pf.add_argument("--candidate", default="")
    sp_pf.set_defaults(func=cmd_preflight)

    # sync
    sp_sy = sub.add_parser("sync", help="无 BOM 同步引擎、技能包配置与上游技能目录至执行后端")
    _add_global_target_flags(sp_sy)
    sp_sy.add_argument("--skill", default="")
    sp_sy.add_argument("--all-releases", action="store_true")
    sp_sy.set_defaults(func=cmd_sync)

    # freeze
    sp_fr = sub.add_parser("freeze", help="将通过开发集复核的候选锁定至 packs/<pack>/releases/<skill>/<ver>/")
    _add_global_target_flags(sp_fr)
    sp_fr.add_argument("--skill", required=True)
    sp_fr.add_argument("--candidate", required=True)
    sp_fr.add_argument("--version", default="v1")
    sp_fr.add_argument("--force", action="store_true")
    sp_fr.set_defaults(func=cmd_freeze)

    # run
    sp_rn = sub.add_parser("run", help="运行单类评测（dev/holdout × trigger/execution）并拉回 summary.json")
    _add_global_target_flags(sp_rn)
    sp_rn.add_argument("--skill", required=True)
    sp_rn.add_argument("--split", choices=["dev", "holdout"], default="dev")
    sp_rn.add_argument("--track", choices=["trigger", "execution"], required=True)
    sp_rn.add_argument("--arm", "--target", dest="arm", choices=["original", "no-skill", "candidate", "release"], default="original")
    sp_rn.add_argument("--candidate", default="")
    sp_rn.add_argument("--version", default="v1")
    sp_rn.add_argument("--tag", default="v1")
    sp_rn.add_argument("--job-name", default="")
    sp_rn.add_argument("--attempts", type=int, default=1)
    sp_rn.add_argument("--concurrent", type=int, default=0)
    sp_rn.add_argument("--no-early-stop", action="store_true")
    sp_rn.add_argument("--max-steps", type=int, default=6)
    sp_rn.add_argument("--include-task", action="append", default=[])
    sp_rn.set_defaults(func=cmd_run)

    # evolve
    sp_ev = sub.add_parser("evolve", help="（可选）以 cand-1 为种子在 dev/ 上运行 GEPA 反思式帕累托演化")
    _add_global_target_flags(sp_ev)
    sp_ev.add_argument("--skill", required=True)
    sp_ev.add_argument("--seed-candidate", default="cand-1", help="初始种子候选目录名（默认 cand-1；传空字符串则从原版演化）")
    sp_ev.add_argument("--run-id", default="cand-gepa")
    sp_ev.add_argument("--reflect-model", default="")
    sp_ev.add_argument("--max-rounds", type=int, default=4)
    sp_ev.add_argument("--minibatch-size", type=int, default=2)
    sp_ev.add_argument("--concurrent", type=int, default=4)
    sp_ev.add_argument("--reuse-seed-job", default="", help="可选：复用种子已有的 dev 运行目录名")
    sp_ev.set_defaults(func=cmd_evolve)

    # accept
    sp_ac = sub.add_parser("accept", help="自动运行留出集 4 组对比测试并拉回 6 项准入判定结果")
    _add_global_target_flags(sp_ac)
    sp_ac.add_argument("--skill", required=True)
    sp_ac.add_argument("--version", default="v1")
    sp_ac.add_argument("--attempts", type=int, default=3)
    sp_ac.add_argument("--exec-concurrent", type=int, default=4)
    sp_ac.add_argument("--trig-concurrent", type=int, default=8)
    sp_ac.add_argument("--skip-trigger-original", action="store_true")
    sp_ac.add_argument("--skip-exec-original", action="store_true")
    sp_ac.set_defaults(func=cmd_accept)

    # judge
    sp_jg = sub.add_parser("judge", help="（可选）对留出集已归档产物运行双盲 A/B 大模型质量评审")
    _add_global_target_flags(sp_jg)
    sp_jg.add_argument("--skill", required=True)
    sp_jg.add_argument("--version", default="v1")
    sp_jg.add_argument("--judge-model", default="")
    sp_jg.add_argument("--max-attempts", type=int, default=3)
    sp_jg.set_defaults(func=cmd_judge)

    # export
    sp_ex = sub.add_parser("export", help="导出标准审阅包 packs/<pack>/exports/<skill>/<version>/")
    _add_global_target_flags(sp_ex)
    sp_ex.add_argument("--skill", required=True)
    sp_ex.add_argument("--version", default="v1")
    sp_ex.add_argument("--change-summary", required=True)
    sp_ex.set_defaults(func=cmd_export)

    # batch-matrix
    sp_bm = sub.add_parser("batch-matrix", help="叠加技能包内已采用版本运行全量竞争技能联合触发回归")
    _add_global_target_flags(sp_bm)
    sp_bm.add_argument("--evals", required=True, help="覆盖包内全量技能正例的 evals.json 路径")
    sp_bm.add_argument("--tag", default="batch1-v1")
    sp_bm.add_argument("--release-version", default="v1")
    sp_bm.add_argument("--attempts", type=int, default=3)
    sp_bm.add_argument("--skip-original", action="store_true")
    sp_bm.set_defaults(func=cmd_batch_matrix)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
