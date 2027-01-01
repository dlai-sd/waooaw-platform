# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R007
# Constitutional basis: C-059 (Implementation Traceability), C-101
"""Reconciliation of uncertain wallet holds (trial wallet and per-hire setup grant).

A RESERVED hold past its expiry is not proof that nothing was consumed: the sweep moves it to UNKNOWN (it keeps reducing availability) and records one
obligation keyed by the original reservation identity. The obligation is resolved only by the existing `WalletLedger.settle` or `release` on that same
reservation; time never releases it. Off unless WALLET_HOLD_RECONCILIATION_ENABLED is set. Reports keep exposure (held) apart from consumption (settled).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from wallet.entity_models import WalletError
from wallet.ledger import WalletLedger

REASON_EXPIRED_UNRESOLVED = "EXPIRED_UNRESOLVED"


def hold_reconciliation_enabled(settings: object | None = None) -> bool:
    if settings is None:
        from config import settings as loaded

        settings = loaded
    return getattr(settings, "WALLET_HOLD_RECONCILIATION_ENABLED", False) is True


def _grace(settings: object | None) -> timedelta:
    value = getattr(settings, "WALLET_HOLD_RECONCILIATION_GRACE_MINUTES", 15) if settings is not None else 15
    return timedelta(minutes=value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 15)


class WalletHoldReconciler:
    """One transaction per reservation, so a failure on one hold never blocks the others."""

    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        settings: object | None = None,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._sessions = sessions
        self._settings = settings
        self._now = now or (lambda: datetime.now(timezone.utc))

    async def run(self, limit: int = 200) -> int:
        """Move due RESERVED holds to UNKNOWN with an obligation; returns how many were moved. Closes obligations already resolved. Releases nothing."""
        if not hold_reconciliation_enabled(self._settings):
            return 0
        cutoff = self._now() - _grace(self._settings)
        async with self._sessions() as session:
            due = (
                (
                    await session.execute(
                        text(
                            """SELECT tenant_id, reservation_id FROM business.wallet_reservations
                               WHERE state = 'RESERVED' AND expires_at <= :cutoff ORDER BY expires_at LIMIT :limit"""
                        ),
                        {"cutoff": cutoff, "limit": limit},
                    )
                )
                .mappings()
                .all()
            )
        moved = 0
        for row in due:
            try:
                if await self.open_obligation(
                    UUID(str(row["tenant_id"])), UUID(str(row["reservation_id"])), REASON_EXPIRED_UNRESOLVED
                ):
                    moved += 1
            except WalletError:
                continue
        await self.close_resolved()
        return moved

    async def open_obligation(self, tenant_id: UUID, reservation_id: UUID, reason: str) -> bool:
        """UNKNOWN plus one obligation for this reservation, atomically. False when the reservation was already resolved or already carries one."""
        async with self._sessions() as session, session.begin():
            ledger = WalletLedger(session, now=self._now)
            try:
                receipt = await ledger.mark_unknown(tenant_id, reservation_id)
            except WalletError as error:
                if error.code == "WALLET_IDEMPOTENCY_CONFLICT":
                    return False
                raise
            created = await session.execute(
                text(
                    """INSERT INTO business.wallet_reconciliation_obligations
                       (reservation_id, tenant_id, account_id, account_class, held_paise, reason, opened_at)
                       VALUES (:reservation, :tenant, :account, :account_class, :held, :reason, :now)
                       ON CONFLICT (reservation_id) DO NOTHING"""
                ),
                {
                    "reservation": str(reservation_id),
                    "tenant": str(tenant_id),
                    "account": str(receipt.account_id),
                    "account_class": receipt.pinned_account_class,
                    "held": receipt.reserved_paise,
                    "reason": reason[:100],
                    "now": self._now(),
                },
            )
            return int(created.rowcount) == 1

    async def settle(self, tenant_id: UUID, reservation_id: UUID, actual_paise: int, evidence_id: UUID) -> str:
        """Resolve by the original reservation identity with the recovered actual cost; idempotent on replay."""
        async with self._sessions() as session, session.begin():
            receipt = await WalletLedger(session, now=self._now).settle(tenant_id, reservation_id, actual_paise, evidence_id)
            await self._close(session, reservation_id, receipt.state)
            return receipt.state

    async def release(self, tenant_id: UUID, reservation_id: UUID, non_dispatch_evidence_id: UUID) -> str:
        """Return the hold only on evidence that the call was never dispatched."""
        async with self._sessions() as session, session.begin():
            receipt = await WalletLedger(session, now=self._now).release(tenant_id, reservation_id, non_dispatch_evidence_id)
            await self._close(session, reservation_id, receipt.state)
            return receipt.state

    async def close_resolved(self) -> int:
        async with self._sessions() as session, session.begin():
            closed = await session.execute(
                text(
                    """UPDATE business.wallet_reconciliation_obligations o
                       SET resolved_at = r.resolved_at, resolution = r.state
                       FROM business.wallet_reservations r
                       WHERE o.resolved_at IS NULL AND r.reservation_id = o.reservation_id AND r.tenant_id = o.tenant_id
                         AND r.state IN ('SETTLED', 'RELEASED')"""
                )
            )
            return int(closed.rowcount)

    async def exposure_report(self, tenant_id: UUID, account_id: UUID) -> dict[str, Any]:
        """Held exposure (reserved and unknown) is reported apart from settled consumption; the open obligations are listed by reservation identity."""
        async with self._sessions() as session:
            totals = (
                (
                    await session.execute(
                        text(
                            """SELECT
                                 COALESCE(SUM(reserved_paise) FILTER (WHERE state = 'RESERVED'), 0) AS reserved,
                                 COALESCE(SUM(reserved_paise) FILTER (WHERE state = 'UNKNOWN'), 0) AS unknown,
                                 COALESCE(SUM(actual_paise) FILTER (WHERE state = 'SETTLED'), 0) AS settled
                               FROM business.wallet_reservations WHERE tenant_id = :tenant AND account_id = :account"""
                        ),
                        {"tenant": str(tenant_id), "account": str(account_id)},
                    )
                )
                .mappings()
                .one()
            )
            open_rows = (
                await session.execute(
                    text(
                        """SELECT reservation_id FROM business.wallet_reconciliation_obligations
                           WHERE tenant_id = :tenant AND account_id = :account AND resolved_at IS NULL ORDER BY opened_at"""
                    ),
                    {"tenant": str(tenant_id), "account": str(account_id)},
                )
            ).all()
        return {
            "heldReservedPaise": int(totals["reserved"]),
            "heldUnknownPaise": int(totals["unknown"]),
            "exposurePaise": int(totals["reserved"]) + int(totals["unknown"]),
            "consumedSettledPaise": int(totals["settled"]),
            "openObligations": [str(row[0]) for row in open_rows],
        }

    @staticmethod
    async def _close(session: AsyncSession, reservation_id: UUID, state: str) -> None:
        await session.execute(
            text(
                """UPDATE business.wallet_reconciliation_obligations SET resolved_at = now(), resolution = :state
                   WHERE reservation_id = :reservation AND resolved_at IS NULL"""
            ),
            {"state": state, "reservation": str(reservation_id)},
        )
