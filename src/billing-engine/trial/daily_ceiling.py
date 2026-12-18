# Implements: architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md §6.6 (WC220-R048)
# Constitutional basis: C-001, C-059, C-101
"""The platform-wide daily trial spend window (India day). It gates new trial starts only; a started trial is never cut by it.

remainingToday = ceiling - spendToday(all TRIAL accounts, reserved or settled, since 00:00 India time)
                          - sum(firstSlice - spend so far) of the trials started today whose first slice is not yet spent
A start is admitted when the pause is off and remainingToday covers one first slice. The ceiling value and the first slice are the
Founder's; this module reads spend and never stores either.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from trial.acquisition_cost import spend_by_trial
from trial.hire_conversion import INDIA
from wallet.entity_models import as_utc

_TS = DateTime(timezone=True)


def india_day_start(now: datetime) -> datetime:
    """00:00 India time of the day that contains ``now``, as an aware UTC instant."""
    local = as_utc(now).astimezone(INDIA)
    return datetime(local.year, local.month, local.day, tzinfo=INDIA).astimezone(timezone.utc)


def admits(*, paused: bool, remaining_paise: int, first_slice_paise: int) -> bool:
    return not paused and first_slice_paise > 0 and remaining_paise >= first_slice_paise


@dataclass(frozen=True)
class CeilingUsage:
    day_start: datetime
    ceiling_paise: int
    spent_today_paise: int
    unspent_first_slices_paise: int

    @property
    def remaining_today_paise(self) -> int:
        return max(0, self.ceiling_paise - self.spent_today_paise - self.unspent_first_slices_paise)

    def as_payload(self, first_slice_paise: int) -> dict[str, object]:
        return {
            "dayStart": self.day_start.isoformat(),
            "ceilingPaise": self.ceiling_paise,
            "spentTodayPaise": self.spent_today_paise,
            "unspentFirstSlicesPaise": self.unspent_first_slices_paise,
            "remainingTodayPaise": self.remaining_today_paise,
            "firstSlicePaise": first_slice_paise,
            "admitsOneStart": admits(
                paused=False, remaining_paise=self.remaining_today_paise, first_slice_paise=first_slice_paise
            ),
        }


class TrialDailyCeiling:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def usage(self, now: datetime, ceiling_paise: int, first_slice_paise: int) -> CeilingUsage:
        day_start = india_day_start(now)
        spent = (
            await self._session.execute(
                text(
                    "SELECT COALESCE(SUM(CASE WHEN r.state = 'SETTLED' THEN r.actual_paise ELSE r.reserved_paise END), 0) "
                    "FROM business.wallet_reservations r "
                    "JOIN business.wallet_accounts a ON a.tenant_id = r.tenant_id AND a.account_id = r.account_id "
                    "WHERE a.account_class = 'TRIAL' AND r.state IN ('RESERVED', 'UNKNOWN', 'SETTLED') "
                    "AND r.created_at >= :day_start"
                ).bindparams(bindparam("day_start", day_start, type_=_TS))
            )
        ).scalar_one()
        started = (
            await self._session.execute(
                text(
                    "SELECT trial_id FROM trial_allocations WHERE started_at >= :day_start AND started_at < :day_end"
                ).bindparams(
                    bindparam("day_start", day_start, type_=_TS),
                    bindparam("day_end", day_start + timedelta(days=1), type_=_TS),
                )
            )
        ).fetchall()
        spends = await spend_by_trial(self._session, [uuid.UUID(str(row[0])) for row in started])
        unspent = sum(max(0, first_slice_paise - spend.exposure_paise) for spend in spends.values())
        return CeilingUsage(day_start, ceiling_paise, int(spent), unspent)
