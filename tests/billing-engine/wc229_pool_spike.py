# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R050 (P6.8 feasibility spike, cases CT-C01 to CT-C09)
# Constitutional basis: C-059, C-089
"""P6.8 synthetic feasibility spike. A throwaway in-process model of the pooled weighted reserve, settle, restore, uncertain-exposure and period-cost-cap
mechanisms, with no database, no live data and no paid call. It shows that the rules of ADR-066 Addendum 1 are mutually consistent and implementable; it does
not show Postgres concurrency, which the consolidated programme proves against the real schema (CT-C02 here uses a lock to model one atomic compare-and-
decrement, and says so). Nothing here is production code and nothing imports it."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from meter.capacity_state import Reservation, exposure_paise, expire_unknown, open_reservation, settle


class RefusedError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class Receipt:
    step_id: str
    units: int
    work_state: str = "RESERVED"
    cost_events: list[tuple[str, int]] = field(default_factory=list)
    restored_for: str | None = None


@dataclass
class Pool:
    """One pool per component; production never draws on the continuity pool (point 2 of the addendum)."""

    units: int
    cost_cap_paise: int
    paise_per_unit: int = 500
    reserved: dict[str, Receipt] = field(default_factory=dict)
    exposure: dict[str, Reservation] = field(default_factory=dict)
    restores: dict[str, int] = field(default_factory=dict)
    late_settlements: list[tuple[str, int]] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def used_units(self) -> int:
        return sum(r.units for r in self.reserved.values() if r.work_state not in {"RELEASED", "LATE_SETTLED"}) - sum(
            self.restores.values()
        )

    def period_exposure_paise(self) -> int:
        return sum(exposure_paise(r) for r in self.exposure.values())

    def reserve(self, step_id: str, weight: int) -> Receipt:
        """Atomic against the component balance and the period cost cap; replay of a step id returns its own receipt."""
        with self._lock:
            if step_id in self.reserved:
                return self.reserved[step_id]
            if weight <= 0:
                raise RefusedError("INVALID_WEIGHT")
            ceiling = weight * self.paise_per_unit
            if self.period_exposure_paise() + ceiling > self.cost_cap_paise:
                raise RefusedError("PERIOD_COST_CAP")
            if self.used_units() + weight > self.units:
                raise RefusedError("COMPONENT_EXHAUSTED")
            receipt = Receipt(step_id, weight)
            self.reserved[step_id] = receipt
            self.exposure[step_id] = open_reservation(ceiling)
            return receipt

    def settle(self, step_id: str, actual_units: int) -> Receipt:
        with self._lock:
            receipt = self.reserved[step_id]
            if receipt.work_state in {"DELIVERED", "PARTIAL"}:
                return receipt  # idempotent replay
            actual_units = min(actual_units, receipt.units)
            freed = receipt.units - actual_units
            receipt.units = actual_units  # the unused remainder is freed atomically
            receipt.work_state = "PARTIAL" if freed else "DELIVERED"
            paise = actual_units * self.paise_per_unit
            receipt.cost_events.append(("SETTLED", paise))
            self.exposure[step_id] = settle(self.exposure[step_id], paise)
            return receipt

    def unknown_outcome(self, step_id: str) -> None:
        with self._lock:
            self.reserved[step_id].work_state = "UNCERTAIN"
            self.exposure[step_id] = expire_unknown(self.exposure[step_id])

    def late_success(self, step_id: str, actual_paise: int) -> None:
        """A late success after expiry: a late settlement row, the actual cost absorbed by the platform and counted once in exposure, and the customer's held
        units restored exactly once (Founder decision WD-52). The restore never changes exposure, so it cannot authorise extra cost."""
        with self._lock:
            if any(s == step_id for s, _ in self.late_settlements):
                return
            self.late_settlements.append((step_id, actual_paise))
            self.exposure[step_id] = settle(self.exposure[step_id], actual_paise)
            self.reserved[step_id].work_state = "LATE_SETTLED"

    def restore(self, step_id: str, reason: str) -> None:
        """A compensating entry referencing the settlement; the settlement is unchanged; replay adds nothing."""
        with self._lock:
            if step_id in self.restores:
                return
            receipt = self.reserved[step_id]
            self.restores[step_id] = receipt.units
            receipt.restored_for = reason
