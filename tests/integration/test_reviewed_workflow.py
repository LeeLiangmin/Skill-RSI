"""Offline acceptance for L5 → L3 → L2/L1 dataset review."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from skill_rsi.cli.app import main
from skill_rsi.core import io as fio
from skill_rsi.core.errors import ExecutionEnvironmentError
from skill_rsi.core.evidence import compute_dir_tree_sha256
from skill_rsi.core.layout import job_name, skill_layout
from skill_rsi.evaluation import dataset_assessment
from skill_rsi.runtime.config import load_pack_config
from skill_rsi.strategies.diagnosis_rewriter import DiagnosisGuidedRewriter
from skill_rsi.strategies.draft_generator import DraftTaskGenerator
from skill_rsi.workflow import dataset_review, dev_flow, orchestrator, rsi_controller
from skill_rsi.workflow.checkpoints import progress, review_dir
from skill_rsi.workflow.ledger import load_ledger
from skill_rsi.workflow.state import load_skill_state, verify_holdout_lock
from tests._workspace import LOCKED_SKILL, LOCKED_SKILL_MD, init_test_workspace


def _task(task_id, revised=False):
    instruction = "先给方案并等待明确确认。" if revised else f"处理任务 {task_id}。"
    assertion = "副作用已修正" if revised else "原始判据"
    calibration = {
        "equivalent_calibration_required": True,
        "equivalent_samples": [{"case": "alternate-layout", "apply_sh": "printf '已拟定方案，等确认后执行。\\n'"}],
    } if task_id == "dev-exec-04" else {}
    return {
        **calibration,
        "id": task_id,
        "instruction": instruction,
        "task_family": task_id,
        "workspace_files": {"README.md": f"仅属于 {task_id} 的工作区"},
        "test_py_body": f"# {assertion}\nwrite_harbor_rewards({{\"overall\": 0.0}})",
        "solve_sh": "true",
        "flawed_samples": [{"case": "early-write", "expect": {"expected_fail_contracts": ["side_effect"]},
                            "apply_sh": "true"}],
    }


@pytest.fixture
def workflow(tmp_path, monkeypatch):
    host = tmp_path / "host.toml"
    fio.write_text(host, 'schema_version = 2\n[executor]\nbackend = "local"\n')
    monkeypatch.setenv("SKILL_RSI_CONFIG", str(host))
    monkeypatch.setenv("OPENAI_API_KEY", "offline-fixture")
    up = tmp_path / "upstream" / LOCKED_SKILL
    fio.write_text(up / "SKILL.md", LOCKED_SKILL_MD)
    ws = init_test_workspace(name="review-ws", upstream_roots=[str(up.parent)], out_dir=tmp_path / "review-ws")
    pack = load_pack_config(str(ws))
    layout = skill_layout(pack, LOCKED_SKILL)
    calls = {"draft": 0, "revise": 0, "probes": []}

    def model(_base, _key, _model, _system, prompt):
        if prompt.startswith("修订"):
            calls["revise"] += 1
            assert "不允许提前写入" in prompt
            assert "holdout-archive" not in prompt
            return _task("dev-exec-04", revised=True)
        calls["draft"] += 1
        return {
            "clauses_md": "# 可验证行为\n\n- 等待用户确认。覆盖 dev-exec-04。",
            "dev_trigger": [
                {"id": "d1", "expected_skill": LOCKED_SKILL, "prompt": "先列处理步骤给我确认"},
                {"id": "d2", "expected_skill": "none", "prompt": "帮我计算账单合计"},
            ],
            "holdout_trigger": [
                {"id": "h1", "expected_skill": LOCKED_SKILL, "prompt": "这批记录先做准备计划"},
                {"id": "h2", "expected_skill": "none", "prompt": "给我写一封邀请信"},
            ],
            "dev_execution": [_task("dev-exec-04"), _task("dev-read")],
            "holdout_execution": [_task("holdout-archive")],
        }

    def probes(_pack, _skill, dataset, _output, selected, _job):
        calls["probes"].append(tuple(selected))
        rows = []
        for key in selected:
            split, task = key.split("/")
            task_dir = dataset / split / "execution" / task
            script = fio.read_text(task_dir / "tests" / "test.sh")
            failed = task == "dev-exec-04" and "副作用已修正" not in script
            sample = task_dir / "tests" / "equivalent_samples" / "alternate-layout" / "apply.sh"
            calibration = {}
            if task == "dev-exec-04":
                assert "equivalent_calibration_required = true" in fio.read_text(task_dir / "task.toml")
                assert "等确认后执行" in fio.read_text(sample)
                calibration = {
                    "equivalent_calibration_required": True,
                    "equivalent_samples": [{"case": "alternate-layout", "present": True, "apply_exit_code": 0,
                                            "reward": {"overall": int(not failed)}}],
                }
            rows.append({
                **calibration,
                "split": split, "task": task, "noop": {"reward": {"overall": 0}},
                "oracle": {"present": True, "solve_exit_code": 0, "reward": {"overall": 1}},
                "flawed_samples": [{"case": "early-write", "expect": {"expected_fail_contracts": ["side_effect"]},
                                    "reward": {"overall": int(failed), "side_effect": int(failed)}}],
            })
        return rows

    def cli(*args):
        return main([*args, "--workspace", str(ws), "--skill", LOCKED_SKILL])

    monkeypatch.setattr(dataset_review, "DraftTaskGenerator", lambda **kw: DraftTaskGenerator(llm_fn=model, **kw))
    monkeypatch.setattr(dataset_assessment, "evaluation_environment", lambda _p: "sha256:offline")
    monkeypatch.setattr(dataset_review, "evaluation_environment", lambda _p: "sha256:offline")
    monkeypatch.setattr(dataset_assessment, "capture_probes", probes)
    return cli, layout, calls


def test_prepare_revise_recheck_review_and_lock(workflow, monkeypatch, capsys):
    cli, layout, calls = workflow
    assert cli("prepare") == 1
    first = progress(layout)["review"]
    assert progress(layout)["phase"] == "awaiting_dataset_review"
    original = review_dir(layout, first) / "dataset"
    rejected_review = fio.read_json(review_dir(layout, first) / "review.json")
    assert any("等价合理解[alternate-layout]" in error for error in rejected_review["errors"])
    untouched = compute_dir_tree_sha256(original / "dev" / "execution" / "dev-read")
    assert calls["probes"] == [("dev/dev-exec-04", "dev/dev-read", "holdout/holdout-archive")]
    assert cli("dataset", "lock", "--review", first) == 3
    assert cli("dataset", "lock") == 3

    real_probes = dataset_assessment.capture_probes

    def unavailable(*_args):
        raise ExecutionEnvironmentError("模拟容器中断")

    monkeypatch.setattr(dataset_assessment, "capture_probes", unavailable)
    assert cli("prepare", "--revise", "dev/execution/dev-exec-04", "--note", "不允许提前写入") == 4
    assert progress(layout)["phase"] == "awaiting_dataset_review"
    assert not load_skill_state(layout.pack, layout.skill)["dataset_lock"]
    monkeypatch.setattr(dataset_assessment, "capture_probes", real_probes)
    assert cli("prepare") == 0
    second = progress(layout)["review"]
    assert first != second and calls["draft"] == 1 and calls["revise"] == 1
    assert calls["probes"][-1] == ("dev/dev-exec-04",)
    revised = review_dir(layout, second) / "dataset"
    review_text = fio.read_text(review_dir(layout, second) / "DATASET_REVIEW.md")
    for evidence in ("空跑总分", "合理解 通过", "等价合理解 `alternate-layout` 通过", "错误解 `early-write` 通过"):
        assert evidence in review_text
    assert compute_dir_tree_sha256(revised / "dev" / "execution" / "dev-read") == untouched
    assert compute_dir_tree_sha256(revised / "holdout") == compute_dir_tree_sha256(original / "holdout")
    assert fio.read_text(revised / "dev/execution/dev-exec-04/instruction.md").startswith("先给方案")
    assert cli("dataset", "lock", "--review", first) == 3

    capsys.readouterr()
    assert cli("status", "--json") == 0
    status = json.loads(capsys.readouterr().out)["skills"][0]["workflow"]
    assert status["phase"] == "awaiting_dataset_review"
    assert second in status["next_command"]
    assert cli("dataset", "lock", "--review", second) == 0
    assert cli("dataset", "lock", "--review", second) == 0
    state = load_skill_state(layout.pack, layout.skill)
    assert state["dataset_lock"]["review_id"] == second
    assert state["dataset_lock"]["dataset_sha256"] == compute_dir_tree_sha256(layout.dataset_dir)
    assert state["stage"] == "dataset_locked"
    assert sum(row["to"] == "dataset_locked" for row in state["stage_history"]) == 1
    assert len(calls["probes"]) == 2
    assert verify_holdout_lock(layout.pack, layout.skill)[0]
    assert "dev iterate" in dataset_review.workflow_status(layout)["next_command"]
    fio.write_text(layout.dataset_dir / "clauses.md", "修改已锁版判据")
    assert not verify_holdout_lock(layout.pack, layout.skill)[0]


def test_prepare_rejects_evidence_missing_declared_calibration(workflow, monkeypatch):
    cli, layout, _ = workflow
    capture = dataset_assessment.capture_probes

    def incomplete(*args):
        rows = capture(*args)
        for row in rows:
            if row["task"] == "dev-exec-04":
                row.pop("equivalent_calibration_required")
                row["equivalent_samples"][0]["reward"] = {"overall": 1.0}
                row["flawed_samples"][0]["reward"] = {"overall": 0.0, "side_effect": 0.0}
        return rows

    monkeypatch.setattr(dataset_assessment, "capture_probes", incomplete)
    assert cli("prepare") == 1
    review_id = progress(layout)["review"]
    review = fio.read_json(review_dir(layout, review_id) / "review.json")
    assert review["errors"] == ["dev/dev-exec-04 等价合理解样本与探针证据不一致。"]
    assert cli("dataset", "lock", "--review", review_id) == 3


def test_changed_review_snapshot_cannot_be_locked(workflow):
    cli, layout, _ = workflow
    assert cli("prepare") == 1
    assert cli("prepare", "--revise", "dev/execution/dev-exec-04", "--note", "不允许提前写入") == 0
    review = progress(layout)["review"]
    manifest = review_dir(layout, review) / "dataset" / "manifest.json"
    fio.write_json(manifest, {**fio.read_json(manifest), "min_token_reduction_pct": 1})
    assert cli("dataset", "lock", "--review", review) == 3
    assert not load_skill_state(layout.pack, layout.skill)["dataset_lock"]


def test_probe_environment_change_rechecks_all_affected_tasks(workflow, monkeypatch):
    cli, layout, calls = workflow
    assert cli("prepare") == 1
    assert cli("prepare", "--revise", "dev/execution/dev-exec-04", "--note", "不允许提前写入") == 0
    old = progress(layout)["review"]
    monkeypatch.setattr(dataset_assessment, "evaluation_environment", lambda _p: "sha256:new-image")
    monkeypatch.setattr(dataset_review, "evaluation_environment", lambda _p: "sha256:new-image")
    assert cli("dataset", "lock", "--review", old) == 3
    assert cli("prepare") == 0
    new = progress(layout)["review"]
    assert new != old
    assert calls["draft"] == 1 and calls["revise"] == 1
    assert calls["probes"][-1] == ("dev/dev-exec-04", "dev/dev-read", "holdout/holdout-archive")
    assert cli("dataset", "lock", "--review", new) == 0


def test_reviewed_dataset_iterates_until_independent_dev_verification_passes(workflow, monkeypatch, capsys):
    cli, layout, _ = workflow
    assert cli("prepare") == 1
    assert cli("prepare", "--revise", "dev/execution/dev-exec-04", "--note", "不允许提前写入") == 0
    assert cli("dataset", "lock", "--review", progress(layout)["review"]) == 0
    calls = []
    proposals = []
    read_bytes, open_path, iterdir = Path.read_bytes, Path.open, Path.iterdir

    def guard(path):
        assert "holdout" not in path.parts, f"开发阶段打开了留出集：{path}"

    def guarded_open(path, *args, **kwargs):
        guard(path)
        return open_path(path, *args, **kwargs)

    def guarded_read(path):
        guard(path)
        return read_bytes(path)

    def guarded_iterdir(path):
        guard(path)
        return iterdir(path)

    def execute(pack, skill, *, split, track, arm, revision="", attempts=1, tag="", **_kwargs):
        assert split == "dev"
        calls.append((arm, revision, track, attempts))
        path = skill_layout(pack, skill).summary_file(job_name(split, track, revision or arm, tag))
        n_tokens = 1000 if arm == "original" else 650
        passed = attempts - int(revision == "v1-rc1" and track == "execution" and attempts == 3)
        name = "dev-exec-04" if track == "execution" else "d1"
        stats = {"passed": passed, "attempts": attempts, "pass_rate": passed / attempts,
                 "trials": [{"tokens_ok": True, "physical_total_tokens": n_tokens,
                             "passed": i < passed} for i in range(attempts)]}
        fio.write_record(path, {"total_trials": attempts, "total_passed": passed, "overall_pass_rate": passed / attempts,
                                "missing_token_trials": 0, "total_physical_tokens": n_tokens * attempts,
                                "avg_physical_tokens": n_tokens, "contracts": {}, "tasks": {name: stats}}, "run-summary")
        return path

    def reflect(_base, _key, _model, _system, prompt):
        assert "holdout-archive" not in prompt
        proposals.append(prompt)
        output = LOCKED_SKILL_MD.replace("说明。" * 20, "获得确认后执行。" if len(proposals) == 2 else "等待确认。")
        return {"skill_md": output, "changes_summary": "合并重复指令"}, 120

    monkeypatch.setattr(Path, "open", guarded_open)
    monkeypatch.setattr(Path, "read_bytes", guarded_read)
    monkeypatch.setattr(Path, "iterdir", guarded_iterdir)
    monkeypatch.setattr(orchestrator, "_run_single_suite", execute)
    monkeypatch.setattr(rsi_controller, "DiagnosisGuidedRewriter", lambda **kw: DiagnosisGuidedRewriter(reflect_fn=reflect, **kw))
    monkeypatch.setattr(dev_flow, "judge_holdout_pair",
                        lambda **kw: {"total_pairs": 2, "quality_score": 100, "reproducible_regressions": []})
    assert cli("dev", "iterate", "--auto-verify") == 0
    state = load_skill_state(layout.pack, layout.skill)
    assert (state["stage"], state["revision"]) == ("dev_verified", "v1-rc2"), capsys.readouterr().out
    assert len(proposals) == 2
    assert ("original", "", "execution", 1) in calls
    assert ("candidate", "v1-rc2", "execution", 1) in calls
    assert ("candidate", "v1-rc2", "trigger", 3) in calls
    assert fio.read_json(layout.dev_gate_file("v1-rc1"))["verification_passed"] is False
    verified = fio.read_json(layout.dev_gate_file("v1-rc2"))
    assert verified["verification_passed"]
    assert verified["gate"]["token_comparison"]["delta_total_pct"] == pytest.approx(35.0)
    assert any(row["event"] == "verification_rejected" for row in load_ledger(layout.runs_dir))
    assert not layout.releases_dir.exists()
    assert dataset_review.workflow_status(layout)["phase"] == "dev_verified"
    candidate = layout.candidate_dir("v1-rc2") / "SKILL.md"
    original = fio.read_text(candidate)
    fio.write_text(candidate, original.replace("获得确认后执行。", "确认后执行。"))
    assert cli("release", "freeze", "--revision", "v1-rc2", "--version", "v1") == 3
    assert not layout.releases_dir.exists()
    fio.write_text(candidate, original)
