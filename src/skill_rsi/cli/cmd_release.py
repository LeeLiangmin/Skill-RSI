"""发布组（阶段 5 的冻结与阶段 6～7）：`release {freeze, ship, decide, deliver, batch-matrix}`。"""

from __future__ import annotations

import argparse

from .common import add_global_target_flags, add_revision_flags


def register_release_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_rl = sub.add_parser("release", help="发布：冻结、留出集终验、人工裁决、交付与整批联合回归")
    rl_sub = sp_rl.add_subparsers(dest="release_action", required=True)

    sp_fr = rl_sub.add_parser("freeze", help="核验 holdout 锁、复核结论与静态门后冻结至 releases/<skill>/<ver>/")
    add_global_target_flags(sp_fr)
    sp_fr.add_argument("--skill", required=True)
    add_revision_flags(sp_fr, default="")
    sp_fr.add_argument("--version", default="v1")
    sp_fr.add_argument("--force", action="store_true")
    sp_fr.add_argument("--allow-unverified", action="store_true", help="显式跳过 dev-gate / dev-judge 复核门禁（不推荐）")

    sp_sh = rl_sub.add_parser("ship", help="留出集终验：校验锁版 -> 4 组对比 -> 可选双盲评审 -> 导出审阅包")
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

    sp_dc = rl_sub.add_parser("decide", help="持久化记录人工审阅裁决（adopt / reject / retest）")
    add_global_target_flags(sp_dc)
    sp_dc.add_argument("--skill", required=True)
    sp_dc.add_argument("--version", default="v1")
    sp_dc.add_argument("--verdict", choices=["adopt", "reject", "retest"], required=True)
    sp_dc.add_argument("--note", default="")
    sp_dc.add_argument("--ack-regressions", action="store_true", help="确认已审阅留出集双盲评审的可复现回归（采用时存在回归则必填，并须写备注）")

    sp_dl = rl_sub.add_parser("deliver", help="导出只读 Unified Diff 补丁包（不改写上游只读仓库）")
    add_global_target_flags(sp_dl)
    sp_dl.add_argument("--skill", required=True)
    sp_dl.add_argument("--version", default="v1")
    sp_dl.add_argument("--out-dir", default="")

    sp_bm = rl_sub.add_parser("batch-matrix", help="叠加工作区内已采用版本运行全量竞争技能联合触发回归")
    add_global_target_flags(sp_bm)
    sp_bm.add_argument("--evals", required=True, help="覆盖包内全量技能正例的 evals.json 路径")
    sp_bm.add_argument("--tag", default="batch1-v1")
    sp_bm.add_argument("--release-version", default="v1")
    sp_bm.add_argument("--attempts", type=int, default=3)
    sp_bm.add_argument("--skip-original", action="store_true")
