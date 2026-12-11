"""L4 optimizer subpackage: failure attribution, rejected-edit memory, and coarse-to-fine rewriting."""

from .rejected_buffer import RejectedEditBuffer
from .two_stage import (
    BoundedEdit,
    apply_bounded_edits,
    apply_coarse_restructure,
    diagnose_failure_layer,
    plan_coarse_restructure,
)

__all__ = [
    "BoundedEdit",
    "RejectedEditBuffer",
    "apply_bounded_edits",
    "apply_coarse_restructure",
    "diagnose_failure_layer",
    "plan_coarse_restructure",
]
