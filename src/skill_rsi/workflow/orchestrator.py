"""L5 Workflow orchestrator: coordinates runtime, evaluation, and strategies."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from skill_rsi.evaluation.diagnosis import build_dev_diagnosis_payload, render_dev_diagnosis
from skill_rsi.evaluation.export_report import export_review_pack
from skill_rsi.evaluation.gate import evaluate_six_rule_gate
from skill_rsi.evaluation.judge import judge_holdout_pair
from skill_rsi.evaluation.preflight import run_preflight
from skill_rsi.evaluation.static_gate import main as static_gate_cli_main
from skill_rsi.evaluation.static_gate import has_frontmatter_changed, measure_skill_text
from skill_rsi.runtime.agents import resolve_harbor_agent_invocation
from skill_rsi.runtime.config import PackConfig, load_host_config, load_pack_config, resolve_skill_goal
from skill_rsi.runtime.env_manager import build_layered_images, run_env_doctor, run_env_prune, run_env_setup
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace
from skill_rsi.strategies.cli_plugins import ExternalGeneratorPlugin, ExternalOptimizerPlugin
from skill_rsi.strategies.gepa import call_reflector_llm, run_gepa_evolution
from skill_rsi.strategies.scaffold_generator import ScaffoldTaskGenerator, init_pack_workspace, init_skill_scaffold
from skill_rsi.workflow.state import (
    deliver_release_patch,
    format_pack_status_table,
    infer_skill_status,
    lock_skill_dataset,
    record_decision,
    rotate_holdout_to_dev,
    verify_holdout_lock,
)

DEFAULT_FINGERPRINT = "opencode__deepseek-compat-deepseek-flash"


def _load_pack_from_args(args: argparse.Namespace) -> PackConfig:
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
    include_holdout = split == "holdout"
    ex = make_executor(pack.host)
    if sync_first:
        sync_pack_workspace(ex, pack, skill=skill, include_holdout=include_holdout)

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
            f"{r_root}/runners/run_trigger_suite.sh",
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
            f"{r_root}/runners/run_execution_suite.sh",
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


def _runner_execution_eval_fn(
    skill_name: str,
    upstream_skill_dir: Path,
    suite_dir: Path,
    skill_dir: Path | None,
    job_name: str,
    jobs_dir: Path,
    include_tasks: list[str] | None,
    concurrent: int,
    *,
    runners_root: Path,
    base_image: str = "skill-harness/base-agent:latest",
    container_ro_root: str = "",
    preserve_ro_subdirs: str = "",
    agent_spec: str = "preinstalled_opencode:PreinstalledOpenCode",
    model_name: str = "deepseek-compat/deepseek-flash",
    agent_aks: list[str] | None = None,
    api_base_env: str = "OPENAI_BASE_URL",
    api_key_env: str = "OPENAI_API_KEY",
    default_api_base: str = "https://api.deepseek.com/v1",
    secrets_file: str = "",
    venv_dir: str = "/srv/pilot/venv",
    price_file: str = "/srv/pilot/configs/model-prices.json",
    container_uid: int = 1000,
) -> dict[str, Any]:
    """L5 container-backed execution evaluator callback injected into L4 GEPA optimizer."""
    script_path = runners_root / "run_execution_suite.sh"
    cmd = [
        str(script_path),
        "--suite",
        str(suite_dir),
        "--job-name",
        job_name,
        "--skill-name",
        skill_name,
        "--upstream-skill-dir",
        str(upstream_skill_dir),
        "--base-image",
        base_image,
        "--container-ro-root",
        container_ro_root,
        "--preserve-ro-subdirs",
        preserve_ro_subdirs,
        "--agent-spec",
        agent_spec,
        "--model",
        model_name,
        "--api-base-env",
        api_base_env,
        "--api-key-env",
        api_key_env,
        "--default-api-base",
        default_api_base,
        "--secrets-file",
        secrets_file,
        "--venv-dir",
        venv_dir,
        "--price-file",
        price_file,
        "--container-uid",
        str(container_uid),
        "--attempts",
        "1",
        "--concurrent",
        str(concurrent),
        "--jobs-dir",
        str(jobs_dir),
    ]
    for ak in (agent_aks or []):
        cmd.extend(["--ak", ak])
    if skill_dir is not None:
        cmd.extend(["--skill-dir", str(skill_dir)])
    if include_tasks:
        for tid in include_tasks:
            cmd.extend(["--include-task", tid])

    proc = subprocess.run(cmd, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"run_execution_suite.sh 执行失败 (job={job_name}, rc={proc.returncode})")
    summary_path = jobs_dir / job_name / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
    summary["_summary_path"] = summary_path
    return summary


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
        pack = _load_pack_from_args(args)
        skills = pack.discover_upstream_skills()
        print(f"=== Workspace: {pack.name} ({len(skills)} skills, target={pack.target.fingerprint}, profile={pack.eval_profile}) ===")
        for sname, spath in skills.items():
            has_ds = "dev+holdout" if (pack.datasets_dir / sname / "holdout").is_dir() else ("dev" if (pack.datasets_dir / sname / "dev").is_dir() else "-")
            has_rel = ",".join(sorted(p.name for p in (pack.releases_dir / sname).iterdir() if p.is_dir())) if (pack.releases_dir / sname).is_dir() else "-"
            print(f"  {sname:26s} datasets={has_ds:12s} releases={has_rel:8s} src={spath}")
        return 0
    raise ValueError(f"未知 workspace/pack 子命令: {action}")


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
        rc = _run_preflight_local(pack, args.skill)
        if rc != 0:
            print("ERROR: preflight 未通过，拒绝锁定数据集。", file=sys.stderr)
            return rc

        probes_ok = False
        if getattr(args, "verify_probes", False):
            ex = make_executor(pack.host)
            sync_pack_workspace(ex, pack, skill=args.skill, include_holdout=True)
            r_root = ex.remote_root
            r_ds = f"{r_root}/packs/{pack.name}/datasets/{args.skill}"
            r_report = f"{r_root}/{_skill_runs_rel(pack, args.skill)}/probes-report.json"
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
            local_report = _local_skill_runs_dir(pack, args.skill) / "probes-report.json"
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
            _run_single_suite(pack, args.skill, split="dev", track="execution", arm="original", attempts=1, tag="smoke")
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
    pack = _load_pack_from_args(args)
    rev = _resolve_rev_arg(args, required=True)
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
    pack = _load_pack_from_args(args)
    return _run_preflight_local(pack, args.skill, _resolve_rev_arg(args, required=False))


def cmd_sync(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    ex = make_executor(pack.host)
    sync_pack_workspace(
        ex,
        pack,
        skill=args.skill or None,
        include_all_releases=args.all_releases,
        include_holdout=bool(getattr(args, "include_holdout", False)),
    )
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
    goal = resolve_skill_goal(pack, args.skill)
    manifest_p = pack.datasets_dir / args.skill / "manifest.json"
    anchor_args: list[str] = []
    if manifest_p.is_file():
        for a in json.loads(manifest_p.read_text(encoding="utf-8-sig")).get("required_anchors") or []:
            anchor_args.extend(["--anchor", str(a)])
    argv = [str(cand_dir), "--baseline", str(orig_dir), "--goal-mode", goal.goal_mode, *anchor_args]
    if goal.max_chars_budget is not None:
        argv.extend(["--max-chars-budget", str(goal.max_chars_budget)])
    rc = static_gate_cli_main(argv)
    if rc != 0:
        print("ERROR: 静态门未通过，禁止冻结。", file=sys.stderr)
        return rc
    if (cand_dir / "scripts").exists():
        print("ERROR: 候选目录包含 scripts/，禁止冻结。", file=sys.stderr)
        return 1

    if not getattr(args, "allow_unverified", False):
        runs_dir = _local_skill_runs_dir(pack, args.skill)
        dev_gate_p = runs_dir / f"dev-gate-{cand_dir.name}.json"
        if not dev_gate_p.is_file():
            print(
                f"ERROR: 缺少开发集 3x 复核结果 {dev_gate_p}，禁止冻结（请先运行 `dev verify` 或显式传 --allow-unverified）。",
                file=sys.stderr,
            )
            return 1
        dev_gate_doc = _load_json(dev_gate_p)
        verdict_code = ((dev_gate_doc.get("gate") or {}).get("verdict_code")) or ""
        if verdict_code != "adopt":
            print(
                f"ERROR: 开发集门禁判定为 {verdict_code!r}（非 'adopt'），硬阻断冻结（见 {dev_gate_p}）。",
                file=sys.stderr,
            )
            return 1
        dev_judge_p = runs_dir / f"dev-judge-{cand_dir.name}.json"
        if dev_judge_p.is_file():
            dev_judge_doc = _load_json(dev_judge_p)
            regs = list(dev_judge_doc.get("reproducible_regressions") or [])
            if regs:
                print(
                    f"ERROR: 冻结前匿名产物对照发现可复现退化任务 {regs}，硬阻断冻结（见 {dev_judge_p}）。",
                    file=sys.stderr,
                )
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
        trig_sum_p = None
        if not args.skip_trigger:
            trig_sum_p = _run_single_suite(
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

        exec_sum = _load_json(exec_sum_p)
        goal = resolve_skill_goal(pack, skill)
        orig_dir = pack.resolve_upstream_skill_dir(skill)
        base_chars = int(measure_skill_text(orig_dir)["total_chars"])
        runs_dir = _local_skill_runs_dir(pack, skill)
        diag_payload = build_dev_diagnosis_payload(
            pack=pack.name,
            skill=skill,
            revision="original",
            cand_summary=exec_sum,
            no_skill_summary=no_skill_sum,
            trig_summary=_load_json(trig_sum_p) if trig_sum_p else None,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
            cand_chars=base_chars,
            base_chars=base_chars,
            is_baseline_run=True,
        )
        diag_out = runs_dir / "diagnosis-original.json"
        diag_out.parent.mkdir(parents=True, exist_ok=True)
        diag_out.write_text(json.dumps(diag_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print()
        print(render_dev_diagnosis(exec_sum, base_summary=no_skill_sum, label="original", base_label="no-skill"))
        print(f"[DIAGNOSIS] {diag_out} (hint={diag_payload['routing_hint']})")
        return 0

    if args.dev_action == "check":
        rev = _resolve_rev_arg(args, required=True)
        rc = _run_preflight_local(pack, skill, rev)
        if rc != 0:
            return rc
        tag = f"{args.attempts}x" if args.attempts > 1 else ""
        orig_dir = pack.resolve_upstream_skill_dir(skill)
        cand_dir = pack.resolve_candidate_dir(skill, rev)
        cand_sum_p = _run_single_suite(
            pack, skill, split="dev", track="execution", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=True
        )
        cand_trig_p = None
        fm_changed = has_frontmatter_changed(orig_dir, cand_dir)
        should_run_trigger = (not args.skip_trigger) and (bool(getattr(args, "with_trigger", False)) or fm_changed)
        if should_run_trigger:
            cand_trig_p = _run_single_suite(
                pack, skill, split="dev", track="trigger", arm="candidate", revision=rev, attempts=args.attempts, tag=tag, sync_first=False
            )
        elif not args.skip_trigger:
            print("[SCHEDULE] frontmatter 未变更，跳过 dev/trigger（如需强制触发评测请传 --with-trigger）")
        runs_dir = _local_skill_runs_dir(pack, skill)
        base_sum_p = _find_best_local_job(
            runs_dir,
            ["dev-execution-original", "dev-execution-original-1x", "dev-execution-original-3x", "dev-execution-original-v1"],
        )
        base_sum = _load_json(base_sum_p) if base_sum_p else None
        cand_sum = _load_json(cand_sum_p)
        goal = resolve_skill_goal(pack, skill)
        base_chars = int(measure_skill_text(orig_dir)["total_chars"])
        cand_chars = int(measure_skill_text(cand_dir)["total_chars"])
        diag_payload = build_dev_diagnosis_payload(
            pack=pack.name,
            skill=skill,
            revision=rev,
            cand_summary=cand_sum,
            base_summary=base_sum,
            trig_summary=_load_json(cand_trig_p) if cand_trig_p else None,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
            cand_chars=cand_chars,
            base_chars=base_chars,
        )
        diag_out = runs_dir / f"diagnosis-{rev}.json"
        diag_out.parent.mkdir(parents=True, exist_ok=True)
        diag_out.write_text(json.dumps(diag_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print()
        print(render_dev_diagnosis(cand_sum, base_summary=base_sum, label=rev, base_label="original"))
        print(f"[DIAGNOSIS] {diag_out} (hint={diag_payload['routing_hint']})")
        return 0

    if args.dev_action == "verify":
        rev = _resolve_rev_arg(args, required=True)
        rc = _run_preflight_local(pack, skill, rev)
        if rc != 0:
            return rc

        orig_dir = pack.resolve_upstream_skill_dir(skill)
        cand_dir = pack.resolve_candidate_dir(skill, rev)
        goal = resolve_skill_goal(pack, skill)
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
        gate = evaluate_six_rule_gate(
            cand_exec,
            orig_exec,
            cand_chars,
            base_chars,
            cand_trig,
            orig_trig,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
        )
        gate_out = runs_dir / f"dev-gate-{rev}.json"
        payload = {"skill": skill, "revision": rev, "attempts": args.attempts, "gate": gate}
        gate_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        diag_payload = build_dev_diagnosis_payload(
            pack=pack.name,
            skill=skill,
            revision=rev,
            cand_summary=cand_exec,
            base_summary=orig_exec,
            trig_summary=cand_trig,
            gate=gate,
            goal_mode=goal.goal_mode,
            min_token_reduction_pct=goal.min_token_reduction_pct,
            max_chars_budget=goal.max_chars_budget,
            max_tokens_budget=goal.max_tokens_budget,
            cand_chars=cand_chars,
            base_chars=base_chars,
        )
        diag_out = runs_dir / f"diagnosis-{rev}.json"
        diag_out.write_text(json.dumps(diag_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print()
        print(render_dev_diagnosis(cand_exec, base_summary=orig_exec, label=rev, base_label="original"))
        print(f"[DIAGNOSIS] {diag_out} (hint={diag_payload['routing_hint']})")
        print(f"\n[DEV_GATE] {rev}: {gate['verdict']} ({gate['verdict_code']}) [mode={gate['goal_mode']}] -> {gate_out}")
        for w in gate.get("warnings") or []:
            print(f"  [WARN] {w}")
        for r in gate["reasons_reject"]:
            print(f"  [REJECT] {r}")
        for r in gate["reasons_insufficient"]:
            print(f"  [INSUFFICIENT] {r}")

        judge_ok = True
        manifest_p = pack.datasets_dir / skill / "manifest.json"
        key_tasks: list[str] = []
        if manifest_p.is_file():
            try:
                key_tasks = [str(t) for t in (_load_json(manifest_p).get("key_review_tasks") or []) if str(t).strip()]
            except Exception:
                key_tasks = []
        if key_tasks and not getattr(args, "skip_dev_judge", False):
            meta_base = os.environ.get(pack.meta_llm.api_base_env, "").strip() or pack.meta_llm.default_api_base
            meta_key = os.environ.get(pack.meta_llm.api_key_env, "").strip() or os.environ.get("OPENAI_API_KEY", "").strip()
            jmodel = str(getattr(args, "judge_model", "") or "") or pack.meta_llm.judge_model
            dev_judge_out = runs_dir / f"dev-judge-{rev}.json"
            dev_judge: dict[str, Any] | None = None
            if meta_key:
                price_book = _load_json(pack.host.price_file) if pack.host.price_file.is_file() else None
                dev_judge = judge_holdout_pair(
                    orig_summary_path=orig_exec_p,
                    rel_summary_path=cand_exec_p,
                    suite_dir=pack.datasets_dir / skill / "dev" / "execution",
                    model=jmodel,
                    base_url=meta_base,
                    api_key=meta_key,
                    max_attempts=args.attempts,
                    price_book=price_book,
                    tasks=key_tasks,
                )
                dev_judge_out.write_text(json.dumps(dev_judge, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            elif pack.host.resolved_backend() == "wsl":
                ex = make_executor(pack.host)
                r_root = ex.remote_root
                r_runs = f"{r_root}/{_skill_runs_rel(pack, skill)}"
                r_orig = f"{r_runs}/{orig_exec_p.parent.name}/summary.json"
                r_cand = f"{r_runs}/{cand_exec_p.parent.name}/summary.json"
                r_suite = f"{r_root}/packs/{pack.name}/datasets/{skill}/dev/execution"
                r_out = f"{r_runs}/dev-judge-{rev}.json"
                cmd_parts = [
                    f"{pack.host.venv_dir}/bin/python",
                    "-m",
                    "skill_rsi.evaluation.judge",
                    "--holdout-exec-orig",
                    r_orig,
                    "--holdout-exec-rel",
                    r_cand,
                    "--suite-dir",
                    r_suite,
                    "--model",
                    jmodel,
                    "--max-attempts",
                    str(args.attempts),
                    "--price-file",
                    f"{r_root}/configs/model-prices.json",
                    "--api-base-env",
                    pack.meta_llm.api_base_env,
                    "--api-key-env",
                    pack.meta_llm.api_key_env,
                    "--default-api-base",
                    pack.meta_llm.default_api_base,
                    "--tasks",
                    ",".join(key_tasks),
                    "--out",
                    r_out,
                ]
                ex.run_bash(f"{_meta_secrets_source_cmd(pack)}PYTHONPATH={r_root} {shlex.join(cmd_parts)}")
                ex.pull_file(r_out, dev_judge_out)
                dev_judge = _load_json(dev_judge_out)
            else:
                print(f"[DEV_JUDGE] 跳过关键产物匿名对照（缺少环境变量 {pack.meta_llm.api_key_env}）")

            if dev_judge is not None:
                regs = dev_judge.get("reproducible_regressions") or []
                print(
                    f"[DEV_JUDGE] {rev}: pairs={dev_judge['total_pairs']} score={dev_judge['quality_score']} "
                    f"regressions={regs} -> {dev_judge_out}"
                )
                if regs:
                    judge_ok = False

        return 0 if (gate["verdict_code"] == "adopt" and judge_ok) else 1

    if args.dev_action == "optimize":
        rev = _resolve_rev_arg(args, required=True)
        orig_dir = pack.resolve_upstream_skill_dir(skill)
        out_cand_dir = pack.candidates_dir / skill / rev
        runs_dir = _local_skill_runs_dir(pack, skill)
        seed_rev = str(getattr(args, "seed_revision", "") or "").strip()
        seed_dir = pack.resolve_candidate_dir(skill, seed_rev) if seed_rev else None
        diag_arg = str(getattr(args, "diagnosis", "") or "").strip()
        if diag_arg:
            diag_p = Path(diag_arg) if Path(diag_arg).is_file() else (runs_dir / diag_arg)
        else:
            cand_diag = runs_dir / f"diagnosis-{seed_rev or rev}.json"
            diag_p = cand_diag if cand_diag.is_file() else None

        manifest_p = pack.datasets_dir / skill / "manifest.json"
        anchors = list(_load_json(manifest_p).get("required_anchors") or []) if manifest_p.is_file() else []
        goal = resolve_skill_goal(pack, skill)

        plugin_cmd = str(getattr(args, "plugin_cmd", "") or "").strip()
        if plugin_cmd:
            plugin = ExternalOptimizerPlugin(plugin_cmd)
            res = plugin.optimize(
                skill=skill,
                orig_dir=orig_dir,
                out_cand_dir=out_cand_dir,
                revision=rev,
                diagnosis_path=diag_p,
                seed_cand_dir=seed_dir,
                extra={
                    "required_anchors": anchors,
                    "goal_mode": goal.goal_mode,
                    "max_chars_budget": goal.max_chars_budget,
                },
            )
            print(f"[DEV_OPTIMIZE] strategy={res.strategy_name} candidate={res.candidate_dir}")
            return 0
        print(
            "内置 L4 改写默认采用人工/Agent 线性改写或内置 GEPA（请运行 `skill-rsi evolve` 或传入 `--plugin-cmd` 调用外部改写器）。"
        )
        return 0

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
    sync_pack_workspace(ex, pack, skill=args.skill, include_holdout=False)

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
        "-m",
        "skill_rsi.workflow.orchestrator",
        "--remote-evolve",
        "--runners-root",
        f"{r_root}/runners",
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
    diag_arg = str(getattr(args, "diagnosis", "") or "").strip()
    if diag_arg:
        cmd_parts.extend(["--diagnosis", f"{r_runs_base}/{Path(diag_arg).name}" if not diag_arg.startswith("/") else diag_arg])

    secrets_src = _meta_secrets_source_cmd(pack)
    if getattr(args, "tasks", ""):
        cmd_parts.extend(["--tasks", args.tasks])
    ex.run_bash(f"{secrets_src}PYTHONPATH={r_root} {shlex.join(cmd_parts)}")

    local_cand = pack.candidates_dir / args.skill / args.run_id
    local_work = _local_skill_runs_dir(pack, args.skill) / args.run_id
    ex.pull_dir(r_out_cand, local_cand)
    ex.pull_file(f"{r_work}/evolution_trace.json", local_work / "evolution_trace.json")
    ex.pull_file(f"{r_work}/winner.SKILL.md.diff", local_work / "winner.SKILL.md.diff")
    print(f"[EVOLVE_PULLED] 已拉回 GEPA 胜出候选至 {local_cand}，演化记录至 {local_work}")
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    pack = _load_pack_from_args(args)
    lock_ok, lock_msg = verify_holdout_lock(pack, args.skill)
    if not lock_ok:
        raise RuntimeError(lock_msg)

    orig_dir = pack.resolve_upstream_skill_dir(args.skill)
    rel_dir = pack.resolve_release_dir(args.skill, args.version)
    goal = resolve_skill_goal(pack, args.skill)
    base_chars = int(measure_skill_text(orig_dir)["total_chars"])
    cand_chars = int(measure_skill_text(rel_dir)["total_chars"])
    if goal.goal_mode == "prune" and cand_chars > base_chars:
        raise RuntimeError(f"冻结版本字符数 ({cand_chars}) 超过原版 ({base_chars})，拒绝启动留出终验。")
    if goal.max_chars_budget is not None and cand_chars > goal.max_chars_budget:
        raise RuntimeError(f"冻结版本字符数 ({cand_chars}) 超过字符预算 ({goal.max_chars_budget})，拒绝启动留出终验。")

    ex = make_executor(pack.host)
    sync_pack_workspace(ex, pack, skill=args.skill, include_holdout=True)

    r_root = ex.remote_root
    r_pack = f"{r_root}/packs/{pack.name}"
    r_jobs = f"{r_root}/{_skill_runs_rel(pack, args.skill)}"
    tag = args.version

    inv_exec = resolve_harbor_agent_invocation(pack.target, track="execution", early_stop=False)
    inv_trig = resolve_harbor_agent_invocation(pack.target, track="trigger", early_stop=True)
    common_flags = _common_remote_flags(pack, inv_exec)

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
    sync_pack_workspace(ex, pack, skill=args.skill, include_holdout=True)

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
    judge_path = runs_dir / f"holdout-judge-{tag}.json"

    export_review_pack(
        skill=args.skill,
        version=tag,
        original_dir=orig_dir,
        release_dir=rel_dir,
        holdout_exec_orig=runs_dir / f"holdout-execution-original-{tag}" / "summary.json",
        holdout_exec_rel=runs_dir / f"holdout-execution-release-{tag}" / "summary.json",
        holdout_trig_orig=runs_dir / f"holdout-trigger-original-{tag}" / "summary.json",
        holdout_trig_rel=runs_dir / f"holdout-trigger-release-{tag}" / "summary.json",
        gate_json=runs_dir / f"holdout-gate-{tag}.json",
        change_summary=args.change_summary,
        out_dir=out_dir,
        judge_json=judge_path if judge_path.is_file() else None,
        pack_name=pack.name,
        upstream_commit=pack.upstream_commit,
        host_label=host_lbl,
        agent_label=f"{pack.target.preset} ({inv['agent_spec']})",
        model_label=pack.target.model,
        fingerprint=pack.target.fingerprint,
        price_label="configs/model-prices.json",
        image=pack.base_image,
        image_digest=pack.base_image_digest,
    )
    return 0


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
        print(f"提示：如已审阅留出集详情并拟继续改写，请先运行 `skill-rsi dataset rotate-holdout --workspace {pack.pack_dir} --skill {args.skill}`。")
    elif args.verdict == "adopt":
        print(f"下一步：可运行 `skill-rsi deliver --workspace {pack.pack_dir} --skill {args.skill} --version {args.version}` 导出只读安全补丁包。")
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
    sync_pack_workspace(ex, pack, include_all_releases=True, include_holdout=False)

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


_COMMAND_HANDLERS = {
    "env": cmd_env,
    "image": cmd_image,
    "workspace": cmd_pack,
    "pack": cmd_pack,
    "status": cmd_status,
    "dataset": cmd_skill,
    "skill": cmd_skill,
    "static-gate": cmd_static_gate,
    "preflight": cmd_preflight,
    "sync": cmd_sync,
    "freeze": cmd_freeze,
    "run": cmd_run,
    "dev": cmd_dev,
    "diagnose": cmd_diagnose,
    "evolve": cmd_evolve,
    "accept": cmd_accept,
    "judge": cmd_judge,
    "export": cmd_export,
    "ship": cmd_ship,
    "decide": cmd_decide,
    "deliver": cmd_deliver,
    "batch-matrix": cmd_batch_matrix,
}


def dispatch_cli(args: argparse.Namespace) -> int:
    handler = _COMMAND_HANDLERS.get(str(getattr(args, "cmd", "")))
    if handler is None:
        raise ValueError(f"未知命令: {getattr(args, 'cmd', '')!r}")
    return int(handler(args))


def _remote_evolve_entry(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Remote L5 GEPA host entry.")
    parser.add_argument("--remote-evolve", action="store_true")
    parser.add_argument("--runners-root", type=Path, required=True)
    parser.add_argument("--skill", required=True)
    parser.add_argument("--orig-dir", type=Path, required=True)
    parser.add_argument("--seed-cand-dir", type=Path, default=None)
    parser.add_argument("--dev-exec-suite", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--out-cand-dir", type=Path, required=True)
    parser.add_argument("--run-id", default="v1-gepa")
    parser.add_argument("--reflect-model", default="deepseek-reasoner")
    parser.add_argument("--max-rounds", type=int, default=4)
    parser.add_argument("--minibatch-size", type=int, default=2)
    parser.add_argument("--max-edits", type=int, default=3)
    parser.add_argument("--concurrent", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--seed-summary", type=Path, default=None)
    parser.add_argument("--diagnosis", type=Path, default=None)
    parser.add_argument("--no-lock-frontmatter", action="store_true")
    parser.add_argument("--meta-api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--meta-api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--meta-default-api-base", default="https://api.deepseek.com/v1")
    parser.add_argument("--base-image", default="skill-harness/base-agent:latest")
    parser.add_argument("--container-ro-root", default="")
    parser.add_argument("--preserve-ro-subdirs", default="")
    parser.add_argument("--agent-spec", default="preinstalled_opencode:PreinstalledOpenCode")
    parser.add_argument("--eval-model", default="deepseek-compat/deepseek-flash")
    parser.add_argument("--ak", action="append", default=[])
    parser.add_argument("--api-base-env", default="OPENAI_BASE_URL")
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--default-api-base", default="https://api.deepseek.com/v1")
    parser.add_argument("--secrets-file", default="")
    parser.add_argument("--venv-dir", default="/srv/pilot/venv")
    parser.add_argument("--price-file", default="/srv/pilot/configs/model-prices.json")
    parser.add_argument("--container-uid", type=int, default=1000)
    args = parser.parse_args(argv)

    base_url = (
        os.environ.get(args.meta_api_base_env)
        or os.environ.get("OPENAI_BASE_URL")
        or args.meta_default_api_base
    )
    api_key = (
        os.environ.get(args.meta_api_key_env)
        or os.environ.get("OPENAI_API_KEY")
        or ""
    )
    if not base_url or not api_key:
        print(f"错误：缺少反思模型 {args.meta_api_base_env} / {args.meta_api_key_env} 环境变量。", file=sys.stderr)
        return 2

    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    anchors = list(manifest.get("required_anchors") or [])
    run_gepa_evolution(
        skill_name=args.skill,
        orig_dir=args.orig_dir,
        seed_cand_dir=args.seed_cand_dir,
        dev_exec_suite=args.dev_exec_suite,
        required_anchors=anchors,
        work_dir=args.work_dir,
        out_cand_dir=args.out_cand_dir,
        run_id=args.run_id,
        reflect_model=args.reflect_model,
        base_url=base_url,
        api_key=api_key,
        max_rounds=args.max_rounds,
        minibatch_size=args.minibatch_size,
        max_edits=args.max_edits,
        concurrent=args.concurrent,
        seed=args.seed,
        seed_summary_path=args.seed_summary,
        diagnosis_path=args.diagnosis,
        lock_frontmatter=not args.no_lock_frontmatter,
        eval_kwargs={
            "runners_root": args.runners_root,
            "base_image": args.base_image,
            "container_ro_root": args.container_ro_root,
            "preserve_ro_subdirs": args.preserve_ro_subdirs,
            "agent_spec": args.agent_spec,
            "model_name": args.eval_model,
            "agent_aks": args.ak,
            "api_base_env": args.api_base_env,
            "api_key_env": args.api_key_env,
            "default_api_base": args.default_api_base,
            "secrets_file": args.secrets_file,
            "venv_dir": args.venv_dir,
            "price_file": args.price_file,
            "container_uid": args.container_uid,
        },
        eval_fn=_runner_execution_eval_fn,
        reflect_fn=call_reflector_llm,
    )
    return 0


if __name__ == "__main__":
    if "--remote-evolve" in sys.argv[1:]:
        sys.exit(_remote_evolve_entry(sys.argv[1:]))
    sys.exit(0)
