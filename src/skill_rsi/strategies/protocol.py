"""Standard protocols and contracts for pluggable L4 task generators and skill optimizers."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass
class GeneratedSuiteResult:
    """Output artifact descriptor produced by a TaskGeneratorStrategy."""

    skill: str
    datasets_dir: Path
    manifest_path: Path
    strategy_name: str = "builtin-scaffold"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class OptimizedCandidateResult:
    """Output artifact descriptor produced by a SkillOptimizerStrategy."""

    skill: str
    revision: str
    candidate_dir: Path
    strategy_name: str = "builtin-gepa"
    changes_summary: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class TaskGeneratorStrategy(Protocol):
    """Protocol for L4 dataset/suite generators (built-in scaffold or external CLI)."""

    name: str

    def generate(
        self,
        *,
        pack_name: str,
        skill: str,
        upstream_skill_dir: Path,
        datasets_dir: Path,
        skill_type: str = "workflow",
        profile: str = "standard",
        force: bool = False,
        extra: dict[str, Any] | None = None,
    ) -> GeneratedSuiteResult: ...


class SkillOptimizerStrategy(Protocol):
    """Protocol for L4 candidate optimizers (must consume dev-only diagnosis, never holdout)."""

    name: str

    def optimize(
        self,
        *,
        skill: str,
        orig_dir: Path,
        out_cand_dir: Path,
        revision: str,
        diagnosis_path: Path | None = None,
        seed_cand_dir: Path | None = None,
        extra: dict[str, Any] | None = None,
    ) -> OptimizedCandidateResult: ...
