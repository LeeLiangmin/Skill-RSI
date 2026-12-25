"""Internal assessment planning records. Native task payloads stay with providers."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

from .evidence import fingerprint

Scope = Literal["dev", "holdout"]


@dataclass(frozen=True)
class Behavior:
    behavior_id: str
    disposition: Literal["required", "static", "exempt", "pending"]
    rationale: str


@dataclass(frozen=True)
class AssessmentIntent:
    intent_id: str
    strategy_refs: tuple[str, ...]
    behavior_ids: tuple[str, ...]
    scenario: str
    expected: str
    evidence: str
    misjudgment_risk: str


@dataclass(frozen=True)
class AssessmentResource:
    """A task, replay or rule instance with platform-resolved provenance."""

    resource_id: str
    scope: Scope
    family_id: str
    material_digest: str
    method_digest: str
    intent_ids: tuple[str, ...]


@dataclass(frozen=True)
class AssessmentDraft:
    # Includes the target, protected inputs, enabled strategy versions and execution policy.
    context_digest: str
    behaviors: tuple[Behavior, ...]
    intents: tuple[AssessmentIntent, ...]
    resources: tuple[AssessmentResource, ...]
    version: int = 1

    def calibration_key(self, resource: AssessmentResource) -> str:
        """Invalidate dependent checks without discarding unrelated calibrations."""
        intents = [i for i in self.intents if i.intent_id in resource.intent_ids]
        behaviors = {b for intent in intents for b in intent.behavior_ids}
        return fingerprint(
            {
                "version": self.version,
                "context": self.context_digest,
                "resource": asdict(resource),
                "intents": [asdict(i) for i in intents],
                "behaviors": [asdict(b) for b in self.behaviors if b.behavior_id in behaviors],
            }
        )


@dataclass(frozen=True)
class VerifiedObservation:
    """Issued by independent calibration, never populated from a generator's claims."""

    calibration_key: str
    intent_id: str
    behavior_id: str
    evidence_ref: str
