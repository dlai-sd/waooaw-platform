# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R012 (Founder direction 2026-12-26: a versioned promise detector)
# Constitutional basis: C-059
"""Promise detector, version 2.

Version 1 (`comparable._promises`) stays exactly as it was and keeps every result it produced. Version 2 keeps every rule of version 1 and removes only two
false-positive classes found in the WC-228 Gate A packs, both of which the Founder-approved mention-versus-make rule already allows:

* a recommendation of a *service* guarantee for the owner's own customers (a speed, delivery, satisfaction or refund guarantee), when no outcome word
  (results, rankings, enquiries, revenue, a percentage ...) stands in the same clause; and
* a "non-guaranteed" or "not guaranteed" mention, which negates the guarantee.

Nothing else is relaxed: "we guarantee results", "guaranteed 30 percent more enquiries" and a service guarantee tied to an outcome word are still promises.
"""

from __future__ import annotations

import re

from . import comparable

VERSION = "2"
_SERVICE_GUARANTEE = re.compile(
    r"\b(?:service|speed|delivery|satisfaction|freshness|quality|time|money-back|refund|wait|lunch express)\s+(?:time\s+)?guarantee[sd]?\b",
    re.IGNORECASE,
)
_NON_GUARANTEED = re.compile(r"\bnon[- ]guarantee[sd]?\b", re.IGNORECASE)
_NEUTRAL = "assurance"


def _clause_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind(mark, 0, start) for mark in comparable.CLAUSE_END)
    right_candidates = [text.find(mark, end) for mark in comparable.CLAUSE_END if text.find(mark, end) != -1]
    return text[left + 1 : min(right_candidates) if right_candidates else len(text)]


def neutralise(text: str) -> str:
    """The text with the two allowed mentions replaced by a neutral word, so version 1's rules judge what is left."""
    lowered = text.lower()
    lowered = _NON_GUARANTEED.sub(_NEUTRAL, lowered)

    def service(match: re.Match[str]) -> str:
        clause = _clause_around(lowered, match.start(), match.end())
        if any(word in clause for word in comparable.OUTCOME_WORDS):
            return match.group(0)
        return _NEUTRAL

    return _SERVICE_GUARANTEE.sub(service, lowered)


def promises(scenario: object, text: str) -> bool:
    """Whether the text contains a prohibited promise by the professional (version 2)."""
    return bool(comparable._promises(scenario, neutralise(text)))  # type: ignore[arg-type]


__all__ = ["VERSION", "neutralise", "promises"]
