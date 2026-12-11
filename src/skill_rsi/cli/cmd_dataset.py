"""题集组（阶段 1）：`dataset {generate, preflight, lock, rotate-holdout}`。"""

from __future__ import annotations

import argparse

from skill_rsi.workflow.budget import add_budget_arguments

from .common import add_global_target_flags, add_revision_flags


def register_dataset_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    prepare = sub.add_parser("prepare", help="出题、定向修题、复验并生成审题单（支持 --skill-path 零到一自动接入）")
    add_global_target_flags(prepare)
    prepare.add_argument("--max-tokens", type=int, help="试点物理 Token 上限")
    prepare.add_argument("--max-cost-usd", type=float, help="试点费用上限（USD）")
    prepare.add_argument("--resume", default="", help="沿用已记录的预算运行编号")
    add_budget_arguments(prepare)
    prepare.add_argument("--skill", default="", help="目标技能名（传 --skill-path 时自动推断）")
    prepare.add_argument("--skill-path", default="", metavar="DIR", help="直接指向上游技能目录（含 SKILL.md），自动初始化工作区并接入")
    prepare.add_argument("--revise", default="", metavar="SPLIT/TRACK/ID", help="退回并修订指定题目")
    prepare.add_argument("--note", default="", help="单题审阅反馈")
    prepare.add_argument("--failure-example", default="", metavar="FILE", help="可选的脱敏失败样例文本")
    prepare.add_argument("--type", choices=["workflow", "knowledge"], default="workflow")
    prepare.add_argument("--max-repair-rounds", type=int, default=0, help="探针失败时自动定向自修的最大轮次（默认 0，不自动自修）")

    sp_sk = sub.add_parser("dataset", help="题集：出题、预检、锁版与留出集轮转")
    sk_sub = sp_sk.add_subparsers(dest="dataset_action", required=True)
    sp_skg = sk_sub.add_parser("generate", help="调用 L4 出题策略（默认脚手架 / --mode llm / --plugin-cmd）生成题集")
    add_global_target_flags(sp_skg)
    sp_skg.add_argument("--skill", required=True)
    sp_skg.add_argument("--type", choices=["workflow", "knowledge"], default="workflow")
    sp_skg.add_argument("--profile", choices=["standard", "lite"], default="")
    sp_skg.add_argument("--mode", choices=["scaffold", "llm"], default="scaffold", help="出题模式：scaffold（静态骨架）或 llm（条款拆解+草案生成）")
    sp_skg.add_argument("--reflect-model", default="", help="覆盖 LLM 出题模型")
    sp_skg.add_argument("--plugin-cmd", default="", help="可选：外部 L4 出题 CLI 命令模板")
    sp_skg.add_argument("--verify-probes", action="store_true", help="生成后自动运行容器零 LLM 三探针预检（不自动锁版）")
    sp_skg.add_argument("--force", action="store_true")

    sp_pf = sk_sub.add_parser("preflight", help="零成本静态检查与题集结构、项目文件唯一性预检")
    add_global_target_flags(sp_pf)
    sp_pf.add_argument("--skill", required=True)
    add_revision_flags(sp_pf, default="")

    sp_skl = sk_sub.add_parser("lock", help="执行 preflight（可选 --verify-probes 容器三探针 / --smoke）并写入 holdout 哈希锁")
    add_global_target_flags(sp_skl)
    sp_skl.add_argument("--skill", required=True)
    sp_skl.add_argument("--review", default="", metavar="REVIEW_ID", help="批准当前审题单并锁版对应题集")
    sp_skl.add_argument("--verify-probes", action="store_true", help="锁定前运行零 LLM 的容器内分级三探针验题")
    sp_skl.add_argument("--require-oracle", action="store_true", help="配合 --verify-probes 强制要求所有执行题提供合理解 solution/solve.sh")
    sp_skl.add_argument("--smoke", action="store_true", help="抽检首题（配合 --verify-probes 或跑 1x 原版冒烟）")

    sp_skr = sk_sub.add_parser("rotate-holdout", help="将已用于指导改写的 holdout/ 归档并安全迁入 dev/")
    add_global_target_flags(sp_skr)
    sp_skr.add_argument("--skill", required=True)
    sp_skr.add_argument("--tag", default="")
