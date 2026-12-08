#!/usr/bin/env python3
"""v2.0 配置：模式校验、配置版本、弃用名称、优先级、生效配置与 workspace init。"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from skill_rsi.cli.app import main as cli_main  # noqa: E402
from skill_rsi.core import config_schema  # noqa: E402
from skill_rsi.core.config_schema import ConfigError  # noqa: E402
from skill_rsi.runtime.config import load_host_config, load_pack_config  # noqa: E402
from skill_rsi.strategies.cli_plugins import _plugin_env  # noqa: E402
from skill_rsi.strategies.scaffold_generator import init_pack_workspace, upstream_path_var  # noqa: E402

SKILL_MD = "---\nname: demo-skill\ndescription: demo\n---\n# Demo\n"


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    config_schema._NOTICES_SHOWN.clear()
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli_main(argv)
    return rc, out.getvalue(), err.getvalue()


class ConfigTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.host = self.root / "host.toml"
        self.host.write_bytes(b'schema_version = 2\n\n[executor]\nbackend = "local"\nremote_root = "/srv/x"\n')
        os.environ["SKILL_RSI_CONFIG"] = str(self.host)
        up = self.root / "ws" / "upstream" / "demo-skill"
        up.mkdir(parents=True)
        (up / "SKILL.md").write_bytes(SKILL_MD.encode())
        with contextlib.redirect_stdout(io.StringIO()):
            self.ws = init_pack_workspace(name="demo", upstream_roots=[str(up.parent)], out_dir=self.root / "ws")
        self.toml = self.ws / "pack.toml"
        config_schema._NOTICES_SHOWN.clear()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _edit(self, old: str, new: str) -> None:
        text = self.toml.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.toml.write_bytes(text.replace(old, new, 1).encode())


class ValidationTest(ConfigTestBase):
    def test_unknown_key_reports_file_key_allowed_and_suggestion(self) -> None:
        self._edit('model = "', 'modle = "x"\nmodel = "')
        with self.assertRaises(ConfigError) as cm:
            load_pack_config(str(self.ws))
        msg = str(cm.exception)
        self.assertIn(str(self.toml), msg)
        self.assertIn("[subject] 未知键 'modle'", msg)
        self.assertIn("是否想写 'model'", msg)
        self.assertIn("preset", msg)

    def test_type_and_choice_errors(self) -> None:
        self._edit('eval_profile = "standard"', 'eval_profile = "huge"')
        self._edit("min_token_reduction_pct = 5.0", 'min_token_reduction_pct = "5"')
        with self.assertRaises(ConfigError) as cm:
            load_pack_config(str(self.ws))
        self.assertIn("'huge' 无效（允许：'standard'、'lite'）", str(cm.exception))
        self.assertIn("'min_token_reduction_pct' 应为数值", str(cm.exception))

    def test_unknown_table_and_host_errors(self) -> None:
        self.toml.write_bytes(self.toml.read_bytes() + b'\n[imgae]\ntag = "x"\n')
        with self.assertRaisesRegex(ConfigError, "未知表或顶层键 'imgae'.*是否想写 'image'"):
            load_pack_config(str(self.ws))

        self.host.write_bytes(b'schema_version = 2\n[executor]\nbackend = "docker"\n[paths]\nANY_NAME = "/x"\n')
        with self.assertRaisesRegex(ConfigError, "'docker' 无效"):
            load_host_config()
        self.host.write_bytes(b'schema_version = 2\n[paths]\nANY_NAME = "/x"\n')
        self.assertEqual(load_host_config().paths, {"ANY_NAME": "/x"})

    def test_bundled_example_and_repo_workspaces_validate(self) -> None:
        example = REPO_ROOT / "src/skill_rsi/assets/configs/harness.example.toml"
        raw = tomllib.loads(example.read_text(encoding="utf-8"))
        self.assertEqual(raw["schema_version"], config_schema.CURRENT_CONFIG_SCHEMA_VERSION)
        self.assertEqual(config_schema.validate_config(raw, config_schema.HOST_SCHEMA, example, config_schema.HOST_MAP_TABLES), [])
        for toml in sorted((REPO_ROOT / "workspaces").glob("*/pack.toml")):
            raw = tomllib.loads(toml.read_text(encoding="utf-8"))
            self.assertEqual(raw.get("schema_version"), config_schema.CURRENT_CONFIG_SCHEMA_VERSION, toml)
            self.assertEqual(config_schema.validate_config(raw, config_schema.PACK_SCHEMA, toml), [])

    def test_cli_exits_2_on_config_error_and_missing_workspace(self) -> None:
        self._edit("[goal]\n", "[goal]\ntypo = 1\n")
        rc, _, err = _run_cli(["status", "--workspace", str(self.ws)])
        self.assertEqual(rc, 2)
        self.assertIn("[goal] 未知键 'typo'", err)
        rc, _, err = _run_cli(["status", "--workspace", str(self.root / "missing")])
        self.assertEqual(rc, 2)
        self.assertIn("未找到实验工作区配置文件", err)
        rc, _, err = _run_cli(["status", "--workspace", str(self.ws), "--host-config", str(self.root / "nope.toml")])
        self.assertEqual(rc, 2)


class VersionAndDeprecationTest(ConfigTestBase):
    def _load_capturing(self) -> str:
        config_schema._NOTICES_SHOWN.clear()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            load_pack_config(str(self.ws))
        return err.getvalue()

    def test_schema_version(self) -> None:
        self.assertEqual(self._load_capturing(), "")
        self._edit("schema_version = 2\n", "")
        self.assertIn("未声明 schema_version，按版本 1 读取", self._load_capturing())
        self.toml.write_bytes(b"schema_version = 3\n" + self.toml.read_bytes())
        with self.assertRaisesRegex(ConfigError, "'schema_version' 的取值 3 无效"):
            load_pack_config(str(self.ws))

    def test_target_table_still_works_with_notice(self) -> None:
        self._edit("[subject]\n", "[target]\n")
        err = self._load_capturing()
        self.assertIn("[target] 节名已弃用", err)
        self.assertEqual(load_pack_config(str(self.ws)).target.preset, "opencode")

    def test_legacy_host_config_locations(self) -> None:
        del os.environ["SKILL_RSI_CONFIG"]
        os.environ["SKILL_HARNESS_CONFIG"] = str(self.host)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(load_host_config().remote_root, "/srv/x")
        self.assertIn("SKILL_HARNESS_CONFIG 已弃用", err.getvalue())

    def test_env_overrides_pack_and_host(self) -> None:
        self.toml.write_bytes(self.toml.read_bytes() + b'\n[executor]\nwsl_distro = "FromPack"\n')
        self.assertEqual(load_pack_config(str(self.ws)).host.wsl_distro, "FromPack")
        os.environ["SKILL_RSI_WSL_DISTRO"] = "FromEnv"
        self.assertEqual(load_pack_config(str(self.ws)).host.wsl_distro, "FromEnv")


class ConfigShowTest(ConfigTestBase):
    def test_json_sources_and_no_credential_values(self) -> None:
        os.environ["OPENAI_API_KEY"] = "sk-secret-value-123"
        os.environ["SKILL_RSI_WSL_DISTRO"] = "EnvDistro"
        rc, out, _ = _run_cli(["workspace", "config", "show", "--workspace", str(self.ws), "--model", "x/y", "--json"])
        self.assertEqual(rc, 0)
        self.assertNotIn("sk-secret-value-123", out)
        doc = json.loads(out)
        items = {it["key"]: it for it in doc["items"]}
        self.assertTrue(all(it["source"] in {"default", "host", "pack", "env", "cli"} for it in doc["items"]))
        self.assertEqual(items["subject.model"], {"key": "subject.model", "value": "x/y", "source": "cli"})
        self.assertEqual(items["executor.wsl_distro"]["source"], "env")
        self.assertEqual(items["executor.remote_root"]["source"], "host")
        self.assertEqual(items["executor.venv_dir"]["source"], "default")
        self.assertEqual(items["layout.state"], {"key": "layout.state", "value": "deliverables/state", "source": "pack"})
        self.assertEqual(items["meta_llm.api_key_env"]["value"], "OPENAI_API_KEY")
        self.assertTrue(items["meta_llm.api_key_env"]["env_set"])
        self.assertEqual(doc["target_fingerprint"], "opencode__x-y")

        rc, out, _ = _run_cli(["workspace", "config", "show", "--workspace", str(self.ws)])
        self.assertEqual(rc, 0)
        self.assertIn("OPENAI_API_KEY（已设置）", out)
        self.assertNotIn("sk-secret-value-123", out)


class WorkspaceInitTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        host = self.root / "host.toml"
        host.write_bytes(b"schema_version = 2\n")
        os.environ["SKILL_RSI_CONFIG"] = str(host)
        self.up = self.root / "skills"
        (self.up / "demo-skill").mkdir(parents=True)
        (self.up / "demo-skill" / "SKILL.md").write_bytes(SKILL_MD.encode())

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _init(self, out_dir: Path) -> tuple[Path, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ws = init_pack_workspace(name="my-pack", upstream_roots=[str(self.up)], out_dir=out_dir)
        return ws, out.getvalue()

    def test_structure_and_out_of_repo_upstream_uses_path_variable(self) -> None:
        ws, printed = self._init(self.root / "my-pack")
        files = sorted(p.relative_to(ws).as_posix() for p in ws.rglob("*") if p.is_file())
        self.assertEqual(files, [
            ".gitignore", "README.md", "datasets/.gitkeep", "deliverables/deliveries/.gitkeep",
            "deliverables/releases/.gitkeep", "deliverables/state/.gitkeep", "docker/.gitkeep", "pack.toml",
        ])
        self.assertFalse((ws / ".artifacts").exists())
        self.assertIn(".artifacts/", (ws / ".gitignore").read_text(encoding="utf-8"))
        text = (ws / "pack.toml").read_text(encoding="utf-8")
        raw = tomllib.loads(text)
        self.assertEqual(raw["schema_version"], 2)
        self.assertEqual(raw["layout"], {
            "state": "deliverables/state", "releases": "deliverables/releases", "deliveries": "deliverables/deliveries",
        })
        var = upstream_path_var("my-pack")
        self.assertEqual(var, "SKILL_RSI_MY_PACK_ROOT")
        self.assertEqual(raw["upstream"]["roots"], ["${SKILL_RSI_MY_PACK_ROOT}"])
        for needle in (str(self.root), self.root.as_posix()):
            self.assertNotIn(needle, text)
        self.assertIn(f"$env:{var}", printed)

        config_schema._NOTICES_SHOWN.clear()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            pack = load_pack_config(str(ws))
        self.assertEqual(err.getvalue(), "")
        self.assertEqual(pack.unresolved_path_vars, [var])
        os.environ[var] = str(self.up)
        pack = load_pack_config(str(ws))
        self.assertEqual(pack.unresolved_path_vars, [])
        self.assertEqual(pack.resolve_upstream_skill_dir("demo-skill"), (self.up / "demo-skill").resolve())
        self.assertEqual(pack.state_dir, (ws / "deliverables/state").resolve())

    def test_same_git_repo_or_inside_workspace_uses_relative_path(self) -> None:
        (self.root / ".git").mkdir()
        ws, printed = self._init(self.root / "workspaces" / "my-pack")
        raw = tomllib.loads((ws / "pack.toml").read_text(encoding="utf-8"))
        self.assertEqual(raw["upstream"]["roots"], ["../../skills"])
        self.assertNotIn("$env:", printed)
        self.assertEqual(load_pack_config(str(ws)).resolve_upstream_skill_dir("demo-skill"), (self.up / "demo-skill").resolve())

    def test_cli_default_location_prefers_workspaces_dir(self) -> None:
        (self.root / "workspaces").mkdir()
        cwd = Path.cwd()
        os.chdir(self.root)
        try:
            rc, _, _ = _run_cli(["workspace", "init", "--name", "my-pack", "--upstream-root", str(self.up)])
        finally:
            os.chdir(cwd)
        self.assertEqual(rc, 0)
        self.assertTrue((self.root / "workspaces" / "my-pack" / "pack.toml").is_file())


class PluginEnvTest(unittest.TestCase):
    def test_new_and_deprecated_names_are_both_passed(self) -> None:
        env = _plugin_env({"SKILL": "demo", "OUT_DIR": "/o"})
        self.assertEqual(env["SKILL_RSI_SKILL"], "demo")
        self.assertEqual(env["SKILL_HARNESS_SKILL"], "demo")
        self.assertEqual(env["SKILL_RSI_OUT_DIR"], "/o")


if __name__ == "__main__":
    unittest.main()
