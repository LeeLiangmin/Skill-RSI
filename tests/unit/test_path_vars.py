"""`pack.toml` 中 `${NAME}` 路径变量解析：环境变量优先，其次宿主配置 `[paths]` 表。"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.core.models import HostConfig  # noqa: E402
from skill_rsi.runtime.config import expand_path_vars, load_host_config, load_pack_config  # noqa: E402

PACK_TOML = """[pack]
name = "demo"

[upstream]
roots = ["${DEMO_UPSTREAM}/skills", "local-skills"]

[image.context_staging]
"src/tools" = "${DEMO_UPSTREAM}/tools"
"""


class PathVarsTest(unittest.TestCase):
    def test_env_overrides_host_paths(self) -> None:
        with mock.patch.dict(os.environ, {"DEMO_UPSTREAM": "/from/env"}):
            self.assertEqual(expand_path_vars("${DEMO_UPSTREAM}/x", {"DEMO_UPSTREAM": "/from/host"}), "/from/env/x")

    def test_host_paths_used_when_env_missing(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DEMO_UPSTREAM", None)
            self.assertEqual(expand_path_vars("${DEMO_UPSTREAM}/x", {"DEMO_UPSTREAM": "/from/host"}), "/from/host/x")

    def test_unresolved_kept_literal_and_reported(self) -> None:
        os.environ.pop("DEMO_UPSTREAM", None)
        missing: list[str] = []
        self.assertEqual(expand_path_vars("${DEMO_UPSTREAM}/x", {}, missing), "${DEMO_UPSTREAM}/x")
        self.assertEqual(missing, ["DEMO_UPSTREAM"])

    def test_load_pack_config_resolves_from_host_config(self) -> None:
        os.environ.pop("DEMO_UPSTREAM", None)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "ws").mkdir()
            (root / "ws" / "pack.toml").write_text(PACK_TOML, encoding="utf-8")
            host_toml = root / "config.toml"
            upstream = (root / "upstream").resolve()
            host_toml.write_text(f'[paths]\nDEMO_UPSTREAM = "{upstream.as_posix()}"\n', encoding="utf-8")

            pack = load_pack_config(str(root / "ws"), host_cfg=load_host_config(host_toml))
            self.assertEqual(pack.upstream_roots[0], upstream / "skills")
            self.assertEqual(pack.upstream_roots[1], (root / "ws" / "local-skills").resolve())
            self.assertEqual(pack.docker_context_roots["src/tools"], upstream / "tools")
            self.assertEqual(pack.unresolved_path_vars, [])

    def test_load_pack_config_reports_unresolved(self) -> None:
        os.environ.pop("DEMO_UPSTREAM", None)
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            ws.mkdir()
            (ws / "pack.toml").write_text(PACK_TOML, encoding="utf-8")
            pack = load_pack_config(str(ws), host_cfg=HostConfig())
            self.assertEqual(pack.unresolved_path_vars, ["DEMO_UPSTREAM"])


if __name__ == "__main__":
    unittest.main()
