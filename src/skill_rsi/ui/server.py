"""FastAPI server factory and REST / SSE routes for `skill-rsi[ui]`."""

from __future__ import annotations

import asyncio
import json
import os
import queue
import re
import socket
import string
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from skill_rsi import __version__
from skill_rsi.workflow.stages import CONTRACTS, check_contract
from skill_rsi.workflow.state import infer_skill_status

from .jobs import JobManager
from .readers import (
    get_dataset_overview,
    get_gate2_overview,
    get_skill_detail,
    get_workspace_config,
    list_artifact_tree,
    list_workspaces_overview,
    read_artifact_preview,
)
from .registry import PathSandboxError, WorkspaceRegistry

STATIC_DIR = Path(__file__).resolve().parent / "static"


class RegisterWorkspaceBody(BaseModel):
    path: str = Field(..., min_length=1)


class InitWorkspaceBody(BaseModel):
    name: str = Field(..., min_length=1)
    out_dir: str = ""
    upstream_roots: list[str] = Field(default_factory=list)
    base_image: str = "skill-rsi-base:latest"
    agent: str = "opencode"
    model: str = ""
    description: str = ""


class DeleteWorkspaceBody(BaseModel):
    mode: str = Field(default="soft", pattern="^(soft|hard)$")
    confirm_name: str = ""


class RestoreWorkspaceBody(BaseModel):
    path: str = Field(..., min_length=1)


class PurgeWorkspaceBody(BaseModel):
    path: str = Field(..., min_length=1)
    confirm_name: str = ""


def _list_local_directories(raw_path: str, workspace_root: Path) -> dict[str, Any]:
    """Read-only local directory listing for the frontend FolderPicker modal."""
    target = Path(raw_path.strip()).expanduser().resolve() if raw_path.strip() else workspace_root.resolve()
    if not target.is_dir():
        target = workspace_root.resolve()

    parent = str(target.parent) if target.parent != target else ""
    dirs: list[dict[str, Any]] = []
    try:
        for p in sorted(target.iterdir(), key=lambda x: x.name.lower()):
            try:
                if not p.is_dir():
                    continue
                if p.name.startswith(".") and p.name not in {".config"}:
                    continue
                dirs.append(
                    {
                        "name": p.name,
                        "path": str(p),
                        "has_pack_toml": (p / "pack.toml").is_file(),
                    }
                )
            except OSError:
                continue
    except OSError as exc:
        raise RuntimeError(f"无法读取目录 {target}: {exc}") from exc

    roots: list[dict[str, str]] = [
        {"label": "当前仓库", "path": str(workspace_root.resolve())},
    ]
    ws_dir = workspace_root.resolve() / "workspaces"
    if ws_dir.is_dir():
        roots.append({"label": "workspaces", "path": str(ws_dir)})
    roots.append({"label": "用户目录", "path": str(Path.home().resolve())})
    if os.name == "nt":
        for letter in string.ascii_uppercase:
            drive = Path(f"{letter}:\\")
            if drive.exists():
                roots.append({"label": f"{letter}:\\", "path": str(drive)})
    else:
        roots.append({"label": "/", "path": "/"})

    return {
        "current": str(target),
        "parent": parent,
        "has_pack_toml": (target / "pack.toml").is_file(),
        "roots": roots,
        "dirs": dirs,
    }


class StartJobBody(BaseModel):
    command: str = Field(..., min_length=1)
    args: list[str] = Field(default_factory=list)


class DecideBody(BaseModel):
    verdict: str = Field(..., pattern="^(adopt|reject|retest)$")
    version: str = ""
    note: str = ""
    ack_regressions: bool = False
    next_round: bool = False
    no_deliver: bool = False


def create_app(workspace_root: Path, ui_config_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="skill-rsi Console", version=__version__)
    registry = WorkspaceRegistry(workspace_root=workspace_root, ui_config_path=ui_config_path)
    jobs = JobManager()

    app.state.registry = registry
    app.state.jobs = jobs

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__, "workspace_root": str(registry.workspace_root)}

    @app.get("/api/fs/list-dirs")
    def api_list_dirs(path: str = Query(default="")) -> dict[str, Any]:
        try:
            return _list_local_directories(path, registry.workspace_root)
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    ws_router = APIRouter(prefix="/api/workspaces")

    @ws_router.get("")
    def api_workspaces() -> dict[str, Any]:
        return list_workspaces_overview(registry, jobs)

    @ws_router.post("/init", status_code=201)
    def api_init_workspace(body: InitWorkspaceBody) -> dict[str, Any]:
        clean_name = body.name.strip()
        if not re.match(r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$", clean_name):
            raise HTTPException(status_code=422, detail="工作区名称仅允许字母、数字、连字符和下划线，且须以字母或数字开头。")

        ws_container = registry.workspace_root / "workspaces"
        if body.out_dir.strip():
            target_dir = Path(body.out_dir.strip()).expanduser().resolve()
        else:
            target_dir = (ws_container / clean_name).resolve()

        if target_dir.exists() and any(target_dir.iterdir()):
            raise HTTPException(status_code=409, detail=f"目标目录已存在且非空: {target_dir}")

        argv = [
            sys.executable,
            "-m",
            "skill_rsi",
            "workspace",
            "init",
            "--name",
            clean_name,
            "--out-dir",
            str(target_dir),
            "--base-image",
            body.base_image.strip() or "skill-rsi-base:latest",
            "--agent",
            body.agent.strip() or "opencode",
        ]
        if body.model.strip():
            argv.extend(["--model", body.model.strip()])
        if body.description.strip():
            argv.extend(["--description", body.description.strip()])
        for root_item in body.upstream_roots:
            item = root_item.strip()
            if item:
                argv.extend(["--upstream-root", item])

        res = subprocess.run(
            argv,
            cwd=str(registry.workspace_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if res.returncode != 0:
            msg = (res.stderr or res.stdout or "workspace init 执行失败").strip()
            raise HTTPException(status_code=422, detail=msg)

        # If initialized outside `<workspace_root>/workspaces`, auto-register so it appears immediately.
        if not target_dir.is_relative_to(ws_container.resolve()):
            entry = registry.register_external(str(target_dir))
        else:
            entry = next((e for e in registry.list_entries() if e.path == target_dir), None)
        return {
            "workspace_id": entry.workspace_id if entry else clean_name,
            "path": str(target_dir),
            "source": entry.source if entry else "discovered",
        }

    @ws_router.post("/registry")
    def api_register_workspace(body: RegisterWorkspaceBody) -> dict[str, Any]:
        try:
            entry = registry.register_external(body.path)
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"workspace_id": entry.workspace_id, "path": str(entry.path), "source": entry.source}

    @ws_router.delete("/registry/{workspace_id}")
    def api_unregister_workspace(workspace_id: str) -> dict[str, Any]:
        removed = registry.unregister_external(workspace_id)
        if not removed:
            raise HTTPException(status_code=404, detail="仅支持移除手动注册的外部工作区")
        return {"removed": workspace_id}

    @ws_router.post("/{workspace_id}/delete")
    def api_delete_workspace(workspace_id: str, body: DeleteWorkspaceBody) -> dict[str, Any]:
        active = [j for j in jobs.list_jobs(workspace_id=workspace_id) if j["status"] == "running"]
        if active:
            raise HTTPException(status_code=409, detail="该工作区有任务正在运行，请先中止任务后再删除。")
        if body.mode == "hard" and body.confirm_name.strip() != workspace_id:
            raise HTTPException(status_code=422, detail=f"永久删除本地目录须输入工作区标识 {workspace_id!r} 进行确认。")
        try:
            return registry.delete_workspace(workspace_id, mode=body.mode)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PathSandboxError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @ws_router.post("/restore")
    def api_restore_workspace(body: RestoreWorkspaceBody) -> dict[str, Any]:
        try:
            return registry.restore_workspace(body.path)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @ws_router.post("/purge")
    def api_purge_workspace(body: PurgeWorkspaceBody) -> dict[str, Any]:
        target_name = Path(body.path).expanduser().resolve().name
        if body.confirm_name.strip() != target_name:
            raise HTTPException(status_code=422, detail=f"彻底删除须输入目录名 {target_name!r} 进行确认。")
        try:
            return registry.purge_path(body.path)
        except PathSandboxError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @ws_router.get("/{workspace_id}/config")
    def api_workspace_config(workspace_id: str) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return get_workspace_config(pack)

    @ws_router.get("/{workspace_id}/skills/{skill}")
    def api_skill_detail(workspace_id: str, skill: str) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return get_skill_detail(workspace_id, pack, skill, jobs)

    @ws_router.get("/{workspace_id}/skills/{skill}/dataset")
    def api_dataset_overview(workspace_id: str, skill: str) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return get_dataset_overview(pack, skill)

    @ws_router.get("/{workspace_id}/skills/{skill}/gate2")
    def api_gate2_overview(workspace_id: str, skill: str, version: str = Query(default="")) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return get_gate2_overview(pack, skill, version=version)

    @ws_router.post("/{workspace_id}/skills/{skill}/decide", status_code=202)
    def api_skill_decide(workspace_id: str, skill: str, body: DecideBody) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        g2 = get_gate2_overview(pack, skill, version=body.version)
        regressions = list((g2.get("judge") or {}).get("reproducible_regressions") or [])
        if body.verdict == "adopt" and regressions and not (body.ack_regressions and body.note.strip()):
            raise HTTPException(
                status_code=422,
                detail="留出集双盲评审存在可复现回归，采用时须勾选 ack_regressions 并填写非空裁决备注。",
            )

        extra_args = [f"--{body.verdict}"]
        if body.version:
            extra_args.extend(["--version", body.version])
        if body.note.strip():
            extra_args.extend(["--note", body.note.strip()])
        if body.ack_regressions:
            extra_args.append("--ack-regressions")
        if body.next_round and body.verdict == "reject":
            extra_args.append("--next-round")
        if body.no_deliver and body.verdict == "adopt":
            extra_args.append("--no-deliver")

        try:
            job = jobs.start_job(
                workspace_id=workspace_id,
                pack=pack,
                skill=skill,
                command="decide",
                extra_args=extra_args,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return job.to_summary()

    @ws_router.post("/{workspace_id}/skills/{skill}/jobs", status_code=202)
    def api_start_skill_job(workspace_id: str, skill: str, body: StartJobBody) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        clean_cmd = " ".join(body.command.strip().split())
        if clean_cmd in CONTRACTS:
            row = infer_skill_status(pack, skill)
            rev = "" if row["latest_cand"] == "-" else str(row["latest_cand"])
            ver = "" if row["latest_release"] == "-" else str(row["latest_release"])
            err = check_contract(clean_cmd, pack, skill, row["stage"], rev, ver)
            if err is not None:
                raise HTTPException(status_code=409, detail=err)

        try:
            job = jobs.start_job(
                workspace_id=workspace_id,
                pack=pack,
                skill=skill,
                command=clean_cmd,
                extra_args=body.args,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return job.to_summary()

    @ws_router.post("/{workspace_id}/jobs", status_code=202)
    def api_start_workspace_job(workspace_id: str, body: StartJobBody) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        try:
            job = jobs.start_job(
                workspace_id=workspace_id,
                pack=pack,
                skill="",
                command=body.command,
                extra_args=body.args,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return job.to_summary()

    @ws_router.get("/{workspace_id}/skills/{skill}/artifacts/tree")
    def api_artifact_tree(workspace_id: str, skill: str) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"files": list_artifact_tree(pack, skill)}

    @ws_router.get("/{workspace_id}/skills/{skill}/artifacts/content")
    def api_artifact_content(workspace_id: str, skill: str, path: str = Query(..., min_length=1)) -> dict[str, Any]:
        try:
            pack = registry.load_pack(workspace_id)
            return read_artifact_preview(pack, path)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PathSandboxError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    app.include_router(ws_router)

    @app.get("/api/jobs")
    def api_list_jobs(workspace_id: str = Query(default=""), skill: str = Query(default="")) -> dict[str, Any]:
        return {"jobs": jobs.list_jobs(workspace_id=workspace_id, skill=skill)}

    @app.get("/api/jobs/{job_id}/events")
    async def api_job_events(job_id: str, request: Request) -> StreamingResponse:
        job = jobs.get_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"未找到任务: {job_id}")

        raw_last = request.headers.get("last-event-id") or request.query_params.get("last_event_id") or "0"
        try:
            last_id = int(raw_last)
        except ValueError:
            last_id = 0

        backlog, q = job.subscribe(last_event_id=last_id)

        async def event_stream():
            try:
                for ev in backlog:
                    eid = ev.get("id")
                    prefix = f"id: {eid}\n" if eid is not None else ""
                    yield f"{prefix}event: {ev['type']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                    if ev["type"] == "done":
                        return
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        ev = await asyncio.to_thread(q.get, True, 1.0)
                    except queue.Empty:
                        yield ": keepalive\n\n"
                        continue
                    eid = ev.get("id")
                    prefix = f"id: {eid}\n" if eid is not None else ""
                    yield f"{prefix}event: {ev['type']}\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
                    if ev["type"] == "done":
                        break
            finally:
                job.unsubscribe(q)

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    @app.post("/api/jobs/{job_id}/abort")
    def api_abort_job(job_id: str) -> dict[str, Any]:
        job = jobs.abort_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"未找到任务: {job_id}")
        return job.to_summary()

    # Mount built React static bundle if present.
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="ui-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> Any:
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        index_html = STATIC_DIR / "index.html"
        if index_html.is_file():
            return FileResponse(str(index_html))
        return JSONResponse(
            {"detail": "前端静态产物尚未构建，请在 web/ 目录运行 npm run build。"},
            status_code=503,
        )

    return app


def _open_browser_when_ready(host: str, port: int, timeout_sec: float = 8.0) -> None:
    connect_host = "127.0.0.1" if host in {"127.0.0.1", "localhost"} else host
    url_host = "localhost" if host == "localhost" else (f"[{host}]" if ":" in host else host)
    url = f"http://{url_host}:{port}"
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((connect_host, port), timeout=0.3):
                if os.name == "nt" and hasattr(os, "startfile"):
                    os.startfile(url)  # noqa: S606
                else:
                    webbrowser.open(url, new=2)
                return
        except OSError:
            time.sleep(0.15)


def serve_ui(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    workspace_root: Path | None = None,
    open_browser: bool = True,
) -> int:
    import uvicorn

    root = (workspace_root or Path.cwd()).resolve()
    app = create_app(workspace_root=root)

    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    sock.listen(128)
    actual_port = int(sock.getsockname()[1])
    url_host = f"[{host}]" if ":" in host else host
    url = f"http://{url_host}:{actual_port}"
    print(f"[skill-rsi ui] 正在启动本机控制台: {url} (workspace_root={root})")

    if open_browser:
        threading.Thread(
            target=_open_browser_when_ready,
            args=(host, actual_port),
            daemon=True,
        ).start()

    config = uvicorn.Config(app, host=host, port=actual_port, log_level="warning")
    server = uvicorn.Server(config)
    try:
        server.run(sockets=[sock])
    finally:
        sock.close()
    return 0
