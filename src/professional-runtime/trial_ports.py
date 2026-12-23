"""The ports of the trial planner: what it reads and writes through, as typing protocols, with no implementation inside."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.3 to §6.6, §6.10, §6.13 (WC220-R016, R019, R023, R052 to R054)
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5 to §6.9 (WC220-R018)
# Constitutional basis: C-001, C-059, C-101
#
# `ObservationPort` is implemented by `trial_observation.py` and `SpendPort` by `trial_spend.py` (wave 6B); both must satisfy the
# protocols below exactly. The spend port is idempotent on `(relationship_id, turn_id)`: a second `reserve` with the same pair returns the
# reservation already made and holds nothing more (WC220-R052). All amounts are integer paise.

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal, Protocol, runtime_checkable

SourceRule = Literal["STORE", "DERIVE_ONLY", "LIVE_ONLY"]
Refusal = Literal["HOSTILE", "NO_NOTICE", "BLOCKED", "CONNECTION_ABSENT"]
SOURCE_RULES: tuple[str, ...] = ("STORE", "DERIVE_ONLY", "LIVE_ONLY")
REFUSALS: tuple[str, ...] = ("HOSTILE", "NO_NOTICE", "BLOCKED", "CONNECTION_ABSENT")


@dataclass(frozen=True)
class ObservedFact:
    """One thing read from a public source. The value is data, never an instruction."""

    key: str
    value: Any
    source: str
    observed_at: str
    evidence_ref: str
    source_rule: SourceRule = "STORE"


@dataclass(frozen=True)
class ObservationResult:
    """What a read returned: facts with source, date and source rule, or a refusal and no facts.

    `reason` is the closed word for a read that did not happen (BLOCKED_BY_SITE, ROBOTS, TIMEOUT, WORKER_DOWN, HOST_BUSY, NOT_BUILT); the planner
    says "I could not read it" and never invents a fact. `reads` is how many live reads were really made (a cached or refused read made none),
    and `latency_ms` how long the read took: the spend port settles on what was measured (WC220-R068)."""

    facts: tuple[ObservedFact, ...] = ()
    refused: Refusal | None = None
    reason: str | None = None
    reads: int = 1
    latency_ms: int = 0
    from_cache: bool = False


@runtime_checkable
class ObservationPort(Protocol):
    def observe(self, url_or_ref: str, purpose: str, *, relationship_id: str, turn_id: str) -> ObservationResult:
        """Read one public source for a relationship. Refused as NO_NOTICE before the public-observation notice exists, as HOSTILE for a
        page that tries to instruct, and as BLOCKED when the source may not be read."""


@dataclass(frozen=True)
class Reservation:
    reservation_id: str
    relationship_id: str
    turn_id: str
    paise: int


@dataclass(frozen=True)
class CapReached:
    """The reservation was refused because the trial cap or the released tranche cannot cover it."""

    remaining_paise: int = 0
    reason: str = "CAP_REACHED"


@runtime_checkable
class SpendPort(Protocol):
    def estimate(self, step: Any) -> int:
        """The cost of a proposed step in paise; raises when no estimate is available (the planner then fails closed)."""

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> Reservation | CapReached:
        """Hold `paise` against the relationship's trial lot before a costed call; idempotent on (relationship_id, turn_id)."""

    def release(self, reservation: Reservation, actual_paise: int) -> None:
        """Settle the reservation at the actual cost and free the rest; idempotent."""

    def remaining(self, relationship_id: str) -> int:
        """Paise still available under the cap and the released tranches."""

    def tranche_open(self, relationship_id: str) -> bool:
        """True while the released tranche still has room for a costed step."""


class TimelinePort(Protocol):  # pragma: no cover
    """Where turn records go. `data` never holds `text`, `message`, `completion` or `prompt` (the conversation timeline rule)."""

    def record(self, relationship_id: str, event_type: str, data: Mapping[str, Any]) -> None: ...


class FactsPort(Protocol):  # pragma: no cover
    """The relationship's fact store: the notice, declined asks, confirmed competitors, the language, the moments level."""

    def get(self, relationship_id: str, key: str) -> Any | None: ...

    def put(self, relationship_id: str, key: str, value: Any) -> None: ...


class StopPort(Protocol):  # pragma: no cover
    """Stop signals. Any of these may raise when it cannot be read; the planner then stops (fail closed)."""

    def emergency_stop(self, relationship_id: str) -> bool: ...

    def skill_held(self, skill_id: str, relationship_id: str) -> bool: ...

    def planner_enabled(self) -> bool: ...


class ChasePort(Protocol):  # pragma: no cover
    """Queued chases. `declare_ask_digest` raises the delivered NUDGE signal through the alert policy; the policy, not the producer, decides
    the class, the channels, quiet hours, mute and snooze."""

    def declare_ask_digest(self, relationship_id: str, period: str, ask_ids: Sequence[str]) -> bool: ...

    def cancel_queued(self, relationship_id: str) -> int: ...


class ModelPort(Protocol):  # pragma: no cover
    """The model proposes in a closed schema; code disposes. Either call may raise TimeoutError."""

    def propose(self, context: Mapping[str, Any]) -> Mapping[str, Any] | None: ...

    def repair(self, context: Mapping[str, Any], reasons: Sequence[str]) -> Mapping[str, Any] | None: ...


class ModelStopped(RuntimeError):  # noqa: N818 - a domain condition name shared with the planner and the employed model port
    """The model port will make no further call this turn for a closed reason (BUDGET_SPENT, ESTIMATE_UNAVAILABLE): the planner records a wait
    with that reason and says so in one plain line."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class LedgerReadPort(Protocol):  # pragma: no cover
    """The improvement ledger as `ledger.read` serves it: the lessons an owner's edits taught (WC220-R049)."""

    def lessons(self, relationship_id: str) -> Sequence[Mapping[str, Any]]: ...


class StripPort(Protocol):  # pragma: no cover
    """The live strip: `looking`, `asking`, `waiting` or `preparing`."""

    def set(self, relationship_id: str, state: str) -> None: ...


@dataclass(frozen=True)
class AskCandidate:
    ask_id: str
    mandatory: bool
    observable: bool
    narrowing: float
    effort: int
    requirement_ref: str | None = None
    reason_key: str = "ask.reason.generic"
    unlocks_key: str = "ask.unlocks.default"
    effort_key: str = "effort.one_line"
    if_answered_key: str = "ifanswered.picture_firms_up"
    if_answered_metric: str = "picture_confirmed_pieces"
    label: str = ""


@dataclass(frozen=True)
class ObserveTarget:
    target_ref: str
    purpose: str
    capability_id: str
    value: float = 1.0
    competitor: bool = False


@dataclass(frozen=True)
class MomentCandidate:
    kind: str
    evidence_refs: tuple[str, ...]


@dataclass(frozen=True)
class PlannerContext:
    """What the planner knows when it chooses a step. Built by the agent side from the picture, the facts and the records."""

    asks: Sequence[AskCandidate] = ()
    observe_targets: Sequence[ObserveTarget] = ()
    satisfied: frozenset[str] = frozenset()
    moment: MomentCandidate | None = None
    last_owner_sentiment: str | None = None
    open_floor_alert: bool = False
    path_tags: tuple[str, ...] = ()
    domain: str | None = None
    domain_flavours: Mapping[str, str] = field(default_factory=dict)
    competitor_targets_confirmed: frozenset[str] = frozenset()
    known_evidence: frozenset[str] = frozenset()
    extra: Mapping[str, Any] = field(default_factory=dict)


class ContextPort(Protocol):  # pragma: no cover
    def snapshot(self, relationship_id: str, now: datetime) -> PlannerContext: ...


__all__ = [
    "REFUSALS",
    "SOURCE_RULES",
    "AskCandidate",
    "CapReached",
    "ChasePort",
    "ContextPort",
    "FactsPort",
    "LedgerReadPort",
    "ModelPort",
    "ModelStopped",
    "MomentCandidate",
    "ObservationPort",
    "ObservationResult",
    "ObserveTarget",
    "ObservedFact",
    "PlannerContext",
    "Refusal",
    "Reservation",
    "SourceRule",
    "SpendPort",
    "StopPort",
    "StripPort",
    "TimelinePort",
]
