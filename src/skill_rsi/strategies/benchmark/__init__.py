"""L4 benchmark subpackage: Invariants/Implementation authoring, phrasing perturbations, and trace ingestion."""

from .perturbation import (
    augment_evals_with_perturbations,
    generate_confirmation_variants,
    generate_trigger_variants,
)
from .trace_importer import import_failure_trace, sanitize_trace_text

__all__ = [
    "augment_evals_with_perturbations",
    "generate_confirmation_variants",
    "generate_trigger_variants",
    "import_failure_trace",
    "sanitize_trace_text",
]
