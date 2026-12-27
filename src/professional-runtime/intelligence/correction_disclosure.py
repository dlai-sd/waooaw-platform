# Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (corrected figure disclosure)
# Constitutional basis: C-002, C-049, C-059
"""When a figure the owner was already shown is later corrected, say so, with the reason; when a figure was never shown, say nothing.

Pure functions over what the ledger records (a governed successor of a reconciliation names what it supersedes and why) and what the owner was shown (the
reconciliation ids that reached the owner in a turn). Nothing here reads a store, a clock or a model. A correction is disclosed once: a successor already
disclosed is not repeated, and a correction with no stated reason is withheld rather than disclosed with an invented one."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Correction:
    prediction_id: str
    original_reconciliation_id: str
    successor_reconciliation_id: str
    reason: str
    metric: str
    unit: str
    original_value: float
    corrected_value: float


def disclosures(
    corrections: Sequence[Correction], shown: Collection[str], already_disclosed: Collection[str] = ()
) -> list[dict[str, object]]:
    """The corrections to tell the owner about now: those whose original figure was shown to the owner, not yet disclosed, and carrying a reason."""
    seen = set(already_disclosed)
    shown_ids = set(shown)
    told: list[dict[str, object]] = []
    for correction in sorted(corrections, key=lambda c: (c.prediction_id, c.successor_reconciliation_id)):
        if (
            correction.original_reconciliation_id in shown_ids
            and correction.successor_reconciliation_id not in seen
            and correction.reason.strip()
        ):
            seen.add(correction.successor_reconciliation_id)
            told.append(
                {
                    "metric": correction.metric,
                    "unit": correction.unit,
                    "was": correction.original_value,
                    "now": correction.corrected_value,
                    "reason": correction.reason.strip(),
                    "supersedes": correction.original_reconciliation_id,
                    "reconciliationId": correction.successor_reconciliation_id,
                }
            )
    return told


def corrections_from_chain(
    links: Sequence[Mapping[str, str]], reconciliations: Mapping[str, Mapping[str, object]]
) -> list[Correction]:
    """Corrections from the ledger's chain rows (`reconciliationId`, `supersedesReconciliationId`, `reason`) and the reconciliations by id (`predictionId`,
    `metric`, `unit`, `actual`). A link whose original or successor is unknown is skipped: nothing is disclosed from half a record."""
    found: list[Correction] = []
    for link in links:
        original = reconciliations.get(link.get("supersedesReconciliationId", ""))
        successor = reconciliations.get(link.get("reconciliationId", ""))
        if original is None or successor is None:
            continue
        original_actual, corrected_actual = original.get("actual"), successor.get("actual")
        if not isinstance(original_actual, (int, float)) or not isinstance(corrected_actual, (int, float)):
            continue
        found.append(
            Correction(
                str(successor.get("predictionId", "")),
                str(link["supersedesReconciliationId"]),
                str(link["reconciliationId"]),
                str(link.get("reason", "")),
                str(successor.get("metric", "")),
                str(successor.get("unit", "")),
                float(original_actual),
                float(corrected_actual),
            )
        )
    return found
