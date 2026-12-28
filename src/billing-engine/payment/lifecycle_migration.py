# Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R008 (WC230-S08: pending terminations under the old rule keep their scheduled end)
# Constitutional basis: C-034, C-038, C-059
"""Which pending terminations were scheduled under the delivered period-end rule, and what each is told when the corrected rule is switched on.

Read-only by construction: it selects and describes; it writes nothing, so no completed period, refund or issued tax document can be altered by it. A termination
scheduled under the old rule keeps its scheduled end. Offering the customer the election to end sooner depends on the election being lawful (WC230-S02, counsel
gate), so the offer says whether the election can be made now and, until that gate is released, it cannot: the scheduled end is simply confirmed."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from wallet.entity_models import as_utc

from payment.lifecycle import _stmt


@dataclass(frozen=True)
class PendingTermination:
    tenant_id: UUID
    relationship_id: UUID
    period_start: datetime
    scheduled_end: datetime
    fee_paid_paise: int


@dataclass(frozen=True)
class MigrationOffer:
    termination: PendingTermination
    scheduled_end_kept: bool
    election_available: bool
    reason_unavailable: str | None


async def pending_under_old_rule(session: AsyncSession, at: datetime, *, rule_marks: bool = False) -> list[PendingTermination]:
    """Periods not yet terminated whose marks hold a termination date still ahead of `at`. With `rule_marks` (the fence tables exist), a period already
    decided under the corrected rule is excluded: it was never scheduled under the old one."""
    exclusion = (
        "AND NOT EXISTS (SELECT 1 FROM business.relationship_period_rule_marks r WHERE r.tenant_id = p.tenant_id "
        "AND r.relationship_id = p.relationship_id AND r.period_start = p.period_start)"
        if rule_marks
        else ""
    )
    rows = (
        (
            await session.execute(
                _stmt(
                    f"""SELECT p.tenant_id, p.relationship_id, p.period_start, m.terminates_at, p.fee_paid_paise
                        FROM business.relationship_periods p
                        JOIN business.relationship_period_marks m
                          ON m.tenant_id = p.tenant_id AND m.relationship_id = p.relationship_id AND m.period_start = p.period_start
                        WHERE p.status <> 'TERMINATED' AND m.terminates_at IS NOT NULL AND m.terminates_at > :at {exclusion}
                        ORDER BY m.terminates_at, p.tenant_id, p.relationship_id""",  # noqa: S608 - `exclusion` is one of two constant strings, never input
                    "at",
                ),
                {"at": as_utc(at)},
            )
        )
        .mappings()
        .all()
    )
    return [
        PendingTermination(
            UUID(str(row["tenant_id"])),
            UUID(str(row["relationship_id"])),
            as_utc(row["period_start"]),
            as_utc(row["terminates_at"]),
            int(row["fee_paid_paise"]),
        )
        for row in rows
    ]


def offer_for(termination: PendingTermination, *, election_lawful: bool) -> MigrationOffer:
    """The scheduled end is always kept. The election to end sooner is offered only once counsel has cleared it; until then the reason is stated, never guessed."""
    return MigrationOffer(
        termination,
        scheduled_end_kept=True,
        election_available=election_lawful,
        reason_unavailable=None if election_lawful else "ELECTION_AWAITING_COUNSEL",
    )
