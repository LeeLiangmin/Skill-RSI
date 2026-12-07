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

__all__ = [
    "GoalSpec",
    "HostConfig",
    "MetaLLMSpec",
    "PackConfig",
    "SubjectSpec",
    "TargetSpec",
    "slugify_fingerprint",
]
