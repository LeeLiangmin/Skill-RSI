"""CLI plugin entry point for optional `skill-rsi ui` console."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def register(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register `skill-rsi ui` via `skill_rsi.cli_plugins` entry point."""
    sp = sub.add_parser("ui", help="启动可选本机可视化管理控制台（需安装 skill-rsi[ui]）")
    sp.add_argument("--host", default="127.0.0.1", help="监听地址（仅允许本机回环地址，默认 127.0.0.1）")
    sp.add_argument("--port", type=int, default=8765, help="监听端口（默认 8765，传 0 自动分配）")
    sp.add_argument("--workspace-root", default="", help="工作区自动扫描根目录（默认当前目录）")
    sp.add_argument("--no-open", action="store_true", help="启动后不自动打开浏览器")
    sp.set_defaults(_plugin_handler=run_ui_command)


def run_ui_command(args: argparse.Namespace) -> int:
    host = str(getattr(args, "host", "127.0.0.1") or "127.0.0.1").strip()
    if host not in LOOPBACK_HOSTS:
        print(
            f"ERROR: 控制台仅允许监听本机回环地址（127.0.0.1 / localhost / ::1），拒绝监听 {host!r}。",
            file=sys.stderr,
        )
        return 2

    port = int(getattr(args, "port", 8765))
    if port < 0 or port > 65535:
        print(f"ERROR: 无效端口号 {port}。", file=sys.stderr)
        return 2

    try:
        from .server import serve_ui
    except ModuleNotFoundError as exc:
        missing = exc.name or ""
        if missing in {"fastapi", "uvicorn", "starlette"}:
            print(
                'ERROR: 未安装控制台可选依赖，请先运行: pip install "skill-rsi[ui]"',
                file=sys.stderr,
            )
            return 2
        raise

    raw_root = str(getattr(args, "workspace_root", "") or "").strip()
    workspace_root = Path(raw_root).expanduser().resolve() if raw_root else Path.cwd().resolve()
    return int(
        serve_ui(
            host=host,
            port=port,
            workspace_root=workspace_root,
            open_browser=not bool(getattr(args, "no_open", False)),
        )
    )
