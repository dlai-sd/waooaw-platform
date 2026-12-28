# Implements: work-contracts/WC-230-employment-lifecycle-corrections.md WC230-R005 (a top-up lot carries over while the hire lives; its unused part is refunded at termination in proportion to unused capacity; consumed capacity is not refunded)
# Constitutional basis: C-059, C-089
"""Top-up lots across the life of a hire: carry-over through renewals and the refund at termination.

Pure arithmetic over `meter.capacity_state.Lot`, which already holds the exact rules (cumulative flooring of recognised revenue, the rounding residual on the
refund side once, replay by event id). A period credit lapses at renewal; a top-up lot does not. At termination every still-open lot is closed out: what was
consumed stays recognised, the unused part is refunded, and recognised plus refunded equals the net amount paid exactly. The amounts are net of GST: the GST side
of a refund is a credit note, which waits for the tax adviser (WC230-S07). A top-up exists only where the customer-funded top-up switch is on; this module
makes no purchase and writes nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from meter.capacity_state import Lot


@dataclass(frozen=True)
class TopUpTermination:
    refunds_paise: dict[str, int]
    total_refund_paise: int
    recognised_paise: dict[str, int]


def carried_over(lots: Mapping[str, Lot]) -> dict[str, Lot]:
    """The lots a renewal leaves in force: every open one, untouched. Renewal never lapses, resizes or refunds a top-up."""
    return {lot_id: lot for lot_id, lot in lots.items() if not lot.closed}


def unused_units(lot: Lot) -> int:
    return 0 if lot.closed else lot.units - lot.consumed_units - lot.refunded_units


def terminate_topups(lots: Mapping[str, Lot], termination_event_id: str) -> TopUpTermination:
    """Close out every open lot at termination. Replaying the same termination refunds nothing again; a lot already closed is not refunded twice."""
    refunds: dict[str, int] = {}
    for lot_id in sorted(lots):
        refunds[lot_id] = lots[lot_id].close_out(f"{termination_event_id}:{lot_id}")
    return TopUpTermination(
        refunds,
        sum(refunds.values()),
        {lot_id: lots[lot_id].recognised_paise() for lot_id in sorted(lots)},
    )


__all__ = ["TopUpTermination", "carried_over", "terminate_topups", "unused_units"]
