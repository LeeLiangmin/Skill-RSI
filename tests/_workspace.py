"""测试用工作区：上游位于临时目录（仓外）时，`workspace init` 写入路径变量，这里同时设置该变量。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from skill_rsi.strategies.scaffold_generator import init_pack_workspace, upstream_path_var


def init_test_workspace(name: str, upstream_roots: list[str], out_dir: Path, **kwargs: Any) -> Path:
    ws = init_pack_workspace(name=name, upstream_roots=upstream_roots, out_dir=out_dir, **kwargs)
    for i, root in enumerate(upstream_roots):
        os.environ[upstream_path_var(name, i)] = str(Path(root).resolve())
    return ws
