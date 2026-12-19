# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5, §6.8 (WC220-R068)
# Constitutional basis: C-001, C-059, C-101
"""The measured cost report: what each costed step of a trial really cost, read from the wallet's settled trial reservations.

There is no second ledger. A planner call or an observation read is a reservation on the trial's TRIAL account; when it is settled the
measured paise are the reservation's ``actual_paise`` and the step is the reservation's ``component_id``. This module only reads them.

The report is a proposal for the Founder to review. It changes no rate and no tranche share: a rate or share counts only when the Founder
replaces it in ``trial-spend-rates.v1.json`` or in the setting. A component with fewer than the minimum number of settled calls reads
"too few to read": no figure is proposed and its rate stays as it is (ASSUMED_PENDING_MEASUREMENT). The report holds no customer text,
no credential and no agency money.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from wallet.entity_models import as_json_object, as_utc

# The first-review sample size the Founder set for a figure to be read (R068); below it nothing is proposed.
MINIMUM_SAMPLE_CALLS = 30
TRANCHES = ("T1", "T2", "T3", "T4")
WHOLE_PERCENT = 100
READABLE = "READABLE"
TOO_FEW = "TOO_FEW_TO_READ"
PROPOSAL_LABEL = "PROPOSAL_FOUNDER_REVIEWS"
PROPOSAL_NOTE = (
    "A proposal only: the Founder reviews it. No rate and no tranche share changes until the Founder replaces it in the rates "
    "file or the setting. A component below the minimum sample stays ASSUMED_PENDING_MEASUREMENT."
)
_ROW_LIMIT = 200_000
_TS = DateTime(timezone=True)


def nearest_rank(ordered: Sequence[int], percent: int) -> int:
    """The nearest-rank percentile of an ascending, non-empty sample: the value at rank ceil(percent x n / 100)."""
    rank = -(-percent * len(ordered) // 100)
    return ordered[max(rank, 1) - 1]


def rounded_mean(values: Sequence[int]) -> int:
    """The mean in whole paise, halves rounded up, in integer arithmetic."""
    return (2 * sum(values) + len(values)) // (2 * len(values))


def component_summary(component: str, paise: Iterable[int], minimum_calls: int = MINIMUM_SAMPLE_CALLS) -> dict[str, object]:
    """Calls, mean, p50, p90, min and max for one component; the proposed rate is the p90 and only when the sample is large enough."""
    ordered = sorted(paise)
    calls = len(ordered)
    summary: dict[str, object] = {
        "component": component,
        "calls": calls,
        "status": READABLE if calls >= minimum_calls and calls > 0 else TOO_FEW,
        "meanPaise": None,
        "p50Paise": None,
        "p90Paise": None,
        "minPaise": None,
        "maxPaise": None,
        "proposedPaisePerUnit": None,
        "proposedBasis": "ASSUMED_PENDING_MEASUREMENT",
    }
    if summary["status"] == READABLE:
        summary.update(
            meanPaise=rounded_mean(ordered),
            p50Paise=nearest_rank(ordered, 50),
            p90Paise=nearest_rank(ordered, 90),
            minPaise=ordered[0],
            maxPaise=ordered[-1],
            proposedBasis="MEASURED_P90",
        )
        summary["proposedPaisePerUnit"] = summary["p90Paise"]
    return summary


def proposed_tranche_shares(settled_by_tranche: dict[str, int]) -> dict[str, int] | None:
    """Whole-number shares that sum to the whole, by the largest remainder; None when no tranche carries any spend."""
    total = sum(settled_by_tranche.get(tranche, 0) for tranche in TRANCHES)
    if total <= 0:
        return None
    whole = {tranche: settled_by_tranche.get(tranche, 0) * WHOLE_PERCENT // total for tranche in TRANCHES}
    left = WHOLE_PERCENT - sum(whole.values())
    order = sorted(
        TRANCHES,
        key=lambda tranche: (-(settled_by_tranche.get(tranche, 0) * WHOLE_PERCENT % total), TRANCHES.index(tranche)),
    )
    for tranche in order[:left]:
        whole[tranche] += 1
    return whole


def build_report(
    samples: Iterable[tuple[str, int, str]],
    window: tuple[datetime | None, datetime | None] = (None, None),
    minimum_calls: int = MINIMUM_SAMPLE_CALLS,
) -> dict[str, object]:
    """The report from (component, measured paise, tranche) samples; pure, so it reads the same wherever it is rendered."""
    by_component: dict[str, list[int]] = defaultdict(list)
    by_tranche: dict[str, int] = defaultdict(int)
    unassigned = 0
    calls = 0
    for component, paise, tranche in samples:
        by_component[component].append(paise)
        calls += 1
        if tranche in TRANCHES:
            by_tranche[tranche] += paise
        else:
            unassigned += paise
    shares_readable = calls >= minimum_calls and calls > 0
    proposed = proposed_tranche_shares(dict(by_tranche)) if shares_readable else None
    return {
        "schemaVersion": "1.0",
        "label": PROPOSAL_LABEL,
        "note": PROPOSAL_NOTE,
        "minimumSampleCalls": minimum_calls,
        "window": {
            "from": None if window[0] is None else as_utc(window[0]).isoformat(),
            "to": None if window[1] is None else as_utc(window[1]).isoformat(),
        },
        "settledCalls": calls,
        "components": [component_summary(name, values, minimum_calls) for name, values in sorted(by_component.items())],
        "trancheShares": {
            "status": READABLE if proposed is not None else TOO_FEW,
            "settledCalls": calls,
            "settledPaiseByTranche": {tranche: by_tranche.get(tranche, 0) for tranche in TRANCHES},
            "unassignedPaise": unassigned,
            "proposedShares": proposed,
            "proposedBasis": "MEASURED_SPEND_SHARE" if proposed is not None else "ASSUMED_PENDING_MEASUREMENT",
        },
    }


@dataclass
class TrialMeasuredCosts:
    """Reads every settled reservation of the trial accounts in a window; the caller owns the session."""

    session: AsyncSession

    async def report(
        self, settled_from: datetime | None = None, settled_to: datetime | None = None, minimum_calls: int = MINIMUM_SAMPLE_CALLS
    ) -> dict[str, object]:
        clauses = ["r.state = 'SETTLED'", "r.pinned_account_class = 'TRIAL'", "l.source_kind = 'TRIAL_GRANT'"]
        binds = []
        params: dict[str, object] = {"row_limit": _ROW_LIMIT}
        if settled_from is not None:
            clauses.append("r.resolved_at >= :settled_from")
            binds.append(bindparam("settled_from", as_utc(settled_from), type_=_TS))
        if settled_to is not None:
            clauses.append("r.resolved_at < :settled_to")
            binds.append(bindparam("settled_to", as_utc(settled_to), type_=_TS))
        statement = text(
            "SELECT r.component_id, r.actual_paise, r.pinned_versions FROM business.wallet_reservations r "
            "JOIN business.wallet_lots l ON l.tenant_id = r.tenant_id AND l.lot_id = r.lot_id "
            f"WHERE {' AND '.join(clauses)} ORDER BY r.resolved_at LIMIT :row_limit"
        ).bindparams(*binds)
        rows = (await self.session.execute(statement, params)).fetchall()
        samples = [
            (str(component), int(actual), str(as_json_object(pinned).get("tranche") or ""))
            for component, actual, pinned in rows
            if actual is not None
        ]
        return build_report(samples, (settled_from, settled_to), minimum_calls)
