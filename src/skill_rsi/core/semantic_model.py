"""Versioned JSON boundary for source-grounded analysis. No model or filesystem access."""

from __future__ import annotations

import re

from .config_schema import ConfigError
from .evidence import fingerprint


def _require(ok, message):
    if not ok:
        raise ConfigError(message)


def _record(value, fields):
    _require(isinstance(value, dict) and value.keys() == set(fields.split()), f"字段须为 {fields}")


def _text(value):
    _require(isinstance(value, str) and value.strip(), "预期非空文本")
    return value


def _index(rows):
    _require(isinstance(rows, list) and rows, "记录列表不能为空")
    indexed = {}
    for row in rows:
        _require(isinstance(row, dict), "记录须为对象")
        key = _text(row.get("id"))
        _require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", key) and key not in indexed, f"编号重复或非法 {key}")
        indexed[key] = row
    return indexed


def _refs(values, available):
    _require(
        isinstance(values, list)
        and all(isinstance(x, str) and x in available for x in values)
        and len(values) == len(set(values)),
        "引用重复或不存在",
    )
    return set(values)


def source_snapshot(materials: dict[str, str]) -> dict:
    """Number nonempty lines from already authorized texts, independent of mapping order."""
    _require(isinstance(materials, dict) and materials, "缺少材料")
    for name, content in materials.items():
        _text(name)
        _text(content)
    sources = {}
    for name, content in sorted(materials.items()):
        for number, line in enumerate(content.splitlines(), 1):
            if line.strip():
                sources[f"S{len(sources) + 1:04}"] = {"file": name, "line": number, "text": line}
    return {"digest": fingerprint(materials), "sources": sources}
