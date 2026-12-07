"""L2 Task execution & evidence capture layer (`ExecutionBackend` protocol and suite runners)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Protocol

from skill_rsi.runtime.executor import (
    BaseExecutor,
    LocalExecutor,
    WslExecutor,
    make_executor,
    sync_pack_workspace,
)

from .suite_runner import (
    DEFAULT_FINGERPRINT,
    common_remote_flags,
    find_best_local_job,
    local_skill_exports_dir,
    local_skill_runs_dir,
    meta_secrets_source_cmd,
    resolve_existing_local_runs_dir,
    run_single_suite,
    runner_execution_eval_fn,
    skill_runs_rel,
)


class ExecutionBackend(Protocol):
    """Protocol for isolated task execution backends (Docker/Harbor via local or WSL)."""

    @property
    def remote_root(self) -> str: ...

    def run_bash(
        self, script: str, check: bool = True, capture: bool = False
    ) -> subprocess.CompletedProcess[bytes]: ...

    def push_trees(self, mappings: list[tuple[Path, str]]) -> int: ...

    def remove_path(self, rel_path: str) -> None: ...

    def pull_file(self, remote_path: str, local_path: Path) -> None: ...

    def pull_dir(self, remote_dir: str, local_dir: Path) -> bool: ...


__all__ = [
    "ExecutionBackend",
    "BaseExecutor",
    "LocalExecutor",
    "WslExecutor",
    "make_executor",
    "sync_pack_workspace",
    "DEFAULT_FINGERPRINT",
    "common_remote_flags",
    "find_best_local_job",
    "local_skill_exports_dir",
    "local_skill_runs_dir",
    "meta_secrets_source_cmd",
    "resolve_existing_local_runs_dir",
    "run_single_suite",
    "runner_execution_eval_fn",
    "skill_runs_rel",
]
