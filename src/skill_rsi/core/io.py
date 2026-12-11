"""统一文件读写：UTF-8 无 BOM、LF 换行、原子替换、统一 JSON 格式与记录头。

引擎包内（不含随包分发的 `assets/`）只有本模块与 `core.fs` 直接写入、复制或删除文件，
由 `tests/unit/test_architecture_boundaries.py` 校验。
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from skill_rsi import __version__

from .fs import safe_copytree, safe_rmtree, win_long_path

SCHEMA_PREFIX = "skill-rsi/"
# 引擎当前写出的记录格式版本；读取到更高版本时拒绝处理
CURRENT_SCHEMA_VERSION = 1
HEADER_KEYS = ("schema", "schema_version", "engine_version")


@contextmanager
def exclusive_file(path: Path) -> Iterator[None]:
    """A process-scoped, nonblocking lock released even if the process exits."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(win_long_path(path), "a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class RecordVersionError(ValueError):
    """记录的 `schema_version` 高于引擎支持的版本，或 `schema` 与预期不符。"""


# ---------------------------------------------------------------- 写入跟踪

_TRACKERS: list[list[Path]] = []


@contextmanager
def track_writes() -> Iterator[list[Path]]:
    """在上下文内收集经本模块写入、复制或移动的目标路径（供执行记录的 `outputs[]` 使用）。"""
    written: list[Path] = []
    _TRACKERS.append(written)
    try:
        yield written
    finally:
        _TRACKERS.remove(written)


def _record(path: Path) -> None:
    for tracker in _TRACKERS:
        tracker.append(Path(path))


# ---------------------------------------------------------------- 写入


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    _record(path)
    target = win_long_path(Path(path))
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write_bytes(path: Path, data: bytes) -> None:
    """原样写入字节（用于二进制文件或已确定内容的快照），原子替换。"""
    _atomic_write_bytes(path, data)


def write_text(path: Path, text: str) -> None:
    """以 UTF-8 无 BOM、LF 换行写入文本，原子替换。"""
    _atomic_write_bytes(path, text.replace("\r\n", "\n").encode("utf-8"))


def dumps_json(obj: Any) -> str:
    """统一 JSON 文本格式：缩进 2 个空格、非 ASCII 原样、以换行结尾。"""
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def write_json(path: Path, obj: Any) -> None:
    write_text(path, dumps_json(obj))


def append_jsonl(path: Path, obj: Any) -> None:
    """向 JSON Lines 文件追加一行完整记录并刷新到磁盘。"""
    _record(path)
    target = win_long_path(Path(path))
    target.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(obj, ensure_ascii=False) + "\n"
    with open(target, "ab") as fh:
        fh.write(line.encode("utf-8"))
        fh.flush()
        os.fsync(fh.fileno())


def copy_file(src: Path, dst: Path) -> None:
    _record(dst)
    target = win_long_path(Path(dst))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(win_long_path(Path(src)), target)


def copy_tree(src: Path, dst: Path) -> None:
    _record(dst)
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    safe_copytree(Path(src), Path(dst))


def remove_file(path: Path) -> None:
    win_long_path(Path(path)).unlink(missing_ok=True)


def remove_tree(path: Path, *, ignore_errors: bool = False) -> None:
    safe_rmtree(Path(path), ignore_errors=ignore_errors)


def move_tree(src: Path, dst: Path) -> None:
    """把目录整体移到 `dst`（`dst` 须不存在）。"""
    _record(dst)
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(win_long_path(Path(src), always=True)), str(win_long_path(Path(dst), always=True)))


# ---------------------------------------------------------------- 读取


def read_text(path: Path) -> str:
    return win_long_path(Path(path)).read_text(encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(read_text(path))


def read_jsonl(path: Path) -> list[Any]:
    p = Path(path)
    if not p.is_file():
        return []
    return [json.loads(line) for line in read_text(p).splitlines() if line.strip()]


# ---------------------------------------------------------------- 记录头


def schema_id(kind: str) -> str:
    return kind if kind.startswith(SCHEMA_PREFIX) else f"{SCHEMA_PREFIX}{kind}"


def stamp(record: dict[str, Any], kind: str) -> dict[str, Any]:
    """返回带记录头的新字典：记录头在前，其余字段保持原有顺序。"""
    body = {k: v for k, v in record.items() if k not in HEADER_KEYS}
    return {
        "schema": schema_id(kind),
        "schema_version": CURRENT_SCHEMA_VERSION,
        "engine_version": __version__,
        **body,
    }


def check_record(record: Any, kind: str, *, source: Path | str = "") -> int:
    """校验记录头并返回格式版本；缺少记录头时按版本 0 处理。"""
    if not isinstance(record, dict):
        return 0
    where = f"（{source}）" if source else ""
    declared = record.get("schema")
    if declared is not None and declared != schema_id(kind):
        raise RecordVersionError(f"记录类型为 {declared!r}，预期 {schema_id(kind)!r}{where}")
    version = record.get("schema_version", 0)
    if not isinstance(version, int) or version < 0:
        raise RecordVersionError(f"记录的 schema_version 无效: {version!r}{where}")
    if version > CURRENT_SCHEMA_VERSION:
        raise RecordVersionError(
            f"记录格式版本 {version} 高于引擎支持的版本 {CURRENT_SCHEMA_VERSION}{where}，请升级 skill-rsi"
        )
    return version


def write_record(path: Path, record: dict[str, Any], kind: str) -> dict[str, Any]:
    """加记录头后写出 JSON 记录，返回写出的内容。"""
    doc = stamp(record, kind)
    write_json(path, doc)
    return doc


def read_record(path: Path, kind: str) -> dict[str, Any]:
    """读取 JSON 记录并校验记录头。"""
    doc = read_json(path)
    check_record(doc, kind, source=path)
    return doc


def append_record(path: Path, record: dict[str, Any], kind: str) -> dict[str, Any]:
    doc = stamp(record, kind)
    append_jsonl(path, doc)
    return doc
