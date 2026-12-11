from types import SimpleNamespace

import pytest

from skill_rsi.core.errors import ExecutionEnvironmentError
from skill_rsi.core.io import read_record
from skill_rsi.workflow.checkpoints import run_task


def test_second_matching_failure_produces_safe_recovery_hint(tmp_path, capsys):
    layout = SimpleNamespace(checkpoints_dir=tmp_path)

    def timeout():
        raise ExecutionEnvironmentError("request timed out; secret-do-not-store")

    for expected_hint in (False, True):
        with pytest.raises(ExecutionEnvironmentError):
            run_task(layout, "scope", "verify", {"input": 1}, timeout, report_progress=False)
        assert ("[RECOVERY]" in capsys.readouterr().err) == expected_hint
    receipt = read_record(next((tmp_path / "tasks").glob("*.json")), "workflow-task")
    assert receipt["environment_blocker"] == "timeout"
    assert receipt["recovery_hint"]
    assert "secret-do-not-store" not in repr(receipt)
    assert run_task(layout, "scope", "verify", {"input": 1}, lambda: "complete", report_progress=False) == "complete"


def test_changed_inputs_or_failure_kind_breaks_the_streak(tmp_path, capsys):
    layout = SimpleNamespace(checkpoints_dir=tmp_path)
    for inputs, reason in ((1, "timeout"), (2, "timeout"), (2, "HTTP 429"), (2, "timeout")):
        def fail(reason=reason):
            raise ExecutionEnvironmentError(reason)

        with pytest.raises(ExecutionEnvironmentError):
            run_task(layout, "scope", "verify", inputs, fail, report_progress=False)
    assert "[RECOVERY]" not in capsys.readouterr().err
