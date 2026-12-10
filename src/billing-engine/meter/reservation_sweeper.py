# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §4.4 and §6 (ReservationSweeper, GM-R007)
# Implements: adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md decision 5
# Constitutional basis: C-023, C-059, C-088
"""Frees a reservation that was held but never used: RESERVED becomes EXPIRED at its ``expires_at`` and the units come back."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from meter.allowance_service import OfferingAllowanceService


class ReservationSweeper:
    """One sweep is one transaction per reservation, so a failure on one hold never blocks the others."""

    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        settings: object | None = None,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._sessions = sessions
        self._allowance = OfferingAllowanceService(sessions, settings)
        self._now = now or (lambda: datetime.now(timezone.utc))

    async def run(self, limit: int = 200) -> int:
        """Expire due holds; returns how many were freed."""
        async with self._sessions() as session:
            due = (
                (
                    await session.execute(
                        text(
                            """SELECT reservation_id, tenant_id FROM business.offering_component_reservations
                           WHERE state='RESERVED' AND expires_at IS NOT NULL AND expires_at <= :now
                           ORDER BY expires_at LIMIT :limit"""
                        ),
                        {"now": self._now(), "limit": limit},
                    )
                )
                .mappings()
                .all()
            )
        freed = 0
        for row in due:
            if await self._expire(UUID(str(row["reservation_id"])), UUID(str(row["tenant_id"]))):
                freed += 1
        return freed

    async def _expire(self, reservation_id: UUID, tenant_id: UUID) -> bool:
        async with self._sessions() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text(
                            """SELECT allocation_id, maximum_units FROM business.offering_component_reservations
                           WHERE reservation_id=:reservation AND state='RESERVED' FOR UPDATE SKIP LOCKED"""
                        ),
                        {"reservation": str(reservation_id)},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return False
            now = self._now()
            await session.execute(
                text(
                    """UPDATE business.offering_component_reservations
                       SET state='EXPIRED',actual_units=0,actual_raw_paise=0,actual_marked_up_paise=0,settled_at=:now
                       WHERE reservation_id=:reservation"""
                ),
                {"now": now, "reservation": str(reservation_id)},
            )
            await session.execute(
                text(
                    """UPDATE business.offering_component_allocations
                       SET reserved_units=reserved_units-:maximum WHERE allocation_id=:allocation"""
                ),
                {"maximum": row["maximum_units"], "allocation": str(row["allocation_id"])},
            )
            await self._allowance._mirror(session, tenant_id, reservation_id, "expire")
            return True
