from __future__ import annotations

import json
import shlex
from types import SimpleNamespace

import pytest

from skill_rsi.core import io as fio
from skill_rsi.core.errors import ExecutionEnvironmentError
from skill_rsi.core.layout import skill_layout
from skill_rsi.runtime.config import load_pack_config
from skill_rsi.workflow import release_flow
from tests._workspace import LOCKED_SKILL, LOCKED_SKILL_MD, init_test_workspace


@pytest.mark.parametrize("judge_enabled", [False, True])
def test_ship_resumes_failed_suite_judge_and_export(tmp_path, monkeypatch, judge_enabled):
    host = tmp_path / 'host.toml'
    fio.write_text(host, 'schema_version = 2\n[executor]\nbackend = "local"\n')
    monkeypatch.setenv('SKILL_RSI_CONFIG', str(host))
    up = tmp_path / 'upstream' / LOCKED_SKILL
    fio.write_text(up / 'SKILL.md', LOCKED_SKILL_MD)
    ws = init_test_workspace(name='release-ws', upstream_roots=[str(up.parent)], out_dir=tmp_path / 'ws')
    pack = load_pack_config(str(ws))
    layout = skill_layout(pack, LOCKED_SKILL)
    fio.write_text(layout.releases_dir / 'v1' / 'SKILL.md', LOCKED_SKILL_MD)
    monkeypatch.setattr(release_flow, 'load_pack_from_args', lambda _: pack)
    monkeypatch.setattr(release_flow, 'build_objective', lambda _: SimpleNamespace(check_static=lambda **kw: []))
    lock_valid = True
    monkeypatch.setattr(release_flow, 'verify_holdout_lock', lambda *_: (lock_valid, 'bad lock'))
    args = SimpleNamespace(skill=LOCKED_SKILL, version='v1', attempts=3, exec_concurrent=4, trig_concurrent=8,
                           skip_trigger_original=False, skip_exec_original=False, judge=judge_enabled,
                           judge_model='', max_attempts=3, change_summary='')
    steps = []
    exports = []
    gate_runs = []
    judge_runs = []
    fio.write_json(layout.holdout_judge_file('v1'), {'stale': True})

    class Executor:
        remote_root = '/fake'

        def run_bash(self, command):
            argv = shlex.split(command)
            step = argv[argv.index('--step') + 1]
            steps.append(step)
            if step == 'execution-release' and steps.count(step) == 1:
                raise ExecutionEnvironmentError('suite interrupted')

        def pull_file(self, remote, local):
            fio.write_json(local, {'source': remote})

        def pull_dir(self, remote, local):
            fio.write_text(local / 'artifact.md', remote)
            return True

    def gate(argv):
        gate_runs.append(argv)
        fio.write_json(layout.holdout_gate_file('v1'), {'gate': {}})
        return 0

    def judge(*args, **kwargs):
        judge_runs.append(True)
        if len(judge_runs) == 1:
            raise TimeoutError('judge interrupted')
        fio.write_json(layout.holdout_judge_file('v1'), {'fresh': True})
        return 0

    def export(**kwargs):
        exports.append(kwargs)
        if judge_enabled:
            assert fio.read_json(kwargs['judge_json']) == {'fresh': True}
        else:
            assert kwargs['judge_json'] is None
        if len(exports) == 1:
            raise ExecutionEnvironmentError('export interrupted')
        fio.write_text(kwargs['out_dir'] / 'REPORT.html', 'ready')

    monkeypatch.setattr(release_flow, 'summarize_run', gate)
    monkeypatch.setattr(release_flow, 'cmd_judge', judge)
    monkeypatch.setattr(release_flow, 'export_review_pack', export)

    def ship():
        return release_flow.cmd_ship(args, executor_factory=lambda _: Executor(), sync_fn=lambda *a, **kw: 0)

    with pytest.raises(ExecutionEnvironmentError, match='suite interrupted'):
        ship()
    lock_valid = False
    with pytest.raises(RuntimeError, match='bad lock'):
        ship()
    lock_valid = True
    if judge_enabled:
        with pytest.raises(TimeoutError, match='judge interrupted'):
            ship()
    with pytest.raises(ExecutionEnvironmentError, match='export interrupted'):
        ship()
    assert ship() == 0
    assert steps == ['preflight', 'trigger-original', 'trigger-release', 'execution-original',
                     'execution-release', 'execution-release']
    assert len(exports) == 2
    assert len(gate_runs) == 1
    assert len(judge_runs) == (2 if judge_enabled else 0)


def test_wsl_suite_repulled_from_verified_receipt_without_external_call(tmp_path):
    local = tmp_path / 'summary.json'
    artifact = local.parent / 'artifacts' / 'answer.txt'
    fio.write_json(local, {'ok': True})
    fio.write_text(artifact, 'answer')
    expected = release_flow._suite_output(local, 'execution')
    local.unlink()
    artifact.unlink()
    pack = SimpleNamespace(host=SimpleNamespace(resolved_backend=lambda: 'wsl', venv_dir='/venv'))

    class Executor:
        remote_root = '/fake'

        def run_bash(self, command, *, check, capture):
            assert 'receipt' in command and not check and capture
            return SimpleNamespace(returncode=0, stdout=json.dumps(expected).encode())

        def pull_file(self, remote, local):
            fio.write_json(local, {'ok': True})

        def pull_dir(self, remote, destination):
            fio.write_text(destination / 'answer.txt', 'answer')
            return True

    assert release_flow._run_holdout_suite(pack, Executor(), 'do not run', 'job', local, 'execution', 'scope') == expected
