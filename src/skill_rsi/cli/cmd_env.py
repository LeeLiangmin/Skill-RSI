"""Environment, image, and sync CLI subcommands."""

from __future__ import annotations

import argparse

from .common import add_global_target_flags


def register_env_commands(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    sp_env = sub.add_parser("env", help="执行环境检查、初始化与临时镜像清理")
    env_sub = sp_env.add_subparsers(dest="env_action", required=True)
    sp_doc = env_sub.add_parser("doctor", help="检查 Docker、Harbor venv、uid=1000、密钥、镜像与目标 Agent CLI")
    add_global_target_flags(sp_doc)
    sp_set = env_sub.add_parser("setup", help="自动创建运行目录、uid=1000 用户并安装 Harbor")
    add_global_target_flags(sp_set)
    sp_set.add_argument("--harbor-version", default="0.25.0")
    sp_set.add_argument("--pypi-index", default="", help="可选 PyPI 镜像源")
    sp_prn = env_sub.add_parser("prune", help="清理临时共享评测镜像与 _staged 暂存目录")
    add_global_target_flags(sp_prn)
    sp_prn.add_argument("--dry-run", action="store_true", help="仅预览可清理项，不执行删除")

    sp_img = sub.add_parser("image", help="构建通用基础 Agent 镜像与技能包工具链镜像")
    img_sub = sp_img.add_subparsers(dest="image_action", required=True)
    sp_ib = img_sub.add_parser("build", help="按 Dockerfile 分层构建评测基础镜像")
    add_global_target_flags(sp_ib)
    sp_ib.add_argument("--base-agent", action="store_true", help="同时构建底层通用 skill-harness/base-agent:latest 镜像")
    sp_ib.add_argument("--no-cache", action="store_true")

    sp_sy = sub.add_parser("sync", help="无 BOM 同步引擎、工作区配置与上游技能目录至执行后端")
    add_global_target_flags(sp_sy)
    sp_sy.add_argument("--skill", default="")
    sp_sy.add_argument("--all-releases", action="store_true")
    sp_sy.add_argument("--include-holdout", action="store_true")
