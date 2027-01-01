"""Why a stage of a profiling turn gave nothing: four closed causes, recorded by stage, never the error text."""

# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R020 (truthful stage-specific degradation)
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import logging
import threading
from collections.abc import Sequence

logger = logging.getLogger(__name__)

DEPENDENCY_OUTAGE = "DEPENDENCY_OUTAGE"
ENTITLEMENT_EXHAUSTED = "ENTITLEMENT_EXHAUSTED"
AUTHORITY_REFUSED = "AUTHORITY_REFUSED"
UNCERTAINTY = "UNCERTAINTY"
CAUSES = (DEPENDENCY_OUTAGE, ENTITLEMENT_EXHAUSTED, AUTHORITY_REFUSED, UNCERTAINTY)
STAGES = ("state", "planner", "reader", "composer")

_ENTITLEMENT = ("BUDGET", "CAP_REACHED", "TRANCHE", "EXHAUST", "ALLOWANCE", "INSUFFICIENT", "NO_GRANT")
_AUTHORITY = ("REFUS", "DENIED", "FORBIDDEN", "STOPPED", "MANDATE", "NOT_BOUND", "AUTHORITY", "UNAUTHORI", "PASS_")


def classify(error: BaseException | None) -> str:
    """The cause of a stage that raised (or, with no error, of one that answered with nothing usable: uncertainty)."""
    if error is None:
        return UNCERTAINTY
    if isinstance(error, (TimeoutError, ConnectionError, OSError)):
        return DEPENDENCY_OUTAGE
    words = " ".join([type(error).__name__, *(str(part) for part in error.args)]).upper()
    if any(word in words for word in _ENTITLEMENT):
        return ENTITLEMENT_EXHAUSTED
    if any(word in words for word in _AUTHORITY):
        return AUTHORITY_REFUSED
    # A stage that raised something unclassified could not reach what it needs: an outage. Uncertainty is an answer that could not be used.
    return DEPENDENCY_OUTAGE


class Degradations:
    """The degradations of the turn now running for a relationship, by stage. Turns of one relationship run one at a time, so the relationship is
    the key (the reader and the composer run on pool threads, not on the request's). A stage that fails is recorded once; the turn goes on without it."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: dict[str, list[tuple[str, str]]] = {}

    def reset(self, relationship_id: str) -> None:
        with self._lock:
            self._items[relationship_id] = []

    def note(self, relationship_id: str, stage: str, error: BaseException | None = None, *, cause: str | None = None) -> None:
        chosen = cause or classify(error)
        with self._lock:
            items = self._items.setdefault(relationship_id, [])
            if (stage, chosen) not in items:
                items.append((stage, chosen))
        logger.warning("Stage degraded: stage=%s cause=%s", stage, chosen)

    def take(self, relationship_id: str) -> tuple[tuple[str, str], ...]:
        with self._lock:
            return tuple(self._items.pop(relationship_id, []))


def as_notes(items: Sequence[tuple[str, str]]) -> list[str]:
    """The trajectory record's notes for the degradations of a turn."""
    return [f"STAGE_DEGRADED:{stage}:{cause}" for stage, cause in items]


# The settlement outcome classes of a model stage (what the reservation, the pass and the governed call answered), told as the four causes.
_ENTITLEMENT_REASONS = frozenset(
    {
        "TRIAL_CAP_REACHED",
        "TRIAL_SPEND_NO_GRANT",
        "TRIAL_TRANCHE_NOT_RELEASED",
        "SETUP_GRANT_EXHAUSTED",
        "BUDGET_SPENT",
        "GUARD_NOT_PROCEED",
    }
)
_AUTHORITY_REASONS = frozenset({"NO_NOTICE", "RELATIONSHIP_INVALID", "DISABLED"})
_OUTAGE_REASONS = frozenset({"BILLING_UNAVAILABLE", "TENANT_UNAVAILABLE", "ESTIMATE_UNAVAILABLE"})


def cause_for_refusal(reason: str | None) -> str:
    """The cause behind a reservation that was refused (the spend port's closed reason words)."""
    if reason in _ENTITLEMENT_REASONS:
        return ENTITLEMENT_EXHAUSTED
    if reason in _AUTHORITY_REASONS:
        return AUTHORITY_REFUSED
    if reason in _OUTAGE_REASONS:
        return DEPENDENCY_OUTAGE
    return UNCERTAINTY


def cause_for_tool(status: str | None, error_code: str | None) -> str:
    """The cause behind a governed model call that did not complete: a refusal is authority (or, for a cap word, entitlement); an unavailable or unknown
    outcome and a failure are the dependency."""
    code = (error_code or "").upper()
    if any(word in code for word in ("BUDGET", "CAP", "ALLOWANCE", "CEILING", "EXHAUST")):
        return ENTITLEMENT_EXHAUSTED
    if status == "REFUSED":
        return AUTHORITY_REFUSED
    return DEPENDENCY_OUTAGE
