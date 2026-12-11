#!/usr/bin/env python3
"""Phase 3 tests: task_family isolation, 3-probe dataset verification, and on-demand trigger scheduling."""

from __future__ import annotations

import argparse
import json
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

from skill_rsi.evaluation.dataset_probes import evaluate_probe_results  # noqa: E402
from skill_rsi.evaluation.preflight import run_preflight  # noqa: E402
from skill_rsi.evaluation.static_gate import extract_frontmatter, has_frontmatter_changed  # noqa: E402
from skill_rsi.runtime.config import load_host_config, load_pack_config  # noqa: E402
from skill_rsi.strategies.scaffold_generator import init_skill_scaffold  # noqa: E402
from skill_rsi.workflow.orchestrator import cmd_dev, cmd_skill  # noqa: E402
from skill_rsi.workflow.state import load_skill_state  # noqa: E402
from tests._workspace import init_test_workspace  # noqa: E402


class ProbesAndSchedulingTest(unittest.TestCase):
    def test_preflight_blocks_overlapping_task_family_between_dev_and_holdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext = root / "skills"
            (ext / "fam-skill").mkdir(parents=True)
            (ext / "fam-skill" / "SKILL.md").write_text("---\nname: fam-skill\n---\n# F\n", encoding="utf-8")
            pack_dir = init_test_workspace(name="fam-pack", upstream_roots=[str(ext)], out_dir=root / "packs" / "fam-pack")
            pack = load_pack_config(str(pack_dir / "pack.toml"))
            ds_dir = init_skill_scaffold(
                pack_name=pack.name,
                upstream_skill_dir=pack.resolve_upstream_skill_dir("fam-skill"),
                datasets_dir=pack.datasets_dir,
                skill="fam-skill",
                profile="lite",
            )
            # Clean disjoint task_family passes
            rc_ok, res_ok = run_preflight("fam-skill", datasets_dir=ds_dir, verbose=False)
            self.assertEqual(rc_ok, 0, res_ok)

            # Force same task_family across dev and holdout -> MUST fail preflight
            hold_toml = ds_dir / "holdout" / "execution" / "task-01-smoke" / "task.toml"
            hold_toml.write_text(
                hold_toml.read_text(encoding="utf-8").replace("holdout-smoke-fam-skill", "dev-smoke-fam-skill"),
                encoding="utf-8",
            )
            rc_bad, res_bad = run_preflight("fam-skill", datasets_dir=ds_dir, verbose=False)
            self.assertEqual(rc_bad, 1)
            self.assertTrue(any("task_family" in e and "dev-smoke-fam-skill" in e for e in res_bad["errors"]))

    def test_evaluate_probe_results_logic(self) -> None:
        pass_rec = [{
            "split": "dev",
            "task": "t1",
            "noop": {"reward": {"overall": 0.0, "c_main": 0.0, "c_keep": 1.0}},
            "oracle": {"present": True, "solve_exit_code": 0, "reward": {"overall": 1.0, "c_main": 1.0, "c_keep": 1.0}},
            "flawed_samples": [{
                "case": "bad-1",
                "expect": {"expected_fail_contracts": ["c_main"], "expected_pass_contracts": ["c_keep"]},
                "reward": {"overall": 0.0, "c_main": 0.0, "c_keep": 1.0},
            }],
        }]
        rep_ok = evaluate_probe_results(pass_rec, require_oracle=True, require_flawed=True)
        self.assertTrue(rep_ok["passed"])

        # No-op accidentally passes -> FAIL
        bad_noop = [{
            "split": "dev",
            "task": "t1",
            "noop": {"reward": {"overall": 1.0}},
            "oracle": {"present": True, "solve_exit_code": 0, "reward": {"overall": 1.0}},
            "flawed_samples": [],
        }]
        rep_bad = evaluate_probe_results(bad_noop)
        self.assertFalse(rep_bad["passed"])
        self.assertIn("空跑探针失败", rep_bad["tasks"][0]["reasons"][0])

        # Flawed sample passes target contract -> FAIL
        bad_flaw = [{
            "split": "dev",
            "task": "t1",
            "noop": {"reward": {"overall": 0.0}},
            "oracle": {"present": False},
            "flawed_samples": [{
                "case": "bad-1",
                "expect": {"expected_fail_contracts": ["c_main"], "expected_pass_contracts": ["c_keep"]},
                "reward": {"overall": 0.0, "c_main": 1.0, "c_keep": 0.0},
            }],
        }]
        rep_flaw_bad = evaluate_probe_results(bad_flaw)
        self.assertFalse(rep_flaw_bad["passed"])

    def test_equivalent_solution_requires_successful_application_and_full_reward(self) -> None:
        base = {
            "split": "dev", "task": "t1", "noop": {"reward": {"overall": 0.0}},
            "oracle": {"present": True, "solve_exit_code": 0, "reward": {"overall": 1.0}},
        }
        sample = {"case": "multiline", "present": True, "apply_exit_code": 0, "reward": {"overall": 1.0}}
        self.assertTrue(evaluate_probe_results([base], require_oracle=True)["passed"])
        required = {**base, "equivalent_calibration_required": True}
        self.assertFalse(evaluate_probe_results([required], require_oracle=True)["passed"])
        valid = {**required, "equivalent_samples": [sample]}
        self.assertTrue(evaluate_probe_results([valid], require_oracle=True)["passed"])
        for change, expected_reason in (
            ({"reward": {"overall": 0.5}}, "overall 应为 1.0"),
            ({"apply_exit_code": 1}, "退出码应为 0"),
            ({"reward": {}}, "overall 应为 1.0"),
            ({"present": False}, "缺少 apply.sh"),
        ):
            with self.subTest(change=change):
                invalid = {**valid, "equivalent_samples": [{**sample, **change}]}
                report = evaluate_probe_results([invalid], require_oracle=True)
                self.assertFalse(report["passed"])
                self.assertIn(expected_reason, report["tasks"][0]["reasons"][0])

    def test_flat_expect_json_checks_each_contract(self) -> None:
        def rec(reward: dict) -> list[dict]:
            return [{
                "split": "dev",
                "task": "t1",
                "noop": {"reward": {"overall": 0.0}},
                "oracle": {"present": False},
                "flawed_samples": [{
                    "case": "flat",
                    "expect": {"overall": 0.0, "c_main": 0.0, "c_keep": 1.0},
                    "reward": reward,
                }],
            }]

        ok = evaluate_probe_results(rec({"reward": 0.0, "overall": 0.0, "c_main": 0.0, "c_keep": 1.0}))
        self.assertTrue(ok["passed"])

        # Overall correctly blocked, but the kept contract was also failed -> must be caught.
        collateral = evaluate_probe_results(rec({"overall": 0.0, "c_main": 0.0, "c_keep": 0.0}))
        self.assertFalse(collateral["passed"])
        self.assertTrue(any("c_keep" in r for r in collateral["tasks"][0]["reasons"]))

        # Target contract not caught -> FAIL.
        missed = evaluate_probe_results(rec({"overall": 0.0, "c_main": 1.0, "c_keep": 1.0}))
        self.assertFalse(missed["passed"])

        # Flat expectation that the flawed sample still passes overall is honoured.
        lenient = [{
            "split": "dev", "task": "t1",
            "noop": {"reward": {"overall": 0.0}},
            "oracle": {"present": False},
            "flawed_samples": [{"case": "flat", "expect": {"overall": 1.0, "c_style": 0.0},
                                "reward": {"overall": 1.0, "c_style": 0.0}}],
        }]
        self.assertTrue(evaluate_probe_results(lenient)["passed"])

    def test_frontmatter_change_detection_and_on_demand_dev_check_scheduling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext = root / "skills"
            (ext / "sched-skill").mkdir(parents=True)
            fm_orig = "---\nname: sched-skill\ndescription: trigger boundary text\n---\n"
            (ext / "sched-skill" / "SKILL.md").write_text(fm_orig + "# Body\nVerbose words.\n", encoding="utf-8")

            pack_dir = init_test_workspace(name="sched-pack", upstream_roots=[str(ext)], out_dir=root / "packs" / "sched-pack")
            host_toml = root / "harness.toml"
            host_toml.write_text(f'[executor]\nbackend = "local"\nremote_root = "{(root / "remote").as_posix()}"\n', encoding="utf-8")
            pack = load_pack_config(str(pack_dir / "pack.toml"), host_cfg=load_host_config(host_toml))
            init_skill_scaffold(
                pack_name=pack.name,
                upstream_skill_dir=pack.resolve_upstream_skill_dir("sched-skill"),
                datasets_dir=pack.datasets_dir,
                skill="sched-skill",
                profile="lite",
            )

            cand_same_fm = pack.candidates_dir / "sched-skill" / "v1-rc1"
            cand_same_fm.mkdir(parents=True)
            (cand_same_fm / "SKILL.md").write_text("---\nname: sched-skill  \ndescription: trigger boundary text\n---\n# Body\nConcise.\n", encoding="utf-8")
            self.assertFalse(has_frontmatter_changed(ext / "sched-skill", cand_same_fm))

            cand_diff_fm = pack.candidates_dir / "sched-skill" / "v1-rc2"
            cand_diff_fm.mkdir(parents=True)
            (cand_diff_fm / "SKILL.md").write_text("---\nname: sched-skill\ndescription: MODIFIED DESC\n---\n# Body\nConcise.\n", encoding="utf-8")
            self.assertTrue(has_frontmatter_changed(ext / "sched-skill", cand_diff_fm))
            self.assertEqual(extract_frontmatter("---\na: 1\n---\nbody"), "a: 1")

            called_suites: list[tuple[str, str]] = []

            def fake_suite(_pack, _skill, split, track, arm, **_kw):
                called_suites.append((track, arm))
                jdir = pack.runs_dir / "sched-skill" / f"{split}-{track}-{arm}"
                jdir.mkdir(parents=True, exist_ok=True)
                sp = jdir / "summary.json"
                sp.write_text(
                    json.dumps({
                        "job_dir": str(jdir),
                        "total_trials": 1,
                        "total_passed": 1,
                        "overall_pass_rate": 1.0,
                        "avg_physical_tokens": 500.0,
                        "total_physical_tokens": 500,
                        "missing_token_trials": 0,
                        "missing_cost_trials": 0,
                        "contracts": {"c1": {"passed": 1, "total": 1, "rate": 1.0}},
                        "tasks": {"task-01-smoke": {"attempts": 1, "passed": 1, "trials": [{"passed": True, "tokens_ok": True, "physical_total_tokens": 500}]}},
                    }),
                    encoding="utf-8",
                )
                return sp

            with patch("skill_rsi.workflow.orchestrator._run_single_suite", side_effect=fake_suite):
                # 1. dev check with unchanged frontmatter -> ONLY execution (skips trigger)
                called_suites.clear()
                rc1 = cmd_dev(argparse.Namespace(
                    pack=str(pack_dir / "pack.toml"),
                    host_config=str(host_toml),
                    dev_action="check",
                    skill="sched-skill",
                    revision="v1-rc1",
                    attempts=1,
                    skip_trigger=False,
                    with_trigger=False,
                ))
                self.assertEqual(rc1, 0)
                self.assertEqual(called_suites, [("execution", "candidate")])

                # 2. dev check with --with-trigger -> execution + trigger
                called_suites.clear()
                cmd_dev(argparse.Namespace(
                    pack=str(pack_dir / "pack.toml"),
                    host_config=str(host_toml),
                    dev_action="check",
                    skill="sched-skill",
                    revision="v1-rc1",
                    attempts=1,
                    skip_trigger=False,
                    with_trigger=True,
                ))
                self.assertEqual(called_suites, [("execution", "candidate"), ("trigger", "candidate")])

                # 3. dev check with changed frontmatter -> execution + trigger automatically
                called_suites.clear()
                cmd_dev(argparse.Namespace(
                    pack=str(pack_dir / "pack.toml"),
                    host_config=str(host_toml),
                    dev_action="check",
                    skill="sched-skill",
                    revision="v1-rc2",
                    attempts=1,
                    skip_trigger=False,
                    with_trigger=False,
                ))
                self.assertEqual(called_suites, [("execution", "candidate"), ("trigger", "candidate")])

                # 4. dev verify ALWAYS runs both execution and trigger even if frontmatter unchanged
                called_suites.clear()
                cmd_dev(argparse.Namespace(
                    pack=str(pack_dir / "pack.toml"),
                    host_config=str(host_toml),
                    dev_action="verify",
                    skill="sched-skill",
                    revision="v1-rc1",
                    attempts=1,
                    rerun_original=True,
                ))
                self.assertIn(("trigger", "candidate"), called_suites)
                self.assertIn(("execution", "candidate"), called_suites)

    def test_lock_dataset_blocks_when_verify_probes_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ext = root / "skills"
            (ext / "blk-skill").mkdir(parents=True)
            (ext / "blk-skill" / "SKILL.md").write_text("---\nname: blk-skill\n---\n# B\n", encoding="utf-8")
            pack_dir = init_test_workspace(name="blk-pack", upstream_roots=[str(ext)], out_dir=root / "packs" / "blk-pack")
            host_toml = root / "harness.toml"
            host_toml.write_text(f'[executor]\nbackend = "local"\nremote_root = "{(root / "remote").as_posix()}"\n', encoding="utf-8")
            pack = load_pack_config(str(pack_dir / "pack.toml"), host_cfg=load_host_config(host_toml))
            init_skill_scaffold(
                pack_name=pack.name,
                upstream_skill_dir=pack.resolve_upstream_skill_dir("blk-skill"),
                datasets_dir=pack.datasets_dir,
                skill="blk-skill",
                profile="lite",
            )

            class FakeEx:
                remote_root = str(root / "remote")

                def push_trees(self, _m):
                    return 0

                def remove_path(self, _p):
                    pass

                def run_bash(self, _s, check=False, capture=False):
                    return subprocess.CompletedProcess(args=["bash"], returncode=1)

                def pull_file(self, _r, local_p: Path):
                    local_p.parent.mkdir(parents=True, exist_ok=True)
                    local_p.write_text(json.dumps({"passed": False}), encoding="utf-8")

            with patch("skill_rsi.workflow.orchestrator.make_executor", return_value=FakeEx()):
                with patch("skill_rsi.workflow.orchestrator.sync_pack_workspace", return_value=0):
                    rc = cmd_skill(argparse.Namespace(
                        pack=str(pack_dir / "pack.toml"),
                        host_config=str(host_toml),
                        skill_action="lock-dataset",
                        skill="blk-skill",
                        verify_probes=True,
                        require_oracle=False,
                        smoke=False,
                    ))
            self.assertEqual(rc, 1)
            self.assertIsNone(load_skill_state(pack, "blk-skill").get("dataset_lock"))


if __name__ == "__main__":
    unittest.main()
