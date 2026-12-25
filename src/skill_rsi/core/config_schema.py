"""配置模式：`pack.toml` 与宿主配置的全部表与键，以及校验规则。

两类配置文件中出现未登记的表或键、类型不符或取值不在允许范围内时，校验报 `ConfigError`，
CLI 以退出码 `2` 退出。
"""

from __future__ import annotations

import difflib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# 配置文件格式版本：缺少 `schema_version` 时按版本 1 读取并提示弃用
CURRENT_CONFIG_SCHEMA_VERSION = 2
SUPPORTED_CONFIG_SCHEMA_VERSIONS = (1, 2)


class ConfigError(ValueError):
    """配置文件或配置取值错误（CLI 退出码 2）。"""


class WorkspaceNotFoundError(ConfigError, FileNotFoundError):
    """未找到工作区的 `pack.toml`（CLI 退出码 2）。"""


@dataclass(frozen=True)
class Field:
    """一个配置键。`kind`：`str`、`int`、`float`、`bool`、`list[str]`、`map[str]`（键任意、值为字符串）、`map`（键值任意）。"""

    kind: str
    choices: tuple[Any, ...] = ()


_S = Field("str")
_STR_LIST = Field("list[str]")
_STR_MAP = Field("map[str]")

_EXECUTOR_PACK: dict[str, Field] = {
    "backend": Field("str", ("auto", "local", "wsl")),
    "wsl_distro": _S,
    "remote_root": _S,
    "venv_dir": _S,
    "secrets_env_file": _S,
}

_SUBJECT: dict[str, Field] = {
    "preset": _S,
    "harbor_agent": _S,
    "model": _S,
    "api_base_env": _S,
    "api_key_env": _S,
    "default_api_base": _S,
    "agent_kwargs": Field("map"),
    "early_stop_capable": Field("bool"),
    # v1.0 兼容：[meta_llm] 未配置时从 [subject] 读取
    "reflect_model": _S,
    "judge_model": _S,
}

PACK_SCHEMA: dict[str, dict[str, Field]] = {
    "pack": {"name": _S, "description": _S, "eval_profile": Field("str", ("standard", "lite"))},
    "goal": {
        "goal_mode": Field("str", ("prune", "enhance", "repair", "adapt")),
        "min_token_reduction_pct": Field("float"),
        "max_chars_budget": Field("int"),
        "max_tokens_budget": Field("int"),
    },
    "upstream": {"roots": _STR_LIST, "commit": _S},
    "image": {
        "tag": _S,
        "digest": _S,
        "dockerfile": _S,
        "context_staging": _STR_MAP,
        "container_readonly_root": _S,
        "preserve_readonly_subdirs": _STR_LIST,
    },
    "layout": {"datasets": _S, "state": _S, "releases": _S, "deliveries": _S},
    "trigger": {"workspace_files": _STR_MAP},
    "subject": _SUBJECT,
    # 弃用节名，`v3.0` 删除
    "target": _SUBJECT,
    "meta_llm": {
        "reflect_model": _S,
        "judge_model": _S,
        "api_base_env": _S,
        "api_key_env": _S,
        "default_api_base": _S,
        "secrets_env_file": _S,
    },
    "executor": _EXECUTOR_PACK,
}

HOST_SCHEMA: dict[str, dict[str, Field]] = {
    "executor": {
        **_EXECUTOR_PACK,
        "container_uid": Field("int"),
        "container_user": _S,
        "price_file": _S,
        "llm_api_key": _S,
    },
}

# 宿主配置中键名任意的表：`[paths]` 登记路径变量 `${NAME}` 的取值
HOST_MAP_TABLES: dict[str, Field] = {"paths": _STR_MAP}

_KIND_LABEL = {
    "str": "字符串",
    "int": "整数",
    "float": "数值",
    "bool": "布尔值",
    "list[str]": "字符串数组",
    "map[str]": "键值均为字符串的表",
    "map": "表",
}


def _type_ok(kind: str, value: Any) -> bool:
    if kind == "str":
        return isinstance(value, str)
    if kind == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "float":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "list[str]":
        return isinstance(value, list) and all(isinstance(x, str) for x in value)
    if kind == "map[str]":
        return isinstance(value, dict) and all(isinstance(v, str) for v in value.values())
    if kind == "map":
        return isinstance(value, dict)
    raise AssertionError(kind)


def _suggest(name: str, known: list[str]) -> str:
    close = difflib.get_close_matches(name, known, n=1, cutoff=0.6)
    return f"；是否想写 {close[0]!r}" if close else ""


def _check_field(where: str, key: str, field: Field, value: Any, errors: list[str]) -> None:
    if not _type_ok(field.kind, value):
        errors.append(f"{where} 键 {key!r} 应为{_KIND_LABEL[field.kind]}，实际为 {value!r}")
    elif field.choices and value not in field.choices:
        allowed = "、".join(repr(c) for c in field.choices)
        errors.append(f"{where} 键 {key!r} 的取值 {value!r} 无效（允许：{allowed}）")


def validate_config(
    raw: dict[str, Any],
    schema: dict[str, dict[str, Field]],
    source: Path | str,
    map_tables: dict[str, Field] | None = None,
) -> list[str]:
    """按配置模式校验已解析的 TOML，返回错误信息列表（为空表示通过）。"""
    errors: list[str] = []
    maps = map_tables or {}
    tables = sorted([*schema, *maps])
    for name, value in raw.items():
        if name == "schema_version":
            _check_field(f"{source}:", name, Field("int", SUPPORTED_CONFIG_SCHEMA_VERSIONS), value, errors)
            continue
        if name in maps:
            _check_field(f"{source}:", name, maps[name], value, errors)
            continue
        if name not in schema:
            errors.append(f"{source}: 未知表或顶层键 {name!r}（允许：schema_version、{'、'.join(tables)}）{_suggest(name, tables)}")
            continue
        if not isinstance(value, dict):
            errors.append(f"{source}: {name!r} 应为表 [{name}]，实际为 {value!r}")
            continue
        fields = schema[name]
        known = sorted(fields)
        for key, val in value.items():
            where = f"{source}: [{name}]"
            if key not in fields:
                errors.append(f"{where} 未知键 {key!r}（允许：{'、'.join(known)}）{_suggest(key, known)}")
                continue
            _check_field(where, key, fields[key], val, errors)
    return errors


def config_schema_version(raw: dict[str, Any], source: Path | str) -> int:
    """返回配置文件声明的格式版本；未声明时按版本 1 处理并输出弃用提示。"""
    version = raw.get("schema_version")
    if version is None:
        deprecation_notice(
            f"{source} 未声明 schema_version，按版本 1 读取；请在文件顶层加入 schema_version = {CURRENT_CONFIG_SCHEMA_VERSION}。"
        )
        return 1
    return int(version)


_NOTICES_SHOWN: set[str] = set()


def deprecation_notice(message: str) -> None:
    """向标准错误输出一行弃用提示（同一进程内同一提示只输出一次）。"""
    if message in _NOTICES_SHOWN:
        return
    _NOTICES_SHOWN.add(message)
    print(f"[DEPRECATED] {message}（v3.0 起不再支持）", file=sys.stderr)
