#!/usr/bin/env python3
"""Host unified CLI for skill-prune-harness (Spec S-8).

Provides BOM-free LF-normalized Windows <-> WSL2 (`RustPilot`) synchronization and
standardized lifecycle commands:
  - static-gate
  - preflight
  - sync
  - run
  - evolve
  - freeze
  - accept
  - judge
  - export
  - batch-matrix
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WSL_DISTRO = "RustPilot"
REMOTE_ROOT = "/srv/pilot"
TEXT_SUFFIXES = {
    ".py",
    ".sh",
    ".md",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".rs",
    ".lock",
    ".txt",
    ".cfg",
}


def resolve_upstream_skill_dir(skill: str) -> tuple[str, Path]:
    for pack in ("engineer-pack", "expert-pack"):
        p = REPO_ROOT / "rustbot" / pack / skill
        if p.is_dir():
            return pack, p
    raise FileNotFoundError(f"未在 rustbot/{{engineer-pack,expert-pack}} 中找到技能: {skill}")


def resolve_local_candidate_path(skill: str, cand_arg: str) -> Path:
    p = Path(cand_arg)
    if p.is_dir():
        return p.resolve()
    by_cand = REPO_ROOT / "candidates" / skill / cand_arg
    if by_cand.is_dir():
        return by_cand.resolve()
    raise FileNotFoundError(f"未找到候选目录: {cand_arg} (亦不存在 {by_cand})")


def resolve_local_release_path(skill: str, ver_arg: str) -> Path:
    p = Path(ver_arg)
    if p.is_dir():
        return p.resolve()
    by_rel = REPO_ROOT / "releases" / skill / ver_arg
    if by_rel.is_dir():
        return by_rel.resolve()
    raise FileNotFoundError(f"未找到冻结版本目录: {ver_arg} (亦不存在 {by_rel})")


def wsl_run(bash_script: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    payload = ("set -euo pipefail\n" + bash_script.replace("\r\n", "\n") + "\n").encode("utf-8")
    proc = subprocess.run(
        ["wsl.exe", "-d", WSL_DISTRO, "-u", "root", "--exec", "/usr/bin/bash", "-s"],
        input=payload,
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"WSL 命令退出码非零: {proc.returncode}")
    return proc


def wsl_pull_file(remote_path: str, local_path: Path) -> None:
    proc = subprocess.run(
        ["wsl.exe", "-d", WSL_DISTRO, "-u", "root", "--exec", "/usr/bin/cat", remote_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"无法从 RustPilot 拉取 {remote_path}: {err}")
    local_path.parent.mkdir(parents=True, exist_ok=True)
    # Strip any accidental UTF-8 BOM and normalize LF
    raw = proc.stdout
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    local_path.write_bytes(raw.replace(b"\r\n", b"\n"))


def wsl_pull_dir(remote_dir: str, local_dir: Path) -> bool:
    """Pull a remote directory from RustPilot via BOM-free tar stream if it exists."""
    proc = subprocess.run(
        [
            "wsl.exe",
            "-d",
            WSL_DISTRO,
            "-u",
            "root",
            "--exec",
            "/usr/bin/bash",
            "-lc",
            f"if [ -d {remote_dir!r} ]; then tar -cf - -C {remote_dir!r} .; else exit 44; fi",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode == 44:
        return False
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"无法从 RustPilot 拉取目录 {remote_dir}: {err}")

    if local_dir.exists():
        shutil.rmtree(local_dir)
    local_dir.mkdir(parents=True, exist_ok=True)

    local_root_res = local_dir.resolve()
    with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode="r:*") as tar:
        for member in tar.getmembers():
            rel = member.name.lstrip("./")
            if not rel:
                continue
            target = (local_dir / rel).resolve()
            if local_root_res not in target.parents and target != local_root_res:
                continue
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                fobj = tar.extractfile(member)
                if fobj is None:
                    continue
                data = fobj.read()
                if data.startswith(b"\xef\xbb\xbf"):
                    data = data[3:]
                if target.suffix.lower() in TEXT_SUFFIXES or target.name in {"Dockerfile", "Makefile"}:
                    data = data.replace(b"\r\n", b"\n")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
    return True


def _add_normalized_tree_to_tar(tar: tarfile.TarFile, src_dir: Path, arc_prefix: str) -> None:
    for p in sorted(src_dir.rglob("*")):
        if "__pycache__" in p.parts or p.name == ".gitkeep":
            continue
        rel = p.relative_to(src_dir).as_posix()
        arcname = f"{arc_prefix}/{rel}".strip("/")
        if p.is_dir():
            ti = tarfile.TarInfo(name=arcname)
            ti.type = tarfile.DIRTYPE
            ti.mode = 0o755
            tar.addfile(ti)
            continue
        data = p.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            data = data[3:]
        if p.suffix.lower() in TEXT_SUFFIXES or p.name in {"Dockerfile", "Makefile"}:
            data = data.replace(b"\r\n", b"\n")
        ti = tarfile.TarInfo(name=arcname)
        ti.size = len(data)
        ti.mode = 0o755 if p.suffix == ".sh" or p.name == "test.sh" else 0o644
        tar.addfile(ti, io.BytesIO(data))


def sync_to_wsl(skill: str | None = None, include_all_releases: bool = False) -> None:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        _add_normalized_tree_to_tar(tar, REPO_ROOT / "scripts", "scripts")
        _add_normalized_tree_to_tar(tar, REPO_ROOT / "configs", "configs")
        if skill:
            for sub in ("datasets", "candidates", "releases"):
                sdir = REPO_ROOT / sub / skill
                if sdir.is_dir():
                    _add_normalized_tree_to_tar(tar, sdir, f"{sub}/{skill}")
        if include_all_releases and (REPO_ROOT / "releases").is_dir():
            _add_normalized_tree_to_tar(tar, REPO_ROOT / "releases", "releases")

    tar_bytes = buf.getvalue()
    proc = subprocess.run(
        [
            "wsl.exe",
            "-d",
            WSL_DISTRO,
            "-u",
            "root",
            "--exec",
            "/usr/bin/bash",
            "-lc",
            f"mkdir -p {REMOTE_ROOT} && tar -xf - -C {REMOTE_ROOT} && rm -f {REMOTE_ROOT}/scripts/run_workflow_suite.sh {REMOTE_ROOT}/scripts/run_val_pair.sh",
        ],
        input=tar_bytes,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"同步至 RustPilot 失败 (exit={proc.returncode})")
    print(f"[SYNC] 已无 BOM 同步至 {WSL_DISTRO}:{REMOTE_ROOT} (bytes={len(tar_bytes):,})")


def cmd_static_gate(args: argparse.Namespace) -> int:
    _, orig_dir = resolve_upstream_skill_dir(args.skill)
    cand_dir = Path(args.candidate).resolve() if Path(args.candidate).is_dir() else resolve_local_candidate_path(args.skill, args.candidate)
    manifest_p = REPO_ROOT / "datasets" / args.skill / "manifest.json"
    anchor_args: list[str] = []
    if manifest_p.is_file():
        for a in json.loads(manifest_p.read_text(encoding="utf-8")).get("required_anchors") or []:
            anchor_args.extend(["--anchor", str(a)])
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "check_static_gate.py"), str(cand_dir), "--baseline", str(orig_dir), *anchor_args]
    return subprocess.call(cmd)


def cmd_preflight(args: argparse.Namespace) -> int:
    _, orig_dir = resolve_upstream_skill_dir(args.skill)
    ds_dir = REPO_ROOT / "datasets" / args.skill
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / "preflight_skill.py"), "--skill", args.skill]
    if ds_dir.is_dir() and any(p.name != ".gitkeep" for p in ds_dir.iterdir()):
        cmd.extend(["--datasets-dir", str(ds_dir)])
    if args.candidate:
        cpath = (
            Path(args.candidate).resolve()
            if Path(args.candidate).is_dir()
            else resolve_local_candidate_path(args.skill, args.candidate)
        )
        cmd.extend(["--candidate", str(cpath), "--baseline", str(orig_dir)])
    return subprocess.call(cmd)


def cmd_sync(args: argparse.Namespace) -> int:
    sync_to_wsl(skill=args.skill or None, include_all_releases=args.all_releases)
    return 0


def cmd_freeze(args: argparse.Namespace) -> int:
    _, orig_dir = resolve_upstream_skill_dir(args.skill)
    cand_dir = resolve_local_candidate_path(args.skill, args.candidate)
    rc = subprocess.call(
        [sys.executable, str(REPO_ROOT / "scripts" / "check_static_gate.py"), str(cand_dir), "--baseline", str(orig_dir)]
    )
    if rc != 0:
        print("ERROR: 静态门未通过，禁止冻结。", file=sys.stderr)
        return rc
    if (cand_dir / "scripts").exists():
        print("ERROR: 候选目录包含 scripts/，禁止冻结。", file=sys.stderr)
        return 1

    dst = REPO_ROOT / "releases" / args.skill / args.version
    if dst.exists():
        if not args.force:
            print(f"ERROR: 冻结目录已存在 ({dst})，如需覆盖请显式传 --force。", file=sys.stderr)
            return 1
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(cand_dir, dst)
    # Remove开发期临时 CHANGELOG 以免计入发布包字符数（保留在 candidates/ 中备查）
    changelog_in_rel = dst / "CHANGELOG.md"
    if changelog_in_rel.is_file() and not (orig_dir / "CHANGELOG.md").is_file():
        changelog_in_rel.unlink()
    print(f"[FREEZE] 已锁定冻结版本: {dst}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    pack, _ = resolve_upstream_skill_dir(args.skill)
    sync_to_wsl(skill=args.skill)

    arm_flag = ""
    arm_tag = args.arm
    if args.arm == "no-skill":
        if args.track == "trigger":
            raise ValueError("trigger 评测不支持 --arm no-skill")
        arm_flag = "--no-skill"
    elif args.arm == "candidate":
        if not args.candidate:
            raise ValueError("--arm candidate 必须指定 --candidate")
        cand_dir = resolve_local_candidate_path(args.skill, args.candidate)
        arm_tag = cand_dir.name
        arm_flag = f"--skill-dir {REMOTE_ROOT}/candidates/{args.skill}/{cand_dir.name}"
    elif args.arm == "release":
        ver = args.version or "v1"
        resolve_local_release_path(args.skill, ver)
        arm_tag = f"release-{ver}"
        arm_flag = f"--skill-dir {REMOTE_ROOT}/releases/{args.skill}/{ver}"

    job_name = args.job_name or f"{args.split}-{args.track}-{arm_tag}-{args.tag}"
    remote_jobs_dir = f"{REMOTE_ROOT}/runs/{args.skill}"

    if args.track == "trigger":
        conc = args.concurrent or 8
        es = "--no-early-stop" if args.no_early_stop else f"--early-stop --max-steps {args.max_steps}"
        script_call = (
            f"{REMOTE_ROOT}/scripts/run_trigger_suite.sh "
            f"--evals {REMOTE_ROOT}/datasets/{args.skill}/{args.split}/trigger/evals.json "
            f"--job-name {job_name} --skill-pack {pack} {arm_flag} "
            f"--attempts {args.attempts} --concurrent {conc} {es} "
            f"--jobs-dir {remote_jobs_dir}"
        )
    else:
        conc = args.concurrent or 4
        inc = " ".join(f"--include-task {t}" for t in (args.include_task or []))
        script_call = (
            f"{REMOTE_ROOT}/scripts/run_execution_suite.sh "
            f"--suite {REMOTE_ROOT}/datasets/{args.skill}/{args.split}/execution "
            f"--job-name {job_name} --skill-name {args.skill} --skill-pack {pack} {arm_flag} "
            f"--attempts {args.attempts} --concurrent {conc} {inc} "
            f"--jobs-dir {remote_jobs_dir}"
        )

    wsl_run(script_call)
    local_job_dir = REPO_ROOT / "runs" / args.skill / job_name
    local_summary = local_job_dir / "summary.json"
    wsl_pull_file(f"{remote_jobs_dir}/{job_name}/summary.json", local_summary)
    if args.track == "execution":
        pulled_art = wsl_pull_dir(f"{remote_jobs_dir}/{job_name}/artifacts", local_job_dir / "artifacts")
        if pulled_art:
            print(f"[PULLED] {local_job_dir / 'artifacts'}")
    print(f"[PULLED] {local_summary}")
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    from check_static_gate import measure_skill_text

    pack, orig_dir = resolve_upstream_skill_dir(args.skill)
    rel_dir = resolve_local_release_path(args.skill, args.version)
    base_chars = int(measure_skill_text(orig_dir)["total_chars"])
    cand_chars = int(measure_skill_text(rel_dir)["total_chars"])
    if cand_chars > base_chars:
        raise RuntimeError(f"冻结版本字符数 ({cand_chars}) 超过原版 ({base_chars})，拒绝启动留出终验。")

    sync_to_wsl(skill=args.skill)
    tag = args.version
    skip_flags = []
    if args.skip_trigger_original:
        skip_flags.append("--skip-trigger-original")
    if args.skip_exec_original:
        skip_flags.append("--skip-exec-original")

    wsl_run(
        f"{REMOTE_ROOT}/scripts/run_holdout_pair.sh "
        f"--skill-name {args.skill} --skill-pack {pack} "
        f"--skill-dir {REMOTE_ROOT}/releases/{args.skill}/{args.version} "
        f"--tag {tag} --attempts {args.attempts} "
        f"--exec-concurrent {args.exec_concurrent} --trig-concurrent {args.trig_concurrent} "
        f"--cand-chars {cand_chars} --base-chars {base_chars} "
        + " ".join(skip_flags)
    )

    remote_jobs = f"{REMOTE_ROOT}/runs/{args.skill}"
    local_runs = REPO_ROOT / "runs" / args.skill
    for jname in (
        f"holdout-trigger-original-{tag}",
        f"holdout-trigger-release-{tag}",
        f"holdout-execution-original-{tag}",
        f"holdout-execution-release-{tag}",
    ):
        wsl_pull_file(f"{remote_jobs}/{jname}/summary.json", local_runs / jname / "summary.json")
    for exec_jname in (
        f"holdout-execution-original-{tag}",
        f"holdout-execution-release-{tag}",
    ):
        wsl_pull_dir(f"{remote_jobs}/{exec_jname}/artifacts", local_runs / exec_jname / "artifacts")
    wsl_pull_file(f"{remote_jobs}/holdout-gate-{tag}.json", local_runs / f"holdout-gate-{tag}.json")
    print(f"[ACCEPT_DONE] 已拉回全部留出终验汇总与试次产物至 {local_runs}")
    return 0


def cmd_evolve(args: argparse.Namespace) -> int:
    """Run optional GEPA reflective evolution on dev/execution inside RustPilot and pull winning candidate."""
    pack, local_orig_dir = resolve_upstream_skill_dir(args.skill)
    seed_cand_name = ""
    if args.seed_candidate:
        seed_cand_local = resolve_local_candidate_path(args.skill, args.seed_candidate)
        seed_cand_name = seed_cand_local.name
        if seed_cand_name == args.run_id:
            raise ValueError(f"--run-id ({args.run_id}) 不能与输入种子候选名 ({seed_cand_name}) 相同")

    cmd_sync(argparse.Namespace(skill=args.skill, all_releases=False))

    run_id = args.run_id
    r_orig = f"{REMOTE_ROOT}/staged/orig-{args.skill}"
    r_suite = f"{REMOTE_ROOT}/datasets/{args.skill}/dev/execution"
    r_manifest = f"{REMOTE_ROOT}/datasets/{args.skill}/manifest.json"
    r_work = f"{REMOTE_ROOT}/runs/{args.skill}/{run_id}"
    r_out_cand = f"{REMOTE_ROOT}/candidates/{args.skill}/{run_id}"

    # Push upstream original skill into staged/ for static-gate baseline comparison
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        _add_normalized_tree_to_tar(tar, local_orig_dir, f"staged/orig-{args.skill}")
    subprocess.run(
        [
            "wsl.exe",
            "-d",
            WSL_DISTRO,
            "-u",
            "root",
            "--exec",
            "/usr/bin/bash",
            "-lc",
            f"rm -rf {r_orig} && mkdir -p {REMOTE_ROOT}/staged && tar -xf - -C {REMOTE_ROOT}",
        ],
        input=buf.getvalue(),
        check=True,
    )

    extra_flags: list[str] = []
    if seed_cand_name:
        extra_flags.append(f"--seed-cand-dir {REMOTE_ROOT}/candidates/{args.skill}/{seed_cand_name}")
    if args.reuse_seed_job:
        extra_flags.append(f"--seed-summary {REMOTE_ROOT}/runs/{args.skill}/{args.reuse_seed_job}/summary.json")

    wsl_run(
        f"set -a && source /root/.pilot-secrets/deepseek.env && set +a\n"
        f"PYTHONPATH={REMOTE_ROOT}/scripts /srv/pilot/venv/bin/python {REMOTE_ROOT}/scripts/evolve_gepa.py "
        f"--skill {args.skill} "
        f"--skill-pack {pack} "
        f"--orig-dir {r_orig} "
        f"--dev-exec-suite {r_suite} "
        f"--manifest {r_manifest} "
        f"--work-dir {r_work} "
        f"--out-cand-dir {r_out_cand} "
        f"--run-id {run_id} "
        f"--reflect-model {args.reflect_model} "
        f"--max-rounds {args.max_rounds} "
        f"--minibatch-size {args.minibatch_size} "
        f"--concurrent {args.concurrent} "
        + " ".join(extra_flags)
    )

    local_cand = REPO_ROOT / "candidates" / args.skill / run_id
    local_work = REPO_ROOT / "runs" / args.skill / run_id
    wsl_pull_dir(r_out_cand, local_cand)
    wsl_pull_file(f"{r_work}/evolution_trace.json", local_work / "evolution_trace.json")
    wsl_pull_file(f"{r_work}/winner.SKILL.md.diff", local_work / "winner.SKILL.md.diff")
    print(f"[EVOLVE_PULLED] 已拉回 GEPA 胜出候选至 {local_cand}，演化记录至 {local_work}")
    return 0


def cmd_judge(args: argparse.Namespace) -> int:
    """Run optional blind pairwise A/B LLM judge on holdout execution artifacts inside RustPilot."""
    cmd_sync(argparse.Namespace(skill=args.skill, all_releases=False))
    tag = args.version
    r_runs = f"{REMOTE_ROOT}/runs/{args.skill}"
    r_orig = f"{r_runs}/holdout-execution-original-{tag}/summary.json"
    r_rel = f"{r_runs}/holdout-execution-release-{tag}/summary.json"
    r_suite = f"{REMOTE_ROOT}/datasets/{args.skill}/holdout/execution"
    r_out = f"{r_runs}/holdout-judge-{tag}.json"
    wsl_run(
        f"set -a && source /root/.pilot-secrets/deepseek.env && set +a\n"
        f"/srv/pilot/venv/bin/python {REMOTE_ROOT}/scripts/judge_artifacts.py "
        f"--holdout-exec-orig {r_orig} "
        f"--holdout-exec-rel {r_rel} "
        f"--suite-dir {r_suite} "
        f"--model {args.judge_model} "
        f"--max-attempts {args.max_attempts} "
        f"--price-file {REMOTE_ROOT}/configs/deepseek-prices.json "
        f"--out {r_out}"
    )
    local_out = REPO_ROOT / "runs" / args.skill / f"holdout-judge-{tag}.json"
    wsl_pull_file(r_out, local_out)
    print(f"[JUDGE_PULLED] 已拉回双盲产物质量评审结果至 {local_out}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    _, orig_dir = resolve_upstream_skill_dir(args.skill)
    rel_dir = resolve_local_release_path(args.skill, args.version)
    tag = args.version
    runs_dir = REPO_ROOT / "runs" / args.skill
    out_dir = REPO_ROOT / "exports" / args.skill / tag
    cmd = [
        sys.executable,
        str(REPO_ROOT / "scripts" / "export_review_pack.py"),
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
    evals_path = Path(args.evals).resolve()
    if not evals_path.is_file():
        raise FileNotFoundError(f"未找到全局路由矩阵 evals.json: {evals_path}")

    # Assemble overlay of all adopted releases/<skill>/<version>/
    overlay_local = REPO_ROOT / "runs" / "_batch_matrix_staging" / args.tag
    if overlay_local.exists():
        shutil.rmtree(overlay_local)
    overlay_local.mkdir(parents=True, exist_ok=True)

    rel_root = REPO_ROOT / "releases"
    overlaid: list[str] = []
    if rel_root.is_dir():
        for sdir in sorted(p for p in rel_root.iterdir() if p.is_dir()):
            vdir = sdir / args.release_version
            if not vdir.is_dir():
                continue
            pack, _ = resolve_upstream_skill_dir(sdir.name)
            dst = overlay_local / sdir.name
            shutil.copytree(vdir, dst)
            orig_scripts = REPO_ROOT / "rustbot" / pack / sdir.name / "scripts"
            if orig_scripts.is_dir():
                shutil.copytree(orig_scripts, dst / "scripts")
            overlaid.append(sdir.name)

    sync_to_wsl(include_all_releases=True)
    # Push matrix evals + overlay bundle
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        _add_normalized_tree_to_tar(tar, overlay_local, f"staged/matrix-overlay-{args.tag}")
        data = evals_path.read_bytes().replace(b"\r\n", b"\n")
        ti = tarfile.TarInfo(name=f"staged/matrix-evals-{args.tag}.json")
        ti.size = len(data)
        ti.mode = 0o644
        tar.addfile(ti, io.BytesIO(data))
    subprocess.run(
        ["wsl.exe", "-d", WSL_DISTRO, "-u", "root", "--exec", "/usr/bin/bash", "-lc", f"tar -xf - -C {REMOTE_ROOT}"],
        input=buf.getvalue(),
        check=True,
    )
    shutil.rmtree(REPO_ROOT / "runs" / "_batch_matrix_staging", ignore_errors=True)

    job_orig = f"batch-matrix-original-{args.tag}"
    job_rel = f"batch-matrix-releases-{args.tag}"
    r_jobs = f"{REMOTE_ROOT}/runs/_batch-matrix"
    r_evals = f"{REMOTE_ROOT}/staged/matrix-evals-{args.tag}.json"
    r_overlay = f"{REMOTE_ROOT}/staged/matrix-overlay-{args.tag}"

    print(f"[BATCH-MATRIX] 叠加已采用技能 ({len(overlaid)}): {overlaid}")
    if not args.skip_original:
        wsl_run(
            f"{REMOTE_ROOT}/scripts/run_trigger_suite.sh --evals {r_evals} "
            f"--job-name {job_orig} --attempts {args.attempts} --concurrent 8 --early-stop --jobs-dir {r_jobs}"
        )
        wsl_pull_file(f"{r_jobs}/{job_orig}/summary.json", REPO_ROOT / "runs" / "_batch-matrix" / job_orig / "summary.json")

    wsl_run(
        f"{REMOTE_ROOT}/scripts/run_trigger_suite.sh --evals {r_evals} "
        f"--job-name {job_rel} --extra-skills-dir {r_overlay} "
        f"--attempts {args.attempts} --concurrent 8 --early-stop --jobs-dir {r_jobs}"
    )
    wsl_pull_file(f"{r_jobs}/{job_rel}/summary.json", REPO_ROOT / "runs" / "_batch-matrix" / job_rel / "summary.json")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="skill-prune-harness 宿主机统一 CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp_sg = sub.add_parser("static-gate", help="检查候选字符数与必留词条")
    sp_sg.add_argument("--skill", required=True)
    sp_sg.add_argument("--candidate", required=True)
    sp_sg.set_defaults(func=cmd_static_gate)

    sp_pf = sub.add_parser("preflight", help="零成本静态检查与数据集结构、项目文件唯一性预检")
    sp_pf.add_argument("--skill", required=True)
    sp_pf.add_argument("--candidate", default="")
    sp_pf.set_defaults(func=cmd_preflight)

    sp_sy = sub.add_parser("sync", help="无 BOM 同步脚本、配置与技能目录至 RustPilot")
    sp_sy.add_argument("--skill", default="")
    sp_sy.add_argument("--all-releases", action="store_true")
    sp_sy.set_defaults(func=cmd_sync)

    sp_fr = sub.add_parser("freeze", help="将通过开发集复核的候选锁定至 releases/<skill>/<ver>/")
    sp_fr.add_argument("--skill", required=True)
    sp_fr.add_argument("--candidate", required=True)
    sp_fr.add_argument("--version", default="v1")
    sp_fr.add_argument("--force", action="store_true")
    sp_fr.set_defaults(func=cmd_freeze)

    sp_rn = sub.add_parser("run", help="运行单类评测（dev/holdout × trigger/execution）并拉回 summary.json")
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

    sp_ev = sub.add_parser("evolve", help="（可选）以 cand-1（或原版）为种子在 dev/ 上运行 GEPA 反思式帕累托演化")
    sp_ev.add_argument("--skill", required=True)
    sp_ev.add_argument("--seed-candidate", default="cand-1", help="初始种子候选目录名（默认 cand-1；传空字符串则直接从原版演化）")
    sp_ev.add_argument("--run-id", default="cand-gepa")
    sp_ev.add_argument("--reflect-model", default="deepseek-reasoner")
    sp_ev.add_argument("--max-rounds", type=int, default=4)
    sp_ev.add_argument("--minibatch-size", type=int, default=2)
    sp_ev.add_argument("--concurrent", type=int, default=4)
    sp_ev.add_argument("--reuse-seed-job", default="", help="可选：复用种子已有的 dev 运行目录名（如 dev-execution-cand-1-v1）")
    sp_ev.set_defaults(func=cmd_evolve)

    sp_ac = sub.add_parser("accept", help="自动运行留出集 4 组对比测试并拉回 6 项准入判定结果")
    sp_ac.add_argument("--skill", required=True)
    sp_ac.add_argument("--version", default="v1")
    sp_ac.add_argument("--attempts", type=int, default=3)
    sp_ac.add_argument("--exec-concurrent", type=int, default=4)
    sp_ac.add_argument("--trig-concurrent", type=int, default=8)
    sp_ac.add_argument("--skip-trigger-original", action="store_true")
    sp_ac.add_argument("--skip-exec-original", action="store_true")
    sp_ac.set_defaults(func=cmd_accept)

    sp_jg = sub.add_parser("judge", help="（可选）对留出集已归档产物运行双盲 A/B 大模型质量评审")
    sp_jg.add_argument("--skill", required=True)
    sp_jg.add_argument("--version", default="v1")
    sp_jg.add_argument("--judge-model", default="deepseek-reasoner")
    sp_jg.add_argument("--max-attempts", type=int, default=3)
    sp_jg.set_defaults(func=cmd_judge)

    sp_ex = sub.add_parser("export", help="导出标准审阅包 exports/<skill>/<version>/")
    sp_ex.add_argument("--skill", required=True)
    sp_ex.add_argument("--version", default="v1")
    sp_ex.add_argument("--change-summary", required=True)
    sp_ex.set_defaults(func=cmd_export)

    sp_bm = sub.add_parser("batch-matrix", help="叠加已采用版本运行 19 技能联合触发回归")
    sp_bm.add_argument("--evals", required=True, help="全局 19 技能正例 evals.json 路径")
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
