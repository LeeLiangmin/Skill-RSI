"""L5 workflow locks, durable progress state, and task checkpoints."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.errors import PreconditionError
from skill_rsi.core.evidence import fingerprint
from skill_rsi.core.layout import SkillLayout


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


def run_task(
    layout: SkillLayout, scope: str, name: str, inputs: Any, operation: Callable[[], Any],
    *, valid: Callable[[Any], bool] | None = None,
) -> Any:
    """Reuse only a completed record matching its inputs and surviving outputs."""
    key = fingerprint([scope, name, inputs])
    path = layout.checkpoints_dir / "tasks" / f"{key}.json"
    previous = fio.read_record(path, "workflow-task") if path.is_file() else {}
    if previous.get("status") == "complete" and (valid is None or valid(previous["result"])):
        return previous["result"]
    history = list(previous.get("prior_attempts", []))
    if previous:
        history.append({k: previous[k] for k in ("attempt", "status", "started_at", "error") if k in previous})
    record = {
        "scope": scope, "name": name, "input_fingerprint": key,
        "attempt": int(previous.get("attempt", 0)) + 1, "status": "running",
        "started_at": datetime.now(UTC).isoformat(), "prior_attempts": history,
    }
    fio.write_record(path, record, "workflow-task")
    save_progress(layout, **{**progress(layout), "task": name, "blocker": ""})
    try:
        result = operation()
    except BaseException as exc:
        # Exception details can include an upstream service response. Keep the
        # durable receipt limited to the type; the command prints the error.
        record.update(status="failed", error=type(exc).__name__)
        fio.write_record(path, record, "workflow-task")
        save_progress(layout, **{**progress(layout), "blocker": type(exc).__name__})
        raise
    fio.write_record(path, {**record, "status": "complete", "result": result}, "workflow-task")
    save_progress(layout, **{**progress(layout), "task": "", "blocker": ""})
    return result
