"""Dataset, static-gate, and preflight CLI subcommands."""

from __future__ import annotations

import argparse

from .common import add_global_target_flags, add_revision_flags


def register_dataset_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_sk = sub.add_parser("dataset", aliases=["skill"], help="单个技能的建档造题脚手架、数据集锁版与留出集轮转")
    sk_sub = sp_sk.add_subparsers(dest="dataset_action", required=True)
    sp_ski = sk_sub.add_parser("init", help="生成 clauses.md、manifest.json 与 dev/holdout 最小可预检骨架")
    add_global_target_flags(sp_ski)
    sp_ski.add_argument("--skill", required=True)
    sp_ski.add_argument("--type", choices=["workflow", "knowledge"], default="workflow")
    sp_ski.add_argument("--profile", choices=["standard", "lite"], default="")
    sp_ski.add_argument("--force", action="store_true")
    sp_skg = sk_sub.add_parser("generate", help="调用 L4 出题策略（默认脚手架 / --mode llm / --plugin-cmd）生成数据集")
    add_global_target_flags(sp_skg)
    sp_skg.add_argument("--skill", required=True)
    sp_skg.add_argument("--type", choices=["workflow", "knowledge"], default="workflow")
    sp_skg.add_argument("--profile", choices=["standard", "lite"], default="")
    sp_skg.add_argument("--mode", choices=["scaffold", "llm"], default="scaffold", help="出题模式：scaffold（静态骨架）或 llm（条款拆解+草案生成）")
    sp_skg.add_argument("--reflect-model", default="", help="覆盖 LLM 出题模型")
    sp_skg.add_argument("--plugin-cmd", default="", help="可选：外部 L4 出题 CLI 命令模板")
    sp_skg.add_argument("--verify-probes", action="store_true", help="生成后自动运行容器零 LLM 三探针预检（不自动锁版）")
    sp_skg.add_argument("--force", action="store_true")
    sp_skl = sk_sub.add_parser(
        "lock",
        aliases=["lock-dataset"],
        help="执行 preflight（可选 --verify-probes 容器三探针 / --smoke）并写入 holdout 哈希锁",
    )
    add_global_target_flags(sp_skl)
    sp_skl.add_argument("--skill", required=True)
    sp_skl.add_argument("--verify-probes", action="store_true", help="锁定前运行零 LLM 的容器内分级三探针验题")
    sp_skl.add_argument("--require-oracle", action="store_true", help="配合 --verify-probes 强制要求所有执行题提供合理解 solution/solve.sh")
    sp_skl.add_argument("--smoke", action="store_true", help="抽检首题（配合 --verify-probes 或跑 1x 原版冒烟）")
    sp_skr = sk_sub.add_parser("rotate-holdout", help="将已用于指导改写的 holdout/ 归档并安全迁入 dev/")
    add_global_target_flags(sp_skr)
    sp_skr.add_argument("--skill", required=True)
    sp_skr.add_argument("--tag", default="")

    sp_sg = sub.add_parser("static-gate", help="检查候选字符数与必留词条")
    add_global_target_flags(sp_sg)
    sp_sg.add_argument("--skill", required=True)
    add_revision_flags(sp_sg, default="")

    sp_pf = sub.add_parser("preflight", help="零成本静态检查与数据集结构、项目文件唯一性预检")
    add_global_target_flags(sp_pf)
    sp_pf.add_argument("--skill", required=True)
    add_revision_flags(sp_pf, default="")
