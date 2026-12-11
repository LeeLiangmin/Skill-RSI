"""开发集组（阶段 2～5，不含冻结）：`dev {baseline, check, optimize, evolve, iterate, verify, ledger}`。"""

from __future__ import annotations

import argparse

from .common import add_global_target_flags, add_revision_flags


def register_dev_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_dv = sub.add_parser("dev", help="开发集闭环：基线、候选改写、复测、复核与迭代台账")
    dv_sub = sp_dv.add_subparsers(dest="dev_action", required=True)

    sp_dvb = dv_sub.add_parser("baseline", help="运行 dev 原版基线（知识型自动加跑 no-skill）并打印诊断简报")
    add_global_target_flags(sp_dvb)
    sp_dvb.add_argument("--skill", required=True)
    sp_dvb.add_argument("--attempts", type=int, default=1)
    sp_dvb.add_argument("--include-no-skill", action="store_true")
    sp_dvb.add_argument("--skip-trigger", action="store_true")

    sp_dvc = dv_sub.add_parser("check", help="对候选修订运行 preflight + dev 1x 测试并输出对比诊断与分流建议")
    add_global_target_flags(sp_dvc)
    sp_dvc.add_argument("--skill", required=True)
    add_revision_flags(sp_dvc, default="v1-rc1")
    sp_dvc.add_argument("--attempts", type=int, default=1)
    sp_dvc.add_argument("--skip-trigger", action="store_true")
    sp_dvc.add_argument("--with-trigger", action="store_true", help="即使 frontmatter 未变更也强制执行 dev/trigger")

    sp_dvo = dv_sub.add_parser("optimize", help="调用 L4 外部改写插件（--plugin-cmd）生成并静态验证候选修订")
    add_global_target_flags(sp_dvo)
    sp_dvo.add_argument("--skill", required=True)
    add_revision_flags(sp_dvo, default="v1-rc1")
    sp_dvo.add_argument("--seed-revision", default="", help="可选：种子候选修订名")
    sp_dvo.add_argument("--diagnosis", default="", help="可选：开发集诊断 diagnosis-*.json 路径或文件名")
    sp_dvo.add_argument("--plugin-cmd", default="", help="可选：外部 L4 改写 CLI 命令模板")

    sp_ev = dv_sub.add_parser("evolve", help="（可选）以 v1-rc1 为种子在 dev/ 上运行 GEPA 反思式帕累托演化")
    add_global_target_flags(sp_ev)
    sp_ev.add_argument("--skill", required=True)
    sp_ev.add_argument("--seed-revision", dest="seed_revision", default="v1-rc1", help="初始种子修订名（默认 v1-rc1；传空字符串则从原版演化）")
    sp_ev.add_argument("--run-id", default="v1-gepa")
    sp_ev.add_argument("--reflect-model", default="")
    sp_ev.add_argument("--meta-api-base-env", default="")
    sp_ev.add_argument("--meta-api-key-env", default="")
    sp_ev.add_argument("--meta-default-api-base", default="")
    sp_ev.add_argument("--no-lock-frontmatter", action="store_true", help="关闭 YAML frontmatter 不可变保护")
    sp_ev.add_argument("--max-rounds", type=int, default=4)
    sp_ev.add_argument("--minibatch-size", type=int, default=2)
    sp_ev.add_argument("--concurrent", type=int, default=4)
    sp_ev.add_argument("--reuse-seed-job", default="", help="可选：复用种子已有的 dev 运行目录名")
    sp_ev.add_argument("--diagnosis", default="", help="可选：dev 诊断 JSON 路径或文件名（如 diagnosis-v1-rc1.json）")

    sp_it = dv_sub.add_parser("iterate", help="在 dev/ 内按预算受控自动串联评测、诊断与策略提案闭环")
    add_global_target_flags(sp_it)
    sp_it.add_argument("--skill", required=True)
    sp_it.add_argument("--max-rounds", type=int, default=4, help="最大自动迭代轮次上限（默认 4）")
    sp_it.add_argument("--max-tokens", type=int, default=None, help="可选：累计物理总 Token 预算上限")
    sp_it.add_argument("--max-cost-usd", type=float, default=None, help="可选：累计费用预算上限（USD）")
    sp_it.add_argument("--patience", type=int, default=2, help="连续无改进早停轮次（默认 2）")
    sp_it.add_argument("--attempts", type=int, default=1, help="单轮评测重复试次数（默认 1）")
    sp_it.add_argument("--auto-verify", action="store_true", help="达标时自动补齐 dev verify（不自动冻结或交付）")
    sp_it.add_argument("--auto-mode", action="store_true", help="基线能力不足时自动切入 enhance 补强模式并锁定预算")
    sp_it.add_argument("--plugin-cmd", default="", help="可选：外部 L4 改写 CLI 命令模板")
    sp_it.add_argument("--seed-revision", default="", help="可选：从已有候选修订及其 dev 诊断/对照反馈起步续改")
    sp_it.add_argument("--resume", default="", help="可选：从指定 run_id 的台账检查点续跑")
    sp_it.add_argument("--no-lock-frontmatter", action="store_true", help="关闭 YAML frontmatter 不可变保护")
    sp_it.add_argument("--reflect-model", default="", help="覆盖反思改写大模型")

    sp_dvv = dv_sub.add_parser("verify", help="运行 dev 3x 复核与 6 项准入预检（dev-gate + 关键产物匿名对照）")
    add_global_target_flags(sp_dvv)
    sp_dvv.add_argument("--skill", required=True)
    add_revision_flags(sp_dvv, default="v1-rc1")
    sp_dvv.add_argument("--attempts", type=int, default=3)
    sp_dvv.add_argument("--rerun-original", action="store_true")
    sp_dvv.add_argument("--skip-dev-judge", action="store_true", help="跳过冻结前 key_review_tasks 匿名产物对照")
    sp_dvv.add_argument("--judge-model", default="", help="覆盖 dev verify 匿名对照裁判模型")

    sp_lg = dv_sub.add_parser("ledger", help="查看技能的结构化运行与迭代台账（ledger.jsonl）")
    add_global_target_flags(sp_lg)
    sp_lg.add_argument("--skill", required=True)
    sp_lg.add_argument("--run-id", default="", help="可选：只查看指定 run_id 的记录")
    sp_lg.add_argument("--json", action="store_true", help="以 JSON 数组输出")
