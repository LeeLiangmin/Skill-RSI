"""底层工具组（不推进阶段，结果只用于排查）：`tool {run, diagnose, static-gate, accept, judge, export, sync}`。"""

from __future__ import annotations

import argparse

from .common import add_global_target_flags, add_revision_flags


def register_tool_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_tl = sub.add_parser("tool", help="底层工具：单组运行、离线诊断、静态门、单步终验与同步（不推进阶段）")
    tl_sub = sp_tl.add_subparsers(dest="tool_action", required=True)

    sp_rn = tl_sub.add_parser("run", help="运行单类评测（dev/holdout × trigger/execution）并拉回 summary.json")
    add_global_target_flags(sp_rn)
    sp_rn.add_argument("--skill", required=True)
    sp_rn.add_argument("--split", choices=["dev", "holdout"], default="dev")
    sp_rn.add_argument("--track", choices=["trigger", "execution"], required=True)
    sp_rn.add_argument("--arm", dest="arm", choices=["original", "no-skill", "candidate", "release"], default="original")
    add_revision_flags(sp_rn, default="")
    sp_rn.add_argument("--version", default="v1")
    sp_rn.add_argument("--tag", default="")
    sp_rn.add_argument("--job-name", default="")
    sp_rn.add_argument("--attempts", type=int, default=1)
    sp_rn.add_argument("--concurrent", type=int, default=0)
    sp_rn.add_argument("--no-early-stop", action="store_true")
    sp_rn.add_argument("--max-steps", type=int, default=6)
    sp_rn.add_argument("--include-task", action="append", default=[])

    sp_dg = tl_sub.add_parser("diagnose", help="零成本离线分析本地已有 summary.json 并输出诊断简报")
    add_global_target_flags(sp_dg)
    sp_dg.add_argument("--skill", required=True)
    sp_dg.add_argument("--job", required=True, help="运行记录目录下的任务目录名")
    sp_dg.add_argument("--baseline-job", default="", help="可选：对比基线任务目录名")

    sp_sg = tl_sub.add_parser("static-gate", help="检查候选字符数与必留词条")
    add_global_target_flags(sp_sg)
    sp_sg.add_argument("--skill", required=True)
    add_revision_flags(sp_sg, default="")

    sp_ac = tl_sub.add_parser("accept", help="校验 holdout 锁后运行留出集 4 组对比测试并拉回 6 项准入结果")
    add_global_target_flags(sp_ac)
    sp_ac.add_argument("--skill", required=True)
    sp_ac.add_argument("--version", default="v1")
    sp_ac.add_argument("--attempts", type=int, default=3)
    sp_ac.add_argument("--exec-concurrent", type=int, default=4)
    sp_ac.add_argument("--trig-concurrent", type=int, default=8)
    sp_ac.add_argument("--skip-trigger-original", action="store_true")
    sp_ac.add_argument("--skip-exec-original", action="store_true")

    sp_jg = tl_sub.add_parser("judge", help="对留出集已归档产物运行双盲 A/B 大模型质量评审")
    add_global_target_flags(sp_jg)
    sp_jg.add_argument("--skill", required=True)
    sp_jg.add_argument("--version", default="v1")
    sp_jg.add_argument("--judge-model", default="")
    sp_jg.add_argument("--max-attempts", type=int, default=3)
    sp_jg.add_argument("--tasks", default="", help="可选：仅抽取指定任务 ID（逗号分隔）")

    sp_ex = tl_sub.add_parser("export", help="导出审阅包 .artifacts/exports/<fp>/<skill>/<version>/")
    add_global_target_flags(sp_ex)
    sp_ex.add_argument("--skill", required=True)
    sp_ex.add_argument("--version", default="v1")
    sp_ex.add_argument("--change-summary", required=True)

    sp_sy = tl_sub.add_parser("sync", help="无 BOM 同步引擎、工作区配置与上游技能目录至执行后端")
    add_global_target_flags(sp_sy)
    sp_sy.add_argument("--skill", default="")
    sp_sy.add_argument("--all-releases", action="store_true")
    sp_sy.add_argument("--include-holdout", action="store_true")
