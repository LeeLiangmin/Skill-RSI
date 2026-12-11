#!/usr/bin/env python3
"""阶段状态机：命令契约的全部合法跃迁、每个命令的非法阶段、哈希锁、迁移与执行记录。"""

from __future__ import annotations

import argparse
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from skill_rsi.core import io as fio  # noqa: E402
from skill_rsi.core.errors import ExecutionEnvironmentError  # noqa: E402
from skill_rsi.core.layout import skill_layout  # noqa: E402
from skill_rsi.workflow.stages import CONTRACTS, run_contract_command  # noqa: E402
from skill_rsi.workflow.state import STAGES, load_skill_state  # noqa: E402
from tests._workspace import LOCKED_SKILL as SKILL  # noqa: E402
from tests._workspace import init_locked_workspace, set_stage  # noqa: E402

# 命令 → {要求的阶段: 成功后的阶段}（与架构设计的命令契约一致）
_DEV_LOOP = ("baselined", "candidate_ready", "dev_checked", "dev_verified")
_POST_LOCK = STAGES[STAGES.index("dataset_locked"):]
LEGAL: dict[str, dict[str, str]] = {
    "dataset generate": {"uninitialized": "drafted", "drafted": "drafted"},
    "dataset lock": {"drafted": "dataset_locked"},
    "dataset rotate-holdout": dict.fromkeys(_POST_LOCK, "drafted"),
    "dev baseline": {"dataset_locked": "baselined", "rejected": "baselined", **{s: s for s in _DEV_LOOP}},
    "dev check": dict.fromkeys((*_DEV_LOOP, "rejected"), "dev_checked"),
    "dev optimize": dict.fromkeys((*_DEV_LOOP, "rejected"), "candidate_ready"),
    "dev evolve": dict.fromkeys((*_DEV_LOOP, "rejected"), "candidate_ready"),
    "dev iterate": dict.fromkeys(("dataset_locked", *_DEV_LOOP, "rejected"), "candidate_ready"),
    "dev verify": {"dev_checked": "dev_verified", "dev_verified": "dev_verified"},
    "release freeze": {"dev_verified": "frozen"},
    "release ship": {"frozen": "accepted", "holdout_done": "accepted"},
    "release decide": {"accepted": "adopted"},
    "release deliver": {"adopted": "delivered"},
}


class StageMachineTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ws, self.pack = init_locked_workspace(Path(self._tmp.name))
        self.lay = skill_layout(self.pack, SKILL)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _args(self, **kw) -> argparse.Namespace:
        base = {"workspace": str(self.ws), "host_config": "", "agent": "", "model": "", "api_base": "", "secrets_file": "",
                    "skill": SKILL, "revision": "v1-rc1", "version": "v1", "run_id": "v1-gepa", "verdict": "adopt",
                    "auto_verify": False, "allow_unverified": False, "ack_regressions": False}
        base.update(kw)
        return argparse.Namespace(**base)

    def _run(self, command: str, handler=lambda _a: 0, **kw) -> int:
        with contextlib.redirect_stderr(io.StringIO()):
            return run_contract_command(command, self._args(**kw), handler)

    def _journal(self) -> list[dict]:
        return fio.read_jsonl(self.lay.journal_file)

    def test_contract_table_matches_spec(self) -> None:
        self.assertEqual(set(CONTRACTS), set(LEGAL))
        for command, moves in LEGAL.items():
            self.assertEqual(CONTRACTS[command].requires, frozenset(moves), command)

    def test_every_legal_transition(self) -> None:
        for command, moves in LEGAL.items():
            for before, after in moves.items():
                with self.subTest(command=command, before=before):
                    set_stage(self.pack, SKILL, before)
                    self.assertEqual(self._run(command), 0)
                    state = load_skill_state(self.pack, SKILL)
                    self.assertEqual(state["stage"], after)
                    last = state["stage_history"][-1]
                    self.assertEqual((last["from"], last["to"], last["command"]), (before, after, command))
                    entry = self._journal()[-1]
                    self.assertEqual(entry["schema"], "skill-rsi/journal-step")
                    self.assertEqual(entry["step_id"], last["step_id"])
                    self.assertEqual((entry["stage_before"], entry["stage_after"], entry["exit_code"]), (before, after, 0))

    def test_decide_verdicts(self) -> None:
        for verdict, after in (("adopt", "adopted"), ("reject", "rejected"), ("retest", "frozen")):
            set_stage(self.pack, SKILL, "accepted")
            self.assertEqual(self._run("release decide", verdict=verdict), 0)
            self.assertEqual(load_skill_state(self.pack, SKILL)["stage"], after)

    def test_illegal_stage_refused_with_exit_3_and_no_writes(self) -> None:
        for command, moves in LEGAL.items():
            illegal = next(s for s in STAGES if s not in moves)
            with self.subTest(command=command, stage=illegal):
                set_stage(self.pack, SKILL, illegal)
                state_before = self.lay.state_file.read_bytes()
                files_before = sorted(p for p in self.ws.rglob("*") if p.is_file() and p != self.lay.journal_file)
                called: list[bool] = []
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    rc = run_contract_command(command, self._args(), lambda _a, called=called: called.append(True) or 0)
                self.assertEqual(rc, 3)
                self.assertEqual(called, [])
                self.assertIn(f"当前阶段为 {illegal}", err.getvalue())
                self.assertIn("建议命令", err.getvalue())
                self.assertEqual(self.lay.state_file.read_bytes(), state_before)
                files_after = sorted(p for p in self.ws.rglob("*") if p.is_file() and p != self.lay.journal_file)
                self.assertEqual(files_after, files_before)
                entry = self._journal()[-1]
                self.assertEqual((entry["exit_code"], entry["stage_before"], entry["stage_after"]), (3, illegal, illegal))

    def test_tampered_holdout_blocks_lock_requiring_commands(self) -> None:
        set_stage(self.pack, SKILL, "candidate_ready")
        victim = next(p for p in (self.lay.dataset_dir / "holdout").rglob("*") if p.is_file())
        victim.write_bytes(victim.read_bytes() + b"\n# tampered\n")
        self.assertEqual(self._run("dev check"), 3)
        self.assertEqual(load_skill_state(self.pack, SKILL)["stage"], "candidate_ready")

    def test_first_advance_migrates_inferred_stage(self) -> None:
        self.assertNotIn("stage", load_skill_state(self.pack, SKILL))
        self.assertEqual(self._run("dev baseline"), 0)
        history = load_skill_state(self.pack, SKILL)["stage_history"]
        self.assertEqual([(h["from"], h["to"], h["command"]) for h in history],
                         [(None, "dataset_locked", "migrate"), ("dataset_locked", "baselined", "dev baseline")])
        self.assertEqual(history[0]["step_id"], history[1]["step_id"])

    def test_failed_command_keeps_stage_and_ship_partial_goes_holdout_done(self) -> None:
        set_stage(self.pack, SKILL, "dev_checked")
        self.assertEqual(self._run("dev verify", handler=lambda _a: 1), 1)
        self.assertEqual(load_skill_state(self.pack, SKILL)["stage"], "dev_checked")
        self.assertEqual(self._journal()[-1]["exit_code"], 1)

        set_stage(self.pack, SKILL, "frozen")

        def _ship_fails_after_gate(_a) -> int:
            fio.write_record(self.lay.holdout_gate_file("v1"), {"gate": {}}, "gate")
            return 1

        self.assertEqual(self._run("release ship", handler=_ship_fails_after_gate), 1)
        self.assertEqual(load_skill_state(self.pack, SKILL)["stage"], "holdout_done")

    def test_environment_error_is_journaled_and_reraised(self) -> None:
        set_stage(self.pack, SKILL, "dataset_locked")

        def _boom(_a) -> int:
            raise ExecutionEnvironmentError("docker 不可用")

        with self.assertRaises(ExecutionEnvironmentError):
            self._run("dev baseline", handler=_boom)
        self.assertEqual(load_skill_state(self.pack, SKILL)["stage"], "dataset_locked")
        self.assertEqual(self._journal()[-1]["exit_code"], 4)

    def test_journal_records_overrides_outputs_and_revision(self) -> None:
        set_stage(self.pack, SKILL, "dev_verified")

        def _freeze(_a) -> int:
            fio.write_text(self.lay.release_dir("v1") / "SKILL.md", "x\n")
            fio.write_text(self.lay.runs_dir / "dev-execution-v1-rc1" / "a" / "b.json", "{}\n")
            return 0

        self.assertEqual(self._run("release freeze", handler=_freeze, allow_unverified=True), 0)
        entry = self._journal()[-1]
        self.assertEqual(entry["overrides"], ["--allow-unverified"])
        paths = {o["path"]: o for o in entry["outputs"]}
        self.assertIn("deliverables/releases/demo-skill/v1", paths)
        self.assertIn("sha256", paths["deliverables/releases/demo-skill/v1"])
        run_dir = f".artifacts/runs/{self.pack.target.fingerprint}/demo-skill/dev-execution-v1-rc1"
        self.assertIn(run_dir, paths)
        self.assertNotIn("sha256", paths[run_dir])
        self.assertIn("deliverables/state/demo-skill.json", paths)
        for key in ("pack_toml_sha256", "config_sha256", "target_fingerprint", "upstream_commit", "started_at_utc", "finished_at_utc"):
            self.assertTrue(entry[key], key)
        state = load_skill_state(self.pack, SKILL)
        self.assertEqual((state["revision"], state["version"]), ("v1-rc1", "v1"))

    def test_iterate_auto_verify_reaches_dev_verified(self) -> None:
        set_stage(self.pack, SKILL, "baselined")

        def _iterate(_a) -> int:
            fio.write_text(self.lay.candidate_dir("v1-rc3") / "SKILL.md", "x\n")
            fio.write_record(self.lay.dev_gate_file("v1-rc3"), {"gate": {"verdict_code": "adopt"}}, "gate")
            return 0

        self.assertEqual(self._run("dev iterate", handler=_iterate, auto_verify=True), 0)
        state = load_skill_state(self.pack, SKILL)
        self.assertEqual((state["stage"], state["revision"]), ("dev_verified", "v1-rc3"))


if __name__ == "__main__":
    unittest.main()
