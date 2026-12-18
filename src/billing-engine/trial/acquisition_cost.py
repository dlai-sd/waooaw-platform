# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.8 (WC220-R036, WC220-R018)
# Constitutional basis: C-001, C-059, C-101
"""The trial acquisition-cost read model: what each trial cost, from the wallet's own reservations and settlements.

There is no second ledger. A trial's grant lot is source_ref ``trial:<trialId>`` on its TRIAL account, and every reservation on that
account is the trial's spend. The view holds no customer text, no credential and no agency money. Read only.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from wallet.entity_models import as_json_object, as_utc

_TS = DateTime(timezone=True)
UNASSIGNED_TRANCHE = "UNASSIGNED"
_TRANCHES = ("T1", "T2", "T3", "T4")


@dataclass
class TrialSpend:
    trial_id: uuid.UUID
    cap_paise: int = 0
    settled_paise: int = 0
    reserved_paise: int = 0
    by_tranche: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    by_component: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    @property
    def exposure_paise(self) -> int:
        return self.settled_paise + self.reserved_paise


async def spend_by_trial(session: AsyncSession, trial_ids: list[uuid.UUID]) -> dict[uuid.UUID, TrialSpend]:
    """The cap, the settled spend and the open reservations of each trial, read from its TRIAL account."""
    spends = {trial_id: TrialSpend(trial_id) for trial_id in trial_ids}
    if not trial_ids:
        return spends
    refs = {f"trial:{trial_id}": trial_id for trial_id in trial_ids}
    lots = (
        await session.execute(
            text(
                "SELECT source_ref, account_id, credited_paise FROM business.wallet_lots "
                "WHERE source_kind = 'TRIAL_GRANT' AND source_ref IN :refs"
            ).bindparams(bindparam("refs", expanding=True)),
            {"refs": list(refs)},
        )
    ).fetchall()
    account_trial: dict[str, uuid.UUID] = {}
    for source_ref, account_id, credited in lots:
        trial_id = refs[str(source_ref)]
        account_trial[str(account_id)] = trial_id
        spends[trial_id].cap_paise += int(credited)
    if not account_trial:
        return spends
    reservations = (
        await session.execute(
            text(
                "SELECT account_id, component_id, state, reserved_paise, actual_paise, pinned_versions "
                "FROM business.wallet_reservations WHERE account_id IN :accounts AND state IN ('SETTLED', 'RESERVED', 'UNKNOWN')"
            ).bindparams(bindparam("accounts", expanding=True)),
            {"accounts": list(account_trial)},
        )
    ).fetchall()
    for account_id, component_id, state, reserved, actual, pinned in reservations:
        spend = spends[account_trial[str(account_id)]]
        if state == "SETTLED":
            paise = int(actual or 0)
            spend.settled_paise += paise
            tranche = str(as_json_object(pinned).get("tranche") or UNASSIGNED_TRANCHE)
            spend.by_tranche[tranche if tranche in _TRANCHES else UNASSIGNED_TRANCHE] += paise
            spend.by_component[str(component_id)] += paise
        else:
            spend.reserved_paise += int(reserved)
    return spends


class TrialAcquisitionCost:
    """trialAcquisitionCost for every trial that started in a window (pack 4 section 6.8)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def for_window(self, started_from: datetime, started_to: datetime) -> list[dict[str, object]]:
        trials = (
            await self._session.execute(
                text(
                    "SELECT trial_id, agent_type, started_at, expires_at, status FROM trial_allocations "
                    "WHERE started_at >= :started_from AND started_at < :started_to ORDER BY started_at"
                ).bindparams(
                    bindparam("started_from", as_utc(started_from), type_=_TS),
                    bindparam("started_to", as_utc(started_to), type_=_TS),
                )
            )
        ).fetchall()
        ids = [uuid.UUID(str(row[0])) for row in trials]
        spends = await spend_by_trial(self._session, ids)
        now = datetime.now(tz=timezone.utc)
        cost: list[dict[str, object]] = []
        for trial_id_value, agent_type, started_at, expires_at, status in trials:
            trial_id = uuid.UUID(str(trial_id_value))
            spend = spends[trial_id]
            outcome = str(status)
            if outcome == "ACTIVE" and as_utc(expires_at) <= now:
                outcome = "EXPIRED"
            cost.append(
                {
                    "trialId": str(trial_id),
                    "agentType": str(agent_type),
                    "domainTag": None,
                    "startedAt": as_utc(started_at).isoformat(),
                    "capPaise": spend.cap_paise,
                    "settledPaise": spend.settled_paise,
                    "byTranche": [
                        {"tranche": tranche, "settledPaise": paise} for tranche, paise in sorted(spend.by_tranche.items())
                    ],
                    "byComponent": [
                        {"component": component, "settledPaise": paise}
                        for component, paise in sorted(spend.by_component.items())
                    ],
                    "outcome": outcome,
                }
            )
        return cost
