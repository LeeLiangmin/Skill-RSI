#!/usr/bin/env python3
"""Thin CLI entrypoint for `skill-rsi`."""

from __future__ import annotations

import argparse
import sys

from skill_rsi import __version__
from skill_rsi.core.config_schema import ConfigError
from skill_rsi.workflow.orchestrator import dispatch_cli

from .cmd_dataset import register_dataset_commands
from .cmd_env import register_env_commands
from .cmd_loop import register_loop_commands
from .cmd_release import register_release_commands
from .cmd_workspace import register_workspace_commands


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="skill-rsi", description="skill-rsi 通用 Agent Skill 递归自改进与评测 CLI")
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    register_env_commands(sub)
    register_workspace_commands(sub)
    register_dataset_commands(sub)
    register_loop_commands(sub)
    register_release_commands(sub)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return dispatch_cli(args)
    except ConfigError as exc:
        # 用法或配置错误（含配置校验失败、未找到工作区）统一以退出码 2 退出
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
