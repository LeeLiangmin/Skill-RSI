#!/usr/bin/env python3
"""Unified CLI for the generic Skill Pruning & Evaluation Harness.

Supports dual-mode execution backends (`local` Linux/macOS & `wsl` Windows),
decoupled Subject & Meta-LLM targets, layered Docker images, declarative
Skill Pack workspaces (`packs/<pack>/pack.toml`), workflow state tracking,
holdout hash locking, and one-command delivery/acceptance pipelines.
"""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from harness_core.agents import BUILTIN_AGENT_PRESETS, resolve_harbor_agent_invocation  # noqa: E402
from harness_core.config import PackConfig, load_host_config, load_pack_config  # noqa: E402
from harness_core.env_manager import build_layered_images, run_env_doctor, run_env_prune, run_env_setup  # noqa: E402
from harness_core.executor import make_executor, sync_pack_workspace  # noqa: E402
from harness_core.pack_scaffold import init_pack_workspace, init_skill_scaffold  # noqa: E402
from harness_core.workflow import (  # noqa: E402
    deliver_release_patch,
    format_pack_status_table,
    infer_skill_status,
    lock_skill_dataset,
    record_decision,
    render_dev_diagnosis,
    rotate_holdout_to_dev,
    verify_holdout_lock,
)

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


def _resolve_rev_arg(args: argparse.Namespace, required: bool = False) -> str:
    val = str(getattr(args, "revision", "") or getattr(args, "candidate", "") or "").strip()
    if required and not val:
        raise ValueError("必须指定 --revision（或兼容别名 --candidate）")
    return val


def _skill_runs_rel(pack: PackConfig, skill: str) -> str:
    """Isolate runs by `<agent>__<model>` when non-default target is selected, preserving default layout."""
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
    return pack.runs_dir / skill


def _local_skill_exports_dir(pack: PackConfig, skill: str) -> Path:
    fp = pack.target.fingerprint
    if fp == DEFAULT_FINGERPRINT:
        return pack.exports_dir / skill
    return pack.exports_dir / fp / skill


def _common_remote_flags(pack: PackConfig, inv: dict[str, Any]) -> list[str]:
    hc = pack.host
    preserve_csv = ",".join(pack.preserve_readonly_subdirs)
    default_base = str(inv.get("default_api_base") or pack.target.default_api_base or "")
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
        default_base,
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


def _meta_secrets_source_cmd(pack: PackConfig) -> str:
    sec = pack.meta_llm.secrets_env_file.strip() or pack.host.secrets_env_file.strip()
    if not sec:
        return ""
    return f"if [ -f {sec!r} ]; then set -a && . {sec!r} && set +a; fi\n"


def _run_preflight_local(pack: PackConfig, skill: str, rev: str = "") -> int:
    orig_dir = pack.resolve_upstream_skill_dir(skill)
    ds_dir = pack.datasets_dir / skill
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "preflight_skill.py"), "--skill", skill]
    if ds_dir.is_dir() and any(p.name != ".gitkeep" for p in ds_dir.iterdir()):
        cmd.extend(["--datasets-dir", str(ds_dir)])
    if rev:
        cpath = pack.resolve_candidate_dir(skill, rev)
        cmd.extend(["--candidate", str(cpath), "--baseline", str(orig_dir)])
    return subprocess.call(cmd)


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
    pack.resolve_upstream_skill_dir(skill)
    ex = make_executor(pack.host)
    if sync_first:
        sync_pack_workspace(ex, pack, skill=skill)

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    r_up_root = f"{r_pack}/upstream-skills"

    arm_flags: list[str] = []
    arm_tag = arm
    if arm == "no-skill":
        if track == "trigger":
            raise ValueError("trigger 评测不支持 --arm no-skill")
        arm_flags = ["--no-skill"]
    elif arm == "candidate":
        if not revision:
            raise ValueError("--arm candidate 必须指定 --revision（或 --candidate）")
        cand_dir = pack.resolve_candidate_dir(skill, revision)
        arm_tag = cand_dir.name
        arm_flags = ["--skill-dir", f"{r_pack}/candidates/{skill}/{cand_dir.name}"]
    elif arm == "release":
        pack.resolve_release_dir(skill, version)
        arm_tag = f"release-{version}"
        arm_flags = ["--skill-dir", f"{r_pack}/releases/{skill}/{version}"]

    computed_job = job_name or (f"{split}-{track}-{arm_tag}-{tag}" if tag else f"{split}-{track}-{arm_tag}")
    r_jobs_dir = f"{r_root}/{_skill_runs_rel(pack, skill)}"

    inv = resolve_harbor_agent_invocation(
        pack.target,
        track=track,
        early_stop=not no_early_stop,
    )
    common_flags = _common_remote_flags(pack, inv)

    if track == "trigger":
        conc = concurrent or 8
        cmd_parts = [
            f"{r_root}/scripts/run_trigger_suite.sh",
            "--evals",
            f"{r_pack}/datasets/{skill}/{split}/trigger/evals.json",
            "--job-name",
            computed_job,
            "--upstream-skills-root",
            r_up_root,
            "--pack-toml",
            f"{r_pack}/pack.toml",
            "--agent-spec",
            inv["agent_spec"],
            "--attempts",
            str(attempts),
            "--concurrent",
            str(conc),
            "--max-steps",
            str(max_steps),
            *arm_flags,
            *common_flags,
            "--jobs-dir",
            r_jobs_dir,
        ]
    else:
        conc = concurrent or 4
        inc_parts: list[str] = []
        for t in (include_tasks or []):
            inc_parts.extend(["--include-task", t])
        cmd_parts = [
            f"{r_root}/scripts/run_execution_suite.sh",
            "--suite",
            f"{r_pack}/datasets/{skill}/{split}/execution",
            "--job-name",
            computed_job,
            "--skill-name",
            skill,
            "--upstream-skill-dir",
            f"{r_up_root}/{skill}",
            "--agent-spec",
            inv["agent_spec"],
            "--attempts",
            str(attempts),
            "--concurrent",
            str(conc),
            *arm_flags,
            *inc_parts,
            *common_flags,
            "--jobs-dir",
            r_jobs_dir,
        ]

    ex.run_bash(shlex.join(cmd_parts))
    local_job_dir = _local_skill_runs_dir(pack, skill) / computed_job
    local_summary = local_job_dir / "summary.json"
    ex.pull_file(f"{r_jobs_dir}/{computed_job}/summary.json", local_summary)
    if track == "execution":
        pulled_art = ex.pull_dir(f"{r_jobs_dir}/{computed_job}/artifacts", local_job_dir / "artifacts")
        if pulled_art:
            print(f"[PULLED] {local_job_dir / 'artifacts'}")
    print(f"[PULLED] {local_summary}")
    return local_summary


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _find_best_local_job(runs_dir: Path, candidates: list[str]) -> Path | None:
    for name in candidates:
        p = runs_dir / name / "summary.json"
        if p.is_file():
            return p
    return None


def cmd_env(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    if args.env_action == "doctor":
        return run_env_doctor(pack)
    if args.env_action == "setup":
        return run_env_setup(pack, harbor_version=args.harbor_version, pypi_index=args.pypi_index)
    if args.env_action == "prune":
        return run_env_prune(pack, dry_run=args.dry_run)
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
        print(f"=== Skill Pack: {pack.name} ({len(skills)} skills, target={pack.target.fingerprint}, profile={pack.eval_profile}) ===")
        for sname, spath in skills.items():
            has_ds = "dev+holdout" if (pack.datasets_dir / sname / "holdout").is_dir() else ("dev" if (pack.datasets_dir / sname / "dev").is_dir() else "-")
            has_rel = ",".join(sorted(p.name for p in (pack.releases_dir / sname).iterdir() if p.is_dir())) if (pack.releases_dir / sname).is_dir() else "-"
            print(f"  {sname:26s} datasets={has_ds:12s} releases={has_rel:8s} src={spath}")
        return 0
    raise ValueError(f"未知 pack 子命令: {args.pack_action}")


def cmd_status(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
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
            _resolve_existing_local_runs_dir(pack, sname),
            _local_skill_exports_dir(pack, sname),
        )
        for sname in target_names
    ]
    print(format_pack_status_table(pack, rows))
    return 0


def cmd_skill(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    if args.skill_action == "init":
        init_skill_scaffold(
            pack=pack,
            skill=args.skill,
            skill_type=args.type,
            profile=args.profile,
            force=args.force,
        )
        return 0
    if args.skill_action == "lock-dataset":
        rc = _run_preflight_local(pack, args.skill)
        if rc != 0:
            print("ERROR: preflight 未通过，拒绝锁定数据集。", file=sys.stderr)
            return rc
        smoke_ok = False
        if args.smoke:
            print(f"[SMOKE] 正在使用原版技能运行 1x dev/execution 自验检查脚本...")
            _run_single_suite(pack, args.skill, split="dev", track="execution", arm="original", attempts=1, tag="smoke")
            smoke_ok = True
        info = lock_skill_dataset(pack, args.skill, smoke_passed=smoke_ok)
        print(
            f"[DATASET_LOCKED] skill={args.skill} holdout_sha256={info['holdout_sha256'][:12]} "
            f"dev_sha256={info['dev_sha256'][:12]} smoke={smoke_ok}"
        )
        return 0
    if args.skill_action == "rotate-holdout":
        rec = rotate_holdout_to_dev(pack, args.skill, tag=args.tag)
        print(
            f"[HOLDOUT_ROTATED] skill={args.skill} backup={rec['backup_dir']} "
            f"migrated_trigger={rec['migrated_trigger_evals']} migrated_execution={rec['migrated_execution_tasks']}"
        )
        print("提醒：旧留出集已归档并迁入 dev/，请补充全新留出集用例后重新运行 `skill lock-dataset`。")
        return 0
    raise ValueError(f"未知 skill 子命令: {args.skill_action}")


def cmd_static_gate(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    rev = _resolve_rev_arg(args, required=True)
    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    cand_dir = pack.resolve_candidate_dir(args.skill, rev)
    manifest_p = pack.datasets_dir / args.skill / "manifest.json"
    anchor_args: list[str] = []
    if manifest_p.is_file():
        for a in json.loads(manifest_p.read_text(encoding="utf-8")).get("required_anchors") or []:
            anchor_args.extend(["--anchor", str(a)])
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "check_static_gate.py"), str(cand_dir), "--baseline", str(orig_dir), *anchor_args]
    return subprocess.call(cmd)


def cmd_preflight(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    return _run_preflight_local(pack, args.skill, _resolve_rev_arg(args, required=False))


def cmd_sync(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, skill=args.skill or None, include_all_releases=args.all_releases)
    return 0


def cmd_freeze(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    rev = _resolve_rev_arg(args, required=True)
    lock_ok, lock_msg = verify_holdout_lock(pack, args.skill)
    if not lock_ok:
        print(f"ERROR: {lock_msg}", file=sys.stderr)
        return 1

    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    cand_dir = pack.resolve_candidate_dir(args.skill, rev)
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
    print(f"[FREEZE] pack={pack.name} revision={cand_dir.name} 已锁定冻结版本: {dst}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    rev = _resolve_rev_arg(args, required=(args.arm == "candidate"))
    _run_single_suite(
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


def cmd_dev(args: argparse.Namespace) -> int:
    from summarize_run import evaluate_six_rule_gate

    pack = _load_pack_from_args(args)
    skill = args.skill

    if args.dev_action == "baseline":
        rc = _run_preflight_local(pack, skill)
        if rc != 0:
            return rc
        tag = f"{args.attempts}x" if args.attempts > 1 else ""
        exec_sum_p = _run_single_suite(
            pack, skill, split="dev", track="execution", arm="original", attempts=args.attempts, tag=tag, sync_first=True
        )
        if not args.skip_trigger:
            _run_single_suite(
                pack, skill, split="dev", track="trigger", arm="original", attempts=args.attempts, tag=tag, sync_first=False
            )

        manifest_p = pack.datasets_dir / skill / "manifest.json"
        is_knowledge = False
        if manifest_p.is_file():
            is_knowledge = str(_load_json(manifest_p).get("skill_type") or "") == "knowledge"
        no_skill_sum = None
        if args.include_no_skill or is_knowledge:
            ns_p = _run_single_suite(
                pack, skill, split="dev", track="execution", arm="no-skill", attempts=args.attempts, tag=tag, sync_first=False
            )
            no_skill_sum = _load_json(ns_p)

        print()
        print(render_dev_diagnosis(_load_json(exec_sum_p), base_summary=no_skill_sum, label="original", base_label="no-skill"))
        return 0

    if args.dev_action == "check":
        rev = _resolve_rev_arg(args, required=True)
        rc = _run_preflight_local(pack, skill, rev)
        if rc != 0:
            return rc
        tag = f"{args.attempts}x" if args.attempts > 1 else ""
        cand_sum_p = _run_single_suite(
            pack, skill, split="dev", track="execution", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=True
        )
        if not args.skip_trigger:
            _run_single_suite(
                pack, skill, split="dev", track="trigger", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=False
            )
        runs_dir = _local_skill_runs_dir(pack, skill)
        base_sum_p = _find_best_local_job(
            runs_dir,
            ["dev-execution-original", "dev-execution-original-1x", "dev-execution-original-3x", "dev-execution-original-v1"],
        )
        base_sum = _load_json(base_sum_p) if base_sum_p else None
        print()
        print(render_dev_diagnosis(_load_json(cand_sum_p), base_summary=base_sum, label=rev, base_label="original"))
        return 0

    if args.dev_action == "verify":
        from check_static_gate import measure_skill_text

        rev = _resolve_rev_arg(args, required=True)
        rc = _run_preflight_local(pack, skill, rev)
        if rc != 0:
            return rc

        orig_dir = pack.resolve_upstream_skill_dir(skill)
        cand_dir = pack.resolve_candidate_dir(skill, rev)
        base_chars = int(measure_skill_text(orig_dir)["total_chars"])
        cand_chars = int(measure_skill_text(cand_dir)["total_chars"])

        runs_dir = _local_skill_runs_dir(pack, skill)
        tag = f"{args.attempts}x"
        orig_exec_p = runs_dir / f"dev-execution-original-{tag}" / "summary.json"
        orig_trig_p = runs_dir / f"dev-trigger-original-{tag}" / "summary.json"

        synced = False
        if args.rerun_original or not orig_exec_p.is_file():
            orig_exec_p = _run_single_suite(
                pack, skill, split="dev", track="execution", arm="original", attempts=args.attempts, tag=tag, sync_first=True
            )
            synced = True
        if args.rerun_original or not orig_trig_p.is_file():
            orig_trig_p = _run_single_suite(
                pack, skill, split="dev", track="trigger", arm="original", attempts=args.attempts, tag=tag, sync_first=not synced
            )
            synced = True

        cand_exec_p = _run_single_suite(
            pack, skill, split="dev", track="execution", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=not synced
        )
        cand_trig_p = _run_single_suite(
            pack, skill, split="dev", track="trigger", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=False
        )

        orig_exec = _load_json(orig_exec_p)
        cand_exec = _load_json(cand_exec_p)
        orig_trig = _load_json(orig_trig_p)
        cand_trig = _load_json(cand_trig_p)
        gate = evaluate_six_rule_gate(cand_exec, orig_exec, cand_chars, base_chars, cand_trig, orig_trig)
        gate_out = runs_dir / f"dev-gate-{rev}.json"
        payload = {"skill": skill, "revision": rev, "attempts": args.attempts, "gate": gate}
        gate_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print()
        print(render_dev_diagnosis(cand_exec, base_summary=orig_exec, label=rev, base_label="original"))
        print(f"\n[DEV_GATE] {rev}: {gate['verdict']} ({gate['verdict_code']}) -> {gate_out}")
        for r in gate["reasons_reject"]:
            print(f"  [REJECT] {r}")
        for r in gate["reasons_insufficient"]:
            print(f"  [INSUFFICIENT] {r}")
        return 0 if gate["verdict_code"] == "adopt" else 1

    raise ValueError(f"未知 dev 子命令: {args.dev_action}")


def cmd_diagnose(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    runs_dir = _resolve_existing_local_runs_dir(pack, args.skill)
    job_p = runs_dir / args.job / "summary.json"
    if not job_p.is_file():
        raise FileNotFoundError(f"未找到诊断目标 summary.json: {job_p}")
    base_sum = None
    if args.baseline_job:
        bp = runs_dir / args.baseline_job / "summary.json"
        if not bp.is_file():
            raise FileNotFoundError(f"未找到基线 summary.json: {bp}")
        base_sum = _load_json(bp)
    print(render_dev_diagnosis(_load_json(job_p), base_summary=base_sum, label=args.job, base_label=args.baseline_job or "original"))
    return 0


def cmd_evolve(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    pack.resolve_upstream_skill_dir(args.skill)
    seed_rev = str(getattr(args, "seed_revision", "") or getattr(args, "seed_candidate", "") or "").strip()
    seed_cand_name = ""
    if seed_rev:
        seed_cand_local = pack.resolve_candidate_dir(args.skill, seed_rev)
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
    reflect_model = args.reflect_model or pack.meta_llm.reflect_model
    meta_api_base_env = args.meta_api_base_env or pack.meta_llm.api_base_env
    meta_api_key_env = args.meta_api_key_env or pack.meta_llm.api_key_env
    meta_default_base = args.meta_default_api_base or pack.meta_llm.default_api_base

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
        "--meta-api-base-env",
        meta_api_base_env,
        "--meta-api-key-env",
        meta_api_key_env,
        "--meta-default-api-base",
        meta_default_base,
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
        str(inv.get("default_api_base") or pack.target.default_api_base or ""),
        "--secrets-file",
        pack.host.secrets_env_file,
        "--venv-dir",
        pack.host.venv_dir,
        "--price-file",
        f"{r_root}/configs/model-prices.json",
        "--container-uid",
        str(pack.host.container_uid),
    ]
    if args.no_lock_frontmatter:
        cmd_parts.append("--no-lock-frontmatter")
    for ak in inv["ak_flags"]:
        cmd_parts.extend(["--ak", ak])
    if seed_cand_name:
        cmd_parts.extend(["--seed-cand-dir", f"{r_pack}/candidates/{args.skill}/{seed_cand_name}"])
    if args.reuse_seed_job:
        cmd_parts.extend(["--seed-summary", f"{r_runs_base}/{args.reuse_seed_job}/summary.json"])

    secrets_src = _meta_secrets_source_cmd(pack)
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
    lock_ok, lock_msg = verify_holdout_lock(pack, args.skill)
    if not lock_ok:
        raise RuntimeError(lock_msg)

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
    jmodel = args.judge_model or pack.meta_llm.judge_model

    secrets_src = _meta_secrets_source_cmd(pack)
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
        "--api-base-env",
        pack.meta_llm.api_base_env,
        "--api-key-env",
        pack.meta_llm.api_key_env,
        "--default-api-base",
        pack.meta_llm.default_api_base,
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
    out_dir = _local_skill_exports_dir(pack, args.skill) / tag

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
        pack.target.fingerprint,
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


def cmd_ship(args: argparse.Namespace) -> int:
    rc = cmd_accept(args)
    if rc != 0:
        return rc
    if args.judge:
        rc = cmd_judge(args)
        if rc != 0:
            return rc
    return cmd_export(args)


def cmd_decide(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    exp_dir = _local_skill_exports_dir(pack, args.skill) / args.version
    entry = record_decision(
        pack=pack,
        skill=args.skill,
        version=args.version,
        verdict=args.verdict,
        note=args.note,
        exports_dir=exp_dir if exp_dir.is_dir() else None,
    )
    print(f"[DECIDE] skill={args.skill} version={args.version} verdict={entry['verdict']} note={args.note or '-'}")
    if args.verdict == "reject":
        print(f"提示：如已审阅留出集详情并拟继续改写，请先运行 `python scripts/harness.py skill rotate-holdout --pack {pack.name} --skill {args.skill}`。")
    elif args.verdict == "adopt":
        print(f"下一步：可运行 `python scripts/harness.py deliver --pack {pack.name} --skill {args.skill} --version {args.version}` 导出只读安全补丁包。")
    return 0


def cmd_deliver(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    out = deliver_release_patch(
        pack=pack,
        skill=args.skill,
        version=args.version,
        out_dir=Path(args.out_dir) if args.out_dir else None,
    )
    print(f"[DELIVERED] 已导出只读安全交付包与补丁至: {out}")
    return 0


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
        f"{r_root}/scripts/run_trigger_suite.sh",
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


def _add_revision_flags(sp: argparse.ArgumentParser, default: str = "", help_text: str = "候选修订名（如 v1-rc1、v1-gepa）") -> None:
    sp.add_argument("--revision", "--candidate", dest="revision", default=default, help=help_text)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="skill-prune-harness 通用技能精简与自动评测 CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    # env doctor / setup / prune
    sp_env = sub.add_parser("env", help="执行环境检查、初始化与临时镜像清理")
    env_sub = sp_env.add_subparsers(dest="env_action", required=True)
    sp_doc = env_sub.add_parser("doctor", help="检查 Docker、Harbor venv、uid=1000、密钥、镜像与目标 Agent CLI")
    _add_global_target_flags(sp_doc)
    sp_set = env_sub.add_parser("setup", help="自动创建运行目录、uid=1000 用户并安装 Harbor")
    _add_global_target_flags(sp_set)
    sp_set.add_argument("--harbor-version", default="0.25.0")
    sp_set.add_argument("--pypi-index", default="", help="可选 PyPI 镜像源")
    sp_prn = env_sub.add_parser("prune", help="清理临时共享评测镜像与 _staged 暂存目录")
    _add_global_target_flags(sp_prn)
    sp_prn.add_argument("--dry-run", action="store_true", help="仅预览可清理项，不执行删除")
    sp_env.set_defaults(func=cmd_env)

    # image build
    sp_img = sub.add_parser("image", help="构建通用基础 Agent 镜像与技能包工具链镜像")
    img_sub = sp_img.add_subparsers(dest="image_action", required=True)
    sp_ib = img_sub.add_parser("build", help="按 Dockerfile 分层构建评测基础镜像")
    _add_global_target_flags(sp_ib)
    sp_ib.add_argument("--base-agent", action="store_true", help="同时构建底层通用 skill-harness/base-agent:latest 镜像")
    sp_ib.add_argument("--no-cache", action="store_true")
    sp_img.set_defaults(func=cmd_image)

    # pack init / list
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
    sp_pl = pk_sub.add_parser("list", help="列出技能包中已发现的全部上游技能")
    _add_global_target_flags(sp_pl)
    sp_pk.set_defaults(func=cmd_pack)

    # status
    sp_st = sub.add_parser("status", help="查看技能包内各技能的生命周期阶段与建议下一步命令")
    _add_global_target_flags(sp_st)
    sp_st.add_argument("--skill", default="", help="可选：只查看指定技能")
    sp_st.set_defaults(func=cmd_status)

    # skill init / lock-dataset / rotate-holdout
    sp_sk = sub.add_parser("skill", help="单个技能的建档造题脚手架、数据集锁版与留出集轮转")
    sk_sub = sp_sk.add_subparsers(dest="skill_action", required=True)
    sp_ski = sk_sub.add_parser("init", help="生成 clauses.md、manifest.json 与 dev/holdout 最小可预检骨架")
    _add_global_target_flags(sp_ski)
    sp_ski.add_argument("--skill", required=True)
    sp_ski.add_argument("--type", choices=["workflow", "knowledge"], default="workflow")
    sp_ski.add_argument("--profile", choices=["standard", "lite"], default="")
    sp_ski.add_argument("--force", action="store_true")
    sp_skl = sk_sub.add_parser("lock-dataset", help="执行 preflight（可选 --smoke 原版冒烟）并写入 holdout 哈希锁")
    _add_global_target_flags(sp_skl)
    sp_skl.add_argument("--skill", required=True)
    sp_skl.add_argument("--smoke", action="store_true", help="锁定前运行 1 次原版 dev/execution 自验检查脚本")
    sp_skr = sk_sub.add_parser("rotate-holdout", help="将已用于指导改写的 holdout/ 归档并安全迁入 dev/")
    _add_global_target_flags(sp_skr)
    sp_skr.add_argument("--skill", required=True)
    sp_skr.add_argument("--tag", default="")
    sp_sk.set_defaults(func=cmd_skill)

    # static-gate
    sp_sg = sub.add_parser("static-gate", help="检查候选字符数与必留词条")
    _add_global_target_flags(sp_sg)
    sp_sg.add_argument("--skill", required=True)
    _add_revision_flags(sp_sg, default="")
    sp_sg.set_defaults(func=cmd_static_gate)

    # preflight
    sp_pf = sub.add_parser("preflight", help="零成本静态检查与数据集结构、项目文件唯一性预检")
    _add_global_target_flags(sp_pf)
    sp_pf.add_argument("--skill", required=True)
    _add_revision_flags(sp_pf, default="")
    sp_pf.set_defaults(func=cmd_preflight)

    # sync
    sp_sy = sub.add_parser("sync", help="无 BOM 同步引擎、技能包配置与上游技能目录至执行后端")
    _add_global_target_flags(sp_sy)
    sp_sy.add_argument("--skill", default="")
    sp_sy.add_argument("--all-releases", action="store_true")
    sp_sy.set_defaults(func=cmd_sync)

    # dev baseline / check / verify
    sp_dv = sub.add_parser("dev", help="开发集闭环工作流宏命令（baseline / check / verify）")
    dv_sub = sp_dv.add_subparsers(dest="dev_action", required=True)
    sp_dvb = dv_sub.add_parser("baseline", help="运行 dev 原版基线（知识型自动加跑 no-skill）并打印诊断简报")
    _add_global_target_flags(sp_dvb)
    sp_dvb.add_argument("--skill", required=True)
    sp_dvb.add_argument("--attempts", type=int, default=1)
    sp_dvb.add_argument("--include-no-skill", action="store_true")
    sp_dvb.add_argument("--skip-trigger", action="store_true")
    sp_dvc = dv_sub.add_parser("check", help="对候选修订运行 preflight + dev 1x 测试并输出对比诊断与分流建议")
    _add_global_target_flags(sp_dvc)
    sp_dvc.add_argument("--skill", required=True)
    _add_revision_flags(sp_dvc, default="v1-rc1")
    sp_dvc.add_argument("--attempts", type=int, default=1)
    sp_dvc.add_argument("--skip-trigger", action="store_true")
    sp_dvv = dv_sub.add_parser("verify", help="运行 dev 3x 复核与 6 项准入预检（dev-gate）")
    _add_global_target_flags(sp_dvv)
    sp_dvv.add_argument("--skill", required=True)
    _add_revision_flags(sp_dvv, default="v1-rc1")
    sp_dvv.add_argument("--attempts", type=int, default=3)
    sp_dvv.add_argument("--rerun-original", action="store_true")
    sp_dv.set_defaults(func=cmd_dev)

    # diagnose
    sp_dg = sub.add_parser("diagnose", help="零成本离线分析本地已有 summary.json 并输出诊断简报")
    _add_global_target_flags(sp_dg)
    sp_dg.add_argument("--skill", required=True)
    sp_dg.add_argument("--job", required=True, help="runs/<skill>/ 下的任务目录名")
    sp_dg.add_argument("--baseline-job", default="", help="可选：对比基线任务目录名")
    sp_dg.set_defaults(func=cmd_diagnose)

    # freeze
    sp_fr = sub.add_parser("freeze", help="核验 holdout 锁与静态门后锁定至 packs/<pack>/releases/<skill>/<ver>/")
    _add_global_target_flags(sp_fr)
    sp_fr.add_argument("--skill", required=True)
    _add_revision_flags(sp_fr, default="")
    sp_fr.add_argument("--version", default="v1")
    sp_fr.add_argument("--force", action="store_true")
    sp_fr.set_defaults(func=cmd_freeze)

    # run (low-level atomic)
    sp_rn = sub.add_parser("run", help="运行单类评测（dev/holdout × trigger/execution）并拉回 summary.json")
    _add_global_target_flags(sp_rn)
    sp_rn.add_argument("--skill", required=True)
    sp_rn.add_argument("--split", choices=["dev", "holdout"], default="dev")
    sp_rn.add_argument("--track", choices=["trigger", "execution"], required=True)
    sp_rn.add_argument("--arm", "--target", dest="arm", choices=["original", "no-skill", "candidate", "release"], default="original")
    _add_revision_flags(sp_rn, default="")
    sp_rn.add_argument("--version", default="v1")
    sp_rn.add_argument("--tag", default="")
    sp_rn.add_argument("--job-name", default="")
    sp_rn.add_argument("--attempts", type=int, default=1)
    sp_rn.add_argument("--concurrent", type=int, default=0)
    sp_rn.add_argument("--no-early-stop", action="store_true")
    sp_rn.add_argument("--max-steps", type=int, default=6)
    sp_rn.add_argument("--include-task", action="append", default=[])
    sp_rn.set_defaults(func=cmd_run)

    # evolve
    sp_ev = sub.add_parser("evolve", help="（可选）以 v1-rc1 为种子在 dev/ 上运行 GEPA 反思式帕累托演化")
    _add_global_target_flags(sp_ev)
    sp_ev.add_argument("--skill", required=True)
    sp_ev.add_argument("--seed-revision", "--seed-candidate", dest="seed_revision", default="v1-rc1", help="初始种子修订名（默认 v1-rc1；传空字符串则从原版演化）")
    sp_ev.add_argument("--run-id", default="v1-gepa")
    sp_ev.add_argument("--reflect-model", default="")
    sp_ev.add_argument("--meta-api-base-env", default="")
    sp_ev.add_argument("--meta-api-key-env", default="")
    sp_ev.add_argument("--meta-default-api-base", default="")
    sp_ev.add_argument("--no-lock-frontmatter", action="store_true", help="关闭 YAML frontmatter 不可变保护")
    sp_ev.add_argument("--max-rounds", type=int, default=4)
    sp_ev.add_argument("--minibatch-size", type=int, default=2)
    sp_ev.add_argument("--concurrent", type=int, default=4)
    sp_ev.add_argument("--reuse-seed-job", default="", help="可选：复用种子已有的 dev 运行目录名")
    sp_ev.set_defaults(func=cmd_evolve)

    # accept
    sp_ac = sub.add_parser("accept", help="校验 holdout 锁后运行留出集 4 组对比测试并拉回 6 项准入结果")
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

    # ship (accept -> optional judge -> export)
    sp_sh = sub.add_parser("ship", help="一键执行阶段 4 验收流水线：校验锁版 -> accept -> 可选 judge -> export")
    _add_global_target_flags(sp_sh)
    sp_sh.add_argument("--skill", required=True)
    sp_sh.add_argument("--version", default="v1")
    sp_sh.add_argument("--attempts", type=int, default=3)
    sp_sh.add_argument("--exec-concurrent", type=int, default=4)
    sp_sh.add_argument("--trig-concurrent", type=int, default=8)
    sp_sh.add_argument("--skip-trigger-original", action="store_true")
    sp_sh.add_argument("--skip-exec-original", action="store_true")
    sp_sh.add_argument("--judge", action="store_true", help="同时运行正反序双盲产物评审")
    sp_sh.add_argument("--judge-model", default="")
    sp_sh.add_argument("--max-attempts", type=int, default=3)
    sp_sh.add_argument("--change-summary", required=True)
    sp_sh.set_defaults(func=cmd_ship)

    # decide
    sp_dc = sub.add_parser("decide", help="持久化记录人工审阅裁决（adopt / reject / retest）")
    _add_global_target_flags(sp_dc)
    sp_dc.add_argument("--skill", required=True)
    sp_dc.add_argument("--version", default="v1")
    sp_dc.add_argument("--verdict", choices=["adopt", "reject", "retest"], required=True)
    sp_dc.add_argument("--note", default="")
    sp_dc.set_defaults(func=cmd_decide)

    # deliver
    sp_dl = sub.add_parser("deliver", help="导出只读安全 Unified Diff 补丁包（不改写上游只读仓库）")
    _add_global_target_flags(sp_dl)
    sp_dl.add_argument("--skill", required=True)
    sp_dl.add_argument("--version", default="v1")
    sp_dl.add_argument("--out-dir", default="")
    sp_dl.set_defaults(func=cmd_deliver)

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
