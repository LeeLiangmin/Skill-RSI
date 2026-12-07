"""Cross-platform filesystem helpers with Windows MAX_PATH (extended-length) safety."""

from __future__ import annotations

import os
import shutil
from pathlib import Path


def win_long_path(path: Path, *, always: bool = False) -> Path:
    """Return extended-length ``\\\\?\\`` Path on Windows when needed (or unconditionally for tree walks)."""
    if os.name != "nt":
        return path
    resolved = os.path.abspath(str(path))
    if resolved.startswith("\\\\?\\") or (not always and len(resolved) < 240):
        return Path(resolved)
    if resolved.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + resolved[2:])
    return Path("\\\\?\\" + resolved)


def safe_rmtree(path: Path, *, ignore_errors: bool = False) -> None:
    """Recursively remove directory tree safely even when nested descendants exceed 260 chars on Windows."""
    fs_path = win_long_path(path, always=True)
    if fs_path.exists():
        shutil.rmtree(fs_path, ignore_errors=ignore_errors)


def safe_copytree(src: Path, dst: Path) -> None:
    """Copy directory tree safely even when nested descendants exceed 260 chars on Windows."""
    shutil.copytree(win_long_path(src, always=True), win_long_path(dst, always=True))
