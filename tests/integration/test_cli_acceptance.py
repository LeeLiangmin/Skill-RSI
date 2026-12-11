"""Offline CLI acceptance from workspace onboarding through the human release gate."""

from __future__ import annotations

import json
import shlex
from pathlib import Path

import pytest

from skill_rsi.cli.app import main
from skill_rsi.core import io as fio
from skill_rsi.core.errors import ExecutionEnvironmentError
from skill_rsi.core.evidence import compute_dir_tree_sha256
from skill_rsi.core.layout import job_name, skill_layout
from skill_rsi.evaluation.gate import evaluate_six_rule_gate
from skill_rsi.strategies.diagnosis_rewriter import DiagnosisGuidedRewriter
from skill_rsi.strategies.scaffold_generator import upstream_path_var
from skill_rsi.workflow import dev_flow, orchestrator, rsi_controller
from skill_rsi.workflow.checkpoints import progress
from skill_rsi.workflow.state import load_skill_state
from tests._workspace import LOCKED_SKILL, LOCKED_SKILL_MD
from tests.integration import test_reviewed_workflow

workflow = test_reviewed_workflow.workflow


TASKS = {
    ("dev", "trigger"): ("d1", "d2"),
    ("dev", "execution"): ("dev-exec-04", "dev-read"),
    ("holdout", "trigger"): ("h1", "h2"),
    ("holdout", "execution"): ("holdout-archive",),
}


def _summary(split, track, arm, attempts, *, failed_task=None):
    tokens = 1000 if arm == "original" else 650
    tasks = {
        task: {"passed": attempts, "attempts": attempts, "pass_rate": 1.0,
               "trials": [{"tokens_ok": True, "physical_total_tokens": tokens, "passed": True}
                          for _ in range(attempts)]}
        for task in TASKS[split, track]
    }
    total = attempts * len(tasks)
    if failed_task:
        task = tasks[failed_task]
        task["passed"] -= 1
        task["pass_rate"] = task["passed"] / attempts
        task["trials"][-1]["passed"] = False
    passed = total - int(failed_task is not None)
    return {"total_trials": total, "total_passed": passed, "overall_pass_rate": passed / total,
            "missing_token_trials": 0, "total_physical_tokens": tokens * total,
            "avg_physical_tokens": tokens, "contracts": {}, "tasks": tasks}


class _HoldoutExecutor:
    remote_root = "/offline"

    def __init__(self, verdict):
        self.verdict = verdict
        self.accept_calls = 0
        self.judge_calls = 0
        self.gate = None

    def summary(self, track, arm):
        failed_task = "holdout-archive" if (track, arm, self.verdict) == ("execution", "release", "reject") else None
        return _summary("holdout", track, arm, 3, failed_task=failed_task)

    def run_bash(self, command):
        if "run_holdout_pair.sh" in command:
            self.accept_calls += 1
            argv = shlex.split(command)
            assert argv[argv.index("--attempts") + 1] == "3"
            self.gate = evaluate_six_rule_gate(
                self.summary("execution", "release"),
                self.summary("execution", "original"),
                int(argv[argv.index("--cand-chars") + 1]), int(argv[argv.index("--base-chars") + 1]),
                self.summary("trigger", "release"),
                self.summary("trigger", "original"),
            )
        else:
            assert "skill_rsi.evaluation.judge" in command
            self.judge_calls += 1
            if self.judge_calls == 1:
                raise ExecutionEnvironmentError("模拟盲审执行中断")

    def pull_file(self, remote, local):
        filename = Path(remote).name
        if filename == "summary.json":
            split, track, arm, _version = Path(remote).parent.name.split("-")
            assert split == "holdout"
            fio.write_record(local, {**self.summary(track, arm),
                                     "job_dir": str(Path(remote).parent)}, "run-summary")
        elif filename == "holdout-gate-v1.json":
            fio.write_record(local, {"gate": self.gate}, "gate")
        else:
            assert filename == "holdout-judge-v1.json"
            fio.write_record(local, {"total_pairs": 3, "quality_score": 100, "delta_vs_baseline": 50,
                                     "release_wins": 3, "position_consistent_pairs": 3,
                                     "judge_model": "offline", "reproducible_regressions": []}, "judge")

    def pull_dir(self, remote, local):
        assert remote.endswith("/artifacts")
        local.mkdir(parents=True, exist_ok=True)


@pytest.mark.parametrize("holdout_verdict", ["adopt", "reject"])
def test_cli_onboards_recovers_holdout_and_awaits_human_decision(request, monkeypatch, capsys, holdout_verdict):
    def init_via_cli(name, upstream_roots, out_dir):
        root, = upstream_roots
        assert main(["workspace", "init", "--name", name,
                     "--upstream-root", root, "--out-dir", str(out_dir)]) == 0
        monkeypatch.setenv(upstream_path_var(name, 0), root)
        return out_dir

    # Reuse the review fixture after routing its workspace creation through the CLI.
    monkeypatch.setattr(test_reviewed_workflow, "init_test_workspace", init_via_cli)
    cli, layout, _ = request.getfixturevalue("workflow")
    pack = layout.pack
    upstream_skill = pack.resolve_upstream_skill_dir(LOCKED_SKILL) / "SKILL.md"

    def status():
        capsys.readouterr()
        assert cli("status", "--json") == 0
        return json.loads(capsys.readouterr().out)["skills"][0]

    def execute(pack, skill, *, split, track, arm, revision="", attempts=1, tag="", **_kwargs):
        assert split == "dev"
        path = skill_layout(pack, skill).summary_file(job_name(split, track, revision or arm, tag))
        failed_task = "dev-exec-04" if revision == "v1-rc1" and track == "execution" and attempts == 3 else None
        fio.write_record(path, _summary(split, track, arm, attempts, failed_task=failed_task), "run-summary")
        return path

    proposals = []

    def reflect(_base, _key, _model, _system, prompt):
        assert "holdout-archive" not in prompt
        proposals.append(prompt)
        revision = "等待确认。" if len(proposals) == 1 else "获得确认后执行。"
        output = LOCKED_SKILL_MD.replace("说明。" * 20, revision)
        return {"skill_md": output, "changes_summary": "合并重复指令"}, 120

    def sync(executor, _pack, *, skill, include_holdout):
        assert executor is holdout and skill == LOCKED_SKILL and include_holdout
        assert load_skill_state(pack, LOCKED_SKILL)["stage"] in {"frozen", "holdout_done"}
        return 0

    holdout = _HoldoutExecutor(holdout_verdict)
    monkeypatch.setattr(orchestrator, "_run_single_suite", execute)
    monkeypatch.setattr(orchestrator, "make_executor", lambda _host: holdout)
    monkeypatch.setattr(orchestrator, "sync_pack_workspace", sync)
    monkeypatch.setattr(rsi_controller, "DiagnosisGuidedRewriter",
                        lambda **kw: DiagnosisGuidedRewriter(reflect_fn=reflect, **kw))
    monkeypatch.setattr(dev_flow, "judge_holdout_pair",
                        lambda **kw: {"total_pairs": 2, "quality_score": 100, "reproducible_regressions": []})

    assert status()["stage"] == "uninitialized"
    assert cli("prepare") == 1
    assert cli("prepare", "--revise", "dev/execution/dev-exec-04", "--note", "不允许提前写入") == 0
    assert status()["workflow"]["phase"] == "awaiting_dataset_review"
    assert cli("run", "--lock", "--review", "invalid-review") == 3
    assert not load_skill_state(pack, LOCKED_SKILL)["dataset_lock"]
    assert not layout.releases_dir.exists()
    review = progress(layout)["review"]
    assert cli("run", "--lock", "--review", review) == 4
    assert "模拟盲审执行中断" in capsys.readouterr().err
    assert len(proposals) == 2
    first_gate = fio.read_record(layout.dev_gate_file("v1-rc1"), "gate")
    assert first_gate["verification_passed"] is False
    verified = fio.read_record(layout.dev_gate_file("v1-rc2"), "gate")
    assert verified["verification_passed"] is True
    assert verified["candidate_sha256"] == compute_dir_tree_sha256(layout.candidate_dir("v1-rc2"))
    assert fio.read_text(layout.release_dir("v1") / "SKILL.md") == fio.read_text(
        layout.candidate_dir("v1-rc2") / "SKILL.md"
    )
    lock = load_skill_state(pack, LOCKED_SKILL)["dataset_lock"]
    assert lock["dataset_sha256"] == compute_dir_tree_sha256(layout.dataset_dir)
    assert lock["holdout_sha256"] == compute_dir_tree_sha256(layout.dataset_dir / "holdout")
    report = layout.export_dir("v1") / "REPORT.html"
    assert not report.exists()
    assert status()["stage"] in {"frozen", "holdout_done"}
    assert (holdout.accept_calls, holdout.judge_calls) == (1, 1)

    assert cli("run") == 0
    assert (holdout.accept_calls, holdout.judge_calls) == (1, 2)
    html = fio.read_text(report)
    assert all(text in html for text in (LOCKED_SKILL, "产物质量分", "holdout-archive", "35.0"))
    report_md = fio.read_text(report.with_suffix(".md"))
    for track in ("execution", "trigger"):
        for arm in ("original", "release"):
            assert job_name("holdout", track, arm, "v1") in report_md
    gate = fio.read_record(layout.holdout_gate_file("v1"), "gate")["gate"]
    assert gate["verdict_code"] == holdout_verdict
    if holdout_verdict == "reject":
        assert any("holdout-archive" in reason for reason in gate["reasons_reject"])
    before_decision = status()
    assert before_decision["stage"] == "accepted"
    assert "release decide" in before_decision["next_cmd"]
    assert not load_skill_state(pack, LOCKED_SKILL).get("decisions")
    assert not layout.delivery_dir("v1").exists()

    assert cli("decide", "--reject", "--note", "人工选择继续审阅") == 0
    assert status()["stage"] == "rejected"
    assert load_skill_state(pack, LOCKED_SKILL)["decisions"][-1]["verdict"] == "reject"
    assert fio.read_text(upstream_skill) == LOCKED_SKILL_MD
    assert not layout.delivery_dir("v1").exists()
