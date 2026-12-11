from argparse import Namespace
from pathlib import Path

import pytest

from skill_rsi.core import io as fio
from skill_rsi.core.evidence import compute_dir_tree_sha256
from skill_rsi.core.layout import job_name, skill_layout
from skill_rsi.evaluation.gate import PAIRED_GATE_PROTOCOL
from skill_rsi.execution.trial_cache import build_summary_from_trials
from skill_rsi.workflow.dev_flow import cmd_dev
from skill_rsi.workflow.state import lock_skill_dataset
from tests._workspace import LOCKED_SKILL, LOCKED_SKILL_MD, init_locked_workspace


@pytest.mark.parametrize(
    ("case", "verdict", "batches"),
    [("safety", "reject", 0), ("persistent", "insufficient", 2), ("aggregate_recovered", "insufficient", 2)],
)
def test_paired_verify_orchestration(tmp_path: Path, case: str, verdict: str, batches: int):
    _, pack = init_locked_workspace(tmp_path)
    layout = skill_layout(pack, LOCKED_SKILL)
    manifest_path = layout.dataset_dir / "manifest.json"
    manifest = fio.read_json(manifest_path)
    manifest.update(gate_protocol=PAIRED_GATE_PROTOCOL, key_review_tasks=[])
    fio.write_json(manifest_path, manifest)
    lock_skill_dataset(
        pack,
        LOCKED_SKILL,
        smoke_passed=True,
        review_id="synthetic-review",
        dataset_sha256=compute_dir_tree_sha256(layout.dataset_dir),
        probe_sha256="synthetic-probe",
        gate_protocol=PAIRED_GATE_PROTOCOL,
    )
    revision = "v1-rc1"
    cand = layout.candidate_dir(revision)
    fio.write_text(cand / "SKILL.md", LOCKED_SKILL_MD.replace("说明。" * 20, "说明。"))
    calls = []

    def execute(_pack, _skill, *, split, track, arm, attempts, tag, revision="", include_tasks=None, **kwargs):
        assert split == "dev"
        calls.append((track, arm, attempts, include_tasks))
        tasks = include_tasks or (["jitter", "stable"] if track == "execution" else ["trigger"])
        selected = {}
        for task in tasks:
            trials = []
            for index in range(attempts):
                initial_loss = task == "jitter" and arm == "candidate" and attempts == 3 and index == 2
                offset = (
                    task == "jitter"
                    and arm == "original"
                    and case == "aggregate_recovered"
                    and tag.startswith("paired-1-")
                    and index == 0
                )
                unsafe = initial_loss and case == "safety"
                passed = not (initial_loss or offset)
                trials.append(
                    {
                        "trial": f"{tag}-{index}",
                        "passed": passed,
                        "output_tokens": 100 if arm == "original" else 70,
                        "contracts": {"workspace_untouched": float(not unsafe)},
                    }
                )
            selected[task] = trials
        path = layout.summary_file(job_name(split, track, revision or arm, tag))
        fio.write_json(path, build_summary_from_trials(selected))
        return path

    args = Namespace(skill=LOCKED_SKILL, dev_action="verify", revision=revision, attempts=3, rerun_original=True)
    assert cmd_dev(args, run_suite_fn=execute, pack_config=pack) == int(verdict != "adopt")
    gate = fio.read_json(layout.dev_gate_file(revision))
    assert gate["gate"]["protocol"] == PAIRED_GATE_PROTOCOL
    assert gate["gate"]["verdict_code"] == verdict
    assert gate["verification_passed"] == (verdict == "adopt")
    assert len(gate["paired_batches"]) == batches
    assert calls == [
        (track, arm, 3, None) for arm in ("original", "candidate") for track in ("execution", "trigger")
    ] + [("execution", arm, 2, ["jitter"]) for _ in range(batches) for arm in ("original", "candidate")]
