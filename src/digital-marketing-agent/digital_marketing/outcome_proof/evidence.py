"""Evidence model of the outcome proof: four kinds of evidence that never interchange, the three texts, the approval digest."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §3 (evidence model)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R003, WC224-R004, WC224-R005, WC224-R013
# Constitutional basis: C-049, C-059, C-062

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class EvidenceError(ValueError):
    """A piece of evidence is malformed, or is offered as a kind of evidence it is not."""


class RelationshipStoppedError(RuntimeError):
    """The relationship is stopped (Emergency Stop): no further proposal, instruction or evidence is accepted."""


class SyntheticEvidenceError(RuntimeError):
    """A synthetic result was offered as customer outcome proof."""


class EvidenceKind(StrEnum):
    """The four kinds of evidence. A verdict is never derived from the first two alone."""

    MODEL_OUTPUT = "MODEL_OUTPUT"
    OWNER_CLAIM = "OWNER_CLAIM"
    PROVIDER_PUBLIC_RESULT = "PROVIDER_PUBLIC_RESULT"
    CONSUMER_FACING_RECORD = "CONSUMER_FACING_RECORD"


class ObservationKind(StrEnum):
    """What an observation is. Only the anonymous public view is a consumer-facing record."""

    RAW_HTTP_RESPONSE = "RAW_HTTP_RESPONSE"
    RENDERED_DOM = "RENDERED_DOM"
    ANONYMOUS_PUBLIC_VIEW = "ANONYMOUS_PUBLIC_VIEW"
    PUBLIC_API_RESULT = "PUBLIC_API_RESULT"


OBSERVATION_EVIDENCE_KIND: dict[ObservationKind, EvidenceKind] = {
    ObservationKind.RAW_HTTP_RESPONSE: EvidenceKind.PROVIDER_PUBLIC_RESULT,
    ObservationKind.RENDERED_DOM: EvidenceKind.PROVIDER_PUBLIC_RESULT,
    ObservationKind.PUBLIC_API_RESULT: EvidenceKind.PROVIDER_PUBLIC_RESULT,
    ObservationKind.ANONYMOUS_PUBLIC_VIEW: EvidenceKind.CONSUMER_FACING_RECORD,
}


def require_aware(value: object, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise EvidenceError(f"{name} must be a timezone-aware datetime")
    return value


def require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceError(f"{name} must be a non-empty string")
    return value


class UntrustedText:
    """Text read from a public page. It is data: it is compared and never interpolated into an instruction or a prompt."""

    __slots__ = ("_text",)

    def __init__(self, text: str) -> None:
        if not isinstance(text, str):
            raise EvidenceError("observed content must be text")
        self._text = text

    def as_data(self) -> str:
        return self._text

    def __repr__(self) -> str:
        return "UntrustedText(<withheld>)"

    def __str__(self) -> str:
        return "<untrusted text withheld>"

    def __format__(self, spec: str) -> str:
        return "<untrusted text withheld>"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, UntrustedText) and self._text == other._text

    def __hash__(self) -> int:
        return hash(self._text)


def digest_of(text: str) -> str:
    """The digest that fixes the approved text exactly as approved."""
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ProposedContent:
    """The professional's proposal. Model output: it may support an approval request and nothing else."""

    text: str
    proposed_at: datetime

    def __post_init__(self) -> None:
        require_text(self.text, "proposed text")
        require_aware(self.proposed_at, "proposed_at")

    @property
    def evidence_kind(self) -> EvidenceKind:
        return EvidenceKind.MODEL_OUTPUT


@dataclass(frozen=True)
class ApprovedTarget:
    """The exact text the owner approved, fixed by digest. A later change is a new approval with a new version."""

    text: str
    digest: str
    approved_at: datetime
    version: int
    approver_ref: str

    def __post_init__(self) -> None:
        require_text(self.text, "approved text")
        require_aware(self.approved_at, "approved_at")
        require_text(self.approver_ref, "approver_ref")
        if not isinstance(self.version, int) or self.version < 1:
            raise EvidenceError("approval version must be a positive integer")
        if self.digest != digest_of(self.text):
            raise EvidenceError("approved text does not match its digest; a change is a new approval")

    @classmethod
    def approve(cls, text: str, *, approved_at: datetime, version: int, approver_ref: str) -> ApprovedTarget:
        return cls(text=text, digest=digest_of(text), approved_at=approved_at, version=version, approver_ref=approver_ref)


@dataclass(frozen=True)
class OwnerExecutionClaim:
    """The owner says the approved text was applied. A claim with its time: it starts the deadline and proves nothing else."""

    claimed_at: datetime
    claimant_ref: str

    def __post_init__(self) -> None:
        require_aware(self.claimed_at, "claimed_at")
        require_text(self.claimant_ref, "claimant_ref")

    @property
    def evidence_kind(self) -> EvidenceKind:
        return EvidenceKind.OWNER_CLAIM


@dataclass(frozen=True)
class ProviderRejection:
    """Definitive rejection by the provider or deployment system."""

    observed_at: datetime
    source_ref: str

    def __post_init__(self) -> None:
        require_aware(self.observed_at, "observed_at")
        require_text(self.source_ref, "source_ref")


@dataclass(frozen=True)
class ProviderPending:
    """The provider or deployment system reports publication or moderation pending."""

    observed_at: datetime
    source_ref: str

    def __post_init__(self) -> None:
        require_aware(self.observed_at, "observed_at")
        require_text(self.source_ref, "source_ref")


@dataclass(frozen=True)
class NonExecutionEvidence:
    """Affirmative evidence that the change was never made."""

    established_at: datetime
    source_ref: str

    def __post_init__(self) -> None:
        require_aware(self.established_at, "established_at")
        require_text(self.source_ref, "source_ref")


@dataclass(frozen=True)
class ActorEvidence:
    """Evidence that identifies who changed the target field. A mismatch alone never produces this."""

    actor_ref: str
    source_ref: str

    def __post_init__(self) -> None:
        require_text(self.actor_ref, "actor_ref")
        require_text(self.source_ref, "source_ref")
