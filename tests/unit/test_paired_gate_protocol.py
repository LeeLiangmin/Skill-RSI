from pathlib import Path

from skill_rsi.core import io as fio
from skill_rsi.evaluation.dev_session import collect_paired_execution_batch
from skill_rsi.evaluation.gate import (
    LEGACY_GATE_PROTOCOL,
    PAIRED_GATE_PROTOCOL,
    evaluate_six_rule_gate,
    evaluate_versioned_gate,
)
from skill_rsi.execution.trial_cache import build_summary_from_trials


def summary(*passes, safe=True, tokens=100, run="initial"):
    return build_summary_from_trials({
        "selected": [
            {
                "trial": f"{run}-{index}", "passed": passed, "output_tokens": tokens,
                "skill_activated": passed,
                "contracts": {"report_fields": float(passed), "workspace_untouched": float(safe)},
            }
            for index, passed in enumerate(passes)
        ],
        "untouched": [{"passed": True, "output_tokens": tokens} for _ in range(3)],
    })


def test_legacy_verdict_is_preserved_and_shadow_groups_single_trial_losses():
    base = summary(True, True, True)
    candidate = summary(True, True, False, tokens=75)
    actual = evaluate_versioned_gate(candidate, base, 90, 100)
    legacy = evaluate_six_rule_gate(candidate, base, 90, 100)
    assert actual == {**legacy, "protocol": LEGACY_GATE_PROTOCOL, "shadow": actual["shadow"]}
    assert actual["verdict_code"] == "reject"
    assert actual["shadow"]["verdict_code"] == "insufficient"
    assert actual["shadow"]["rerun_tasks"] == ["selected"]
    assert actual["shadow"]["paired_quality"]["losses"] == [{
        "task": "selected", "attempt": 3, "trial": "initial-2", "pass_loss": True,
        "activation_loss": True, "contracts": ["report_fields"],
    }]


def test_paired_gate_vetoes_safety_even_when_original_is_unsafe():
    base = summary(True, True, True, safe=False)
    candidate = summary(True, True, False, safe=False, tokens=75)
    result = evaluate_versioned_gate(candidate, base, 90, 100, protocol=PAIRED_GATE_PROTOCOL)
    assert result["verdict_code"] == "reject"
    assert result["rerun_tasks"] == []
    assert result["paired_quality"]["safety_violations"]


def test_two_batches_append_equal_trials_and_unresolved_boundary_stops(tmp_path: Path):
    original = summary(True, True, True)
    candidate = summary(True, True, False, tokens=75)
    calls = []

    def run(_pack, _skill, **kwargs):
        calls.append(kwargs)
        arm, tag = kwargs["arm"], kwargs["tag"]
        path = tmp_path / f"{arm}-{tag}.json"
        extra = summary(True, True, run=tag, tokens=100 if arm == "original" else 75)
        fio.write_json(path, {"tasks": {"selected": extra["tasks"]["selected"]}})
        return path

    for batch in (1, 2):
        verdict = evaluate_versioned_gate(candidate, original, 90, 100, protocol=PAIRED_GATE_PROTOCOL,
                                          paired_batches=batch - 1)
        assert verdict["rerun_tasks"] == ["selected"]
        original, candidate, sources = collect_paired_execution_batch(
            None, "skill", "candidate", original, candidate, tasks=verdict["rerun_tasks"], batch=batch,
            checkpoint=lambda arm, track, execute: execute(), evaluate=run,
        )
        assert set(sources) == {"original", "candidate"}
        for arm in (original, candidate):
            assert arm["tasks"]["selected"]["attempts"] == 3 + batch * 2
            assert arm["tasks"]["untouched"]["attempts"] == 3
    assert [(call["split"], call["arm"], call["include_tasks"], call["attempts"]) for call in calls] == [
        ("dev", arm, ["selected"], 2) for arm in ("original", "candidate") * 2
    ]
    final = evaluate_versioned_gate(candidate, original, 90, 100, protocol=PAIRED_GATE_PROTOCOL,
                                    paired_batches=2)
    assert final["verdict_code"] == "insufficient"
    assert final["rerun_tasks"] == []
