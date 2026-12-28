# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.1, P6.7 (WC229-R028, WC229-R049)
# Constitutional basis: C-059, C-088, C-089
"""A shared cost attributed to a relationship counts in its period's exposure through the production reserve path on PostgreSQL built from the whole init chain."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_wc212_credit_guard_postgres import identity, seed
from test_wc229_period_cost_cap_postgres import ENFORCED, cap, world  # noqa: F401

pytestmark = pytest.mark.integration


async def _share(sessions, row: dict, paise: int, *, period: bool = True) -> None:
    from meter.shared_cost import record_shared_cost

    now = datetime.now(timezone.utc)
    async with sessions() as session, session.begin():
        await record_shared_cost(
            session,
            event_id=f"evt-{uuid4()}",
            total_paise=paise,
            basis="usage:test",
            shares={UUID(row["relationship"]): (UUID(row["tenant"]), paise)},
            period_start=now if period else None,
            period_end=now + timedelta(days=1) if period else None,
        )


def test_an_attributed_shared_cost_uses_up_the_periods_headroom_and_an_event_without_a_period_is_never_counted(world) -> None:  # noqa: F811
    from meter.allowance_service import AllowanceDenied, OfferingAllowanceService

    sessions, engine = world

    async def run() -> None:
        row = await seed(sessions, granted=50)
        await cap(sessions, row, 500)
        await _share(sessions, row, 450)
        await _share(sessions, row, 10_000, period=False)
        service = OfferingAllowanceService(sessions, ENFORCED)
        with pytest.raises(AllowanceDenied, match="ALLOWANCE_PERIOD_COST_CAP"):
            await service.reserve(identity(row, units_digest="a" * 64), 1)  # 450 shared + 100 ceiling > 500
        other = await seed(sessions, granted=50)
        await cap(sessions, other, 500)
        await _share(sessions, other, 300)
        await service.reserve(identity(other, units_digest="b" * 64), 1)  # 300 + 100 fits
        await engine.dispose()

    asyncio.run(run())
