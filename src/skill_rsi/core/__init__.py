"""Shared domain models and workspace layout contracts (zero reverse dependencies)."""

from .models import (
    GoalSpec,
    HostConfig,
    MetaLLMSpec,
    PackConfig,
    SubjectSpec,
    TargetSpec,
    slugify_fingerprint,
)
from .objectives import (
    SUPPORTED_GOAL_MODES,
    AdaptObjective,
    EnhanceObjective,
    Objective,
    PruneObjective,
    RepairObjective,
    build_objective,
)

__all__ = [
    "SUPPORTED_GOAL_MODES",
    "AdaptObjective",
    "EnhanceObjective",
    "GoalSpec",
    "HostConfig",
    "MetaLLMSpec",
    "Objective",
    "PackConfig",
    "PruneObjective",
    "RepairObjective",
    "SubjectSpec",
    "TargetSpec",
    "build_objective",
    "slugify_fingerprint",
]
