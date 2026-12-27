# Implements: validation/evidence/wc229/wc229-financial-state-specification.md (IR3-13 to IR3-18, RC-06, RC-07: reference model of the financial states)
# Constitutional basis: C-059 (Implementation Traceability); C-089 (minimum margin)
"""Integer-paise reference model of the WC-229 financial states. It is a specification check, not production code.

Exposure of a reservation = actual incurred + remaining unresolved maximum, never the ceiling alone and never both a ceiling and an actual for the same
cost. Settlement and late settlement replace the unresolved maximum with the actual; they never add to it. Overrun above the ceiling is reported as excess
but is part of incurred, so it is counted once.

Lots recognise revenue by cumulative flooring: recognised(c) = net_paid * c // units, so per-period increments telescope and the total over all
consumption is exact. Rounding residual at close-out goes to the refund side (favours the customer) and is allocated once. Events carry ids; replay of
an applied event id changes nothing. Revenue and cap are computed on the net (GST-exclusive) amount of the invoice, never the gross payment.

No model, network or spend.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_financial_state --check
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field, replace

CAP_NUM = 40  # the cap increment is 40 percent of recognised lot revenue
CAP_DEN = 100


@dataclass(frozen=True)
class Reservation:
    ceiling: int  # authorised ceiling in paise
    incurred: int = 0  # actual cost incurred so far, known
    unresolved_max: int = 0  # remaining unresolved maximum, bounded independently of the actual
    state: str = "open"  # open | partial | uncertain | settled | late_settled


def exposure(r: Reservation) -> int:
    """Actual incurred plus the remaining unresolved maximum."""
    return r.incurred + r.unresolved_max


def excess(r: Reservation) -> int:
    """Incurred above the ceiling; reported separately, already inside incurred."""
    return max(r.incurred - r.ceiling, 0)


def open_reservation(ceiling: int) -> Reservation:
    return Reservation(ceiling=ceiling, unresolved_max=ceiling)


def record_partial(r: Reservation, incurred_now: int, remaining_max: int) -> Reservation:
    """Part of the work is done: incurred_now is added; the remainder is bounded by remaining_max (set by the caller, never inferred)."""
    return replace(r, incurred=r.incurred + incurred_now, unresolved_max=remaining_max, state="partial")


def expire_unknown(r: Reservation) -> Reservation:
    """Expiry with an unknown outcome keeps the unresolved maximum; nothing is released."""
    return replace(r, state="uncertain")


def settle(r: Reservation, actual_remaining: int) -> Reservation:
    """Settlement or late settlement of the unresolved part: the maximum is replaced by the actual, never added to it."""
    state = "late_settled" if r.state == "uncertain" else "settled"
    return replace(r, incurred=r.incurred + actual_remaining, unresolved_max=0, state=state)


def total_exposure(rs: list[Reservation]) -> int:
    return sum(exposure(r) for r in rs)


def gst_split(gross: int, rate_bp: int) -> tuple[int, int]:
    """Net and GST of an invoice, GST half-up once per invoice (rate_bp in basis points)."""
    gst = (gross * rate_bp * 2 + (10000 + rate_bp)) // (2 * (10000 + rate_bp))
    return gross - gst, gst


@dataclass
class Lot:
    gross_paid: int
    units: int
    rate_bp: int = 1800
    consumed: int = 0
    refunded: int = 0  # paise refunded in net terms
    closed: bool = False
    applied: set[str] = field(default_factory=set)

    @property
    def net_paid(self) -> int:
        return gst_split(self.gross_paid, self.rate_bp)[0]

    def recognised_cum(self, consumed: int | None = None) -> int:
        c = self.consumed if consumed is None else consumed
        return self.net_paid * c // self.units

    def consume(self, event_id: str, units: int) -> int:
        """Consume units; returns the revenue increment for this period (telescoping, never double counted)."""
        if event_id in self.applied:
            return 0
        self.applied.add(event_id)
        before = self.recognised_cum()
        self.consumed += units
        return self.recognised_cum() - before

    def cap_increment(self) -> int:
        return self.recognised_cum() * CAP_NUM // CAP_DEN

    def earmark(self, consumed_plus_reserved: int) -> int:
        """Authority to reserve work before consumption: the cap share of the funded units, from the funded amount and not from recognition.
        It equals the cap increment once those units are consumed, so converting an earmark to recognised revenue adds nothing twice."""
        return self.recognised_cum(consumed_plus_reserved) * CAP_NUM // CAP_DEN

    def partial_refund(self, event_id: str, units: int) -> int:
        """Refund of unused units now (net terms): cumulative floor over refunded units from the unused end."""
        if event_id in self.applied or self.closed:
            return 0
        self.applied.add(event_id)
        unused = self.units - self.consumed
        already_units = self._refunded_units
        take = min(units, unused - already_units)
        before = self.net_paid * already_units // self.units
        self._refunded_units = already_units + take
        amount = self.net_paid * self._refunded_units // self.units - before
        self.refunded += amount
        return amount

    _refunded_units: int = 0

    def close_out(self, event_id: str) -> int:
        """Refund the rest of the unused part. The rounding residual goes to the refund side so recognised + refunded = net paid exactly."""
        if event_id in self.applied or self.closed:
            return 0
        self.applied.add(event_id)
        self.closed = True
        remaining = self.net_paid - self.recognised_cum() - self.refunded
        self.refunded += remaining
        return remaining

    def net_revenue(self) -> int:
        return self.net_paid - self.refunded


def refund_with_fee(principal: int, fee: int) -> dict[str, int]:
    """Refund principal reduces revenue; the processing fee is a separate cost."""
    return {"revenue_reduction": principal, "separate_cost": fee}


def check() -> list[str]:
    errors: list[str] = []

    def expect(name: str, got: object, want: object) -> None:
        if got != want:
            errors.append(f"{name}: got {got!r}, want {want!r}")

    # Exposure: open, partial with an independently bounded remainder, uncertain, overrun, late settlement.
    r = open_reservation(1000)
    expect("open exposure", exposure(r), 1000)
    r = record_partial(r, 400, 500)  # remainder bounded at 500, below ceiling minus incurred (600): independent bound
    expect("partial exposure is incurred plus remaining max", exposure(r), 900)
    r2 = expire_unknown(r)
    expect("expiry keeps exposure", exposure(r2), 900)
    over = record_partial(open_reservation(1000), 1300, 200)  # overrun: incurred above the ceiling
    expect("overrun exposure counts the actual once", exposure(over), 1500)
    expect("overrun excess", excess(over), 300)
    late = settle(expire_unknown(over), 150)
    expect("late settlement replaces the maximum", exposure(late), 1450)
    expect("late settlement state", late.state, "late_settled")
    big_late = settle(expire_unknown(over), 900)  # actual above the unresolved maximum
    expect("late actual above the maximum raises exposure to the actual", exposure(big_late), 2200)
    expect("settled has no unresolved maximum", big_late.unresolved_max, 0)
    expect("total exposure", total_exposure([open_reservation(1000), r, over]), 1000 + 900 + 1500)
    expect("settlement never adds to the maximum", exposure(settle(r, 500)), 900)

    # The rounding case from review: paid 100, 3 units, 1 consumed, rate 0 (net equals gross).
    lot = Lot(gross_paid=100, units=3, rate_bp=0)
    expect("recognised after one unit", lot.consume("e1", 1), 33)
    expect("replayed event is a no-op", lot.consume("e1", 1), 0)
    expect("close-out refund takes the residual", lot.close_out("c1"), 67)
    expect("recognised plus refunded is net paid", lot.recognised_cum() + lot.refunded, 100)
    expect("retained revenue equals recognised", lot.net_revenue(), 33)
    expect("close-out is idempotent", lot.close_out("c1"), 0)

    # Multi-period consumption telescopes exactly.
    lot = Lot(gross_paid=1000, units=7, rate_bp=0)
    parts = [lot.consume(f"p{i}", u) for i, u in enumerate([1, 2, 1, 3])]
    expect("increments sum to the total", sum(parts), 1000)
    expect("total recognised", lot.recognised_cum(), 1000)
    expect("full use leaves nothing to refund", lot.close_out("c"), 0)

    # GST: recognition and cap on net, once per invoice.
    lot = Lot(gross_paid=11800, units=10, rate_bp=1800)
    expect("net paid is GST exclusive", lot.net_paid, 10000)
    lot.consume("a", 5)
    expect("cap increment on net revenue", lot.cap_increment(), 2000)

    # Partial refund then more consumption then close-out: sums stay exact and the retained part never goes negative.
    lot = Lot(gross_paid=100, units=3, rate_bp=0)
    lot.consume("a", 1)
    expect("partial refund of one unit", lot.partial_refund("r1", 1), 33)
    expect("replayed partial refund is a no-op", lot.partial_refund("r1", 1), 0)
    expect("close-out takes the remaining residual", lot.close_out("c"), 34)
    expect("all paise accounted", lot.recognised_cum() + lot.refunded, 100)
    expect("retained revenue", lot.net_revenue(), 33)

    # A funded lot can reserve before consumption without circular authority: the earmark equals the cap once consumed.
    lot = Lot(gross_paid=11800, units=10, rate_bp=1800)
    earmark = lot.earmark(4)
    lot.consume("x", 4)
    expect("earmark equals the cap increment after consumption", earmark, lot.cap_increment())
    expect("reservation before consumption adds no revenue", Lot(gross_paid=11800, units=10).recognised_cum(), 0)

    expect("refund and fee are separate", refund_with_fee(4000, 59), {"revenue_reduction": 4000, "separate_cost": 59})
    return errors


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.parse_args(argv)
    errors = check()
    print("financial-state reference model: " + ("PASS" if not errors else "FAIL"))
    for e in errors:
        print(" - " + e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
