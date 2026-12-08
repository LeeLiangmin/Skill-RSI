"""Holdout acceptance, judging, export, decision, delivery, and matrix CLI subcommands."""

from __future__ import annotations

import argparse

from .common import add_global_target_flags


def register_release_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_ac = sub.add_parser("accept", help="校验 holdout 锁后运行留出集 4 组对比测试并拉回 6 项准入结果")
    add_global_target_flags(sp_ac)
    sp_ac.add_argument("--skill", required=True)
    sp_ac.add_argument("--version", default="v1")
    sp_ac.add_argument("--attempts", type=int, default=3)
    sp_ac.add_argument("--exec-concurrent", type=int, default=4)
    sp_ac.add_argument("--trig-concurrent", type=int, default=8)
    sp_ac.add_argument("--skip-trigger-original", action="store_true")
    sp_ac.add_argument("--skip-exec-original", action="store_true")

    sp_jg = sub.add_parser("judge", help="（可选）对留出集已归档产物运行双盲 A/B 大模型质量评审")
    add_global_target_flags(sp_jg)
    sp_jg.add_argument("--skill", required=True)
    sp_jg.add_argument("--version", default="v1")
    sp_jg.add_argument("--judge-model", default="")
    sp_jg.add_argument("--max-attempts", type=int, default=3)
    sp_jg.add_argument("--tasks", default="", help="可选：仅抽取指定任务 ID（逗号分隔）")

    sp_ex = sub.add_parser("export", help="导出标准审阅包 <workspace>/.artifacts/exports/<skill>/<version>/")
    add_global_target_flags(sp_ex)
    sp_ex.add_argument("--skill", required=True)
    sp_ex.add_argument("--version", default="v1")
    sp_ex.add_argument("--change-summary", required=True)

    sp_sh = sub.add_parser("ship", help="一键执行验收流水线：校验锁版 -> accept -> 可选 judge -> export")
    add_global_target_flags(sp_sh)
    sp_sh.add_argument("--skill", required=True)
    sp_sh.add_argument("--version", default="v1")
    sp_sh.add_argument("--attempts", type=int, default=3)
    sp_sh.add_argument("--exec-concurrent", type=int, default=4)
    sp_sh.add_argument("--trig-concurrent", type=int, default=8)
    sp_sh.add_argument("--skip-trigger-original", action="store_true")
    sp_sh.add_argument("--skip-exec-original", action="store_true")
    sp_sh.add_argument("--judge", action="store_true", help="同时运行正反序双盲产物评审")
    sp_sh.add_argument("--judge-model", default="")
    sp_sh.add_argument("--max-attempts", type=int, default=3)
    sp_sh.add_argument("--change-summary", required=True)

    sp_dc = sub.add_parser("decide", help="持久化记录人工审阅裁决（adopt / reject / retest）")
    add_global_target_flags(sp_dc)
    sp_dc.add_argument("--skill", required=True)
    sp_dc.add_argument("--version", default="v1")
    sp_dc.add_argument("--verdict", choices=["adopt", "reject", "retest"], required=True)
    sp_dc.add_argument("--note", default="")
    sp_dc.add_argument("--ack-regressions", action="store_true", help="确认已审阅留出集双盲评审的可复现回归（采用时存在回归则必填，并须写备注）")

    sp_dl = sub.add_parser("deliver", help="导出只读安全 Unified Diff 补丁包（不改写上游只读仓库）")
    add_global_target_flags(sp_dl)
    sp_dl.add_argument("--skill", required=True)
    sp_dl.add_argument("--version", default="v1")
    sp_dl.add_argument("--out-dir", default="")

    sp_bm = sub.add_parser("batch-matrix", help="叠加工作区内已采用版本运行全量竞争技能联合触发回归")
    add_global_target_flags(sp_bm)
    sp_bm.add_argument("--evals", required=True, help="覆盖包内全量技能正例的 evals.json 路径")
    sp_bm.add_argument("--tag", default="batch1-v1")
    sp_bm.add_argument("--release-version", default="v1")
    sp_bm.add_argument("--attempts", type=int, default=3)
    sp_bm.add_argument("--skip-original", action="store_true")
