"""Shared CLI argument builders."""

from __future__ import annotations

import argparse

from skill_rsi.runtime.agents import BUILTIN_AGENT_PRESETS


def add_global_target_flags(sp: argparse.ArgumentParser) -> None:
    sp.add_argument(
        "--workspace",
        dest="workspace",
        default="",
        help="实验工作区目录或 pack.toml 路径（未传时读取 SKILL_RSI_WORKSPACE 或向上查找 pack.toml）",
    )
    sp.add_argument("--host-config", default="", help="可选：宿主配置 config.toml 路径（未传时读取 SKILL_RSI_CONFIG 或 ~/.config/skill-rsi/config.toml）")
    sp.add_argument(
        "--agent",
        default="",
        help=f"覆盖被测 Agent 预设（内置：{', '.join(BUILTIN_AGENT_PRESETS)}，或传 custom）",
    )
    sp.add_argument("--model", default="", help="覆盖被测大模型（如 openai/gpt-4o、anthropic/claude-sonnet-4-5）")
    sp.add_argument("--api-base", default="", help="覆盖模型网关 Base URL")
    sp.add_argument("--secrets-file", default="", help="覆盖运行环境内的密钥文件路径")


def add_revision_flags(
    sp: argparse.ArgumentParser,
    default: str = "",
    help_text: str = "候选修订名（如 v1-rc1、v1-gepa）",
) -> None:
    sp.add_argument("--revision", dest="revision", default=default, help=help_text)
