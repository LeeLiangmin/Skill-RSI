#!/usr/bin/env python3
"""Unit tests for optional `skill-rsi[ui]` console and extensible CLI plugin hook."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from skill_rsi.cli.app import build_parser
from skill_rsi.ui.cli_plugin import run_ui_command
from skill_rsi.ui.jobs import JobManager
from skill_rsi.ui.readers import get_dataset_overview, get_workspace_config, list_workspaces_overview
from skill_rsi.ui.registry import PathSandboxError, WorkspaceRegistry, safe_resolve


class UiConsoleTest(unittest.TestCase):
    def test_cli_plugin_registers_ui_and_rejects_non_loopback(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["ui", "--host", "0.0.0.0", "--port", "8765"])
        self.assertEqual(args.cmd, "ui")
        self.assertTrue(callable(getattr(args, "_plugin_handler", None)))
        self.assertEqual(run_ui_command(args), 2)

    def test_path_sandbox_blocks_traversal_and_absolute(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "ok.txt").write_text("hi", encoding="utf-8")
            resolved = safe_resolve(root, "ok.txt")
            self.assertEqual(resolved, (root / "ok.txt").resolve())
            with self.assertRaises(PathSandboxError):
                safe_resolve(root, "../outside.txt")
            with self.assertRaises(PathSandboxError):
                safe_resolve(root, "/etc/passwd")

    def test_workspace_registry_discovers_and_persists_external(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            ws1 = base / "workspaces" / "alpha"
            ws1.mkdir(parents=True)
            (ws1 / "pack.toml").write_text('[pack]\nname = "alpha"\n', encoding="utf-8")

            ext = base / "ext-pack"
            ext.mkdir(parents=True)
            (ext / "pack.toml").write_text('[pack]\nname = "ext-pack"\n', encoding="utf-8")

            ui_cfg = base / "ui.json"
            reg = WorkspaceRegistry(workspace_root=base, ui_config_path=ui_cfg)
            self.assertEqual([e.workspace_id for e in reg.list_entries()], ["alpha"])

            added = reg.register_external(str(ext))
            self.assertEqual(added.source, "registered")
            self.assertEqual(len(reg.list_entries()), 2)

            self.assertTrue(reg.unregister_external(added.workspace_id))
            self.assertEqual([e.workspace_id for e in reg.list_entries()], ["alpha"])

            # Re-register and test soft delete -> restore -> hard delete
            added2 = reg.register_external(str(ext))
            res_soft = reg.delete_workspace(added2.workspace_id, mode="soft")
            self.assertEqual(res_soft["mode"], "soft")
            self.assertFalse(res_soft["deleted_files"])
            self.assertTrue(ext.is_dir())
            self.assertEqual([e.workspace_id for e in reg.list_entries()], ["alpha"])
            self.assertEqual(len(reg.list_soft_deleted()), 1)

            reg.restore_workspace(str(ext))
            self.assertEqual(len(reg.list_entries()), 2)
            self.assertEqual(len(reg.list_soft_deleted()), 0)

            res_hard = reg.delete_workspace(added2.workspace_id, mode="hard")
            self.assertEqual(res_hard["mode"], "hard")
            self.assertTrue(res_hard["deleted_files"])
            self.assertFalse(ext.exists())

    def test_overview_reads_repo_workspaces_without_crashing(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as td:
            reg = WorkspaceRegistry(workspace_root=repo_root, ui_config_path=Path(td) / "ui.json")
            jobs = JobManager()
            data = list_workspaces_overview(reg, jobs)
            self.assertIn("summary", data)
            self.assertGreaterEqual(data["summary"]["workspaces"], 1)
            first_ws = reg.list_entries()[0].workspace_id
            cfg = get_workspace_config(reg.load_pack(first_ws))
            self.assertIn("effective", cfg)
            self.assertIn("reflect_model", cfg["meta_llm"])

            if any(e.workspace_id == "rustbot" for e in reg.list_entries()):
                ds = get_dataset_overview(reg.load_pack("rustbot"), "rust-tree")
                self.assertTrue(ds["exists"])
                self.assertGreater(len(ds["splits"]["dev"]["execution"]), 0)
                self.assertGreater(len(ds["splits"]["dev"]["trigger_evals"]), 0)
                self.assertTrue(ds["splits"]["dev"]["execution"][0]["instruction"])

    def test_fastapi_app_health_and_routes(self) -> None:
        try:
            from skill_rsi.ui.server import create_app
        except ModuleNotFoundError:
            self.skipTest("fastapi/uvicorn not installed")
        repo_root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as td:
            app = create_app(workspace_root=repo_root, ui_config_path=Path(td) / "ui.json")
            paths = set(app.openapi()["paths"].keys())
            self.assertIn("/api/health", paths)
            self.assertIn("/api/fs/list-dirs", paths)
            self.assertIn("/api/workspaces", paths)
            self.assertIn("/api/workspaces/init", paths)
            self.assertIn("/api/workspaces/{workspace_id}/delete", paths)
            self.assertIn("/api/workspaces/restore", paths)
            self.assertIn("/api/workspaces/purge", paths)
            self.assertIn("/api/workspaces/{workspace_id}/skills/{skill}", paths)
            self.assertIn("/api/jobs/{job_id}/events", paths)


if __name__ == "__main__":
    unittest.main()
