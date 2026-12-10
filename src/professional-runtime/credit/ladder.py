"""The cost ladder: sketch before preview, preview before final, one controlled retry, then the owner's yes."""

# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §4.3 and §6 (LadderGuard)
# Implements: adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md decision 4
# Constitutional basis: C-051, C-058, C-088
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

PROCEED = "PROCEED"
NEEDS_OWNER_YES = "NEEDS_OWNER_YES"
DENY = "DENY"
FREE_RETRIES = 1


@dataclass(frozen=True)
class LadderVerdict:
    decision: str
    reason: str = "NONE"


def check(
    ladder: Mapping[str, Any] | None,
    approved: Callable[[str], bool],
) -> LadderVerdict:
    """A pure function over artifact states, run before any reserve. ``approved`` says whether the platform holds that artifact as approved for this relationship.

    An id typed by a skill is only a claim: it counts when the platform confirms it. The ceilings of an item and of a month are
    WBE's to enforce atomically in reserve; they are read from the Pricing records and are not decided here.
    """
    if not ladder:
        return LadderVerdict(PROCEED)
    rung = ladder["rung"]
    sketch, preview = ladder.get("approvedSketchArtifactId"), ladder.get("approvedPreviewArtifactId")
    if rung == "preview" and not ladder.get("simple") and not (sketch and approved(sketch)):
        return LadderVerdict(DENY, "LADDER_NOT_SATISFIED")
    if rung == "final" and not (preview and approved(preview)):
        return LadderVerdict(DENY, "LADDER_NOT_SATISFIED")
    if int(ladder.get("retryNumber", 0)) > FREE_RETRIES:
        return LadderVerdict(NEEDS_OWNER_YES, "SECOND_RETRY")
    return LadderVerdict(PROCEED)
