# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (the credit owed for a suspension the platform caused, from its recorded start and end)
# Constitutional basis: C-034, C-038, C-059
"""A suspension the platform caused, read from its append-only start and end events.

Each suspension is a start and, once it is over, an end. A suspension with no end yet is still running and is counted up to the moment asked about; one with an end but no start is
not a suspension at all (it is reported as unmatched, never guessed). The credit is the pro-rata fee, to the second, of the suspended time beyond the free 24 hours, inside the period, and the credits of one period together never exceed the fee
that was not already refunded.

THE FREE 24 HOURS is cumulative over the billing period (Founder decision, 2026-12-28, on WD-03 / WC230-R006): one allowance for all platform-caused suspended time of the period, overlapping time counted once.
PER_INCIDENT is kept only as an explicit, non-default mode for comparison. It computes an amount; whether a credit is issued, and as what, waits for the counsel-gated credit mechanism
(WC230-S07), so nothing here writes anything.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from payment.prorata import PLATFORM_SUSPENSION_FREE_SECONDS, period_seconds, platform_suspension_credit_paise, prorated_share
from wallet.entity_models import as_utc


@dataclass(frozen=True)
class SuspensionWindow:
    suspension_id: str
    started_at: datetime
    ended_at: datetime | None  # None: still running


def windows_from_events(events: Iterable[Mapping[str, Any]]) -> tuple[list[SuspensionWindow], list[str]]:
    """The suspensions and the ids that cannot be one: an end with no start, or an end not after its start."""
    starts: dict[str, datetime] = {}
    ends: dict[str, datetime] = {}
    voided = {str(event["suspension_id"]) for event in events if event["event"] == "VOIDED"}
    for event in events:
        if event["event"] == "VOIDED" or str(event["suspension_id"]) in voided:
            continue  # a voided suspension is not a suspension: it earns no credit, and it is not reported as unmatched
        target = starts if event["event"] == "STARTED" else ends
        target.setdefault(str(event["suspension_id"]), as_utc(event["occurred_at"]))
    unmatched = sorted(sid for sid, ended in ends.items() if sid not in starts or ended <= starts[sid])
    windows = [SuspensionWindow(sid, started, ends.get(sid) if sid not in unmatched else None) for sid, started in starts.items() if sid not in unmatched]
    return sorted(windows, key=lambda window: (window.started_at, window.suspension_id)), unmatched


PER_INCIDENT = "PER_INCIDENT"
CUMULATIVE = "CUMULATIVE"
MODES = (PER_INCIDENT, CUMULATIVE)


def credit_due_paise(
    events: Iterable[Mapping[str, Any]],
    fee_paid_paise: int,
    refunded_fee_paise: int,
    period_start: datetime,
    period_end: datetime,
    as_of: datetime,
    *,
    mode: str = CUMULATIVE,
) -> tuple[int, list[str]]:
    """The credit owed for the period, and the unmatched suspension ids. A running suspension counts up to `as_of`. `mode` is PER_INCIDENT (each suspension has its own free 24 hours) or
    CUMULATIVE (the decided policy and the default: one free 24 hours for all the suspended time of the period, overlap counted once)."""
    if mode not in MODES:
        raise ValueError("SUSPENSION_ALLOWANCE_MODE_REQUIRED")
    windows, unmatched = windows_from_events(events)
    unrefunded = max(fee_paid_paise - refunded_fee_paise, 0)
    start, end = as_utc(period_start), as_utc(period_end)
    if mode == PER_INCIDENT:
        total = sum(
            platform_suspension_credit_paise(fee_paid_paise, refunded_fee_paise, start, end, window.started_at, window.ended_at or as_utc(as_of))
            for window in windows
        )
        return min(total, unrefunded), unmatched
    inside = sorted(
        (max(window.started_at, start), min(window.ended_at or as_utc(as_of), end)) for window in windows
    )
    seconds, reach = 0, start
    for begin, finish in inside:
        begin = max(begin, reach)
        if finish > begin:
            seconds += int((finish - begin).total_seconds())
            reach = finish
    over = seconds - PLATFORM_SUSPENSION_FREE_SECONDS
    if over <= 0 or fee_paid_paise <= 0:
        return 0, unmatched
    return min(prorated_share(fee_paid_paise, over, period_seconds(start, end)), unrefunded), unmatched


class PlatformSuspensionStore:
    """Writes and reads the append-only suspension events. It records what happened and never issues a credit: that waits for the counsel-gated mechanism (WC230-S07).
    A repeated start or end of the same suspension is a no-op, so a retried report records nothing twice."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _record(
        self,
        event: str,
        tenant_id: UUID,
        relationship_id: UUID,
        suspension_id: UUID,
        occurred_at: datetime,
        evidence_ref: str,
        reported_by: str | None = None,
        reporter_role: str | None = None,
        affected_scope: str | None = None,
        correction_reason: str | None = None,
    ) -> bool:
        if not evidence_ref or not evidence_ref.strip():
            raise ValueError("SUSPENSION_EVIDENCE_REQUIRED")
        result = await self._session.execute(
            text(
                """INSERT INTO business.platform_suspension_events
                   (tenant_id, relationship_id, suspension_id, event, occurred_at, evidence_ref, reported_by, reporter_role, affected_scope, correction_reason)
                   VALUES (:tenant, :relationship, :suspension, :event, :at, :evidence, :by, :role, :scope, :reason)
                   ON CONFLICT DO NOTHING"""
            ),
            {
                "tenant": str(tenant_id),
                "relationship": str(relationship_id),
                "suspension": str(suspension_id),
                "event": event,
                "at": as_utc(occurred_at),
                "evidence": evidence_ref.strip(),
                "by": reported_by,
                "role": reporter_role,
                "scope": affected_scope,
                "reason": correction_reason,
            },
        )
        return bool(result.rowcount)

    async def started(
        self, tenant_id: UUID, relationship_id: UUID, suspension_id: UUID, at: datetime, evidence_ref: str, **who: str | None
    ) -> bool:
        return await self._record("STARTED", tenant_id, relationship_id, suspension_id, at, evidence_ref, **who)

    async def ended(
        self, tenant_id: UUID, relationship_id: UUID, suspension_id: UUID, at: datetime, evidence_ref: str, **who: str | None
    ) -> bool:
        return await self._record("ENDED", tenant_id, relationship_id, suspension_id, at, evidence_ref, **who)

    async def voided(
        self, tenant_id: UUID, relationship_id: UUID, suspension_id: UUID, at: datetime, evidence_ref: str, **who: str | None
    ) -> bool:
        """A correction: the suspension is withdrawn by a NEW row; the original rows, their evidence and reporter stay as the audit history. It needs a stated reason and an authorising
        identity, and no caller is authorised for it yet (the route gates it); it must not be used to reverse a credit already calculated, communicated or issued."""
        if not who.get("correction_reason") or not who.get("reported_by"):
            raise ValueError("SUSPENSION_CORRECTION_NEEDS_REASON_AND_IDENTITY")
        return await self._record("VOIDED", tenant_id, relationship_id, suspension_id, at, evidence_ref, **who)

    async def events(self, tenant_id: UUID, relationship_id: UUID) -> list[dict[str, Any]]:
        rows = (
            await self._session.execute(
                text(
                    """SELECT suspension_id, event, occurred_at, evidence_ref, reported_by, reporter_role, affected_scope, correction_reason FROM business.platform_suspension_events
                       WHERE tenant_id = :tenant AND relationship_id = :relationship ORDER BY occurred_at, event"""
                ),
                {"tenant": str(tenant_id), "relationship": str(relationship_id)},
            )
        ).mappings().all()
        return [dict(row) for row in rows]


__all__ = [
    "CUMULATIVE",
    "MODES",
    "PER_INCIDENT",
    "PlatformSuspensionStore",
    "SuspensionWindow",
    "credit_due_paise",
    "windows_from_events",
]
