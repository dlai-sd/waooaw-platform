"""The spend path of a costed tool step in an employed turn: priced from the declared rates, held and settled inside the turn's one allowance."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-22
# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-7
# Constitutional basis: C-059 (Implementation Traceability)
#
# The planner's SpendPort for an employed turn. A costed tool step is priced from the same rate data and component mapping the delivered spend uses;
# the optional credit guard is the delivered credit estimate (it holds nothing; only PROCEED lets the step on). The hold and the settlement are made
# inside the reasoning allowance the dispatch reserved, through the model port that owns it, so the turn can never spend more than the Business
# Platform reserved. A step with no rate, a guard that cannot answer or an allowance that cannot cover the price is refused (ESTIMATE_UNAVAILABLE,
# BUDGET_SPENT); nothing is guessed and no wallet is reached.

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

from trial_ports import CapReached, Reservation

PROCEED = "PROCEED"
Components = Callable[[Any], Sequence[tuple[str, int]]]
Guard = Callable[[str, Sequence[tuple[str, int]]], Mapping[str, Any]]


class Allowance(Protocol):  # pragma: no cover
    @property
    def remaining_paise(self) -> int: ...

    def hold_tool(self, paise: int) -> bool: ...

    def settle_tool(self, held_paise: int, actual_paise: int) -> None: ...


class EstimateUnavailableError(RuntimeError):
    """A costed step has no price: no rate, no component or a guard that did not say PROCEED."""


class TurnAllowanceSpend:
    """SpendPort over one turn's reasoning allowance. One instance serves one turn."""

    def __init__(
        self, allowance: Allowance, rates: Mapping[str, int], components: Components, guard: Guard | None = None
    ) -> None:
        self._allowance, self._rates, self._components, self._guard = allowance, dict(rates), components, guard
        self._held: dict[tuple[str, str], Reservation] = {}
        self._released: set[str] = set()
        self._lock = threading.Lock()
        self._relationship = ""
        self.settled_count = 0

    def estimate(self, step: Any) -> int:
        components = list(self._components(step))
        if not components:
            raise EstimateUnavailableError("NO_COMPONENT")
        total = 0
        for component, units in components:
            rate = self._rates.get(component)
            if rate is None or type(rate) is not int or rate < 0 or type(units) is not int or units < 0:
                raise EstimateUnavailableError("UNRATED")
            total += rate * units
        if total <= 0:
            raise EstimateUnavailableError("NO_PRICE")
        if self._guard is not None:
            verdict = self._guard(self._relationship, components)
            if not isinstance(verdict, Mapping) or verdict.get("decision") != PROCEED:
                raise EstimateUnavailableError("GUARD_NOT_PROCEED")
        return total

    def bind(self, relationship_id: str) -> None:
        self._relationship = relationship_id

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> Reservation | CapReached:
        with self._lock:
            existing = self._held.get((relationship_id, turn_id))
            if existing is not None:
                return existing
            if not self._allowance.hold_tool(paise):
                return CapReached(self._allowance.remaining_paise)
            held = Reservation(f"turn:{turn_id}", relationship_id, turn_id, paise)
            self._held[(relationship_id, turn_id)] = held
            return held

    def release(self, reservation: Reservation, actual_paise: int) -> None:
        with self._lock:
            if reservation.reservation_id in self._released:
                return
            self._released.add(reservation.reservation_id)
        self._allowance.settle_tool(reservation.paise, actual_paise)
        self.settled_count += 1

    def remaining(self, relationship_id: str) -> int:
        return self._allowance.remaining_paise

    def tranche_open(self, relationship_id: str) -> bool:
        return self._allowance.remaining_paise > 0


__all__ = ["PROCEED", "Allowance", "EstimateUnavailableError", "TurnAllowanceSpend"]
