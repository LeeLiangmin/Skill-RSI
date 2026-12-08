"""Workspace and status CLI subcommands."""

from __future__ import annotations

import argparse

from skill_rsi.core.defaults import DEFAULT_SUBJECT_MODEL

from .common import add_global_target_flags


def register_workspace_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_pk = sub.add_parser("workspace", aliases=["pack"], help="管理实验工作区（初始化外部技能包、查看技能状态）")
    pk_sub = sp_pk.add_subparsers(dest="workspace_action", required=True)
    sp_pi = pk_sub.add_parser("init", help="为任意外部技能目录初始化独立实验工作区与 pack.toml")
    sp_pi.add_argument("--name", required=True, help="工作区名称")
    sp_pi.add_argument("--upstream-root", action="append", required=True, help="包含 <skill>/SKILL.md 的上游路径（可多次传入）")
    sp_pi.add_argument("--base-image", default="skill-harness/base-agent:latest")
    sp_pi.add_argument("--agent", default="opencode")
    sp_pi.add_argument("--model", default=DEFAULT_SUBJECT_MODEL)
    sp_pi.add_argument("--description", default="")
    sp_pi.add_argument("--out-dir", default="", help="工作区目录；未传时，当前目录下有 workspaces 目录则建在其中的 <name> 子目录，否则为 ./<name>")
    sp_pl = pk_sub.add_parser("list", help="列出工作区中已发现的全部上游技能")
    add_global_target_flags(sp_pl)
    sp_cf = pk_sub.add_parser("config", help="查看工作区的生效配置")
    cf_sub = sp_cf.add_subparsers(dest="config_action", required=True)
    sp_cs = cf_sub.add_parser("show", help="列出每个配置项的生效值与来源（default/host/pack/env/cli），不显示凭据取值")
    add_global_target_flags(sp_cs)
    sp_cs.add_argument("--json", action="store_true", help="以 JSON 输出")

    sp_st = sub.add_parser("status", help="查看工作区内各技能的生命周期阶段与建议下一步命令")
    add_global_target_flags(sp_st)
    sp_st.add_argument("--skill", default="", help="可选：只查看指定技能")
