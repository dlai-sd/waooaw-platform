# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R005 (top-up lot persistence)
# Constitutional basis: C-034, C-059, C-089
"""Persistence of top-up lots: terms written once, state by replaying append-only events through `meter.capacity_state.Lot`, which holds every rule. Nothing here buys,
refunds or issues a tax document; the refund amounts it yields wait for the credit mechanism."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from meter.capacity_state import Lot
from payment.topup_lifecycle import TopUpTermination, terminate_topups


class TopUpLotStore:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, lot_id: UUID, tenant_id: UUID, relationship_id: UUID, lot: Lot) -> bool:
        """Write the lot's terms once; False on a replay (the first terms stand)."""
        done = await self._session.execute(
            text(
                """INSERT INTO business.topup_lots (lot_id, tenant_id, relationship_id, gross_paid_paise, units, rate_basis_points)
                   VALUES (:lot, :tenant, :relationship, :gross, :units, :rate) ON CONFLICT (lot_id) DO NOTHING"""
            ),
            {
                "lot": str(lot_id),
                "tenant": str(tenant_id),
                "relationship": str(relationship_id),
                "gross": lot.gross_paid_paise,
                "units": lot.units,
                "rate": lot.rate_basis_points,
            },
        )
        return bool(done.rowcount)

    async def _event(self, lot_id: UUID, event_id: str, kind: str, units: int) -> None:
        await self._session.execute(
            text(
                """INSERT INTO business.topup_lot_events (lot_id, event_id, kind, units) VALUES (:lot, :event, :kind, :units)
                   ON CONFLICT (lot_id, event_id) DO NOTHING"""
            ),
            {"lot": str(lot_id), "event": event_id, "kind": kind, "units": units},
        )

    async def load(self, tenant_id: UUID, relationship_id: UUID) -> dict[str, Lot]:
        """Every lot of the relationship, rebuilt by replaying its events in the order they were recorded."""
        rows = (
            await self._session.execute(
                text(
                    "SELECT lot_id, gross_paid_paise, units, rate_basis_points FROM business.topup_lots WHERE tenant_id=:t AND relationship_id=:r ORDER BY created_at, lot_id"
                ),
                {"t": str(tenant_id), "r": str(relationship_id)},
            )
        ).all()
        lots: dict[str, Lot] = {}
        for lot_id, gross, units, rate in rows:
            lot = Lot(gross_paid_paise=int(gross), units=int(units), rate_basis_points=int(rate))
            events = (
                await self._session.execute(
                    text(
                        "SELECT event_id, kind, units FROM business.topup_lot_events WHERE lot_id=:lot ORDER BY recorded_at, event_id"
                    ),
                    {"lot": str(lot_id)},
                )
            ).all()
            for event_id, kind, event_units in events:
                if kind == "CONSUME":
                    lot.consume(event_id, int(event_units))
                elif kind == "PARTIAL_REFUND":
                    lot.partial_refund(event_id, int(event_units))
                else:
                    lot.close_out(event_id)
            lots[str(lot_id)] = lot
        return lots

    async def consume(self, lot_id: UUID, event_id: str, units: int) -> None:
        await self._event(lot_id, event_id, "CONSUME", units)

    async def terminate(self, tenant_id: UUID, relationship_id: UUID, termination_event_id: str) -> TopUpTermination:
        """Close out every open lot once for the termination event and return the net refund amounts; replaying it records and refunds nothing more."""
        lots = await self.load(tenant_id, relationship_id)
        result = terminate_topups(lots, termination_event_id)
        for lot_id in lots:
            await self._event(UUID(lot_id), f"{termination_event_id}:{lot_id}", "CLOSE_OUT", 0)
        return result
