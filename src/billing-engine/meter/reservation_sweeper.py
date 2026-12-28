# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §4.4 and §6 (ReservationSweeper, GM-R007)
# Implements: adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md decision 5
# Constitutional basis: C-023, C-059, C-088
"""Expires a reservation that was held past its ``expires_at``: RESERVED becomes EXPIRED. By default the units come back (WC-212). With
UNCERTAIN_EXPOSURE_HELD on (WC-229, ADR-066 Addendum 1 point 12) an expired reservation keeps its units and its exposure until a late settlement or an authorised
write-off resolves it, and `escalate` raises an investigation after the reconciliation horizon without releasing anything."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from meter.allowance_service import OfferingAllowanceService, uncertain_exposure_held


class ReservationSweeper:
    """One sweep is one transaction per reservation, so a failure on one hold never blocks the others."""

    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        settings: object | None = None,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._sessions = sessions
        self._settings = settings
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
            if not uncertain_exposure_held(self._settings):
                await session.execute(
                    text(
                        """UPDATE business.offering_component_allocations
                           SET reserved_units=reserved_units-:maximum WHERE allocation_id=:allocation"""
                    ),
                    {"maximum": row["maximum_units"], "allocation": str(row["allocation_id"])},
                )
            else:
                await session.execute(
                    text(
                        """INSERT INTO business.offering_held_units (reservation_id,allocation_id,units,held_at)
                           VALUES (:reservation,:allocation,:units,:now) ON CONFLICT (reservation_id) DO NOTHING"""
                    ),
                    {
                        "reservation": str(reservation_id),
                        "allocation": str(row["allocation_id"]),
                        "units": row["maximum_units"],
                        "now": now,
                    },
                )
            await self._allowance._mirror(session, tenant_id, reservation_id, "expire")
            return True

    async def escalate(self, horizon_hours: int = 72, limit: int = 200) -> int:
        """Raise an escalation for every expired reservation still unresolved after the reconciliation horizon (provisional 72 hours, configurable). It raises
        investigation only: it never changes exposure or units. Returns how many were raised; a reservation is raised once."""
        async with self._sessions() as session, session.begin():
            raised = await session.execute(
                text(
                    """INSERT INTO business.offering_exposure_escalations
                       (reservation_id,tenant_id,relationship_id,horizon_hours,raised_at)
                       SELECT r.reservation_id,r.tenant_id,r.relationship_id,:horizon,:now
                       FROM business.offering_component_reservations r
                       WHERE r.state='EXPIRED' AND r.settled_at <= :cutoff
                         AND NOT EXISTS (SELECT 1 FROM business.offering_late_settlements l WHERE l.reservation_id=r.reservation_id)
                         AND NOT EXISTS (SELECT 1 FROM business.offering_exposure_resolutions x WHERE x.reservation_id=r.reservation_id)
                       ORDER BY r.settled_at LIMIT :limit
                       ON CONFLICT (reservation_id) DO NOTHING"""
                ),
                {
                    "horizon": horizon_hours,
                    "now": self._now(),
                    "cutoff": self._now() - timedelta(hours=horizon_hours),
                    "limit": limit,
                },
            )
            return int(raised.rowcount)
