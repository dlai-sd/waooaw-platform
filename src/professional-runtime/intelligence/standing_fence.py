# Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decision 10 (WC-229)
# Constitutional basis: C-001, C-023
"""The effect-boundary fence of an autonomous turn. The route that runs the turn sets a fence for the thread it runs on; each place that would create an
effect (registering a proposal) asks it first. It only reads a flag Business Platform sets by asking the runtime to cancel the dispatch, so it is never
authority: it can stop work, it cannot allow any."""

from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar

STANDING_REVOKED = "STANDING_AUTHORITY_REVOKED"

_FENCE: ContextVar[Callable[[], bool] | None] = ContextVar("standing_turn_fence", default=None)


def set_fence(is_revoked: Callable[[], bool] | None) -> None:
    _FENCE.set(is_revoked)


def revoked() -> bool:
    """True when the running turn belongs to a dispatch that has been told to stop. A turn that is not an autonomous one has no fence and is never stopped here."""
    fence = _FENCE.get()
    return fence is not None and fence()
