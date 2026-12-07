"""工作流状态机、编排与人工决策交付层（L5）。"""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS: dict[str, tuple[str, str]] = {
    "dispatch_cli": (".orchestrator", "dispatch_cli"),
    "compute_dir_tree_sha256": (".state", "compute_dir_tree_sha256"),
    "deliver_release_patch": (".state", "deliver_release_patch"),
    "format_pack_status_table": (".state", "format_pack_status_table"),
    "infer_skill_status": (".state", "infer_skill_status"),
    "load_skill_state": (".state", "load_skill_state"),
    "lock_skill_dataset": (".state", "lock_skill_dataset"),
    "record_decision": (".state", "record_decision"),
    "rotate_holdout_to_dev": (".state", "rotate_holdout_to_dev"),
    "save_skill_state": (".state", "save_skill_state"),
    "verify_holdout_lock": (".state", "verify_holdout_lock"),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    submod_name, attr_name = target
    mod = importlib.import_module(submod_name, package=__name__)
    val = getattr(mod, attr_name)
    globals()[name] = val
    return val
