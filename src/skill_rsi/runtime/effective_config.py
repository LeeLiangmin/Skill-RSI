"""生效配置：列出每个配置项的生效值与来源，供 `workspace config show` 使用。

来源取值：`default`（引擎默认值）、`host`（宿主配置）、`pack`（工作区 `pack.toml`）、
`env`（登记的环境变量）、`cli`（命令行参数）。凭据只列环境变量名与是否已设置，不读取取值。
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from skill_rsi.core.models import PackConfig

from .config import find_host_config_path, read_config_file

# 命令行参数 → 配置项
CLI_OVERRIDES = {
    "agent": "subject.preset",
    "model": "subject.model",
    "api_base": "subject.default_api_base",
    "secrets_file": "executor.secrets_env_file",
}
# 登记的环境变量 → 配置项
ENV_OVERRIDES = {"SKILL_RSI_WSL_DISTRO": "executor.wsl_distro"}
# [meta_llm] 未配置时回退读取 [subject] 的键（v1.0 兼容）
_META_FALLBACK = {"reflect_model", "judge_model", "api_base_env", "api_key_env", "default_api_base"}


def _items(pack: PackConfig) -> list[tuple[str, Callable[[PackConfig], Any]]]:
    def _path(p: Path | None) -> str | None:
        return pack.rel(p) if p is not None else None

    return [
        ("executor.backend", lambda p: p.host.backend),
        ("executor.wsl_distro", lambda p: p.host.wsl_distro),
        ("executor.remote_root", lambda p: p.host.remote_root),
        ("executor.venv_dir", lambda p: p.host.venv_dir),
        ("executor.secrets_env_file", lambda p: p.host.secrets_env_file),
        ("executor.container_uid", lambda p: p.host.container_uid),
        ("executor.container_user", lambda p: p.host.container_user),
        ("executor.price_file", lambda p: str(p.host.price_file) if p.host.price_file else ""),
        ("pack.name", lambda p: p.name),
        ("pack.description", lambda p: p.description),
        ("pack.eval_profile", lambda p: p.eval_profile),
        ("goal.goal_mode", lambda p: p.goal.goal_mode),
        ("goal.min_token_reduction_pct", lambda p: p.goal.min_token_reduction_pct),
        ("goal.max_chars_budget", lambda p: p.goal.max_chars_budget),
        ("goal.max_tokens_budget", lambda p: p.goal.max_tokens_budget),
        ("upstream.roots", lambda p: [_path(r) for r in p.upstream_roots]),
        ("upstream.commit", lambda p: p.upstream_commit),
        ("image.tag", lambda p: p.base_image),
        ("image.digest", lambda p: p.base_image_digest),
        ("image.dockerfile", lambda p: _path(p.dockerfile)),
        ("image.context_staging", lambda p: {k: _path(v) for k, v in p.docker_context_roots.items()}),
        ("image.container_readonly_root", lambda p: p.container_readonly_root),
        ("image.preserve_readonly_subdirs", lambda p: list(p.preserve_readonly_subdirs)),
        ("layout.datasets", lambda p: _path(p.datasets_dir)),
        ("layout.state", lambda p: _path(p.state_dir)),
        ("layout.releases", lambda p: _path(p.releases_dir)),
        ("layout.deliveries", lambda p: _path(p.deliveries_dir)),
        ("trigger.workspace_files", lambda p: dict(p.default_trigger_workspace)),
        ("subject.preset", lambda p: p.target.preset),
        ("subject.harbor_agent", lambda p: p.target.harbor_agent),
        ("subject.model", lambda p: p.target.model),
        ("subject.api_base_env", lambda p: p.target.api_base_env),
        ("subject.api_key_env", lambda p: p.target.api_key_env),
        ("subject.default_api_base", lambda p: p.target.default_api_base),
        ("subject.agent_kwargs", lambda p: dict(p.target.agent_kwargs)),
        ("subject.early_stop_capable", lambda p: p.target.early_stop_capable),
        ("meta_llm.reflect_model", lambda p: p.meta_llm.reflect_model),
        ("meta_llm.judge_model", lambda p: p.meta_llm.judge_model),
        ("meta_llm.api_base_env", lambda p: p.meta_llm.api_base_env),
        ("meta_llm.api_key_env", lambda p: p.meta_llm.api_key_env),
        ("meta_llm.default_api_base", lambda p: p.meta_llm.default_api_base),
        ("meta_llm.secrets_env_file", lambda p: p.meta_llm.secrets_env_file),
    ]


def _has(raw: dict[str, Any], table: str, key: str) -> bool:
    return isinstance(raw.get(table), dict) and key in raw[table]


def _source(key: str, pack_raw: dict[str, Any], host_raw: dict[str, Any], cli: dict[str, str]) -> str:
    table, name = key.split(".", 1)
    if any(cli.get(arg) and target == key for arg, target in CLI_OVERRIDES.items()):
        return "cli"
    # 换用其他 Agent 预设时，被测模型的凭据变量名由预设重新解析
    if key in {"subject.api_base_env", "subject.api_key_env"} and cli.get("agent_overridden"):
        return "cli"
    if any(os.environ.get(env, "").strip() and target == key for env, target in ENV_OVERRIDES.items()):
        return "env"
    subject_tables = ("subject",) if "subject" in pack_raw else ("target",)
    if table == "subject":
        return "pack" if any(_has(pack_raw, t, name) for t in subject_tables) else "default"
    if table == "meta_llm":
        if _has(pack_raw, "meta_llm", name):
            return "pack"
        if name in _META_FALLBACK and any(_has(pack_raw, t, name) for t in subject_tables):
            return "pack"
        return "default"
    if _has(pack_raw, table, name):
        return "pack"
    # 宿主配置中 price_file 留空表示使用随包价格表
    if (
        table == "executor"
        and _has(host_raw, table, name)
        and not (name == "price_file" and not str(host_raw[table][name]).strip())
    ):
        return "host"
    return "default"


def describe_effective_config(
    pack: PackConfig,
    *,
    host_config_arg: str = "",
    cli: dict[str, str] | None = None,
) -> dict[str, Any]:
    """返回生效配置：配置文件位置、目标指纹与逐项的 `{key, value, source}`。"""
    cli = dict(cli or {})
    host_path = find_host_config_path(Path(host_config_arg) if host_config_arg else None)
    host_raw = read_config_file(host_path, "host") if host_path is not None and host_path.is_file() else {}
    pack_raw = read_config_file(pack.pack_toml_path, "pack")
    if cli.get("agent"):
        raw_subject = pack_raw.get("subject") or pack_raw.get("target") or {}
        cli["agent_overridden"] = "1" if cli["agent"] != str(raw_subject.get("preset") or "opencode") else ""

    items: list[dict[str, Any]] = []
    for key, getter in _items(pack):
        item: dict[str, Any] = {"key": key, "value": getter(pack), "source": _source(key, pack_raw, host_raw, cli)}
        if key.endswith("_env") and item["value"]:
            item["env_set"] = bool(os.environ.get(str(item["value"]), "").strip())
        items.append(item)
    return {
        "host_config": str(host_path) if host_path is not None else None,
        "pack_toml": str(pack.pack_toml_path),
        "target_fingerprint": pack.target.fingerprint,
        "unresolved_path_vars": list(pack.unresolved_path_vars),
        "items": items,
    }


# 文本输出中单个值的最大字符数（完整取值用 --json 查看）
_TEXT_VALUE_MAX = 80


def format_effective_config(doc: dict[str, Any]) -> str:
    lines = [
        f"宿主配置: {doc['host_config'] or '（未使用，全部取引擎默认值）'}",
        f"工作区配置: {doc['pack_toml']}",
        f"目标指纹: {doc['target_fingerprint']}",
    ]
    if doc["unresolved_path_vars"]:
        lines.append(f"未定义的路径变量: {', '.join(doc['unresolved_path_vars'])}")
    width = max(len(it["key"]) for it in doc["items"])
    lines.append("")
    # 中文表头每字占两列，按显示宽度补齐
    lines.append(f"{'配置项':<{width - 3}}  {'来源':<5}  生效值")
    for it in doc["items"]:
        value = it["value"]
        shown = "" if value is None else str(value)
        if len(shown) > _TEXT_VALUE_MAX:
            shown = shown[: _TEXT_VALUE_MAX - 1] + "…"
        if "env_set" in it:
            shown += "（已设置）" if it["env_set"] else "（未设置）"
        lines.append(f"{it['key']:<{width}}  {it['source']:<7}  {shown}")
    return "\n".join(lines)
