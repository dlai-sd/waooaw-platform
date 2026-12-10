# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §4.2, §4.5, §4.6 and §9 (GM-R002, R008 to R012, R020 to R022, R024, R025)
# Implements: adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md decisions 2, 3, 6, 7 and 8
# Constitutional basis: C-051, C-059, C-088, C-089, C-090, C-091
"""Credit guard on the offering-usage chain: an estimate that holds nothing, the owner's balance, and the top-up rules.

No rupee amount, rate, ceiling or allowance is typed here: every figure is read from the Thread Catalog and the package
allocations, or handed in by the caller from the Pricing records. The only constant is the Founder's decision FD-15 that a
credit top-up is priced at a quarter of the monthly hire price.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
from typing import Any, Final
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# FD-15 (decision record section 3.4): a credit top-up pack costs 25% of the monthly hire price; its contents are derived.
TOPUP_PRICE_FRACTION: Final = Fraction(1, 4)
CREDIT_TOPUP: Final = "CREDIT_TOPUP"
AD_SPEND: Final = "AD_SPEND"
GRANT_INCLUDED: Final = "GRANT_INCLUDED"
PROCEED: Final = "PROCEED"
NEEDS_OWNER_YES: Final = "NEEDS_OWNER_YES"
DENY: Final = "DENY"
MAXIMUM_ITEMS: Final = 10


class FundingDeniedError(ValueError):
    """A funding source was used for something it must never buy; ``str(error)`` is the stable code."""


class TopUpInfeasibleError(ValueError):
    """No top-up contents can hold the margin floor at this price and ration."""


@dataclass(frozen=True)
class EstimateItem:
    component_id: str
    units: int


@dataclass(frozen=True)
class ComponentFacts:
    """What the Thread Catalog and the allocation say about one component; ``None`` fields mean there is no such row."""

    component_id: str
    catalogue_status: str | None
    founder_authorized: bool
    marked_up_cost_paise: int
    raw_cost_paise: int
    rate_basis: str
    granted_units: int | None
    reserved_units: int
    settled_units: int
    admission_fenced: bool

    @property
    def priced(self) -> bool:
        return self.catalogue_status == "ACTIVE" and self.founder_authorized

    @property
    def remaining_units(self) -> int:
        if self.granted_units is None:
            return 0
        return max(0, self.granted_units - self.reserved_units - self.settled_units)


@dataclass(frozen=True)
class Estimate:
    decision: str
    reason: str
    low_units: int
    high_units: int
    low_paise: int
    high_paise: int
    remaining_units: int
    basis: str

    def wire(self, ladder: Mapping[str, Any] | None) -> dict[str, Any]:
        return {
            "schemaVersion": "1.0",
            "decision": self.decision,
            "estimate": None
            if self.decision == DENY
            else {
                "lowUnits": self.low_units,
                "highUnits": self.high_units,
                "lowPaise": self.low_paise,
                "highPaise": self.high_paise,
                "basis": self.basis,
            },
            "allowance": {"remainingUnits": self.remaining_units},
            # Ordering of the rungs is enforced by the platform before any reserve (ADR-066 decision 4); WBE echoes it.
            "ladder": {"required": (ladder or {}).get("rung"), "satisfied": None if ladder is None else True},
            "reason": self.reason,
        }


def decide(items: list[EstimateItem], facts: Mapping[str, ComponentFacts]) -> Estimate:
    """PROCEED, NEEDS_OWNER_YES or DENY from the catalogue and the allowance; creates nothing and holds nothing."""
    if not items or len(items) > MAXIMUM_ITEMS or any(item.units <= 0 for item in items):
        raise ValueError("ESTIMATE_REQUEST_INVALID")
    low = paise = 0
    remaining_by_item: list[int] = []
    basis_parts: list[str] = []
    reason, decision = "NONE", PROCEED
    for item in items:
        known = facts.get(item.component_id)
        if known is None or not known.priced:
            # No Thread Catalog entry, or one the Founder has not valued: the call does not run and nothing is held (C-091).
            return Estimate(DENY, "PRICE_UNKNOWN", 0, 0, 0, 0, 0, "")
        low += item.units
        paise += item.units * known.marked_up_cost_paise
        remaining_by_item.append(known.remaining_units)
        basis_parts.append(known.rate_basis)
        if known.admission_fenced or item.units > known.remaining_units:
            decision, reason = NEEDS_OWNER_YES, "ALLOWANCE_REACHED"
    basis = "rates " + hashlib.sha256("|".join(sorted(basis_parts)).encode()).hexdigest()[:16]
    return Estimate(decision, reason, low, low, paise, paise, min(remaining_by_item), basis)


class CreditEstimateService:
    """Reads only: an estimate creates no row, so the same request always gets the same answer (GM-R005)."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession], now: Any = None) -> None:
        self._sessions = sessions
        self._now = now or (lambda: datetime.now(timezone.utc))

    async def _facts(
        self, session: AsyncSession, tenant: UUID, relationship: UUID, component_ids: list[str]
    ) -> dict[str, ComponentFacts]:
        now = self._now()
        facts: dict[str, ComponentFacts] = {}
        for component in dict.fromkeys(component_ids):
            row = (
                (
                    await session.execute(
                        text(
                            """
                        SELECT tc.thread_id, tc.status, tc.founder_authorized_at, tc.raw_cost_inr_paise,
                               tc.marked_up_cost_paise, tc.updated_at,
                               allocation.granted_units, allocation.reserved_units, allocation.settled_units,
                               allocation.admission_fenced
                        FROM institutional.thread_catalog tc
                        LEFT JOIN business.offering_component_allocations allocation
                          ON allocation.component_id = tc.thread_id
                         AND allocation.tenant_id = :tenant AND allocation.relationship_id = :relationship
                         AND :now >= allocation.period_start AND :now < allocation.period_end
                        WHERE tc.thread_id = :component
                        """
                        ),
                        {"tenant": str(tenant), "relationship": str(relationship), "component": component, "now": now},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                continue
            facts[component] = ComponentFacts(
                component_id=component,
                catalogue_status=row["status"],
                founder_authorized=row["founder_authorized_at"] is not None,
                marked_up_cost_paise=int(row["marked_up_cost_paise"] or 0),
                raw_cost_paise=int(row["raw_cost_inr_paise"] or 0),
                rate_basis=f"{row['thread_id']}:{row['raw_cost_inr_paise']}:{row['marked_up_cost_paise']}:{row['updated_at'].isoformat()}",
                granted_units=None if row["granted_units"] is None else int(row["granted_units"]),
                reserved_units=int(row["reserved_units"] or 0),
                settled_units=int(row["settled_units"] or 0),
                admission_fenced=bool(row["admission_fenced"]),
            )
        return facts

    async def estimate(
        self, tenant: UUID, relationship: UUID, items: list[EstimateItem], ladder: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        async with self._sessions() as session:
            facts = await self._facts(session, tenant, relationship, [item.component_id for item in items])
        return decide(items, facts).wire(ladder)

    async def balance(self, tenant: UUID, relationship: UUID) -> dict[str, Any]:
        """What is left, per component, with no unit names in the words (C-051); only this relationship's rows are read."""
        now = self._now()
        async with self._sessions() as session:
            rows = (
                (
                    await session.execute(
                        text(
                            """
                        SELECT component_id, granted_units, reserved_units, settled_units, period_end
                        FROM business.offering_component_allocations
                        WHERE tenant_id = :tenant AND relationship_id = :relationship
                          AND :now >= period_start AND :now < period_end
                        ORDER BY component_id
                        """
                        ),
                        {"tenant": str(tenant), "relationship": str(relationship), "now": now},
                    )
                )
                .mappings()
                .all()
            )
        components = []
        for row in rows:
            granted = int(row["granted_units"])
            remaining = max(0, granted - int(row["reserved_units"]) - int(row["settled_units"]))
            share = 0 if granted == 0 else remaining * 100 // granted
            components.append(
                {
                    "componentId": row["component_id"],
                    "remainingUnits": remaining,
                    "periodEnd": row["period_end"].isoformat(),
                    "capacity": "REACHED" if remaining == 0 else "LOW" if share <= 20 else "AVAILABLE",
                }
            )
        return {
            "schemaVersion": "1.0",
            "components": components,
            "summary": {
                "capacity": "REACHED" if components and all(c["capacity"] == "REACHED" for c in components) else "AVAILABLE"
            },
        }


def allowance_reached_choices() -> dict[str, Any]:
    """Allowance reached returns the owner's two choices and never charges (GM-R011): wait for the next period, or buy a top-up."""
    return {
        "decision": NEEDS_OWNER_YES,
        "reason": "ALLOWANCE_REACHED",
        "choices": ["WAIT_FOR_NEXT_PERIOD", "BUY_TOP_UP"],
        "charged": False,
    }


@dataclass(frozen=True)
class TopUpPack:
    price_paise: int
    units: dict[str, int]
    raw_cost_paise: int

    def margin(self) -> Fraction:
        return Fraction(self.price_paise - self.raw_cost_paise, self.price_paise)


def derive_topup(
    *,
    monthly_hire_price_paise: int,
    floor_fraction: Fraction,
    ration_percent: Mapping[str, int],
    unit_raw_paise: Mapping[str, int],
) -> TopUpPack:
    """The price is the rule and the contents are the output (C-089): the most units, in the declared ration, that keep the floor.

    ``floor_fraction`` and the ration come from the Pricing records; this function holds no margin of its own.
    """
    if monthly_hire_price_paise <= 0 or sum(ration_percent.values()) != 100 or set(ration_percent) - set(unit_raw_paise):
        raise TopUpInfeasibleError("TOPUP_CONFIGURATION_INVALID")
    price = int(monthly_hire_price_paise * TOPUP_PRICE_FRACTION)
    budget = price * (1 - floor_fraction)
    weighted = sum(Fraction(share, 100) * unit_raw_paise[component] for component, share in ration_percent.items())
    if weighted <= 0:
        raise TopUpInfeasibleError("TOPUP_UNIT_COST_UNKNOWN")
    total = int(budget / weighted)
    units = {component: total * share // 100 for component, share in ration_percent.items()}
    if not any(units.values()):
        raise TopUpInfeasibleError("TOPUP_FLOOR_CANNOT_BE_HELD")
    pack = TopUpPack(price, units, sum(units[c] * unit_raw_paise[c] for c in units))
    assert_margin_floor(pack, floor_fraction)
    return pack


def assert_margin_floor(pack: TopUpPack, floor_fraction: Fraction) -> None:
    """Fails the build (the test) and rejects a configuration whose margin would fall under the floor (GM-R021)."""
    if pack.price_paise <= 0 or pack.margin() < floor_fraction:
        raise TopUpInfeasibleError("TOPUP_MARGIN_BELOW_FLOOR")


def check_funding(source: str, component_id: str) -> None:
    """A credit top-up never funds ad spend and ad spend never buys credit units (ADR-066 decision 8)."""
    is_boost = component_id.startswith(("boost.", "ads."))
    if source == CREDIT_TOPUP and is_boost:
        raise FundingDeniedError("TOPUP_CANNOT_FUND_BOOST")
    if source in {AD_SPEND, GRANT_INCLUDED} and not is_boost:
        raise FundingDeniedError("AD_SPEND_CANNOT_BUY_UNITS")


DORMANT_FUNDING = frozenset({"CUSTOMER_FUNDED_TOPUP", "INVOICE_2_LINE", "TOPUP_FEE"})


def require_dormant_funding_enabled(kind: str, settings: object | None = None) -> None:
    """The customer-funded top-up, Invoice 2 and the 10% fee stay dormant until the Founder enables them (GM-R024, FD-2)."""
    if kind in DORMANT_FUNDING and getattr(settings, "DMA_CUSTOMER_FUNDED_TOPUP_ENABLED", False) is not True:
        raise FundingDeniedError("DORMANT_UNTIL_FOUNDER_ENABLES")
