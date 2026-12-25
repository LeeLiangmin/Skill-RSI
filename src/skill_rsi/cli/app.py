#!/usr/bin/env python3
"""Thin CLI entrypoint for `skill-rsi`."""

from __future__ import annotations

import argparse
from importlib.metadata import entry_points
import sys

from skill_rsi import __version__
from skill_rsi.core.errors import exit_code_for
from skill_rsi.workflow.orchestrator import dispatch_cli

from .aliases import normalize_argv
from .cmd_dataset import register_dataset_commands
from .cmd_dev import register_dev_commands
from .cmd_env import register_env_commands
from .cmd_flow import register_flow_commands
from .cmd_release import register_release_commands
from .cmd_tool import register_tool_commands
from .cmd_workspace import register_workspace_commands


def _register_cli_plugins(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """发现并注册通过 `skill_rsi.cli_plugins` entry point 挂载的可选子命令。"""
    for ep in entry_points(group="skill_rsi.cli_plugins"):
        try:
            register_fn = ep.load()
            register_fn(sub)
        except Exception as exc:
            print(f"WARNING: 跳过无效 CLI 插件 {ep.name!r}: {exc}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="skill-rsi", description="skill-rsi 通用 Agent Skill 递归自改进与评测 CLI")
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="{analyze,prepare,run,decide,trace,status,env,image,workspace,dataset,dev,release,tool,...}")
    register_env_commands(sub)
    register_workspace_commands(sub)
    register_dataset_commands(sub)
    register_dev_commands(sub)
    register_release_commands(sub)
    register_tool_commands(sub)
    register_flow_commands(sub)
    _register_cli_plugins(sub)
    return p


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    normalized = normalize_argv(raw)
    parser = build_parser()
    args = parser.parse_args(normalized)
    args._argv = normalized
    try:
        plugin_handler = getattr(args, "_plugin_handler", None)
        if callable(plugin_handler):
            return int(plugin_handler(args))
        return dispatch_cli(args)
    except BaseException as exc:
        code = exit_code_for(exc)
        if code is None:
            raise
        message = "运行被中断" if isinstance(exc, KeyboardInterrupt) else str(exc)
        print(f"ERROR: {message}", file=sys.stderr)
        return code


if __name__ == "__main__":
    sys.exit(main())
