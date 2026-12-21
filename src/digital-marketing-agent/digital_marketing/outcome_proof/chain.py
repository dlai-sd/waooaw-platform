"""The evidence chain: defined event shapes, held in memory, append-only, replayable. No ledger is written in Milestone A."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §9 (evidence chain, Milestone A)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R015, WC224-R030
# Constitutional basis: C-049, C-059, C-062

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from .evidence import (
    ApprovedTarget,
    EvidenceError,
    OwnerExecutionClaim,
    ProposedContent,
    RelationshipStoppedError,
    require_aware,
    require_text,
)
from .observation import Observation
from .verdict import ExperimentEvidence, VerdictRecord, evaluate

MAX_EVENTS = 200
MAX_REOBSERVATIONS = 8


class Writer(StrEnum):
    """Who wrote an event. Observations and verdicts are written by the platform, never by the professional that benefits."""

    PLATFORM = "PLATFORM"
    AGENT = "AGENT"
    OWNER = "OWNER"


class EventType(StrEnum):
    BASELINE_OBSERVED = "BASELINE_OBSERVED"
    CONTENT_PROPOSED = "CONTENT_PROPOSED"
    ACTION_APPROVED = "ACTION_APPROVED"
    EXECUTION_CLAIMED = "EXECUTION_CLAIMED"
    REOBSERVED = "REOBSERVED"
    VERDICT_ISSUED = "VERDICT_ISSUED"
    CORRECTION = "CORRECTION"


_WRITER_OF: dict[EventType, Writer] = {
    EventType.BASELINE_OBSERVED: Writer.PLATFORM,
    EventType.CONTENT_PROPOSED: Writer.AGENT,
    EventType.ACTION_APPROVED: Writer.OWNER,
    EventType.EXECUTION_CLAIMED: Writer.OWNER,
    EventType.REOBSERVED: Writer.PLATFORM,
    EventType.VERDICT_ISSUED: Writer.PLATFORM,
}
_PAYLOAD_OF: dict[EventType, type] = {
    EventType.BASELINE_OBSERVED: Observation,
    EventType.CONTENT_PROPOSED: ProposedContent,
    EventType.ACTION_APPROVED: ApprovedTarget,
    EventType.EXECUTION_CLAIMED: OwnerExecutionClaim,
    EventType.REOBSERVED: Observation,
    EventType.VERDICT_ISSUED: VerdictRecord,
}


class ChainError(EvidenceError):
    """An event is out of order, written by the wrong party, or carries the wrong payload."""


@dataclass(frozen=True)
class Correction:
    """A superseding entry. The earlier entry stays in the chain, marked superseded; it is never rewritten or removed."""

    supersedes_seq: int
    replaces: EventType
    payload: object
    reason: str


@dataclass(frozen=True)
class ChainEvent:
    seq: int
    event_id: str
    event_type: EventType
    writer: Writer
    payload: object
    recorded_at: datetime


class EvidenceChain:
    """Per-relationship chain held in memory. It has no delete, clear, pop or item assignment, by design."""

    def __init__(self, relationship_id: str) -> None:
        self.relationship_id = require_text(relationship_id, "relationship_id")
        self._events: list[ChainEvent] = []
        self._stopped = False

    @property
    def events(self) -> tuple[ChainEvent, ...]:
        return tuple(self._events)

    @property
    def stopped(self) -> bool:
        return self._stopped

    def stop(self) -> None:
        """Emergency Stop: the relationship accepts no further proposal, instruction or evidence."""
        self._stopped = True

    def append(
        self,
        event_id: str,
        event_type: EventType,
        writer: Writer,
        payload: object,
        recorded_at: datetime,
    ) -> ChainEvent:
        require_text(event_id, "event_id")
        require_aware(recorded_at, "recorded_at")
        if self._stopped:
            raise RelationshipStoppedError("the relationship is stopped")
        existing = next((item for item in self._events if item.event_id == event_id), None)
        if existing is not None:
            # A replayed event resolves to one logical entry; a changed replay is refused.
            if (existing.event_type, existing.writer, existing.payload) != (event_type, writer, payload):
                raise ChainError("EVENT_ID_REUSED_WITH_DIFFERENT_CONTENT")
            return existing
        if len(self._events) >= MAX_EVENTS:
            raise ChainError("EVENT_LIMIT_REACHED")
        self._check(event_type, writer, payload)
        event = ChainEvent(len(self._events) + 1, event_id, event_type, writer, payload, recorded_at)
        self._events.append(event)
        return event

    def append_correction(self, event_id: str, correction: Correction, writer: Writer, recorded_at: datetime) -> ChainEvent:
        """Append a superseding entry. The superseded entry is untouched."""
        if correction.supersedes_seq < 1 or correction.supersedes_seq > len(self._events):
            raise ChainError("CORRECTION_TARGET_UNKNOWN")
        target = self._events[correction.supersedes_seq - 1]
        if target.event_type is not correction.replaces:
            raise ChainError("CORRECTION_TYPE_MISMATCH")
        require_text(correction.reason, "reason")
        self._check_shape(correction.replaces, writer, correction.payload)
        return self.append(event_id, EventType.CORRECTION, writer, correction, recorded_at)

    def _check_shape(self, event_type: EventType, writer: Writer, payload: object) -> None:
        if writer is not _WRITER_OF[event_type]:
            raise ChainError(f"WRITER_NOT_PERMITTED: {event_type.value} is written by {_WRITER_OF[event_type].value}")
        if not isinstance(payload, _PAYLOAD_OF[event_type]):
            raise ChainError(f"PAYLOAD_TYPE_MISMATCH: {event_type.value}")

    def _check(self, event_type: EventType, writer: Writer, payload: object) -> None:
        if event_type is EventType.CORRECTION:
            if not isinstance(payload, Correction):
                raise ChainError("PAYLOAD_TYPE_MISMATCH")
            return
        self._check_shape(event_type, writer, payload)
        kinds = [item.event_type for item in self._events]
        if event_type is EventType.BASELINE_OBSERVED and kinds:
            raise ChainError("BASELINE_MUST_BE_FIRST")
        if event_type is not EventType.BASELINE_OBSERVED and EventType.BASELINE_OBSERVED not in kinds:
            raise ChainError("BASELINE_REQUIRED_FIRST")
        if event_type is EventType.ACTION_APPROVED and EventType.CONTENT_PROPOSED not in kinds:
            raise ChainError("APPROVAL_REQUIRES_A_PROPOSAL")
        if event_type is EventType.EXECUTION_CLAIMED and EventType.ACTION_APPROVED not in kinds:
            raise ChainError("CLAIM_REQUIRES_AN_APPROVAL")
        if event_type is EventType.REOBSERVED:
            if EventType.ACTION_APPROVED not in kinds:
                raise ChainError("REOBSERVATION_REQUIRES_AN_APPROVAL")
            if kinds.count(EventType.REOBSERVED) >= MAX_REOBSERVATIONS:
                raise ChainError("REOBSERVATION_LIMIT_REACHED")

    def _effective(self) -> dict[int, ChainEvent]:
        """Events by sequence, with each superseded payload replaced by its latest correction."""
        effective = {item.seq: item for item in self._events if item.event_type is not EventType.CORRECTION}
        for item in self._events:
            if item.event_type is EventType.CORRECTION:
                correction = item.payload
                assert isinstance(correction, Correction)
                original = effective[correction.supersedes_seq]
                effective[correction.supersedes_seq] = ChainEvent(
                    original.seq,
                    original.event_id,
                    original.event_type,
                    original.writer,
                    correction.payload,
                    original.recorded_at,
                )
        return effective

    def evidence(self) -> ExperimentEvidence:
        """Rebuild the verdict's inputs from the chain alone."""
        effective = [effective for _, effective in sorted(self._effective().items())]
        baseline = next((item.payload for item in effective if item.event_type is EventType.BASELINE_OBSERVED), None)
        approved = [item.payload for item in effective if item.event_type is EventType.ACTION_APPROVED]
        claims = [item.payload for item in effective if item.event_type is EventType.EXECUTION_CLAIMED]
        later = tuple(item.payload for item in effective if item.event_type is EventType.REOBSERVED)
        if baseline is None or not approved:
            raise ChainError("THE_CHAIN_HAS_NO_APPROVED_BASELINE_YET")
        assert isinstance(baseline, Observation)
        approved_target = approved[-1]
        assert isinstance(approved_target, ApprovedTarget)
        latest_claim = claims[-1] if claims else None
        assert latest_claim is None or isinstance(latest_claim, OwnerExecutionClaim)
        return ExperimentEvidence(
            original=baseline,
            approved=approved_target,
            execution_claim=latest_claim,
            observations=tuple(item for item in later if isinstance(item, Observation)),
        )

    def verdict(self, now: datetime) -> VerdictRecord:
        return evaluate(self.evidence(), now)

    def replay_matches(self) -> bool:
        """Replaying the chain reproduces the verdict it recorded, at the time it was recorded."""
        recorded = [item for item in self._events if item.event_type is EventType.VERDICT_ISSUED]
        if not recorded:
            return False
        last = recorded[-1]
        upto = EvidenceChain(self.relationship_id)
        for item in self._events:
            if item.seq >= last.seq:
                break
            upto._events.append(item)
        return upto.verdict(last.recorded_at) == last.payload
