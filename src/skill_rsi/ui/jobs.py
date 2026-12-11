"""Subprocess CLI job runner, ring-buffer log streaming (SSE), and workflow.lock awareness."""

from __future__ import annotations

import os
import queue
import secrets
import signal
import subprocess
import sys
import threading
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.core.layout import skill_layout
from skill_rsi.runtime.config import PackConfig
from skill_rsi.workflow.checkpoints import progress as read_workflow_progress

MAX_LOG_LINES = 5000

# Allowlisted CLI subcommands that the UI may spawn as subprocesses.
ALLOWED_COMMANDS: frozenset[str] = frozenset(
    {
        "prepare",
        "run",
        "decide",
        "env doctor",
        "image build",
        "dataset generate",
        "dataset preflight",
        "dataset lock",
        "dataset rotate-holdout",
        "dev baseline",
        "dev check",
        "dev optimize",
        "dev evolve",
        "dev iterate",
        "dev verify",
        "release freeze",
        "release ship",
        "release decide",
        "release deliver",
        "trace import",
    }
)


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def is_workflow_lock_held(lock_path: Path) -> bool:
    """Non-blocking probe to detect whether another process holds `workflow.lock`."""
    if not lock_path.exists():
        return False
    try:
        with fio.exclusive_file(lock_path):
            return False
    except OSError:
        return True


@dataclass
class ManagedJob:
    job_id: str
    workspace_id: str
    skill: str
    command: str
    argv: list[str]
    log_path: Path
    started_at_utc: str = field(default_factory=_now_iso)
    finished_at_utc: str = ""
    status: str = "running"  # running | succeeded | failed | aborted
    exit_code: int | None = None
    _proc: subprocess.Popen[str] | None = field(default=None, repr=False)
    _buffer: deque[tuple[int, str, str]] = field(default_factory=lambda: deque(maxlen=MAX_LOG_LINES), repr=False)
    _seq: int = field(default=0, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _subscribers: list[queue.Queue[dict[str, Any]]] = field(default_factory=list, repr=False)

    def to_summary(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "workspace_id": self.workspace_id,
            "skill": self.skill,
            "command": self.command,
            "status": self.status,
            "exit_code": self.exit_code,
            "started_at_utc": self.started_at_utc,
            "finished_at_utc": self.finished_at_utc,
            "log_lines": len(self._buffer),
        }

    def append_line(self, text: str) -> None:
        ts = _now_iso()
        with self._lock:
            self._seq += 1
            seq = self._seq
            self._buffer.append((seq, ts, text))
            subs = list(self._subscribers)
        try:
            fio.append_text(self.log_path, f"[{ts[11:19]}] {text}\n")
        except OSError:
            pass
        event = {"type": "log", "id": seq, "ts": ts, "line": text}
        for q in subs:
            try:
                q.put_nowait(event)
            except queue.Full:
                pass

    def broadcast(self, event: dict[str, Any]) -> None:
        with self._lock:
            subs = list(self._subscribers)
        for q in subs:
            try:
                q.put_nowait(event)
            except queue.Full:
                pass

    def subscribe(self, last_event_id: int = 0) -> tuple[list[dict[str, Any]], queue.Queue[dict[str, Any]]]:
        q: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=1024)
        with self._lock:
            backlog = [
                {"type": "log", "id": seq, "ts": ts, "line": line}
                for seq, ts, line in self._buffer
                if seq > last_event_id
            ]
            if self.status != "running":
                backlog.append({"type": "done", "status": self.status, "exit_code": self.exit_code})
            else:
                self._subscribers.append(q)
        return backlog, q

    def unsubscribe(self, q: queue.Queue[dict[str, Any]]) -> None:
        with self._lock:
            if q in self._subscribers:
                self._subscribers.remove(q)


class JobManager:
    """Tracks UI-spawned CLI subprocesses and inspects external CLI locks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, ManagedJob] = {}

    def list_jobs(self, workspace_id: str = "", skill: str = "") -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._jobs.values())
        out = []
        for job in reversed(items):
            if workspace_id and job.workspace_id != workspace_id:
                continue
            if skill and job.skill != skill:
                continue
            out.append(job.to_summary())
        return out

    def get_job(self, job_id: str) -> ManagedJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def active_job_for(self, workspace_id: str, skill: str) -> ManagedJob | None:
        with self._lock:
            for job in self._jobs.values():
                if job.workspace_id == workspace_id and job.skill == skill and job.status == "running":
                    return job
        return None

    def lock_state_for(self, workspace_id: str, pack: PackConfig, skill: str) -> dict[str, Any]:
        active = self.active_job_for(workspace_id, skill)
        lay = skill_layout(pack, skill)
        wf_prog = read_workflow_progress(lay)
        if active is not None:
            return {
                "state": "ui_job",
                "job_id": active.job_id,
                "command": active.command,
                "progress": wf_prog,
            }
        if is_workflow_lock_held(lay.workflow_lock):
            return {
                "state": "external_cli",
                "job_id": "",
                "command": str(wf_prog.get("task") or "external"),
                "progress": wf_prog,
            }
        return {"state": "idle", "job_id": "", "command": "", "progress": wf_prog}

    def start_job(
        self,
        *,
        workspace_id: str,
        pack: PackConfig,
        skill: str,
        command: str,
        extra_args: list[str] | None = None,
    ) -> ManagedJob:
        clean_cmd = " ".join(command.strip().split())
        if clean_cmd not in ALLOWED_COMMANDS:
            raise ValueError(f"不允许的命令: {command!r}")

        if skill:
            lock_info = self.lock_state_for(workspace_id, pack, skill)
            if lock_info["state"] != "idle":
                src = "UI 任务" if lock_info["state"] == "ui_job" else "外部终端 CLI"
                raise PermissionError(f"技能 {skill} 当前正被{src}占用（workflow.lock），请等待完成或中止。")

        cmd_tokens = clean_cmd.split(" ")
        argv = [sys.executable, "-m", "skill_rsi", *cmd_tokens, "--workspace", str(pack.pack_dir)]
        if skill and clean_cmd not in {"env doctor", "image build"}:
            argv.extend(["--skill", skill])
        if extra_args:
            argv.extend(str(a) for a in extra_args)

        job_id = f"job-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"
        log_dir = skill_layout(pack, skill).runs_dir if skill else pack.runs_dir
        log_path = log_dir / f"ui-{job_id}.log"

        job = ManagedJob(
            job_id=job_id,
            workspace_id=workspace_id,
            skill=skill,
            command=clean_cmd,
            argv=argv,
            log_path=log_path,
        )

        popen_kwargs: dict[str, Any] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
            "env": {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1"},
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(argv, **popen_kwargs)
        job._proc = proc
        job.append_line(f"$ {' '.join(argv)}")

        with self._lock:
            self._jobs[job_id] = job

        t = threading.Thread(target=self._watch_process, args=(job, pack), daemon=True)
        t.start()
        return job

    def _watch_process(self, job: ManagedJob, pack: PackConfig) -> None:
        proc = job._proc
        assert proc is not None
        lay = skill_layout(pack, job.skill) if job.skill else None
        try:
            if proc.stdout is not None:
                for raw in proc.stdout:
                    job.append_line(raw.rstrip("\r\n"))
                    if lay is not None:
                        prog = read_workflow_progress(lay)
                        if prog:
                            job.broadcast({"type": "progress", "progress": prog})
            rc = proc.wait()
        except OSError as exc:
            job.append_line(f"[UI ERROR] 进程读取异常: {exc}")
            rc = -1

        with job._lock:
            job.exit_code = rc
            job.finished_at_utc = _now_iso()
            if job.status != "aborted":
                job.status = "succeeded" if rc == 0 else "failed"
            final_status = job.status
        job.broadcast({"type": "done", "status": final_status, "exit_code": rc})

    def abort_job(self, job_id: str) -> ManagedJob | None:
        job = self.get_job(job_id)
        if job is None:
            return None
        proc = job._proc
        if proc is None or proc.poll() is not None:
            return job

        with job._lock:
            job.status = "aborted"
        job.append_line("[UI] 收到中止请求，正在终止子进程组...")

        try:
            if os.name == "nt":
                try:
                    proc.send_signal(signal.CTRL_BREAK_EVENT)
                    proc.wait(timeout=5)
                except (OSError, subprocess.TimeoutExpired):
                    proc.kill()
            else:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                    proc.wait(timeout=5)
                except (OSError, subprocess.TimeoutExpired):
                    os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        return job
