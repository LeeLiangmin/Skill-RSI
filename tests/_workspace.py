"""测试用工作区：上游位于临时目录（仓外）时，`workspace init` 写入路径变量，这里同时设置该变量。"""

from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
from typing import Any

from skill_rsi.core.models import PackConfig
from skill_rsi.runtime.config import load_pack_config
from skill_rsi.strategies.scaffold_generator import init_pack_workspace, init_skill_scaffold, upstream_path_var
from skill_rsi.workflow.state import load_skill_state, lock_skill_dataset, save_skill_state

LOCKED_SKILL = "demo-skill"
LOCKED_SKILL_MD = "---\nname: demo-skill\ndescription: demo\n---\n# Demo\n" + ("说明。" * 20) + "\n"


def init_test_workspace(name: str, upstream_roots: list[str], out_dir: Path, **kwargs: Any) -> Path:
    ws = init_pack_workspace(name=name, upstream_roots=upstream_roots, out_dir=out_dir, **kwargs)
    for i, root in enumerate(upstream_roots):
        os.environ[upstream_path_var(name, i)] = str(Path(root).resolve())
    return ws


def init_locked_workspace(root: Path) -> tuple[Path, PackConfig]:
    """在 `root` 下建宿主配置、仓外上游与工作区，生成 `demo-skill` 的 lite 题集并锁定。"""
    host = root / "host.toml"
    host.write_bytes(b'schema_version = 2\n[executor]\nbackend = "local"\n')
    os.environ["SKILL_RSI_CONFIG"] = str(host)
    up = root / "upstream" / LOCKED_SKILL
    up.mkdir(parents=True)
    (up / "SKILL.md").write_bytes(LOCKED_SKILL_MD.encode())
    with contextlib.redirect_stdout(io.StringIO()):
        ws = init_test_workspace(name="demo-ws", upstream_roots=[str(up.parent)], out_dir=root / "demo-ws")
        pack = load_pack_config(str(ws))
        init_skill_scaffold(
            pack_name=pack.name,
            upstream_skill_dir=pack.resolve_upstream_skill_dir(LOCKED_SKILL),
            datasets_dir=pack.datasets_dir,
            skill=LOCKED_SKILL,
            profile="lite",
        )
        lock_skill_dataset(pack, LOCKED_SKILL, smoke_passed=True)
    return ws, pack


def set_stage(pack: PackConfig, skill: str, stage: str, **fields: str) -> None:
    """直接写入阶段记录（测试中跳过前序命令时使用）。"""
    state = load_skill_state(pack, skill)
    state["stage"] = stage
    state.update(fields)
    save_skill_state(pack, skill, state)
