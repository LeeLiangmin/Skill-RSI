#!/usr/bin/env python3
"""CLI 契约：分组帮助、弃用别名、退出码 0～4、状态读取与记录往返。"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from skill_rsi.cli.aliases import normalize_argv  # noqa: E402
from skill_rsi.cli.app import build_parser  # noqa: E402
from skill_rsi.cli.app import main as cli_main  # noqa: E402
from skill_rsi.core import config_schema  # noqa: E402
from skill_rsi.core import io as fio  # noqa: E402
from skill_rsi.core.errors import ExecutionEnvironmentError  # noqa: E402
from skill_rsi.core.layout import skill_layout  # noqa: E402
from tests._workspace import LOCKED_SKILL as SKILL  # noqa: E402
from tests._workspace import init_locked_workspace, set_stage  # noqa: E402

GROUPS = {"analyze", "env", "image", "workspace", "status", "dataset", "dev", "release", "tool", "prepare", "run", "decide", "trace"}


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    config_schema._NOTICES_SHOWN.clear()
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli_main(argv)
    return rc, out.getvalue(), err.getvalue()


class ParserAndAliasTest(unittest.TestCase):
    def test_top_level_lists_groups_and_workflow_commands(self) -> None:
        from unittest.mock import patch

        with patch("skill_rsi.cli.app.entry_points", return_value=()):
            parser = build_parser()
        choices = next(a for a in parser._actions if a.dest == "cmd").choices
        self.assertEqual(set(choices), GROUPS)
        self.assertNotIn("freeze", parser.format_help())

    def test_normalize_argv_rewrites_names_with_notices(self) -> None:
        cases = {
            ("freeze", "--pack", "w", "--candidate", "v1-rc1"): ["release", "freeze", "--workspace", "w", "--revision", "v1-rc1"],
            ("skill", "lock-dataset", "--skill", "s"): ["dataset", "lock", "--skill", "s"],
            ("skill", "init"): ["dataset", "generate"],
            ("run", "--target=original"): ["tool", "run", "--arm=original"],
            ("dev", "iterate", "--seed-candidate", "x"): ["dev", "iterate", "--seed-revision", "x"],
            ("release", "ship"): ["release", "ship"],
        }
        for argv, expected in cases.items():
            with self.subTest(argv=argv):
                config_schema._NOTICES_SHOWN.clear()
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(normalize_argv(list(argv)), expected)
                self.assertEqual("[DEPRECATED]" in err.getvalue(), list(argv) != expected)


class CliExitCodeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ws, self.pack = init_locked_workspace(Path(self._tmp.name))
        self.lay = skill_layout(self.pack, SKILL)
        self.w = ["--workspace", str(self.ws)]

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_exit_0_and_deprecated_command_still_runs(self) -> None:
        rc, out, _ = _run_cli(["workspace", "config", "show", *self.w])
        self.assertEqual(rc, 0)
        self.assertIn("目标指纹", out)
        rc, out, err = _run_cli(["pack", "config", "show", "--pack", str(self.ws)])
        self.assertEqual(rc, 0)
        self.assertIn("目标指纹", out)
        self.assertIn("命令 `pack` 已弃用", err)
        self.assertIn("参数 `--pack` 已弃用", err)

    def test_exit_1_when_judgment_fails(self) -> None:
        cand = self.lay.candidate_dir("v1-rc1")
        upstream_md = (self.pack.resolve_upstream_skill_dir(SKILL) / "SKILL.md").read_text(encoding="utf-8")
        fio.write_text(cand / "SKILL.md", upstream_md + "多余内容。" * 50 + "\n")
        rc, _, _ = _run_cli(["tool", "static-gate", *self.w, "--skill", SKILL, "--revision", "v1-rc1"])
        self.assertEqual(rc, 1)

    def test_exit_2_on_unreadable_record_version(self) -> None:
        doc = fio.read_json(self.lay.state_file)
        doc["schema_version"] = 99
        fio.write_json(self.lay.state_file, doc)
        rc, _, err = _run_cli(["status", *self.w])
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)

    def test_exit_3_when_stage_precondition_fails(self) -> None:
        before = self.lay.state_file.read_bytes()
        rc, _, err = _run_cli(["release", "freeze", *self.w, "--skill", SKILL, "--version", "v1", "--revision", "v1-rc1"])
        self.assertEqual(rc, 3)
        self.assertIn("当前阶段为 dataset_locked", err)
        self.assertEqual(self.lay.state_file.read_bytes(), before)
        entry = fio.read_jsonl(self.lay.journal_file)[-1]
        self.assertEqual(entry["argv"][:2], ["release", "freeze"])
        self.assertEqual(entry["exit_code"], 3)

    def test_exit_4_on_environment_error_and_interrupt(self) -> None:
        argv = ["tool", "sync", *self.w, "--skill", SKILL]
        for exc, text in ((ExecutionEnvironmentError("WSL 未启动"), "WSL 未启动"), (KeyboardInterrupt(), "运行被中断")):
            with self.subTest(exc=type(exc).__name__), \
                    mock.patch("skill_rsi.workflow.orchestrator.make_executor", return_value=object()), \
                    mock.patch("skill_rsi.workflow.orchestrator.sync_pack_workspace", side_effect=exc):
                rc, _, err = _run_cli(argv)
                self.assertEqual(rc, 4)
                self.assertIn(f"ERROR: {text}", err)

    def test_status_json_reports_inferred_and_inconsistent_stages(self) -> None:
        rc, out, _ = _run_cli(["status", *self.w, "--json"])
        self.assertEqual(rc, 0)
        doc = json.loads(out)
        row = next(s for s in doc["skills"] if s["skill"] == SKILL)
        self.assertEqual((row["stage"], row["stage_source"], row["locked"]), ("dataset_locked", "inferred", True))
        self.assertIn("dev baseline", row["next_cmd"])

        set_stage(self.pack, SKILL, "frozen", version="v1")
        rc, out, _ = _run_cli(["status", *self.w, "--json", "--skill", SKILL])
        self.assertEqual(rc, 0)
        row = json.loads(out)["skills"][0]
        self.assertEqual((row["stage"], row["recorded_stage"], row["stage_source"]), ("inconsistent", "frozen", "state"))
        self.assertTrue(row["issues"])

    def test_record_read_then_write_is_byte_identical(self) -> None:
        set_stage(self.pack, SKILL, "baselined")
        before = self.lay.state_file.read_bytes()
        fio.write_record(self.lay.state_file, fio.read_record(self.lay.state_file, "state"), "state")
        self.assertEqual(self.lay.state_file.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
