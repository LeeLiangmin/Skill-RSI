"""命令契约、阶段跃迁与执行记录。

推进阶段的命令（`CONTRACTS`）经 `run_contract_command()` 执行：
1. 检查当前阶段与哈希锁；不满足时以退出码 3 拒绝，除执行记录外不写任何文件。
2. 执行命令；成功后把新阶段写入状态文件，并向 `stage_history[]` 追加跃迁记录。
3. 无论成功与否，向 `R/journal.jsonl` 追加一条执行记录，与 `stage_history[]` 共用 `step_id`。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import secrets
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from skill_rsi.core import io as fio
from skill_rsi.core.errors import EXIT_FAILED, EXIT_PRECONDITION, exit_code_for
from skill_rsi.core.evidence import file_fingerprint
from skill_rsi.core.layout import skill_layout
from skill_rsi.runtime.config import PackConfig
from skill_rsi.runtime.effective_config import CLI_OVERRIDES, describe_effective_config

from .admin_flow import load_pack_from_args
from .state import (
    POST_LOCK_STAGES,
    STAGES,
    compute_dir_tree_sha256,
    infer_stage_from_disk,
    load_skill_state,
    next_command,
    save_skill_state,
    verify_dev_lock,
    verify_holdout_lock,
)

_DEV_LOOP = frozenset({"baselined", "candidate_ready", "dev_checked", "dev_verified"})


@dataclass(frozen=True)
class Contract:
    requires: frozenset[str]
    needs_lock: bool = False


CONTRACTS: dict[str, Contract] = {
    "dataset generate": Contract(frozenset({"uninitialized", "drafted"})),
    "dataset lock": Contract(frozenset({"drafted"})),
    "dataset rotate-holdout": Contract(POST_LOCK_STAGES),
    "dev baseline": Contract(frozenset({"dataset_locked", "rejected"}) | _DEV_LOOP, needs_lock=True),
    "dev check": Contract(_DEV_LOOP | {"rejected"}, needs_lock=True),
    "dev optimize": Contract(_DEV_LOOP | {"rejected"}, needs_lock=True),
    "dev evolve": Contract(_DEV_LOOP | {"rejected"}, needs_lock=True),
    "dev iterate": Contract(_DEV_LOOP | {"dataset_locked", "rejected"}, needs_lock=True),
    "dev verify": Contract(frozenset({"dev_checked", "dev_verified"}), needs_lock=True),
    "release freeze": Contract(frozenset({"dev_verified"}), needs_lock=True),
    # 终验在导出审阅包前失败（holdout_done）时可重新执行
    "release ship": Contract(frozenset({"frozen", "holdout_done"}), needs_lock=True),
    "release decide": Contract(frozenset({"accepted"})),
    "release deliver": Contract(frozenset({"adopted"})),
}

# 放行参数：使用时记入执行记录的 overrides[]
OVERRIDE_FLAGS = {"allow_unverified": "--allow-unverified", "ack_regressions": "--ack-regressions"}

_DECISION_STAGE = {"adopt": "adopted", "reject": "rejected", "retest": "frozen"}


def _now() -> datetime:
    return datetime.now(UTC)


def new_step_id(now: datetime | None = None) -> str:
    return f"{(now or _now()).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"


def _required_text(contract: Contract) -> str:
    return "、".join(s for s in STAGES if s in contract.requires)


def check_contract(command: str, pack: PackConfig, skill: str, stage: str, revision: str, version: str) -> str | None:
    """返回拒绝原因；满足契约时返回 `None`。"""
    contract = CONTRACTS[command]
    if stage not in contract.requires:
        return (
            f"`{command}` 要求阶段为 {_required_text(contract)}，{skill} 当前阶段为 {stage}。"
            f"建议命令: {next_command(pack, skill, stage, revision, version)}"
        )
    if contract.needs_lock:
        verify_lock = verify_dev_lock if command.startswith("dev ") or command == "release freeze" else verify_holdout_lock
        ok, msg = verify_lock(pack, skill)
        if not ok:
            return f"`{command}` 要求哈希锁一致：{msg}"
    return None


def _latest_candidate(pack: PackConfig, skill: str) -> str:
    cands = skill_layout(pack, skill).candidates_dir
    if not cands.is_dir():
        return ""
    dirs = [p for p in cands.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()]
    return max(dirs, key=lambda p: p.stat().st_mtime).name if dirs else ""


def _fresh(path: Path, since: datetime) -> bool:
    return path.is_file() and path.stat().st_mtime >= since.timestamp() - 1


def target_stage(
    command: str,
    before: str,
    args: argparse.Namespace,
    pack: PackConfig,
    skill: str,
    exit_code: int,
    started: datetime,
) -> tuple[str, dict[str, str]] | None:
    """命令执行后的阶段与要更新的 `revision`/`version`；阶段不变且不记录跃迁时返回 `None`。"""
    lay = skill_layout(pack, skill)
    version = str(getattr(args, "version", "") or "")
    if command == "release ship":
        if exit_code == 0:
            return "accepted", {"version": version}
        if _fresh(lay.holdout_gate_file(version), started):
            return "holdout_done", {"version": version}
        return None
    if exit_code != 0:
        return None
    revision = str(getattr(args, "revision", "") or "")
    if command == "dataset generate":
        return "drafted", {}
    if command == "dataset lock":
        return "dataset_locked", {}
    if command == "dataset rotate-holdout":
        return "drafted", {}
    if command == "dev baseline":
        return ("baselined" if before in {"dataset_locked", "rejected"} else before), {}
    if command == "dev check":
        return "dev_checked", {"revision": revision}
    if command == "dev optimize":
        return "candidate_ready", {"revision": revision}
    if command == "dev evolve":
        return "candidate_ready", {"revision": str(getattr(args, "run_id", "") or revision)}
    if command == "dev iterate":
        rev = getattr(args, "_verified_revision", "") or _latest_candidate(pack, skill)
        if not rev and lay.diagnosis_file("original").is_file():
            return "baselined", {}
        gate_p = lay.dev_gate_file(rev) if rev else None
        if gate_p is not None and getattr(args, "auto_verify", False) and _fresh(gate_p, started):
            gate = (fio.read_json(gate_p).get("gate") or {}) if gate_p.is_file() else {}
            if gate.get("verdict_code") == "adopt" and fio.read_json(gate_p).get("verification_passed", True):
                return "dev_verified", {"revision": rev}
        ran = rev and lay.runs_dir.is_dir() and any(p.name.startswith(f"dev-execution-{rev}") for p in lay.runs_dir.iterdir())
        return ("dev_checked" if ran else "candidate_ready"), {"revision": rev}
    if command == "dev verify":
        return "dev_verified", {"revision": revision}
    if command == "release freeze":
        return "frozen", {"revision": revision, "version": version}
    if command == "release decide":
        return _DECISION_STAGE[str(args.verdict)], {"version": version}
    if command == "release deliver":
        return "delivered", {"version": version}
    raise KeyError(command)


def record_transition(
    pack: PackConfig,
    skill: str,
    *,
    before: str,
    to: str,
    command: str,
    step_id: str,
    fields: dict[str, str],
) -> None:
    """写入新阶段并追加跃迁记录；状态文件尚无阶段时先追加一条 `migrate` 记录。"""
    state = load_skill_state(pack, skill)
    history = state.setdefault("stage_history", [])
    at = _now().isoformat()
    if not state.get("stage"):
        history.append({"from": None, "to": before, "command": "migrate", "step_id": step_id, "transitioned_at_utc": at})
    history.append({"from": before, "to": to, "command": command, "step_id": step_id, "transitioned_at_utc": at})
    state["stage"] = to
    for key, val in fields.items():
        if val:
            state[key] = val
    save_skill_state(pack, skill, state)


def summarize_outputs(pack: PackConfig, skill: str, paths: list[Path]) -> list[dict[str, str]]:
    """把写入的文件归并到产物单位（运行目录、候选、冻结版本、交付包等）；受控资产附 sha256。"""
    roots: list[tuple[Path, int, bool]] = [
        (pack.runs_dir, 3, False),
        (pack.exports_dir, 3, False),
        (pack.candidates_dir, 2, False),
        (pack.archive_dir, 2, False),
        (pack.releases_dir, 2, True),
        (pack.deliveries_dir, 2, True),
        (pack.datasets_dir, 1, True),
        (pack.state_dir, 1, True),
    ]
    journal = skill_layout(pack, skill).journal_file.resolve()
    seen: dict[Path, bool] = {}
    for raw in paths:
        p = Path(raw).resolve()
        if p == journal:
            continue
        unit, controlled = p, False
        for root, depth, is_controlled in roots:
            r = root.resolve()
            if p.is_relative_to(r) and p != r:
                unit, controlled = r.joinpath(*p.relative_to(r).parts[:depth]), is_controlled
                break
        seen.setdefault(unit, controlled)
    out: list[dict[str, str]] = []
    for unit, controlled in seen.items():
        item = {"path": pack.rel(unit)}
        if controlled and unit.exists():
            item["sha256"] = file_fingerprint(unit) if unit.is_file() else compute_dir_tree_sha256(unit)
        out.append(item)
    return out


def _config_sha256(pack: PackConfig, args: argparse.Namespace) -> str:
    doc = describe_effective_config(
        pack,
        host_config_arg=str(getattr(args, "host_config", "") or ""),
        cli={k: str(getattr(args, k, "") or "") for k in CLI_OVERRIDES},
    )
    return hashlib.sha256(json.dumps(doc["items"], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def run_contract_command(command: str, args: argparse.Namespace, handler: Callable[[argparse.Namespace], int]) -> int:
    """按命令契约执行推进阶段的命令，并写阶段记录与执行记录。"""
    pack = load_pack_from_args(args)
    skill = str(args.skill)
    state = load_skill_state(pack, skill)
    disk = infer_stage_from_disk(pack, skill) if not state.get("stage") else {}
    before = str(state.get("stage") or disk["stage"])
    revision = str(state.get("revision") or disk.get("revision") or "")
    version = str(state.get("version") or disk.get("version") or "")
    started = _now()
    step_id = new_step_id(started)
    after = before
    written: list[Path] = []
    exit_code = EXIT_PRECONDITION
    try:
        refusal = check_contract(command, pack, skill, before, revision, version)
        if refusal is not None:
            print(f"ERROR: {refusal}", file=sys.stderr)
            return exit_code
        with fio.track_writes() as written:
            exit_code = EXIT_FAILED
            try:
                exit_code = int(handler(args))
            except BaseException as exc:
                exit_code = exit_code_for(exc) or EXIT_FAILED
                raise
            target = target_stage(command, before, args, pack, skill, exit_code, started)
            if target is not None:
                after, fields = target
                record_transition(pack, skill, before=before, to=after, command=command, step_id=step_id, fields=fields)
        return exit_code
    finally:
        _append_journal(pack, skill, args, command=command, step_id=step_id, started=started,
                        exit_code=exit_code, before=before, after=after, written=written)


def _append_journal(
    pack: PackConfig,
    skill: str,
    args: argparse.Namespace,
    *,
    command: str,
    step_id: str,
    started: datetime,
    exit_code: int,
    before: str,
    after: str,
    written: list[Path],
) -> None:
    fio.append_record(
        skill_layout(pack, skill).journal_file,
        {
            "step_id": step_id,
            "command": command,
            "argv": list(getattr(args, "_argv", None) or []),
            "started_at_utc": started.isoformat(),
            "finished_at_utc": _now().isoformat(),
            "exit_code": exit_code,
            "pack": pack.name,
            "skill": skill,
            "target_fingerprint": pack.target.fingerprint,
            "upstream_commit": pack.upstream_commit,
            "pack_toml_sha256": file_fingerprint(pack.pack_toml_path),
            "config_sha256": _config_sha256(pack, args),
            "stage_before": before,
            "stage_after": after,
            "overrides": [flag for attr, flag in OVERRIDE_FLAGS.items() if getattr(args, attr, False)],
            "outputs": summarize_outputs(pack, skill, written),
        },
        "journal-step",
    )
