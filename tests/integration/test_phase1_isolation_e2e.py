#!/usr/bin/env python3
"""Phase 1 E2E integration tests: CLI -> sync(dev-only) -> summarize -> artifact pull & external workspace checks."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.evaluation.preflight import run_preflight  # noqa: E402
from skill_rsi.evaluation.summarize_run import summarize_job  # noqa: E402
from skill_rsi.runtime.assets import get_default_price_file, get_runners_dir  # noqa: E402
from skill_rsi.runtime.config import load_host_config, load_pack_config  # noqa: E402
from skill_rsi.runtime.executor import LocalExecutor  # noqa: E402
from skill_rsi.strategies.scaffold_generator import init_skill_scaffold  # noqa: E402
from skill_rsi.strategies.scaffold_generator import upstream_path_var  # noqa: E402
from tests._workspace import init_test_workspace  # noqa: E402
from skill_rsi.workflow.orchestrator import _run_single_suite  # noqa: E402
from skill_rsi.core.layout import skill_layout  # noqa: E402
from skill_rsi.workflow.state import infer_skill_status, lock_skill_dataset, record_decision  # noqa: E402


class Phase1IsolationE2ETest(unittest.TestCase):
    def test_cli_sync_runner_summarize_and_pull_dev_never_touches_holdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            upstream_dir = root / "upstream"
            skill_src = upstream_dir / "mini-skill"
            skill_src.mkdir(parents=True)
            (skill_src / "SKILL.md").write_text(
                "---\nname: mini-skill\ndescription: Mini skill for Phase 1 isolation test.\n---\n# Mini Skill\nRULE_1\n",
                encoding="utf-8",
            )

            pack_dir = root / "workspaces" / "iso-pack"
            remote_root = root / "remote_root"
            host_toml = root / "harness.toml"
            host_toml.write_text(
                "\n".join([
                    "[executor]",
                    'backend = "local"',
                    f'remote_root = "{remote_root.as_posix()}"',
                    f'venv_dir = "{(root / "venv").as_posix()}"',
                    f'price_file = "{get_default_price_file().as_posix()}"',
                ]) + "\n",
                encoding="utf-8",
            )
            os.environ[upstream_path_var("iso-pack")] = str(upstream_dir)
            env = {**os.environ, "PYTHONPATH": str(SRC_DIR)}

            # 1. CLI workspace init
            r1 = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skill_rsi",
                    "workspace",
                    "init",
                    "--name",
                    "iso-pack",
                    "--upstream-root",
                    str(upstream_dir),
                    "--out-dir",
                    str(pack_dir),
                ],
                cwd=str(root),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)

            # 2. CLI dataset init
            r2 = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skill_rsi",
                    "dataset",
                    "init",
                    "--workspace",
                    str(pack_dir),
                    "--host-config",
                    str(host_toml),
                    "--skill",
                    "mini-skill",
                    "--profile",
                    "lite",
                ],
                cwd=str(root),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)

            # Plant a stale holdout file in remote_root to verify active cleanup
            stale_holdout = remote_root / "packs" / "iso-pack" / "datasets" / "mini-skill" / "holdout" / "stale.txt"
            stale_holdout.parent.mkdir(parents=True, exist_ok=True)
            stale_holdout.write_text("SECRET_HOLDOUT_MUST_BE_PURGED\n", encoding="utf-8")

            # 3. CLI sync (default dev-only scope)
            r3 = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skill_rsi",
                    "sync",
                    "--workspace",
                    str(pack_dir),
                    "--host-config",
                    str(host_toml),
                    "--skill",
                    "mini-skill",
                ],
                cwd=str(root),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r3.returncode, 0, r3.stdout + r3.stderr)

            self.assertTrue((remote_root / "runners" / "run_execution_suite.sh").is_file())
            self.assertTrue((remote_root / "skill_rsi" / "evaluation" / "summarize_run.py").is_file())
            self.assertFalse((remote_root / "scripts").exists())
            synced_ds = remote_root / "packs" / "iso-pack" / "datasets" / "mini-skill"
            self.assertTrue((synced_ds / "dev" / "execution").is_dir())
            self.assertTrue((synced_ds / "manifest.json").is_file())
            self.assertFalse((synced_ds / "holdout").exists(), "Dev sync must exclude and purge holdout/")

            # 4. Run dev suite via orchestrator with controlled runner execution
            host_cfg = load_host_config(host_toml)
            pack = load_pack_config(str(pack_dir / "pack.toml"), host_cfg=host_cfg)
            ex = LocalExecutor(host_cfg)

            def fake_run_bash(script: str, check: bool = True, capture: bool = False):
                self.assertIn("/runners/run_execution_suite.sh", script)
                self.assertIn("datasets/mini-skill/dev/execution", script)
                self.assertFalse((synced_ds / "holdout").exists())

                r_job_dir = remote_root / skill_layout(pack, "mini-skill").remote_runs_rel / "dev-execution-original"
                trial_dir = r_job_dir / "task-01-smoke__trial1"
                (trial_dir / "agent").mkdir(parents=True, exist_ok=True)
                (trial_dir / "verifier" / "workspace_snapshot").mkdir(parents=True, exist_ok=True)
                (trial_dir / "verifier" / "workspace_snapshot" / "README.md").write_text("UPDATED_BY_TEST\n", encoding="utf-8")
                (trial_dir / "agent" / "trajectory.json").write_text(
                    json.dumps({
                        "steps": [{"source": "agent", "message": "done", "tool_calls": [{"name": "skill", "arguments": {"name": "mini-skill"}}]}],
                        "final_metrics": {"total_prompt_tokens": 500, "total_cached_tokens": 200, "total_completion_tokens": 100},
                    }),
                    encoding="utf-8",
                )
                (trial_dir / "result.json").write_text(
                    json.dumps({
                        "task_name": "task-01-smoke",
                        "started_at": "2026-12-01T00:00:00Z",
                        "finished_at": "2026-12-01T00:00:05Z",
                        "verifier_result": {"rewards": {"overall": 1.0, "reward": 1.0, "workspace_ready": 1.0}},
                    }),
                    encoding="utf-8",
                )
                r_suite = synced_ds / "dev" / "execution"
                summary = summarize_job(r_job_dir, None, target_skill="mini-skill", suite_dir=r_suite)
                (r_job_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
                return subprocess.CompletedProcess(args=["bash"], returncode=0, stdout=b"", stderr=b"")

            with patch("skill_rsi.workflow.orchestrator.make_executor", return_value=ex):
                with patch.object(ex, "run_bash", side_effect=fake_run_bash):
                    pulled_summary = _run_single_suite(
                        pack=pack,
                        skill="mini-skill",
                        split="dev",
                        track="execution",
                        arm="original",
                        sync_first=True,
                    )

            self.assertTrue(pulled_summary.is_file())
            self.assertIn(".artifacts", pulled_summary.parts)
            pulled_doc = json.loads(pulled_summary.read_text(encoding="utf-8"))
            self.assertEqual(pulled_doc["total_passed"], 1)
            self.assertTrue((pulled_summary.parent / "artifacts" / "task-01-smoke" / "attempt-1" / "meta.json").is_file())
            self.assertFalse((synced_ds / "holdout").exists())

    def test_synthetic_adopted_skill_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            up = root / "upstream"
            (up / "demo-skill").mkdir(parents=True)
            (up / "demo-skill" / "SKILL.md").write_text("---\nname: demo-skill\n---\n# Demo\n", encoding="utf-8")
            ws_dir = init_test_workspace(name="demo-ws", upstream_roots=[str(up)], out_dir=root / "demo-ws")
            pack = load_pack_config(str(ws_dir))
            init_skill_scaffold(
                pack_name=pack.name,
                upstream_skill_dir=pack.resolve_upstream_skill_dir("demo-skill"),
                datasets_dir=pack.datasets_dir,
                skill="demo-skill",
                profile="lite",
            )
            lock_skill_dataset(pack, "demo-skill", smoke_passed=True)
            rel_dir = pack.releases_dir / "demo-skill" / "v1"
            rel_dir.mkdir(parents=True)
            (rel_dir / "SKILL.md").write_text("---\nname: demo-skill\n---\n# Demo\n", encoding="utf-8")
            exp_dir = skill_layout(pack, "demo-skill").export_dir("v1")
            exp_dir.mkdir(parents=True)
            record_decision(pack, "demo-skill", "v1", "adopt", note="verified", exports_dir=exp_dir)

            row = infer_skill_status(pack, "demo-skill")
            self.assertEqual(row["stage"], "adopted")
            self.assertEqual(row["verdict"], "adopt (v1)")

    def test_minimal_example_workspace_passes_preflight(self) -> None:
        ex_ws = REPO_ROOT / "workspaces" / "minimal"
        pack = load_pack_config(str(ex_ws))
        rc, res = run_preflight(skill="hello-skill", datasets_dir=pack.datasets_dir / "hello-skill", verbose=False)
        self.assertEqual(rc, 0, res)

    def test_execution_runner_preserves_only_active_skill_scripts_under_ro_root(self) -> None:
        runner_txt = (get_runners_dir() / "run_execution_suite.sh").read_text(encoding="utf-8")
        self.assertIn("if preserve_csv and not no_skill:", runner_txt)
        self.assertIn("! -path '*/{skill_name}/scripts/*'", runner_txt)
        self.assertIn("elif preserve_csv:", runner_txt)
        self.assertIn("else rm -f \"$_d\"", runner_txt.replace('\\"', '"'))


if __name__ == "__main__":
    unittest.main()
