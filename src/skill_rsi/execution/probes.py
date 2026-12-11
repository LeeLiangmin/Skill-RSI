"""L2 container probes. The controller chooses the dataset and the work to run."""

from __future__ import annotations

import shlex
from contextlib import suppress
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.errors import ExecutionEnvironmentError
from skill_rsi.core.evidence import compute_dir_tree_sha256, file_fingerprint
from skill_rsi.core.layout import skill_layout
from skill_rsi.core.models import PackConfig
from skill_rsi.runtime.assets import get_runners_dir
from skill_rsi.runtime.executor import make_executor, sync_pack_workspace


def probe_dataset(
    pack: PackConfig, skill: str, *, executor_factory=make_executor, sync_fn=sync_pack_workspace,
    smoke: bool = False, require_oracle: bool = False,
) -> tuple[int, Path]:
    """Compatibility runner for the published dataset commands."""
    ex = executor_factory(pack.host)
    sync_fn(ex, pack, skill=skill, include_holdout=True)
    lay = skill_layout(pack, skill)
    local_report = lay.probes_report
    root = ex.remote_root
    remote_report = f"{root}/{lay.remote_runs_rel}/{local_report.name}"
    command = [
        f"{root}/runners/verify_dataset_probes.sh", "--datasets-dir", f"{root}/{lay.remote_dataset_rel()}",
        "--base-image", pack.base_image, "--venv-dir", pack.host.venv_dir, "--out", remote_report,
    ]
    if smoke:
        command.append("--smoke")
    if require_oracle:
        command.append("--require-oracle")
    result = ex.run_bash(shlex.join(command), check=False)
    ex.pull_file(remote_report, local_report)
    return int(result.returncode), local_report


def probe_environment(pack: PackConfig) -> str:
    ex = make_executor(pack.host)
    command = ["docker", "image", "inspect", "--format", "{{.Id}}", pack.base_image]
    result = ex.run_bash(shlex.join(command), check=False, capture=True)
    image = result.stdout.decode("utf-8", errors="replace").strip()
    if result.returncode or not image.startswith("sha256:"):
        raise ExecutionEnvironmentError(f"无法读取验题镜像 {pack.base_image}，请先运行 env doctor 和 image build。")
    return image


def probe_runner_inputs() -> tuple[str, str]:
    runners = get_runners_dir()
    return file_fingerprint(runners / "verify_dataset_probes.sh"), compute_dir_tree_sha256(runners / "graders")


def capture_probes(
    pack: PackConfig, skill: str, dataset: Path, output: Path, selected: list[str], job: str,
) -> list[dict[str, Any]]:
    """Run only the selected execution probes and return raw scores to L5."""
    ex = make_executor(pack.host)
    rel = skill_layout(pack, skill).remote_checkpoint_rel(job)
    root = ex.remote_root
    remote = f"{root}/{rel}"
    ex.push_trees([(get_runners_dir(), f"{rel}/runners"), (dataset, f"{rel}/dataset")])
    command = [
        f"{remote}/runners/verify_dataset_probes.sh", "--datasets-dir", f"{remote}/dataset",
        "--base-image", pack.base_image, "--venv-dir", pack.host.venv_dir,
        "--out", f"{remote}/probe-results.json", "--raw", "--select-tasks", ",".join(selected),
    ]
    try:
        ex.run_bash(shlex.join(command))
        ex.pull_file(f"{remote}/probe-results.json", output)
    finally:
        with suppress(ExecutionEnvironmentError, OSError):
            ex.remove_path(rel)
    return fio.read_json(output)["tasks"]
