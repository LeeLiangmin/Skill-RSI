#!/usr/bin/env python3
"""Integration tests for `skill-rsi iterate`, `ledger`, checkpoint resume, and offline REPORT.html."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_rsi.evaluation.export_report import export_review_pack  # noqa: E402
from skill_rsi.evaluation.gate import evaluate_six_rule_gate  # noqa: E402
from skill_rsi.execution.suite_runner import local_skill_runs_dir  # noqa: E402
from skill_rsi.runtime.config import load_pack_config  # noqa: E402
from skill_rsi.strategies.protocol import OptimizedCandidateResult  # noqa: E402
from skill_rsi.strategies.scaffold_generator import init_pack_workspace, init_skill_scaffold  # noqa: E402
from skill_rsi.workflow.ledger import load_ledger  # noqa: E402
from skill_rsi.workflow.rsi_controller import IterateConfig, run_rsi_iterate  # noqa: E402
from skill_rsi.workflow.state import lock_skill_dataset  # noqa: E402


def _setup_locked_workspace(root: Path, skill: str = "iter-skill"):
    up = root / "upstream"
    sdir = up / skill
    sdir.mkdir(parents=True)
    (sdir / "SKILL.md").write_text(
        f"---\nname: {skill}\ndescription: Iter test skill.\n---\n# {skill}\nANCHOR_KEEP\nREDUNDANT_TEXT\n",
        encoding="utf-8",
    )
    ws_dir = init_pack_workspace(name="iter-ws", upstream_roots=[str(up)], out_dir=root / "iter-ws")
    pack = load_pack_config(str(ws_dir))
    ds_dir = init_skill_scaffold(
        pack_name=pack.name,
        upstream_skill_dir=pack.resolve_upstream_skill_dir(skill),
        datasets_dir=pack.datasets_dir,
        skill=skill,
        profile="lite",
    )
    mf = json.loads((ds_dir / "manifest.json").read_text(encoding="utf-8"))
    mf["required_anchors"] = ["ANCHOR_KEEP"]
    (ds_dir / "manifest.json").write_text(json.dumps(mf, ensure_ascii=False, indent=2), encoding="utf-8")
    return pack, ds_dir


class RsiIterateAndLedgerTest(unittest.TestCase):
    def test_iterate_blocks_unlocked_and_tampered_holdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack, ds_dir = _setup_locked_workspace(root)
            with self.assertRaises(PermissionError):
                run_rsi_iterate(pack, "iter-skill")

            lock_skill_dataset(pack, "iter-skill")
            (ds_dir / "holdout" / "execution" / "task-01-smoke" / "instruction.md").write_text("tampered", encoding="utf-8")
            with self.assertRaises(PermissionError):
                run_rsi_iterate(pack, "iter-skill")

    def test_iterate_converges_and_triggers_auto_verify_without_freezing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack, _ = _setup_locked_workspace(root)
            lock_skill_dataset(pack, "iter-skill")
            runs_dir = local_skill_runs_dir(pack, "iter-skill")

            def fake_baseline(p, s, _attempts):
                dp = runs_dir / "diagnosis-original.json"
                dp.parent.mkdir(parents=True, exist_ok=True)
                (runs_dir / "dev-execution-original").mkdir(parents=True, exist_ok=True)
                (runs_dir / "dev-execution-original" / "summary.json").write_text(
                    json.dumps({"total_physical_tokens": 1000, "avg_physical_tokens": 1000.0, "total_trials": 1, "total_cost_usd": 0.01}),
                    encoding="utf-8",
                )
                dp.write_text(
                    json.dumps({"split": "dev", "ability": {"overall_pass_rate": 1.0}, "tokens": {"cand_avg_physical_tokens": 1000.0}, "routing_hint": "linear_fix"}),
                    encoding="utf-8",
                )
                return dp

            class FakeRewriter:
                def optimize(self, *, skill, orig_dir, out_cand_dir, revision, diagnosis_path=None, seed_cand_dir=None, extra=None):
                    out_cand_dir.mkdir(parents=True, exist_ok=True)
                    (out_cand_dir / "SKILL.md").write_text(
                        f"---\nname: {skill}\ndescription: Iter test skill.\n---\n# {skill}\nANCHOR_KEEP\n",
                        encoding="utf-8",
                    )
                    return OptimizedCandidateResult(skill=skill, revision=revision, candidate_dir=out_cand_dir, strategy_name="fake-rw")

            def fake_check(p, s, rev, _attempts):
                dp = runs_dir / f"diagnosis-{rev}.json"
                (runs_dir / f"dev-execution-{rev}").mkdir(parents=True, exist_ok=True)
                (runs_dir / f"dev-execution-{rev}" / "summary.json").write_text(
                    json.dumps({"total_physical_tokens": 750, "avg_physical_tokens": 750.0, "total_trials": 1, "total_cost_usd": 0.007}),
                    encoding="utf-8",
                )
                dp.write_text(
                    json.dumps({"split": "dev", "ability": {"overall_pass_rate": 1.0}, "tokens": {"cand_avg_physical_tokens": 750.0}, "routing_hint": "ready_to_verify"}),
                    encoding="utf-8",
                )
                return dp

            verify_calls: list[str] = []

            def fake_verify(p, s, rev):
                verify_calls.append(rev)
                return 0

            outcome = run_rsi_iterate(
                pack,
                "iter-skill",
                IterateConfig(max_rounds=3, auto_verify=True),
                baseline_fn=fake_baseline,
                check_fn=fake_check,
                verify_fn=fake_verify,
                rewrite_strategy=FakeRewriter(),
            )
            self.assertEqual(outcome.status, "converged")
            self.assertEqual(outcome.rounds_executed, 1)
            self.assertEqual(outcome.best_revision, "v1-rc1")
            self.assertEqual(verify_calls, ["v1-rc1"])
            self.assertFalse((pack.releases_dir / "iter-skill" / "v1").exists())
            entries = load_ledger(runs_dir, run_id=outcome.run_id)
            self.assertTrue(any(e.get("event") == "converged" for e in entries))

    def test_iterate_blocks_static_gate_failure_and_supports_resume(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack, _ = _setup_locked_workspace(root)
            lock_skill_dataset(pack, "iter-skill")
            runs_dir = local_skill_runs_dir(pack, "iter-skill")

            # Seed baseline diagnosis directly
            runs_dir.mkdir(parents=True, exist_ok=True)
            (runs_dir / "diagnosis-original.json").write_text(
                json.dumps({"split": "dev", "ability": {"overall_pass_rate": 1.0}, "tokens": {"cand_avg_physical_tokens": 1000.0}, "routing_hint": "linear_fix"}),
                encoding="utf-8",
            )

            check_calls = 0

            class BadStaticRewriter:
                def optimize(self, *, skill, orig_dir, out_cand_dir, revision, **_kw):
                    out_cand_dir.mkdir(parents=True, exist_ok=True)
                    # Missing required anchor ANCHOR_KEEP and adds forbidden scripts/
                    (out_cand_dir / "SKILL.md").write_text(f"---\nname: {skill}\n---\nshort\n", encoding="utf-8")
                    (out_cand_dir / "scripts").mkdir(exist_ok=True)
                    return OptimizedCandidateResult(skill=skill, revision=revision, candidate_dir=out_cand_dir, strategy_name="bad")

            def never_check(*_a):
                nonlocal check_calls
                check_calls += 1
                raise AssertionError("check_fn must NOT be called when static gate fails")

            out1 = run_rsi_iterate(
                pack,
                "iter-skill",
                IterateConfig(max_rounds=1, patience=3),
                check_fn=never_check,
                rewrite_strategy=BadStaticRewriter(),
            )
            self.assertEqual(check_calls, 0)
            self.assertEqual(out1.status, "budget_exhausted")
            entries = load_ledger(runs_dir, run_id=out1.run_id)
            self.assertTrue(any(e.get("event") == "static_gate_rejected" for e in entries))

            # Resume same run_id with valid rewriter and higher max_rounds
            class GoodRewriter:
                def optimize(self, *, skill, orig_dir, out_cand_dir, revision, **_kw):
                    out_cand_dir.mkdir(parents=True, exist_ok=True)
                    (out_cand_dir / "SKILL.md").write_text(f"---\nname: {skill}\n---\n# {skill}\nANCHOR_KEEP\n", encoding="utf-8")
                    return OptimizedCandidateResult(skill=skill, revision=revision, candidate_dir=out_cand_dir, strategy_name="good")

            def good_check(p, s, rev, _attempts):
                dp = runs_dir / f"diagnosis-{rev}.json"
                dp.write_text(
                    json.dumps({"split": "dev", "ability": {"overall_pass_rate": 1.0}, "tokens": {"cand_avg_physical_tokens": 700.0}, "routing_hint": "ready_to_verify"}),
                    encoding="utf-8",
                )
                return dp

            out2 = run_rsi_iterate(
                pack,
                "iter-skill",
                IterateConfig(max_rounds=3, resume_run_id=out1.run_id),
                check_fn=good_check,
                rewrite_strategy=GoodRewriter(),
            )
            self.assertEqual(out2.run_id, out1.run_id)
            self.assertEqual(out2.status, "converged")
            self.assertEqual(out2.rounds_executed, 2)
            self.assertEqual(out2.best_revision, "v1-rc2")

            # Verify CLI ledger command prints entries
            env = {**os.environ, "PYTHONPATH": str(SRC_DIR)}
            r_led = subprocess.run(
                [sys.executable, "-m", "skill_rsi", "ledger", "--workspace", str(pack.pack_dir), "--skill", "iter-skill", "--run-id", out1.run_id],
                cwd=str(root),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_led.returncode, 0, r_led.stdout + r_led.stderr)
            self.assertIn(out1.run_id, r_led.stdout)

    def test_export_review_pack_generates_offline_report_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            orig = root / "orig"
            rel = root / "rel"
            orig.mkdir()
            rel.mkdir()
            (orig / "SKILL.md").write_text("---\nname: h\n---\n# H\nOLD\n", encoding="utf-8")
            (rel / "SKILL.md").write_text("---\nname: h\n---\n# H\n", encoding="utf-8")

            def _write_sum(p: Path, tok: int):
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(
                    json.dumps({
                        "job_dir": str(p.parent),
                        "total_trials": 3,
                        "total_passed": 3,
                        "overall_pass_rate": 1.0,
                        "avg_physical_tokens": float(tok),
                        "total_physical_tokens": tok * 3,
                        "missing_token_trials": 0,
                        "contracts": {"workspace_ready": {"passed": 3, "total": 3, "rate": 1.0}},
                        "tasks": {"t1": {"attempts": 3, "passed": 3, "avg_physical_tokens": float(tok), "trials": [{"passed": True, "tokens_ok": True, "physical_total_tokens": tok}] * 3}},
                    }),
                    encoding="utf-8",
                )

            ex_b = root / "runs" / "ex_b" / "summary.json"
            ex_c = root / "runs" / "ex_c" / "summary.json"
            tr_b = root / "runs" / "tr_b" / "summary.json"
            tr_c = root / "runs" / "tr_c" / "summary.json"
            _write_sum(ex_b, 1000)
            _write_sum(ex_c, 700)
            _write_sum(tr_b, 200)
            _write_sum(tr_c, 180)
            gate = evaluate_six_rule_gate(json.loads(ex_c.read_text()), json.loads(ex_b.read_text()), 20, 30)
            gate_p = root / "runs" / "gate.json"
            gate_p.write_text(json.dumps({"gate": gate}), encoding="utf-8")

            out_dir = export_review_pack(
                skill="h",
                version="v1",
                original_dir=orig,
                release_dir=rel,
                holdout_exec_orig=ex_b,
                holdout_exec_rel=ex_c,
                holdout_trig_orig=tr_b,
                holdout_trig_rel=tr_c,
                gate_json=gate_p,
                change_summary="精简冗余",
                out_dir=root / "export",
            )
            html_p = out_dir / "REPORT.html"
            self.assertTrue(html_p.is_file())
            html_txt = html_p.read_text(encoding="utf-8")
            self.assertIn("skill-rsi 验收审阅报告", html_txt)
            self.assertNotIn("https://", html_txt)
            self.assertNotIn("http://", html_txt)


if __name__ == "__main__":
    unittest.main()
