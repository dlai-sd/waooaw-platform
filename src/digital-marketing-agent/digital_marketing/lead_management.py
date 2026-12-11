"""Package C lead intake, progression, handoff, and conversion semantics."""

# Implements: architecture/reference/components/dma-demand-search-lifecycle-and-advanced-solution-contract.md §7.5
# Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §1a U6 (WC219-R008 to WC219-R010)
# Constitutional basis: C-001, C-041, C-059, C-063, C-078, C-080

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, replace
from enum import StrEnum

from contracts.cde.foundation import CdeDenied, CdeReason


class LeadState(StrEnum):
    CAPTURED = "CAPTURED"
    ACKNOWLEDGEMENT_PENDING = "ACKNOWLEDGEMENT_PENDING"
    SPAM = "SPAM"
    INVALID = "INVALID"
    DUPLICATE = "DUPLICATE"
    SUPPRESSED = "SUPPRESSED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    ESCALATED = "ESCALATED"
    EXPIRED = "EXPIRED"
    QUALIFICATION_PENDING = "QUALIFICATION_PENDING"
    QUALIFIED = "QUALIFIED"
    UNQUALIFIED = "UNQUALIFIED"
    NEEDS_INPUT = "NEEDS_INPUT"
    HUMAN_TAKEOVER = "HUMAN_TAKEOVER"
    ROUTING_PENDING = "ROUTING_PENDING"
    ROUTED = "ROUTED"
    BOOKING_PENDING = "BOOKING_PENDING"
    BOOKED = "BOOKED"
    HANDED_OFF = "HANDED_OFF"
    NURTURE_PENDING = "NURTURE_PENDING"
    NURTURING = "NURTURING"
    FAILED = "FAILED"
    # Operational: what routing or booking did cannot be proven; reconcile, never retry blind.
    OUTCOME_UNKNOWN = "OUTCOME_UNKNOWN"
    WON = "WON"
    LOST = "LOST"
    NO_RESPONSE = "NO_RESPONSE"
    # Commercial: the enquiry ended and nobody knows whether it was won.
    UNKNOWN_OUTCOME = "UNKNOWN_OUTCOME"


_ENDED = frozenset(
    {
        LeadState.WON,
        LeadState.LOST,
        LeadState.NO_RESPONSE,
        LeadState.UNKNOWN_OUTCOME,
        LeadState.SUPPRESSED,
    }
)

# Section 7.5 of the lead contract, exactly; a state with no entry has no exit until the contract lists one.
LEGAL_TRANSITIONS: dict[LeadState, frozenset[LeadState]] = {
    LeadState.CAPTURED: frozenset(
        {
            LeadState.ACKNOWLEDGEMENT_PENDING,
            LeadState.SPAM,
            LeadState.INVALID,
            LeadState.DUPLICATE,
            LeadState.SUPPRESSED,
        }
    ),
    LeadState.ACKNOWLEDGEMENT_PENDING: frozenset({LeadState.ACKNOWLEDGED, LeadState.ESCALATED, LeadState.EXPIRED}),
    LeadState.ACKNOWLEDGED: frozenset({LeadState.QUALIFICATION_PENDING, LeadState.HUMAN_TAKEOVER, LeadState.SUPPRESSED}),
    LeadState.QUALIFICATION_PENDING: frozenset(
        {
            LeadState.QUALIFIED,
            LeadState.UNQUALIFIED,
            LeadState.NEEDS_INPUT,
            LeadState.HUMAN_TAKEOVER,
        }
    ),
    LeadState.QUALIFIED: frozenset({LeadState.ROUTING_PENDING, LeadState.NURTURE_PENDING, LeadState.HUMAN_TAKEOVER}),
    LeadState.ROUTING_PENDING: frozenset(
        {
            LeadState.ROUTED,
            LeadState.BOOKING_PENDING,
            LeadState.FAILED,
            LeadState.OUTCOME_UNKNOWN,
        }
    ),
    LeadState.BOOKING_PENDING: frozenset(
        {
            LeadState.BOOKED,
            LeadState.HANDED_OFF,
            LeadState.FAILED,
            LeadState.OUTCOME_UNKNOWN,
        }
    ),
    LeadState.NURTURE_PENDING: frozenset({LeadState.NURTURING, LeadState.SUPPRESSED, LeadState.EXPIRED}),
    LeadState.ROUTED: _ENDED,
    LeadState.BOOKED: _ENDED,
    LeadState.HANDED_OFF: _ENDED,
    LeadState.NURTURING: _ENDED,
}

TAKEOVER_CLASSES = frozenset(
    {
        "SENSITIVE",
        "DISPUTED",
        "HIGH_VALUE",
        "COMPLAINT",
        "APPARENT_MINOR",
        "UNSUPPORTED_DOMAIN",
        "OUTSIDE_AUTHORITY",
    }
)
PROHIBITED_COMMITMENTS = frozenset({"PRICE", "LEGAL", "CLINICAL", "INVENTORY", "ELIGIBILITY", "CREDIT", "SERVICE_GUARANTEE"})


@dataclass(frozen=True)
class LeadCaseVersion:
    lead_id: str
    version: int
    state: LeadState
    tenant_ref: str
    relationship_ref: str
    source_ref: str
    campaign_ref: str | None
    purpose: str
    consent_ref: str
    suppression_ref: str
    rule_version: str
    classification: str | None = None

    def transition(self, target: LeadState) -> LeadCaseVersion:
        takeover_safe_targets = {
            LeadState.ACKNOWLEDGEMENT_PENDING,
            LeadState.ACKNOWLEDGED,
            LeadState.HUMAN_TAKEOVER,
            LeadState.SUPPRESSED,
        }
        if self.classification in TAKEOVER_CLASSES and target not in takeover_safe_targets:
            raise CdeDenied(CdeReason.AUTHORITY_DENIED)
        if target not in LEGAL_TRANSITIONS.get(self.state, frozenset()):
            raise CdeDenied(CdeReason.VERSION_CONFLICT)
        if target is LeadState.SUPPRESSED and not self.suppression_ref:
            raise CdeDenied(CdeReason.SUPPRESSED)
        return replace(self, version=self.version + 1, state=target)


class WebhookInbox:
    def __init__(self, secret: bytes) -> None:
        self._secret = secret
        self._events: dict[str, str] = {}

    def accept(self, *, event_id: str, purpose: str, payload_digest: str, signature: str) -> bool:
        expected = hmac.new(
            self._secret,
            f"{event_id}:{purpose}:{payload_digest}".encode(),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise CdeDenied(CdeReason.AUTHORITY_DENIED)
        prior = self._events.get(event_id)
        if prior is not None and prior != payload_digest:
            raise CdeDenied(CdeReason.IDEMPOTENCY_CONFLICT)
        self._events[event_id] = payload_digest
        return prior is None


def require_contact_allowed(*, consent_current: bool, suppressed: bool, commitment: str | None) -> None:
    if suppressed:
        raise CdeDenied(CdeReason.SUPPRESSED)
    if not consent_current:
        raise CdeDenied(CdeReason.CONSENT_REQUIRED)
    if commitment in PROHIBITED_COMMITMENTS:
        raise CdeDenied(CdeReason.AUTHORITY_DENIED)


@dataclass(frozen=True)
class ConversionObservation:
    observation_id: str
    outcome_type: str
    source: str
    method: str
    window: str
    mapping_version: str
    confidence: str
    coverage: str
    correction_ref: str | None
    limitations: tuple[str, ...]

    def __post_init__(self) -> None:
        outcome_types = {
            "ENGAGEMENT",
            "LEAD",
            "BOOKING",
            "CONVERSION",
            "REVENUE",
            "CUSTOMER_OUTCOME",
            "DMA_PERFORMANCE",
        }
        if self.outcome_type not in outcome_types or not self.limitations:
            raise CdeDenied(CdeReason.INVALID_REQUEST)
