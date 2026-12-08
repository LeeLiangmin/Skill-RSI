"""L2 Suite runner & evidence collection helpers (no evaluation/strategies/workflow dependencies)."""

from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path
from typing import Any, Callable

from skill_rsi.core.defaults import DEFAULT_API_BASE, DEFAULT_SUBJECT_MODEL, DEFAULT_SUBJECT_PRESET
from skill_rsi.core.models import PackConfig, slugify_fingerprint
from skill_rsi.runtime.agents import resolve_harbor_agent_invocation
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace

DEFAULT_FINGERPRINT = slugify_fingerprint(DEFAULT_SUBJECT_PRESET, DEFAULT_SUBJECT_MODEL)


def skill_runs_rel(pack: PackConfig, skill: str) -> str:
    """Isolate runs by `<agent>__<model>` when non-default target is selected."""
    fp = pack.target.fingerprint
    if fp == DEFAULT_FINGERPRINT:
        return f"packs/{pack.name}/runs/{skill}"
    return f"packs/{pack.name}/runs/{fp}/{skill}"


def local_skill_runs_dir(pack: PackConfig, skill: str) -> Path:
    fp = pack.target.fingerprint
    if fp == DEFAULT_FINGERPRINT:
        return pack.runs_dir / skill
    return pack.runs_dir / fp / skill


def local_skill_exports_dir(pack: PackConfig, skill: str) -> Path:
    fp = pack.target.fingerprint
    if fp == DEFAULT_FINGERPRINT:
        return pack.exports_dir / skill
    return pack.exports_dir / fp / skill


def common_remote_flags(pack: PackConfig, inv: dict[str, Any]) -> list[str]:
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


def meta_secrets_source_cmd(pack: PackConfig) -> str:
    sec = pack.meta_llm.secrets_env_file.strip() or pack.host.secrets_env_file.strip()
    if not sec:
        return ""
    return f"if [ -f {sec!r} ]; then set -a && . {sec!r} && set +a; fi\n"


def job_name(split: str, track: str, arm_tag: str, tag: str = "") -> str:
    """运行目录名的唯一生成规则：`<split>-<track>-<arm>[-<tag>]`。

    dev 上 `tag` 为 attempts>1 时的 `Nx`；留出集上为版本号（如 `holdout-execution-release-v1`）。
    """
    return f"{split}-{track}-{arm_tag}-{tag}" if tag else f"{split}-{track}-{arm_tag}"


_job_name = job_name  # run_single_suite 的参数名 job_name 会遮蔽同名函数


def find_best_local_job(runs_dir: Path, candidates: list[str]) -> Path | None:
    for name in candidates:
        p = runs_dir / name / "summary.json"
        if p.is_file():
            return p
    return None


def run_single_suite(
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
    *,
    executor_factory: Callable[..., Any] = make_executor,
    sync_fn: Callable[..., int] = sync_pack_workspace,
) -> Path:
    pack.resolve_upstream_skill_dir(skill)
    include_holdout = split == "holdout"
    ex = executor_factory(pack.host)
    if sync_first:
        sync_fn(ex, pack, skill=skill, include_holdout=include_holdout)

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

    computed_job = job_name or _job_name(split, track, arm_tag, tag)
    r_jobs_dir = f"{r_root}/{skill_runs_rel(pack, skill)}"

    inv = resolve_harbor_agent_invocation(
        pack.target,
        track=track,
        early_stop=not no_early_stop,
    )
    common_flags = common_remote_flags(pack, inv)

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
    local_job_dir = local_skill_runs_dir(pack, skill) / computed_job
    local_summary = local_job_dir / "summary.json"
    ex.pull_file(f"{r_jobs_dir}/{computed_job}/summary.json", local_summary)
    if track == "execution":
        pulled_art = ex.pull_dir(f"{r_jobs_dir}/{computed_job}/artifacts", local_job_dir / "artifacts")
        if pulled_art:
            print(f"[PULLED] {local_job_dir / 'artifacts'}")
    print(f"[PULLED] {local_summary}")
    return local_summary


def runner_execution_eval_fn(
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
    model_name: str = DEFAULT_SUBJECT_MODEL,
    agent_aks: list[str] | None = None,
    api_base_env: str = "OPENAI_BASE_URL",
    api_key_env: str = "OPENAI_API_KEY",
    default_api_base: str = DEFAULT_API_BASE,
    secrets_file: str = "",
    venv_dir: str = "/srv/pilot/venv",
    price_file: str = "/srv/pilot/configs/model-prices.json",
    container_uid: int = 1000,
) -> dict[str, Any]:
    """Container-backed execution evaluator callback injected into L4 GEPA optimizer."""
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
