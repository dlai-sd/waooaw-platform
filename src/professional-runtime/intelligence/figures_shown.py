# Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (which figures the owner was shown, reported to the ledger's owner)
# Constitutional basis: C-002, C-049, C-059, C-063
"""Which reconciled figures a delivered turn put in front of the owner, so a later correction of one of them is owed to the owner.

A turn shows a figure when a verified citation of the turn names a lesson that the platform derived from a reconciliation (`evidenceRef` is `ledger:<id>`).
Only citations the turn's own request carried can be verified, so nothing is claimed shown that the reasoner was not given. The report goes to the Business
Platform's signed route, which keeps only ids that are reconciliations of that relationship; it is idempotent there, so a repeat is harmless. A failed report is
retried a few times and then counted and logged, never raised into the turn: the owner's reply is not held back by bookkeeping."""

from __future__ import annotations

import logging
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

logger = logging.getLogger(__name__)

LEDGER_REF = "ledger:"
MAXIMUM_IDS = 50
ATTEMPTS = 3


def reconciliations_shown(cited: Collection[str], lessons: Sequence[Mapping[str, Any]]) -> list[str]:
    """The reconciliation ids behind the lessons the turn verifiably cited, in order, each once."""
    wanted = set(cited)
    found: list[str] = []
    for lesson in lessons:
        reference = lesson.get("evidenceRef")
        if (
            lesson.get("lessonId") in wanted
            and isinstance(reference, str)
            and reference.startswith(LEDGER_REF)
            and reference[len(LEDGER_REF) :].startswith("rc_")
        ):
            found.append(reference[len(LEDGER_REF) :])
    return list(dict.fromkeys(found))[:MAXIMUM_IDS]


def report(
    send: Callable[[str, Sequence[str]], None] | None,
    relationship_id: str,
    cited: Collection[str],
    lessons: Sequence[Mapping[str, Any]],
    counter: Callable[[str], None] | None = None,
) -> int:
    """Report the figures this turn showed. Returns how many ids were sent; zero when nothing was shown, nothing is wired, or every attempt failed."""
    ids = reconciliations_shown(cited, lessons)
    if send is None or not ids:
        return 0
    for attempt in range(ATTEMPTS):
        try:
            send(relationship_id, ids)
            return len(ids)
        except Exception as error:  # noqa: BLE001 - bookkeeping must never reach the owner's turn
            logger.warning("Figures-shown report failed (attempt %d): %s", attempt + 1, type(error).__name__)
    if counter is not None:
        counter("figures_shown_report_failed")
    return 0


__all__ = ["ATTEMPTS", "reconciliations_shown", "report"]
