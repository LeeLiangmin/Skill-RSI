"""L5 workflow locks, durable progress state, and task checkpoints."""

from __future__ import annotations

import re
import sys
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from skill_rsi import __version__
from skill_rsi.core import io as fio
from skill_rsi.core.errors import ExecutionEnvironmentError, PreconditionError
from skill_rsi.core.evidence import compute_dir_tree_sha256, file_fingerprint, fingerprint
from skill_rsi.core.layout import SkillLayout, skill_layout
from skill_rsi.core.models import PackConfig
from skill_rsi.runtime.assets import get_runners_dir
from skill_rsi.workflow.budget import measured, summary_usage


@contextmanager
def workflow_lock(layout: SkillLayout) -> Iterator[None]:
    with ExitStack() as stack:
        try:
            stack.enter_context(fio.exclusive_file(layout.workflow_lock))
        except OSError as exc:
            raise PreconditionError(f"无法取得 {layout.skill} 的工作流锁，可能有命令正在运行。") from exc
        yield


def progress(layout: SkillLayout) -> dict[str, Any]:
    path = layout.checkpoints_dir / "workflow.json"
    return fio.read_record(path, "workflow-progress") if path.is_file() else {}


def save_progress(layout: SkillLayout, **state: Any) -> dict[str, Any]:
    return fio.write_record(layout.checkpoints_dir / "workflow.json", state, "workflow-progress")


def review_dir(layout: SkillLayout, review: str) -> Path:
    if not review.startswith("review-") or any(not c.isascii() or not (c.isalnum() or c == "-") for c in review):
        raise PreconditionError(f"无效审题单编号 {review!r}")
    return layout.checkpoints_dir / "reviews" / review


_BLOCKER_HINTS = {
    "timeout": "确认执行后端和模型接口可达、响应时延恢复后，以原参数续跑。",
    "rate_limit": "等待服务商限流窗口结束，并确认配额或并发限制后，以原参数续跑。",
    "connection": "确认执行后端正常、网络和模型接口连接已恢复后，以原参数续跑。",
    "interrupted": "确认没有其它运行占用工作流锁、执行环境已就绪后，以原参数续跑。",
}


def _environment_blocker(exc: BaseException) -> str | None:
    if isinstance(exc, KeyboardInterrupt):
        return "interrupted"
    cause: BaseException | None = exc
    while cause is not None:
        if isinstance(cause, TimeoutError) or (isinstance(cause, ExecutionEnvironmentError) and
                re.search(r"timeout|timed out|超时", str(cause), re.IGNORECASE)):
            return "timeout"
        if getattr(cause, "code", None) == 429 or (isinstance(cause, ExecutionEnvironmentError) and
                re.search(r"\b429\b|rate.limit|限流", str(cause), re.IGNORECASE)):
            return "rate_limit"
        if isinstance(cause, ConnectionError) or (isinstance(cause, ExecutionEnvironmentError) and
                re.search(r"connection (?:refused|reset|failed)|无法连接", str(cause), re.IGNORECASE)):
            return "connection"
        cause = cause.__cause__
    return None


def run_task(
    layout: SkillLayout, scope: str, name: str, inputs: Any, operation: Callable[[], Any],
    *, valid: Callable[[Any], bool] | None = None, report_progress: bool = True,
) -> Any:
    """Reuse only a completed record matching its inputs and surviving outputs."""
    key = fingerprint([scope, name, inputs])
    path = layout.checkpoints_dir / "tasks" / f"{key}.json"
    previous = fio.read_record(path, "workflow-task") if path.is_file() else {}
    if previous.get("status") == "complete" and (valid is None or valid(previous["result"])):
        return previous["result"]
    history = list(previous.get("prior_attempts", []))
    if previous:
        history.append({k: previous[k] for k in ("attempt", "status", "started_at", "error", "environment_blocker") if k in previous})
    record = {
        "scope": scope, "name": name, "input_fingerprint": key,
        "attempt": int(previous.get("attempt", 0)) + 1, "status": "running",
        "started_at": datetime.now(UTC).isoformat(), "prior_attempts": history,
    }
    fio.write_record(path, record, "workflow-task")
    if report_progress:
        save_progress(layout, **{**progress(layout), "task": name, "blocker": ""})
    try:
        result = operation()
    except BaseException as exc:
        # Exception details can include an upstream service response. Keep the
        # durable receipt limited to the type; the command prints the error.
        record.update(status="failed", error=type(exc).__name__)
        blocker = _environment_blocker(exc)
        if blocker:
            record["environment_blocker"] = blocker
        if blocker and previous.get("status") == "failed" and previous.get("environment_blocker") == blocker:
            hint = _BLOCKER_HINTS[blocker]
            record["recovery_hint"] = hint
            print(f"[RECOVERY] 同一步骤 {name} 连续出现 {blocker}，未产生新有效结果。{hint}", file=sys.stderr)
        fio.write_record(path, record, "workflow-task")
        if report_progress:
            save_progress(layout, **{**progress(layout), "blocker": type(exc).__name__})
        raise
    fio.write_record(path, {**record, "status": "complete", "result": result}, "workflow-task")
    if report_progress:
        save_progress(layout, **{**progress(layout), "task": "", "blocker": ""})
    return result


class VerificationCheckpoint:
    """Reuse completed suites within an interrupted verification session."""

    def __init__(self, layout: SkillLayout, identity: str, *, kind: str = "verify") -> None:
        self.layout = layout
        self.path = layout.checkpoints_dir / f"{kind}-{identity}.json"
        previous = fio.read_json(self.path) if self.path.is_file() else {}
        self.session = previous.get("session") or uuid4().hex
        fio.write_json(self.path, {"session": self.session})

    def __call__(self, arm: str, track: str, execute: Callable[[], Path]) -> Path:
        def run() -> dict[str, str]:
            path = measured("verification", f"{arm}-{track}", execute, usage=summary_usage)
            return {"path": str(path), "digest": compute_dir_tree_sha256(path.parent)}

        def valid(result: dict[str, str]) -> bool:
            path = Path(result["path"])
            return path.is_file() and compute_dir_tree_sha256(path.parent) == result["digest"]

        result = run_task(self.layout, self.session, f"{arm}-{track}", None, run,
                          valid=valid, report_progress=False)
        return Path(result["path"])

    def finish(self) -> None:
        fio.write_json(self.path, {})


def verification_checkpoint(
    pack: PackConfig, skill: str, revision: str, attempts: int, candidate_sha: str,
    rerun_original: bool,
) -> VerificationCheckpoint:
    layout = skill_layout(pack, skill)
    identity = fingerprint([
        __version__, revision, attempts, candidate_sha, rerun_original,
        file_fingerprint(pack.pack_toml_path), compute_dir_tree_sha256(get_runners_dir()),
        pack.host.resolved_backend(), pack.host.wsl_distro, pack.host.container_uid,
        compute_dir_tree_sha256(layout.dataset_dir, omit_root=frozenset({"holdout"})),
        compute_dir_tree_sha256(pack.resolve_upstream_skill_dir(skill)),
        asdict(pack.target), pack.base_image, pack.base_image_digest,
    ])
    return VerificationCheckpoint(layout, identity)
