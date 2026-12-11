"""Shared fingerprints for skill inputs and persisted evaluation evidence."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .fs import win_long_path

TEXT_SUFFIXES = {
    ".py",
    ".sh",
    ".md",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".rs",
    ".lock",
    ".txt",
    ".cfg",
    ".js",
    ".ts",
}


def fingerprint(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def file_fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def compute_dir_tree_sha256(root: Path, *, omit_root: frozenset[str] = frozenset()) -> str:
    """Compute deterministic LF-normalized SHA-256 across all non-transient files under `root`.

    遍历顺序与操作系统无关：按逐级路径分量小写排序（与历史上在 Windows 锁版时的顺序一致，
    使既有哈希锁在 Linux / macOS 上同样可校验），分量仅大小写不同时再以原文兜底。
    """
    root = win_long_path(root, always=True)
    if not root.is_dir():
        return ""

    def _order_key(path: Path) -> tuple[tuple[str, ...], tuple[str, ...]]:
        parts = path.relative_to(root).parts
        return tuple(x.lower() for x in parts), parts

    h = hashlib.sha256()
    roots = [p for p in root.iterdir() if p.name not in omit_root]
    paths = (p for top in roots for p in (top, *top.rglob("*")))
    for p in sorted(paths, key=_order_key):
        if "__pycache__" in p.parts or ".git" in p.parts or p.name == ".gitkeep":
            continue
        rel = p.relative_to(root).as_posix()
        if p.is_dir():
            h.update(f"D:{rel}\n".encode())
        elif p.is_file():
            raw = p.read_bytes()
            if p.suffix.lower() in TEXT_SUFFIXES or p.name in {"Dockerfile", "Makefile"}:
                raw = raw.replace(b"\r\n", b"\n")
            h.update(f"F:{rel}:".encode())
            h.update(raw)
            h.update(b"\0")
    return h.hexdigest()


@dataclass(frozen=True)
class CostWeights:
    """Weights for cache-aware effective token cost calculation."""

    uncached_input_weight: float = 1.0
    cached_input_weight: float = 0.1
    output_weight: float = 4.0


DEFAULT_COST_WEIGHTS = CostWeights()


@dataclass(frozen=True)
class CostBreakdown:
    """Immutable token breakdown separating uncached input, cached input, and output."""

    uncached_in: int = 0
    cached_in: int = 0
    output_tokens: int = 0
    tokens_ok: bool = True

    @property
    def physical_total_tokens(self) -> int:
        return self.uncached_in + self.cached_in + self.output_tokens

    @property
    def total_input_tokens(self) -> int:
        return self.uncached_in + self.cached_in

    @property
    def cache_hit_rate(self) -> float | None:
        total_in = self.total_input_tokens
        if not self.tokens_ok or total_in <= 0:
            return None
        return self.cached_in / total_in

    def effective_weighted_tokens(self, weights: CostWeights = DEFAULT_COST_WEIGHTS) -> float:
        return (
            self.uncached_in * weights.uncached_input_weight
            + self.cached_in * weights.cached_input_weight
            + self.output_tokens * weights.output_weight
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "uncached_in": self.uncached_in,
            "cached_in": self.cached_in,
            "output_tokens": self.output_tokens,
            "physical_total_tokens": self.physical_total_tokens,
            "tokens_ok": self.tokens_ok,
        }

    @classmethod
    def from_trial_dict(cls, trial: dict[str, Any]) -> CostBreakdown:
        if trial.get("tokens_ok") is False:
            return cls(tokens_ok=False)
        if "uncached_in" in trial or "cached_in" in trial or "output_tokens" in trial:
            uncached = max(0, int(trial.get("uncached_in") or 0))
            cached = max(0, int(trial.get("cached_in") or 0))
            output = max(0, int(trial.get("output_tokens") or 0))
            ok = bool(trial.get("tokens_ok", True)) and (
                trial.get("tokens_ok") is True or (uncached + cached + output) > 0
            )
            return cls(uncached_in=uncached, cached_in=cached, output_tokens=output, tokens_ok=ok)
        if trial.get("physical_total_tokens") is not None:
            phys = max(0, int(trial["physical_total_tokens"]))
            return cls(uncached_in=phys, cached_in=0, output_tokens=0, tokens_ok=True)
        return cls(tokens_ok=False)


@dataclass(frozen=True)
class TrialRecord:
    """Immutable single-attempt trial evidence extracted from a summary or runner."""

    task: str
    attempt: int
    passed: bool
    overall: float
    contracts: tuple[tuple[str, float], ...]
    cost: CostBreakdown
    turns: int = 0
    ref_reads: int = 0
    skill_activated: bool | None = None
    trial_id: str = ""
    artifact_dir: str = ""

    def contract_map(self) -> dict[str, float]:
        return dict(self.contracts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "attempt": self.attempt,
            "passed": self.passed,
            "overall": self.overall,
            "contracts": self.contract_map(),
            **self.cost.to_dict(),
            "turns": self.turns,
            "ref_reads": self.ref_reads,
            "skill_activated": self.skill_activated,
            "trial": self.trial_id,
            "artifact_dir": self.artifact_dir,
        }

    @classmethod
    def from_dict(cls, task: str, data: dict[str, Any], *, default_attempt: int = 1) -> TrialRecord:
        raw_contracts = data.get("contracts") or {}
        contracts = tuple(sorted((str(k), float(v)) for k, v in raw_contracts.items()))
        overall_raw = data.get("overall")
        passed = bool(data.get("passed", False))
        overall = float(overall_raw) if overall_raw is not None else (1.0 if passed else 0.0)
        activated_raw = data.get("skill_activated")
        activated = None if activated_raw is None else bool(activated_raw)
        return cls(
            task=task,
            attempt=int(data.get("attempt") or default_attempt),
            passed=passed,
            overall=overall,
            contracts=contracts,
            cost=CostBreakdown.from_trial_dict(data),
            turns=max(0, int(data.get("turns") or 0)),
            ref_reads=max(0, int(data.get("ref_reads") or 0)),
            skill_activated=activated,
            trial_id=str(data.get("trial") or ""),
            artifact_dir=str(data.get("artifact_dir") or ""),
        )


@dataclass(frozen=True)
class SuiteEvidence:
    """Immutable collection of trials for one (split, track, arm) evaluation."""

    trials: tuple[TrialRecord, ...]
    split: str = ""
    track: str = ""
    arm: str = ""
    missing_token_trials: int = 0

    def by_task(self) -> dict[str, list[TrialRecord]]:
        grouped: dict[str, list[TrialRecord]] = {}
        for tr in self.trials:
            grouped.setdefault(tr.task, []).append(tr)
        return grouped

    @property
    def overall_pass_rate(self) -> float:
        if not self.trials:
            return 0.0
        return sum(1 for tr in self.trials if tr.passed) / len(self.trials)

    @classmethod
    def from_summary(
        cls,
        summary: dict[str, Any],
        *,
        split: str = "",
        track: str = "",
        arm: str = "",
    ) -> SuiteEvidence:
        records: list[TrialRecord] = []
        tasks = summary.get("tasks") or {}
        for tname in sorted(tasks):
            tinfo = tasks[tname] or {}
            raw_trials = tinfo.get("trials") or []
            if raw_trials:
                for idx, tr in enumerate(raw_trials, start=1):
                    records.append(TrialRecord.from_dict(str(tname), tr, default_attempt=idx))
            else:
                attempts = int(tinfo.get("attempts") or 0)
                passed_n = int(tinfo.get("passed") or 0)
                for idx in range(1, attempts + 1):
                    records.append(
                        TrialRecord(
                            task=str(tname),
                            attempt=idx,
                            passed=idx <= passed_n,
                            overall=1.0 if idx <= passed_n else 0.0,
                            contracts=(),
                            cost=CostBreakdown(tokens_ok=False),
                        )
                    )
        missing = summary.get("missing_token_trials")
        if missing is None:
            missing = summary.get("missing_cost_trials")
        if missing is None:
            missing = sum(1 for r in records if not r.cost.tokens_ok)
        return cls(
            trials=tuple(records),
            split=split,
            track=track,
            arm=arm,
            missing_token_trials=int(missing or 0),
        )


@dataclass(frozen=True)
class RejectedEdit:
    """Immutable record of a rejected or falsified candidate edit for optimizer memory."""

    revision: str
    hypothesis: str
    change_summary: str
    failure_reason: str
    failed_tasks: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "revision": self.revision,
            "hypothesis": self.hypothesis,
            "change_summary": self.change_summary,
            "failure_reason": self.failure_reason,
            "failed_tasks": list(self.failed_tasks),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RejectedEdit:
        return cls(
            revision=str(data.get("revision") or ""),
            hypothesis=str(data.get("hypothesis") or ""),
            change_summary=str(data.get("change_summary") or ""),
            failure_reason=str(data.get("failure_reason") or ""),
            failed_tasks=tuple(str(t) for t in (data.get("failed_tasks") or []) if str(t).strip()),
        )
