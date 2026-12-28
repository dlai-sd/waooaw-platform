# P6.11 bounded CBA decision item: the period of a top-up earmark

Governing authority (not reopened): financial-state specification section 4 (net basis; recognition `net_paid * c // units` cumulatively; cap increment is 40 percent of recognised revenue; a funded lot may
earmark capacity for a reservation, equal to the cap share of the funded units, taken from the funded amount and not from recognition; when the units are consumed the earmark equals the cap increment so
nothing is recognised or capped twice), ADR-066 Addendum 1 (period cost cap as append-only entries, exposure of a reservation, sum under an advisory lock), and the existing `meter/period_cost_cap.py`
and `payment/topup_lifecycle.py`. The cap is held per period (`period_start`, `period_end`); the exposure query attributes a reservation to the period containing `reserved_at`.

## What is settled and implemented
Net basis, cumulative recognition, the 40 percent share, the rounding residual to the refund side, replay by event id, and the entry sources `TOP_UP_EARMARK` and `TOP_UP_RECOGNITION` exist.

## The unresolved point
The specification states the earmark and the recognition are equal and never counted twice, but it is silent on which **period** holds the earmark when the reservation and the consumption fall in different periods.

Example. A lot: gross 11,800 paise (18 percent GST), net 10,000, 100 units. The owner's reservation on the last day of period P1 earmarks 10 units: cap share `40% * (10,000 * 10 // 100) = 400` paise,
written to P1 (the period of `reserved_at`). The work settles on the first day of P2, consuming 8 units: recognised `10,000 * 8 // 100 = 800`, cap increment `320`, which belongs to P2.

- Reading A (earmark stays in P1): P1 holds 400 and P2 holds 320; total 720 for 8 units, against the specified 320. The earmark is counted twice across periods.
- Reading B (earmark is reversed in P1 and recognised in P2): P1 net 0 after a `-400` reversal, P2 holds 320. Total 320, exact. A reservation that is released unused reverses the whole 400.
- Reading C (earmark moves to P2): not possible, P2 may not exist when the reservation is made.

## Recommended resolution
Reading B. The earmark is an append-only entry in the period of `reserved_at` (source `TOP_UP_EARMARK`); settlement or release writes a reversing entry of the same event family in that same period for exactly
the earmark, and the recognition entry (source `TOP_UP_RECOGNITION`) in the period of settlement. This keeps every entry append-only, keeps the specification's equality (earmark equals cap increment when the
units are consumed in one period: reversal and recognition then net to the same period total), and leaves the period sums replay-safe. It needs no change to a settled rule.

## Effect of waiting
Top-up lots are persisted and closed out at termination but their earmarks and recognitions are not yet written to the cap, so a top-up cannot yet fund a reservation. Nothing is spent or capped wrongly in the
meantime: the shared cap simply does not include top-ups.

## Decision (Founder, 28 Dec 2026): Reading B accepted, with safeguards
Earmark and its reversal in the reservation period; consumed top-up revenue and its permanent cap increment in the settlement period; coverage of incurred costs and unresolved exposure preserved through the transition; settlement, recognition and reversal atomic; existing refund, termination and cap-adjustment rules applied without erasing incurred costs or overriding ceilings; 60 percent margin control and no double counting preserved.

Implemented in `src/billing-engine/meter/top_up_cap.py` (IMPLEMENTED_UNVERIFIED): one transaction under both period locks; recognition written before reversal; the whole step is refused (`HELD_COVERAGE`, nothing written) when the reservation period's cap after the reversal would not cover its incurred costs and unresolved exposure; a release recognises nothing; replay by event id. The exposure query is now one shared function (`period_exposure_paise`) used by the reserve decision and by the settlement.

Precise open conflict (no policy invented): when a settlement moves cap from period P1 to P2 and P1 already carries incurred cost that the earmark covered, the approved rules say neither whether P1 keeps that cover nor who funds it. The implementation holds the earmark (HELD_COVERAGE) until the existing governed exposure resolution applies. Not yet wired: the reserve-and-settle callers (a top-up cannot yet fund a reservation) and a retry/alert for held steps. Tests authored, unexecuted: `tests/billing-engine/test_wc229_top_up_cap_postgres.py` (needs the harness fixtures `session` and `uncovered_exposure`).
