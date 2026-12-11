"""Workspace discovery, external registry (`~/.config/skill-rsi/ui.json`), and path sandboxing."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_rsi.core import io as fio
from skill_rsi.runtime.config import PackConfig, load_host_config, load_pack_config

DEFAULT_UI_CONFIG_PATH = Path.home() / ".config" / "skill-rsi" / "ui.json"
_SLUG_RE = re.compile(r"[^a-zA-Z0-9_-]+")


class PathSandboxError(PermissionError):
    """Raised when a requested path escapes the allowed workspace root."""


@dataclass(frozen=True)
class WorkspaceEntry:
    workspace_id: str
    path: Path
    source: str  # "discovered" | "registered"


def safe_resolve(root: Path, rel_path: str) -> Path:
    """Resolve `rel_path` strictly inside `root`, rejecting traversal and escaping symlinks."""
    clean = (rel_path or "").strip().replace("\\", "/")
    if not clean or clean.startswith("/") or re.match(r"^[A-Za-z]:", clean):
        raise PathSandboxError(f"禁止使用绝对路径: {rel_path!r}")
    root_resolved = root.resolve()
    target = (root_resolved / clean).resolve()
    if not target.is_relative_to(root_resolved):
        raise PathSandboxError(f"路径越出允许目录边界: {rel_path!r}")
    return target


class WorkspaceRegistry:
    """Manages discovered workspaces under `<workspace_root>/workspaces` and registered external dirs."""

    def __init__(self, workspace_root: Path, ui_config_path: Path | None = None) -> None:
        self.workspace_root = workspace_root.resolve()
        self.ui_config_path = (ui_config_path or DEFAULT_UI_CONFIG_PATH).expanduser().resolve()

    def _read_ui_config(self) -> dict[str, Any]:
        if not self.ui_config_path.is_file():
            return {"registered_workspaces": [], "soft_deleted_workspaces": []}
        try:
            doc = fio.read_json(self.ui_config_path)
            if isinstance(doc, dict):
                doc.setdefault("registered_workspaces", [])
                doc.setdefault("soft_deleted_workspaces", [])
                return doc
        except (OSError, ValueError):
            pass
        return {"registered_workspaces": [], "soft_deleted_workspaces": []}

    def _write_ui_config(self, doc: dict[str, Any]) -> None:
        fio.write_json(self.ui_config_path, doc)

    def _make_id(self, path: Path, used: set[str]) -> str:
        base = _SLUG_RE.sub("-", path.name).strip("-") or "workspace"
        if base not in used:
            return base
        short = hashlib.sha256(str(path).encode("utf-8")).hexdigest()[:6]
        return f"{base}-{short}"

    def _soft_deleted_set(self, cfg: dict[str, Any]) -> set[Path]:
        out: set[Path] = set()
        for raw in cfg.get("soft_deleted_workspaces") or []:
            if isinstance(raw, str) and raw.strip():
                out.add(Path(raw).expanduser().resolve())
        return out

    def list_entries(self) -> list[WorkspaceEntry]:
        cfg = self._read_ui_config()
        soft_deleted = self._soft_deleted_set(cfg)
        seen_paths: dict[Path, str] = {}
        ws_container = self.workspace_root / "workspaces"
        if ws_container.is_dir():
            for toml in sorted(ws_container.glob("*/pack.toml")):
                p = toml.parent.resolve()
                if p not in soft_deleted:
                    seen_paths[p] = "discovered"

        for raw in cfg.get("registered_workspaces") or []:
            if not isinstance(raw, str) or not raw.strip():
                continue
            p = Path(raw).expanduser().resolve()
            if p not in seen_paths and p not in soft_deleted and (p / "pack.toml").is_file():
                seen_paths[p] = "registered"

        used_ids: set[str] = set()
        entries: list[WorkspaceEntry] = []
        for path, source in seen_paths.items():
            ws_id = self._make_id(path, used_ids)
            used_ids.add(ws_id)
            entries.append(WorkspaceEntry(workspace_id=ws_id, path=path, source=source))
        return entries

    def list_soft_deleted(self) -> list[dict[str, Any]]:
        cfg = self._read_ui_config()
        out: list[dict[str, Any]] = []
        for raw in cfg.get("soft_deleted_workspaces") or []:
            if not isinstance(raw, str) or not raw.strip():
                continue
            p = Path(raw).expanduser().resolve()
            out.append(
                {
                    "name": p.name,
                    "path": str(p),
                    "exists": (p / "pack.toml").is_file(),
                }
            )
        return out

    def get_entry(self, workspace_id: str) -> WorkspaceEntry | None:
        for entry in self.list_entries():
            if entry.workspace_id == workspace_id:
                return entry
        return None

    def load_pack(self, workspace_id: str) -> PackConfig:
        entry = self.get_entry(workspace_id)
        if entry is None:
            raise KeyError(f"未找到工作区: {workspace_id!r}")
        host_cfg = load_host_config()
        return load_pack_config(pack_arg=str(entry.path), host_cfg=host_cfg)

    def register_external(self, raw_path: str) -> WorkspaceEntry:
        p = Path(raw_path).expanduser().resolve()
        if not (p / "pack.toml").is_file():
            raise ValueError(f"目录中未找到 pack.toml: {p}")
        cfg = self._read_ui_config()
        items = [str(x) for x in (cfg.get("registered_workspaces") or []) if isinstance(x, str)]
        if str(p) not in items:
            items.append(str(p))
            cfg["registered_workspaces"] = items
            self._write_ui_config(cfg)
        for entry in self.list_entries():
            if entry.path == p:
                return entry
        raise RuntimeError(f"注册工作区失败: {p}")

    def unregister_external(self, workspace_id: str) -> bool:
        entry = self.get_entry(workspace_id)
        if entry is None or entry.source != "registered":
            return False
        cfg = self._read_ui_config()
        items = [str(x) for x in (cfg.get("registered_workspaces") or []) if isinstance(x, str)]
        kept = [x for x in items if Path(x).expanduser().resolve() != entry.path]
        cfg["registered_workspaces"] = kept
        self._write_ui_config(cfg)
        return True

    def delete_workspace(self, workspace_id: str, *, mode: str = "soft") -> dict[str, Any]:
        """Soft-delete (hide into trash in ui.json) or hard-delete (remove directory on disk)."""
        entry = self.get_entry(workspace_id)
        if entry is None:
            raise KeyError(f"未找到工作区: {workspace_id!r}")
        if mode not in {"soft", "hard"}:
            raise ValueError(f"无效删除模式: {mode!r}（仅支持 soft / hard）")

        target = entry.path.resolve()
        if mode == "soft":
            cfg = self._read_ui_config()
            items = [str(x) for x in (cfg.get("soft_deleted_workspaces") or []) if isinstance(x, str)]
            if str(target) not in items:
                items.append(str(target))
                cfg["soft_deleted_workspaces"] = items
                self._write_ui_config(cfg)
            return {"workspace_id": workspace_id, "path": str(target), "mode": "soft", "deleted_files": False}

        return self.purge_path(str(target), workspace_id=workspace_id)

    def restore_workspace(self, raw_path: str) -> dict[str, Any]:
        target = Path(raw_path).expanduser().resolve()
        cfg = self._read_ui_config()
        items = [str(x) for x in (cfg.get("soft_deleted_workspaces") or []) if isinstance(x, str)]
        kept = [x for x in items if Path(x).expanduser().resolve() != target]
        if len(kept) == len(items):
            raise KeyError(f"回收站中未找到工作区: {target}")
        cfg["soft_deleted_workspaces"] = kept
        self._write_ui_config(cfg)
        return {"restored": str(target), "name": target.name}

    def purge_path(self, raw_path: str, *, workspace_id: str = "") -> dict[str, Any]:
        target = Path(raw_path).expanduser().resolve()
        if not (target / "pack.toml").is_file():
            raise ValueError(f"目标目录缺少 pack.toml，拒绝删除: {target}")
        if target == self.workspace_root or target == target.parent:
            raise PathSandboxError(f"拒绝删除根目录: {target}")

        cfg = self._read_ui_config()
        reg = [str(x) for x in (cfg.get("registered_workspaces") or []) if isinstance(x, str)]
        soft = [str(x) for x in (cfg.get("soft_deleted_workspaces") or []) if isinstance(x, str)]
        cfg["registered_workspaces"] = [x for x in reg if Path(x).expanduser().resolve() != target]
        cfg["soft_deleted_workspaces"] = [x for x in soft if Path(x).expanduser().resolve() != target]
        self._write_ui_config(cfg)

        fio.remove_tree(target)
        return {"workspace_id": workspace_id or target.name, "path": str(target), "mode": "hard", "deleted_files": True}
