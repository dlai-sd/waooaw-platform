# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11: exposure and top-up lot arithmetic)
# Constitutional basis: C-059, C-089
"""Integer-paise exposure and top-up lot arithmetic for pooled capacity (financial-state specification sections 3 and 4).

Pure functions and frozen records: no database, clock or network. Nothing here is wired into reserve or settle yet; wiring waits for the ADR-066 addendum and
the P6.8 spike. The rules:

* exposure of a reservation is actual incurred plus the remaining independently bounded unresolved maximum; settlement and late settlement replace the
  maximum with the actual and never add to it; overrun above the ceiling is reported as excess and is already inside incurred, so it is counted once;
* a top-up lot recognises net (GST-exclusive) revenue by cumulative flooring, so period increments telescope and the total is exact; the cap increment is
  40 percent of recognised revenue; the rounding residual goes to the refund side once; events carry ids so replay changes nothing."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

CAP_NUMERATOR = 40
CAP_DENOMINATOR = 100


@dataclass(frozen=True)
class Reservation:
    ceiling_paise: int
    incurred_paise: int = 0
    unresolved_max_paise: int = 0
    state: str = "open"  # open | partial | uncertain | settled | late_settled


def exposure_paise(reservation: Reservation) -> int:
    return reservation.incurred_paise + reservation.unresolved_max_paise


def excess_paise(reservation: Reservation) -> int:
    return max(reservation.incurred_paise - reservation.ceiling_paise, 0)


def open_reservation(ceiling_paise: int) -> Reservation:
    if ceiling_paise < 0:
        raise ValueError("a ceiling cannot be negative")
    return Reservation(ceiling_paise, 0, ceiling_paise)


def record_partial(reservation: Reservation, incurred_now_paise: int, remaining_max_paise: int) -> Reservation:
    if incurred_now_paise < 0 or remaining_max_paise < 0:
        raise ValueError("amounts cannot be negative")
    return replace(
        reservation,
        incurred_paise=reservation.incurred_paise + incurred_now_paise,
        unresolved_max_paise=remaining_max_paise,
        state="partial",
    )


def expire_unknown(reservation: Reservation) -> Reservation:
    """Expiry with an unknown outcome keeps the unresolved maximum; nothing is released."""
    return replace(reservation, state="uncertain")


def settle(reservation: Reservation, actual_remaining_paise: int) -> Reservation:
    state = "late_settled" if reservation.state == "uncertain" else "settled"
    return replace(
        reservation,
        incurred_paise=reservation.incurred_paise + actual_remaining_paise,
        unresolved_max_paise=0,
        state=state,
    )


def total_exposure_paise(reservations: list[Reservation]) -> int:
    return sum(exposure_paise(r) for r in reservations)


def gst_split_paise(gross_paise: int, rate_basis_points: int) -> tuple[int, int]:
    """Net and GST of one invoice; GST rounds half up once."""
    gst = (gross_paise * rate_basis_points * 2 + (10000 + rate_basis_points)) // (2 * (10000 + rate_basis_points))
    return gross_paise - gst, gst


@dataclass
class Lot:
    gross_paid_paise: int
    units: int
    rate_basis_points: (
        int  # the tax rate of the invoice, always stated by the caller from configuration: no rate is assumed here (WC229-R049)
    )
    consumed_units: int = 0
    refunded_paise: int = 0
    refunded_units: int = 0
    closed: bool = False
    applied_events: set[str] = field(default_factory=set)

    @property
    def net_paid_paise(self) -> int:
        return gst_split_paise(self.gross_paid_paise, self.rate_basis_points)[0]

    def recognised_paise(self, consumed_units: int | None = None) -> int:
        units = self.consumed_units if consumed_units is None else consumed_units
        return self.net_paid_paise * units // self.units

    def consume(self, event_id: str, units: int) -> int:
        """Revenue increment for this consumption (telescoping); a replayed event adds nothing."""
        if event_id in self.applied_events or self.closed:
            return 0
        self.applied_events.add(event_id)
        before = self.recognised_paise()
        self.consumed_units += units
        return self.recognised_paise() - before

    def cap_increment_paise(self) -> int:
        return self.recognised_paise() * CAP_NUMERATOR // CAP_DENOMINATOR

    def earmark_paise(self, consumed_plus_reserved_units: int) -> int:
        """Authority to reserve before consumption: the cap share of the funded units, taken from the funded amount and not from recognition."""
        return self.recognised_paise(consumed_plus_reserved_units) * CAP_NUMERATOR // CAP_DENOMINATOR

    def partial_refund(self, event_id: str, units: int) -> int:
        if event_id in self.applied_events or self.closed:
            return 0
        self.applied_events.add(event_id)
        take = min(units, self.units - self.consumed_units - self.refunded_units)
        before = self.net_paid_paise * self.refunded_units // self.units
        self.refunded_units += take
        amount = self.net_paid_paise * self.refunded_units // self.units - before
        self.refunded_paise += amount
        return amount

    def close_out(self, event_id: str) -> int:
        """Refund the rest of the unused part; the rounding residual goes to the refund side so recognised plus refunded equals net paid exactly."""
        if event_id in self.applied_events or self.closed:
            return 0
        self.applied_events.add(event_id)
        self.closed = True
        remaining = self.net_paid_paise - self.recognised_paise() - self.refunded_paise
        self.refunded_paise += remaining
        return remaining

    def net_revenue_paise(self) -> int:
        return self.net_paid_paise - self.refunded_paise
