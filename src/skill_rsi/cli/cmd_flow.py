"""顶层 v3 主流程命令：`run`、`decide` 与 `trace import`（复用底层原语与状态机）。"""

from __future__ import annotations

import argparse

from skill_rsi.workflow.budget import add_budget_arguments

from .common import add_global_target_flags


def register_flow_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_run = sub.add_parser("run", help="门禁 1 至门禁 2 全自动可续跑闭环（锁版、开发集迭代复核、定稿与留出终验）")
    add_global_target_flags(sp_run)
    sp_run.add_argument("--skill", required=True)
    sp_run.add_argument("--lock", action="store_true", help="首次从 drafted 推进时先完成锁版")
    sp_run.add_argument("--review", default="", metavar="REVIEW_ID", help="配合 --lock 指定已通过审阅的审题单 ID")
    sp_run.add_argument("--max-rounds", type=int, default=4)
    sp_run.add_argument("--max-tokens", type=int, default=None, help="物理 Token 用量上限，按步骤检查")
    sp_run.add_argument("--max-cost-usd", type=float, default=None, help="费用（USD）用量上限，按步骤检查。单步消耗可能超出估算。")
    add_budget_arguments(sp_run)
    sp_run.add_argument("--patience", type=int, default=2)
    sp_run.add_argument("--attempts", type=int, default=1)
    sp_run.add_argument("--version", default="", help="可选：显式指定冻结版本号（默认自动递增）")
    sp_run.add_argument("--change-summary", default="")
    sp_run.add_argument("--judge", action=argparse.BooleanOptionalAction, default=True, help="是否在留出集终验中运行双盲质量评审（默认开启，可用 --no-judge 关闭）")
    sp_run.add_argument("--auto-mode", action=argparse.BooleanOptionalAction, default=True, help="基线能力不足时自动从 prune 切入 enhance 补强并锁预算（默认开启）")
    sp_run.add_argument("--judge-model", default="")
    sp_run.add_argument("--plugin-cmd", default="")
    sp_run.add_argument("--seed-revision", default="")
    sp_run.add_argument("--resume", default="")
    sp_run.add_argument("--no-lock-frontmatter", action="store_true")
    sp_run.add_argument("--reflect-model", default="")

    sp_dec = sub.add_parser("decide", help="人工门禁 2 裁决：--adopt 自动交付，--reject --next-round 自动轮转并增量出题")
    add_global_target_flags(sp_dec)
    sp_dec.add_argument("--skill", required=True)
    sp_dec.add_argument("--version", default="", help="可选：默认自动推断最新待裁决版本")
    sp_dec.add_argument("--adopt", action="store_true", help="采用并自动导出只读补丁")
    sp_dec.add_argument("--reject", action="store_true", help="退回候选")
    sp_dec.add_argument("--retest", action="store_true", help="退回 frozen 重新终验")
    sp_dec.add_argument("--verdict", choices=["adopt", "reject", "retest"], default="")
    sp_dec.add_argument("--note", default="")
    sp_dec.add_argument("--ack-regressions", action="store_true")
    sp_dec.add_argument("--next-round", action="store_true", help="配合 --reject 自动轮转留出集并增量准备新留出题")
    sp_dec.add_argument("--max-rotations", type=int, default=1, help="配合 --next-round 的受控留出集轮转上限（默认 1 次）")
    sp_dec.add_argument("--no-deliver", action="store_true", help="配合 --adopt 仅记录裁决、暂不导出补丁")
    sp_dec.add_argument("--out-dir", default="")

    sp_tr = sub.add_parser("trace", help="真实失败轨迹脱敏导入（进入草案，须经人工门禁 1 审题锁版）")
    tr_sub = sp_tr.add_subparsers(dest="trace_action", required=True)
    sp_ti = tr_sub.add_parser("import", help="将真实失败样例脱敏防注入后生成回归题草案")
    add_global_target_flags(sp_ti)
    sp_ti.add_argument("--skill", required=True)
    sp_ti.add_argument("--task-id", default="", help="回归题号（小写字母、数字、连字符和下划线）")
    sp_ti.add_argument("--prompt", default="", help="原始用户输入")
    sp_ti.add_argument("--expected", default="", help="预期产物或行为")
    sp_ti.add_argument("--observed", default="", help="实际观察到的失败现象")
    sp_ti.add_argument("--split", choices=["dev", "holdout"], default="dev")
    sp_ti.add_argument("--safety-redline", default="", help="可选：标记为安全红线契约 ID")
    sp_ti.add_argument("--from-json", default="", metavar="FILE", help="可选：从 JSON 文件读取轨迹字段")
