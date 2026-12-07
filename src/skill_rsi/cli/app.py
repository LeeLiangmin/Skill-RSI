#!/usr/bin/env python3
"""Thin CLI entrypoint for `skill-rsi`."""

from __future__ import annotations

import argparse
import sys

from skill_rsi.runtime.agents import BUILTIN_AGENT_PRESETS
from skill_rsi.workflow.orchestrator import dispatch_cli


def _add_global_target_flags(sp: argparse.ArgumentParser) -> None:
    sp.add_argument(
        "--workspace",
        "--pack",
        dest="workspace",
        default="",
        help="实验工作区目录或 pack.toml 路径（未传时读取 SKILL_RSI_WORKSPACE 或向上查找 pack.toml）",
    )
    sp.add_argument("--host-config", default="", help="可选：全局宿主机 config.toml / harness.toml 路径")
    sp.add_argument(
        "--agent",
        default="",
        help=f"覆盖被测 Agent 预设（内置：{', '.join(BUILTIN_AGENT_PRESETS)}，或传 custom）",
    )
    sp.add_argument("--model", default="", help="覆盖被测大模型（如 openai/gpt-4o、anthropic/claude-sonnet-4-5）")
    sp.add_argument("--api-base", default="", help="覆盖模型网关 Base URL")
    sp.add_argument("--secrets-file", default="", help="覆盖运行环境内的密钥文件路径")


def _add_revision_flags(
    sp: argparse.ArgumentParser,
    default: str = "",
    help_text: str = "候选修订名（如 v1-rc1、v1-gepa）",
) -> None:
    sp.add_argument("--revision", "--candidate", dest="revision", default=default, help=help_text)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="skill-rsi", description="skill-rsi 通用 Agent Skill 递归自改进与评测 CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    # env doctor / setup / prune
    sp_env = sub.add_parser("env", help="执行环境检查、初始化与临时镜像清理")
    env_sub = sp_env.add_subparsers(dest="env_action", required=True)
    sp_doc = env_sub.add_parser("doctor", help="检查 Docker、Harbor venv、uid=1000、密钥、镜像与目标 Agent CLI")
    _add_global_target_flags(sp_doc)
    sp_set = env_sub.add_parser("setup", help="自动创建运行目录、uid=1000 用户并安装 Harbor")
    _add_global_target_flags(sp_set)
    sp_set.add_argument("--harbor-version", default="0.25.0")
    sp_set.add_argument("--pypi-index", default="", help="可选 PyPI 镜像源")
    sp_prn = env_sub.add_parser("prune", help="清理临时共享评测镜像与 _staged 暂存目录")
    _add_global_target_flags(sp_prn)
    sp_prn.add_argument("--dry-run", action="store_true", help="仅预览可清理项，不执行删除")

    # image build
    sp_img = sub.add_parser("image", help="构建通用基础 Agent 镜像与技能包工具链镜像")
    img_sub = sp_img.add_subparsers(dest="image_action", required=True)
    sp_ib = img_sub.add_parser("build", help="按 Dockerfile 分层构建评测基础镜像")
    _add_global_target_flags(sp_ib)
    sp_ib.add_argument("--base-agent", action="store_true", help="同时构建底层通用 skill-harness/base-agent:latest 镜像")
    sp_ib.add_argument("--no-cache", action="store_true")

    # workspace (alias: pack) init / list
    sp_pk = sub.add_parser("workspace", aliases=["pack"], help="管理实验工作区（初始化外部技能包、查看技能状态）")
    pk_sub = sp_pk.add_subparsers(dest="workspace_action", required=True)
    sp_pi = pk_sub.add_parser("init", help="为任意外部技能目录初始化独立实验工作区与 pack.toml")
    sp_pi.add_argument("--name", required=True, help="工作区名称")
    sp_pi.add_argument("--upstream-root", action="append", required=True, help="包含 <skill>/SKILL.md 的上游路径（可多次传入）")
    sp_pi.add_argument("--base-image", default="skill-harness/base-agent:latest")
    sp_pi.add_argument("--agent", default="opencode")
    sp_pi.add_argument("--model", default="deepseek-compat/deepseek-flash")
    sp_pi.add_argument("--description", default="")
    sp_pi.add_argument("--out-dir", default="")
    sp_pl = pk_sub.add_parser("list", help="列出工作区中已发现的全部上游技能")
    _add_global_target_flags(sp_pl)

    # status
    sp_st = sub.add_parser("status", help="查看工作区内各技能的生命周期阶段与建议下一步命令")
    _add_global_target_flags(sp_st)
    sp_st.add_argument("--skill", default="", help="可选：只查看指定技能")

    # dataset (alias: skill) init / generate / lock (lock-dataset) / rotate-holdout
    sp_sk = sub.add_parser("dataset", aliases=["skill"], help="单个技能的建档造题脚手架、数据集锁版与留出集轮转")
    sk_sub = sp_sk.add_subparsers(dest="dataset_action", required=True)
    sp_ski = sk_sub.add_parser("init", help="生成 clauses.md、manifest.json 与 dev/holdout 最小可预检骨架")
    _add_global_target_flags(sp_ski)
    sp_ski.add_argument("--skill", required=True)
    sp_ski.add_argument("--type", choices=["workflow", "knowledge"], default="workflow")
    sp_ski.add_argument("--profile", choices=["standard", "lite"], default="")
    sp_ski.add_argument("--force", action="store_true")
    sp_skg = sk_sub.add_parser("generate", help="调用 L4 出题策略（默认内置脚手架或 --plugin-cmd 外部出题插件）生成数据集")
    _add_global_target_flags(sp_skg)
    sp_skg.add_argument("--skill", required=True)
    sp_skg.add_argument("--type", choices=["workflow", "knowledge"], default="workflow")
    sp_skg.add_argument("--profile", choices=["standard", "lite"], default="")
    sp_skg.add_argument("--plugin-cmd", default="", help="可选：外部 L4 出题 CLI 命令模板")
    sp_skg.add_argument("--force", action="store_true")
    sp_skl = sk_sub.add_parser("lock", aliases=["lock-dataset"], help="执行 preflight（可选 --verify-probes 容器三探针 / --smoke）并写入 holdout 哈希锁")
    _add_global_target_flags(sp_skl)
    sp_skl.add_argument("--skill", required=True)
    sp_skl.add_argument("--verify-probes", action="store_true", help="锁定前运行零 LLM 的容器内分级三探针验题")
    sp_skl.add_argument("--require-oracle", action="store_true", help="配合 --verify-probes 强制要求所有执行题提供合理解 solution/solve.sh")
    sp_skl.add_argument("--smoke", action="store_true", help="抽检首题（配合 --verify-probes 或跑 1x 原版冒烟）")
    sp_skr = sk_sub.add_parser("rotate-holdout", help="将已用于指导改写的 holdout/ 归档并安全迁入 dev/")
    _add_global_target_flags(sp_skr)
    sp_skr.add_argument("--skill", required=True)
    sp_skr.add_argument("--tag", default="")

    # static-gate
    sp_sg = sub.add_parser("static-gate", help="检查候选字符数与必留词条")
    _add_global_target_flags(sp_sg)
    sp_sg.add_argument("--skill", required=True)
    _add_revision_flags(sp_sg, default="")

    # preflight
    sp_pf = sub.add_parser("preflight", help="零成本静态检查与数据集结构、项目文件唯一性预检")
    _add_global_target_flags(sp_pf)
    sp_pf.add_argument("--skill", required=True)
    _add_revision_flags(sp_pf, default="")

    # sync
    sp_sy = sub.add_parser("sync", help="无 BOM 同步引擎、工作区配置与上游技能目录至执行后端")
    _add_global_target_flags(sp_sy)
    sp_sy.add_argument("--skill", default="")
    sp_sy.add_argument("--all-releases", action="store_true")
    sp_sy.add_argument("--include-holdout", action="store_true")

    # dev baseline / check / verify / optimize
    sp_dv = sub.add_parser("dev", help="开发集闭环工作流宏命令（baseline / check / verify / optimize）")
    dv_sub = sp_dv.add_subparsers(dest="dev_action", required=True)
    sp_dvb = dv_sub.add_parser("baseline", help="运行 dev 原版基线（知识型自动加跑 no-skill）并打印诊断简报")
    _add_global_target_flags(sp_dvb)
    sp_dvb.add_argument("--skill", required=True)
    sp_dvb.add_argument("--attempts", type=int, default=1)
    sp_dvb.add_argument("--include-no-skill", action="store_true")
    sp_dvb.add_argument("--skip-trigger", action="store_true")
    sp_dvc = dv_sub.add_parser("check", help="对候选修订运行 preflight + dev 1x 测试并输出对比诊断与分流建议")
    _add_global_target_flags(sp_dvc)
    sp_dvc.add_argument("--skill", required=True)
    _add_revision_flags(sp_dvc, default="v1-rc1")
    sp_dvc.add_argument("--attempts", type=int, default=1)
    sp_dvc.add_argument("--skip-trigger", action="store_true")
    sp_dvc.add_argument("--with-trigger", action="store_true", help="即使 frontmatter 未变更也强制执行 dev/trigger")
    sp_dvv = dv_sub.add_parser("verify", help="运行 dev 3x 复核与 6 项准入预检（dev-gate + 关键产物匿名对照）")
    _add_global_target_flags(sp_dvv)
    sp_dvv.add_argument("--skill", required=True)
    _add_revision_flags(sp_dvv, default="v1-rc1")
    sp_dvv.add_argument("--attempts", type=int, default=3)
    sp_dvv.add_argument("--rerun-original", action="store_true")
    sp_dvv.add_argument("--skip-dev-judge", action="store_true", help="跳过冻结前 key_review_tasks 匿名产物对照")
    sp_dvv.add_argument("--judge-model", default="", help="覆盖 dev verify 匿名对照裁判模型")
    sp_dvo = dv_sub.add_parser("optimize", help="调用 L4 外部改写插件（--plugin-cmd）生成并静态验证候选修订")
    _add_global_target_flags(sp_dvo)
    sp_dvo.add_argument("--skill", required=True)
    _add_revision_flags(sp_dvo, default="v1-rc1")
    sp_dvo.add_argument("--seed-revision", default="", help="可选：种子候选修订名")
    sp_dvo.add_argument("--diagnosis", default="", help="可选：开发集诊断 diagnosis-*.json 路径或文件名")
    sp_dvo.add_argument("--plugin-cmd", default="", help="可选：外部 L4 改写 CLI 命令模板")

    # diagnose
    sp_dg = sub.add_parser("diagnose", help="零成本离线分析本地已有 summary.json 并输出诊断简报")
    _add_global_target_flags(sp_dg)
    sp_dg.add_argument("--skill", required=True)
    sp_dg.add_argument("--job", required=True, help="runs/<skill>/ 下的任务目录名")
    sp_dg.add_argument("--baseline-job", default="", help="可选：对比基线任务目录名")

    # freeze
    sp_fr = sub.add_parser("freeze", help="核验 holdout 锁与静态门后锁定至 <workspace>/releases/<skill>/<ver>/")
    _add_global_target_flags(sp_fr)
    sp_fr.add_argument("--skill", required=True)
    _add_revision_flags(sp_fr, default="")
    sp_fr.add_argument("--version", default="v1")
    sp_fr.add_argument("--force", action="store_true")
    sp_fr.add_argument("--allow-unverified", action="store_true", help="显式跳过 dev-gate / dev-judge 复核门禁（不推荐）")

    # run
    sp_rn = sub.add_parser("run", help="运行单类评测（dev/holdout × trigger/execution）并拉回 summary.json")
    _add_global_target_flags(sp_rn)
    sp_rn.add_argument("--skill", required=True)
    sp_rn.add_argument("--split", choices=["dev", "holdout"], default="dev")
    sp_rn.add_argument("--track", choices=["trigger", "execution"], required=True)
    sp_rn.add_argument("--arm", "--target", dest="arm", choices=["original", "no-skill", "candidate", "release"], default="original")
    _add_revision_flags(sp_rn, default="")
    sp_rn.add_argument("--version", default="v1")
    sp_rn.add_argument("--tag", default="")
    sp_rn.add_argument("--job-name", default="")
    sp_rn.add_argument("--attempts", type=int, default=1)
    sp_rn.add_argument("--concurrent", type=int, default=0)
    sp_rn.add_argument("--no-early-stop", action="store_true")
    sp_rn.add_argument("--max-steps", type=int, default=6)
    sp_rn.add_argument("--include-task", action="append", default=[])

    # evolve
    sp_ev = sub.add_parser("evolve", help="（可选）以 v1-rc1 为种子在 dev/ 上运行 GEPA 反思式帕累托演化")
    _add_global_target_flags(sp_ev)
    sp_ev.add_argument("--skill", required=True)
    sp_ev.add_argument("--seed-revision", "--seed-candidate", dest="seed_revision", default="v1-rc1", help="初始种子修订名（默认 v1-rc1；传空字符串则从原版演化）")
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

    # accept
    sp_ac = sub.add_parser("accept", help="校验 holdout 锁后运行留出集 4 组对比测试并拉回 6 项准入结果")
    _add_global_target_flags(sp_ac)
    sp_ac.add_argument("--skill", required=True)
    sp_ac.add_argument("--version", default="v1")
    sp_ac.add_argument("--attempts", type=int, default=3)
    sp_ac.add_argument("--exec-concurrent", type=int, default=4)
    sp_ac.add_argument("--trig-concurrent", type=int, default=8)
    sp_ac.add_argument("--skip-trigger-original", action="store_true")
    sp_ac.add_argument("--skip-exec-original", action="store_true")

    # judge
    sp_jg = sub.add_parser("judge", help="（可选）对留出集已归档产物运行双盲 A/B 大模型质量评审")
    _add_global_target_flags(sp_jg)
    sp_jg.add_argument("--skill", required=True)
    sp_jg.add_argument("--version", default="v1")
    sp_jg.add_argument("--judge-model", default="")
    sp_jg.add_argument("--max-attempts", type=int, default=3)
    sp_jg.add_argument("--tasks", default="", help="可选：仅抽取指定任务 ID（逗号分隔）")

    # export
    sp_ex = sub.add_parser("export", help="导出标准审阅包 <workspace>/.artifacts/exports/<skill>/<version>/")
    _add_global_target_flags(sp_ex)
    sp_ex.add_argument("--skill", required=True)
    sp_ex.add_argument("--version", default="v1")
    sp_ex.add_argument("--change-summary", required=True)

    # ship
    sp_sh = sub.add_parser("ship", help="一键执行验收流水线：校验锁版 -> accept -> 可选 judge -> export")
    _add_global_target_flags(sp_sh)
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

    # decide
    sp_dc = sub.add_parser("decide", help="持久化记录人工审阅裁决（adopt / reject / retest）")
    _add_global_target_flags(sp_dc)
    sp_dc.add_argument("--skill", required=True)
    sp_dc.add_argument("--version", default="v1")
    sp_dc.add_argument("--verdict", choices=["adopt", "reject", "retest"], required=True)
    sp_dc.add_argument("--note", default="")

    # deliver
    sp_dl = sub.add_parser("deliver", help="导出只读安全 Unified Diff 补丁包（不改写上游只读仓库）")
    _add_global_target_flags(sp_dl)
    sp_dl.add_argument("--skill", required=True)
    sp_dl.add_argument("--version", default="v1")
    sp_dl.add_argument("--out-dir", default="")

    # batch-matrix
    sp_bm = sub.add_parser("batch-matrix", help="叠加工作区内已采用版本运行全量竞争技能联合触发回归")
    _add_global_target_flags(sp_bm)
    sp_bm.add_argument("--evals", required=True, help="覆盖包内全量技能正例的 evals.json 路径")
    sp_bm.add_argument("--tag", default="batch1-v1")
    sp_bm.add_argument("--release-version", default="v1")
    sp_bm.add_argument("--attempts", type=int, default=3)
    sp_bm.add_argument("--skip-original", action="store_true")

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return dispatch_cli(args)


if __name__ == "__main__":
    sys.exit(main())
