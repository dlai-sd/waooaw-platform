# Implements: validation/evidence/wc229/wc229-financial-state-specification.md (IR3-13 to IR3-18: reference model of the financial states)
# Constitutional basis: C-059 (Implementation Traceability); C-089 (minimum margin)
"""Integer-paise reference model of the WC-229 financial states: exposure states, top-up lot recognition and refunds, and the floor test. It is a specification
check, not production code. It proves, over explicit scenarios, that every reservation is in exactly one exposure state, that carried lot revenue is recognised in
proportion to consumption, that a refund reduces revenue once, and that processing fees are separate costs. No model, network or spend.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_financial_state --check
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

CAP_FRACTION_NUM = 40  # cap increment is 40 percent of recognised lot revenue
CAP_FRACTION_DEN = 100


@dataclass(frozen=True)
class Reservation:
    ceiling: int  # reserved ceiling in paise
    actual: int  # settled actual of the completed part in paise
    state: str  # open | partial | uncertain | late | excess_marker
    expired: bool = False
    settled: bool = False


def exposure(r: Reservation) -> tuple[str, int]:
    """One state and one amount per reservation. Actual above the ceiling is excess; uncertain stays at its ceiling; a late settlement is its actual."""
    if r.state == "late":
        return "late", r.actual
    if r.state == "uncertain" or (r.expired and not r.settled):
        return "uncertain", r.ceiling
    if r.settled and r.actual > r.ceiling:
        return "excess", r.actual
    if r.settled:
        return "settled", r.actual
    if r.state == "partial":
        return "partial", r.actual + max(r.ceiling - r.actual, 0)
    return "open", r.ceiling


def total_exposure(rs: list[Reservation]) -> int:
    return sum(exposure(r)[1] for r in rs)


@dataclass
class Lot:
    paid: int  # paise
    units: int
    consumed: int = 0
    refunded_units: int = 0

    def recognised(self) -> int:
        return self.paid * self.consumed // self.units

    def cap_increment(self) -> int:
        return self.recognised() * CAP_FRACTION_NUM // CAP_FRACTION_DEN

    def refund_unused(self) -> int:
        unused = self.units - self.consumed - self.refunded_units
        amount = self.paid * unused // self.units
        self.refunded_units += unused
        return amount

    def net_revenue(self) -> int:
        return self.paid - self.paid * self.refunded_units // self.units


def refund_with_fee(principal: int, fee: int) -> dict[str, int]:
    """Refund principal reduces revenue; the processing fee is a separate cost."""
    return {"revenue_reduction": principal, "separate_cost": fee}


def check() -> list[str]:
    errors: list[str] = []

    def expect(name: str, got: object, want: object) -> None:
        if got != want:
            errors.append(f"{name}: got {got!r}, want {want!r}")

    rs = [
        Reservation(1000, 0, "open"),
        Reservation(1000, 400, "partial"),
        Reservation(1000, 0, "uncertain", expired=True),
        Reservation(1000, 700, "late"),
        Reservation(1000, 1300, "open", settled=True),
    ]
    states = [exposure(r)[0] for r in rs]
    expect("disjoint states", states, ["open", "partial", "uncertain", "late", "excess"])
    expect("total exposure", total_exposure(rs), 1000 + 1000 + 1000 + 700 + 1300)

    lot = Lot(paid=10000, units=100, consumed=30)
    expect("recognised proportional", lot.recognised(), 3000)
    expect("cap increment 40 percent", lot.cap_increment(), 1200)
    lot.consumed = 60
    expect("recognised after more use", lot.recognised(), 6000)
    refund = lot.refund_unused()
    expect("refund only the unused part", refund, 4000)
    expect("revenue reduced once", lot.net_revenue(), 6000)
    expect("recognised equals net revenue after full use and refund", lot.recognised(), lot.net_revenue())
    expect("second refund is zero", lot.refund_unused(), 0)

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
