"""The cumulative evaluation spend cap: INR 5,000 across every real-provider run (Founder decision D5, entry check 8)."""

from __future__ import annotations

import json
import logging
import math
from collections.abc import Mapping
from pathlib import Path

from visitor_simulation.customer import CostCapExceeded, RunBudget

LOGGER = logging.getLogger(__name__)

CAP_PAISE = 500_000  # INR 5,000
LEDGER_SCHEMA = "waooaw.evaluation-spend-ledger/v1"
PENDING = "PENDING_FOUNDER_CONFIRMATION"
OPENING_KIND = "OPENING_BALANCE"
OPENING_NOTE = "opening balance confirmed"

# Direction record section 5 allocations in paise; they sum to the cap and are rescaled, never extended.
STAGE_ALLOCATIONS_PAISE: dict[str, int] = {
    "probe": 25_000,
    "baselines": 70_000,
    "cd": 50_000,
    "ce": 75_000,
    "parity": 100_000,
    "cf": 150_000,
    "reserve": 30_000,
}
HALT_FACTOR = 1.2  # a stage halts at 120 percent of its allocation
INTERIM_STAGES = frozenset({"cd", "ce"})


class SpendCapExceeded(CostCapExceeded):
    """The next charge would take cumulative evaluation spend past the cap; the run stops before the call."""


class OpeningBalanceUnconfirmed(SpendCapExceeded):
    """No dated 'opening balance confirmed' first entry exists; live runs are refused, deterministic work is not."""


class StageHalt(CostCapExceeded):
    """A stage would pass 120 percent of its allocation."""


class ScopeCapExceeded(SpendCapExceeded):
    """A scoped hard cap (for example the INR 600 pilot cap) is reached; the run stops, and the spend that reached it is already recorded."""


class SpendLedger:
    """A committed record of cumulative spend; a missing or malformed ledger refuses a real-provider run.

    With ``require_opening`` the ledger also refuses every charge until a dated first entry confirms the opening balance.
    The cumulative cap is checked on the ledger total (opening balance plus all entries) before any stage limit.
    """

    def __init__(self, path: Path, cap_paise: int = CAP_PAISE, *, require_opening: bool = False) -> None:
        self.path = path
        self.cap_paise = cap_paise
        self.require_opening = require_opening
        self.entries: list[dict[str, object]] = []
        self.spent_paise = 0.0
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if data.get("schema") != LEDGER_SCHEMA or int(data.get("capPaise", -1)) != self.cap_paise:
            raise SpendCapExceeded("the spend ledger is malformed or records a different cap")
        self.entries = list(data.get("entries", ()))
        self.spent_paise = float(sum(float(entry["costPaise"]) for entry in self.entries))
        if data.get("openingBalance", PENDING) != PENDING and not self.opening_confirmed:
            raise SpendCapExceeded("the spend ledger states an opening balance but has no dated first entry for it")

    @property
    def opening_confirmed(self) -> bool:
        first = self.entries[0] if self.entries else {}
        return first.get("kind") == OPENING_KIND and bool(first.get("date")) and first.get("note") == OPENING_NOTE

    @property
    def opening_paise(self) -> float:
        return float(self.entries[0]["costPaise"]) if self.opening_confirmed else 0.0

    @property
    def total_paise(self) -> float:
        return self.spent_paise

    def remaining_paise(self) -> float:
        return self.cap_paise - self.spent_paise

    def confirm_opening(self, paise: float, *, date: str, statement: str) -> None:
        """Record the Founder-confirmed prior spend as the dated first entry; only possible on an empty ledger."""
        if self.entries:
            raise ValueError("the opening balance must be the first entry")
        if paise < 0 or paise > self.cap_paise or not date or not statement:
            raise ValueError("an opening balance needs a non-negative amount within the cap, a date and the statement")
        self.entries.append(
            {
                "kind": OPENING_KIND,
                "note": OPENING_NOTE,
                "date": date,
                "statement": statement,
                "runId": "opening-balance",
                "provider": "-",
                "model": "-",
                "costPaise": paise,
            }
        )
        self.spent_paise += paise

    def stage_limits_paise(self) -> dict[str, float]:
        """The stage table rescaled proportionally to the cap left after the opening balance; never extended."""
        scale = max(0.0, self.cap_paise - self.opening_paise) / CAP_PAISE
        return {stage: amount * scale for stage, amount in STAGE_ALLOCATIONS_PAISE.items()}

    def stage_spent_paise(self, stage: str) -> float:
        return float(sum(float(e["costPaise"]) for e in self.entries if e.get("stage") == stage))

    def scope_spent_paise(self, scope: str) -> float:
        """Spend recorded under one scope (for example the pilot), whatever the stage."""
        return float(sum(float(e["costPaise"]) for e in self.entries if e.get("scope") == scope))

    def assert_live_allowed(self) -> None:
        """Run before every live call, whatever the stage, cache state or reserve."""
        if self.require_opening and not self.opening_confirmed:
            raise OpeningBalanceUnconfirmed("the opening balance is not confirmed; live runs are refused")
        if self.spent_paise >= self.cap_paise:
            raise SpendCapExceeded(f"cumulative evaluation spend has reached the cap of {self.cap_paise} paise")

    def assert_headroom(
        self,
        ceiling_paise: float,
        *,
        stage: str | None = None,
        scope: str | None = None,
        scope_cap_paise: float | None = None,
    ) -> None:
        """Refuse BEFORE a chargeable call when its maximum cost would pass the cumulative cap, the scope cap or 120 percent of the stage."""
        self.assert_live_allowed()
        if self.spent_paise + ceiling_paise > self.cap_paise:
            raise SpendCapExceeded(f"a turn of up to {ceiling_paise} paise would pass the cap of {self.cap_paise} paise")
        if scope is not None and scope_cap_paise is not None and self.scope_spent_paise(scope) + ceiling_paise > scope_cap_paise:
            raise ScopeCapExceeded(f"a turn of up to {ceiling_paise} paise would pass the {scope} cap of {scope_cap_paise} paise")
        if stage is not None:
            if stage not in STAGE_ALLOCATIONS_PAISE:
                raise ValueError(f"unknown stage {stage!r}")
            if self.stage_spent_paise(stage) + ceiling_paise > self.stage_limits_paise()[stage] * HALT_FACTOR:
                raise StageHalt(f"a turn of up to {ceiling_paise} paise would pass 120 percent of stage {stage}")

    def charge(
        self,
        cost_paise: float,
        *,
        run_id: str,
        provider: str,
        model: str,
        stage: str | None = None,
        reserve_for: str | None = None,
        scope: str | None = None,
        scope_cap_paise: float | None = None,
        turn_ref: str | None = None,
    ) -> None:
        if cost_paise < 0:
            raise ValueError("a charge cannot be negative")
        if stage is not None and stage not in STAGE_ALLOCATIONS_PAISE:
            raise ValueError(f"unknown stage {stage!r}")
        if (stage == "reserve") != (reserve_for is not None) or (
            reserve_for is not None and reserve_for not in STAGE_ALLOCATIONS_PAISE
        ):
            raise ValueError("a reserve draw names the stage it is for, and only the reserve stage takes one")
        if self.require_opening and not self.opening_confirmed:
            raise OpeningBalanceUnconfirmed("the opening balance is not confirmed; live runs are refused")
        if self.spent_paise + cost_paise > self.cap_paise:
            raise SpendCapExceeded(f"cumulative evaluation spend would pass the cap of {self.cap_paise} paise")
        if stage is not None:
            limit = self.stage_limits_paise()[stage] * HALT_FACTOR
            if self.stage_spent_paise(stage) + cost_paise > limit:
                raise StageHalt(f"stage {stage} would pass 120 percent of its allocation")
        entry: dict[str, object] = {"runId": run_id, "provider": provider, "model": model, "costPaise": cost_paise}
        if stage is not None:
            entry["stage"] = stage
        if scope is not None:
            entry["scope"] = scope
        if turn_ref is not None:
            entry["turnRef"] = turn_ref
        if reserve_for is not None:
            entry["reserveFor"] = reserve_for
            LOGGER.warning("reserve draw of %s paise for stage %s by run %s", cost_paise, reserve_for, run_id)
        self.spent_paise += cost_paise
        self.entries.append(entry)
        # A call that may already have been paid is recorded first; only then does the scope cap halt the run.
        if scope is not None and scope_cap_paise is not None and self.scope_spent_paise(scope) > scope_cap_paise:
            raise ScopeCapExceeded(
                f"the {scope} cap of {scope_cap_paise} paise is exceeded; the spend is recorded and the run stops"
            )

    def save(self) -> None:
        body = {
            "schema": LEDGER_SCHEMA,
            "capPaise": self.cap_paise,
            "openingBalance": self.opening_paise if self.opening_confirmed else PENDING,
            "spentPaise": round(self.spent_paise, 2),
            "entries": self.entries,
        }
        if self.path.exists():
            # The repository search that justified the opening balance is evidence, not spend: a save never drops it.
            kept = json.loads(self.path.read_text(encoding="utf-8")).get("repositoryEvidence")
            if kept is not None:
                body["repositoryEvidence"] = kept
        self.path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def screening_runs(stage: str, runs_per_scenario: int) -> int:
    """Interim screening N applies only to C-D and C-E; baselines, parity and C-F run the full count."""
    return max(1, math.ceil(runs_per_scenario / 3)) if stage in INTERIM_STAGES else runs_per_scenario


def evidence_label(stage: str) -> str:
    return "INTERIM" if stage in INTERIM_STAGES else "FULL"


class ProbeProjectionExceeded(SpendCapExceeded):
    """The stage 0 probe projects the programme over the remaining cap; stop and report, never reduce final-stage N."""

    def __init__(self, report: dict[str, object]) -> None:
        super().__init__("the probe projects the programme over the cap; stopped, final-stage N is not reduced")
        self.report = report


def assert_probe_projection(per_turn_paise: float, programme_turns: dict[str, int], ledger: SpendLedger) -> dict[str, object]:
    """Project the programme from the probe's per-turn cost; over the remaining cap it raises with a report."""
    projected = per_turn_paise * sum(programme_turns.values())
    remaining = ledger.remaining_paise()
    report: dict[str, object] = {
        "perTurnPaise": per_turn_paise,
        "projectedPaise": projected,
        "remainingPaise": remaining,
        "stopped": projected > remaining,
        "finalStageRunsReduced": False,
    }
    if projected > remaining:
        raise ProbeProjectionExceeded(report)
    return report


class EvaluationBudget(RunBudget):
    """``RunBudget`` plus the cumulative paise cap. A real provider needs a ledger; scripted runs cost nothing."""

    def __init__(
        self,
        ledger: SpendLedger | None = None,
        *,
        real_provider: bool = False,
        run_id: str = "run",
        stage: str | None = None,
        reserve_for: str | None = None,
        scope: str | None = None,
        scope_cap_paise: float | None = None,
        **caps: int,
    ) -> None:
        super().__init__(**caps)
        if real_provider and ledger is None:
            raise SpendCapExceeded("a real-provider run needs the spend ledger; the cap is wired before any real call")
        if real_provider and ledger is not None:
            ledger.assert_live_allowed()
        self.ledger = ledger
        self.run_id = run_id
        self.stage = stage
        self.reserve_for = reserve_for
        self.scope = scope
        self.scope_cap_paise = scope_cap_paise
        self.run_cost_paise = 0.0

    def assert_headroom(self, ceiling_paise: float) -> None:
        """The pre-call check for one turn of at most ``ceiling_paise``; a scripted run without a ledger has nothing to check."""
        if self.ledger is not None:
            self.ledger.assert_headroom(ceiling_paise, stage=self.stage, scope=self.scope, scope_cap_paise=self.scope_cap_paise)

    def charge_cost(self, cost_paise: float, *, provider: str, model: str, turn_ref: str | None = None) -> None:
        if self.ledger is not None:
            try:
                self.ledger.charge(
                    cost_paise,
                    run_id=self.run_id,
                    provider=provider,
                    model=model,
                    stage=self.stage,
                    reserve_for=self.reserve_for,
                    scope=self.scope,
                    scope_cap_paise=self.scope_cap_paise,
                    turn_ref=turn_ref,
                )
                self.ledger.save()  # durable at once: a crash after a paid call must never lose the record of it
            except ScopeCapExceeded:
                self.ledger.save()
                self.run_cost_paise += cost_paise  # recorded in the ledger before the halt; the run total follows it
                raise
        self.run_cost_paise += cost_paise


def reconcile_unsettled(ledger: SpendLedger, settled_by_turn: Mapping[str, float]) -> dict[str, object]:
    """Compare every unsettled estimate (a call that timed out or failed after it may have been paid) with the settlement later traced.

    The ledger is append-only and keeps the upper bound recorded at the time; this report names, per turn, what was recorded, what the
    trace shows was settled and the overstatement, so the Founder sees the true cost without any entry being edited or removed.
    """
    rows = []
    for entry in ledger.entries:
        if entry.get("model") != "unsettled-estimate":
            continue
        ref = str(entry.get("turnRef", ""))
        recorded = float(entry["costPaise"])
        settled = settled_by_turn.get(ref) if ref else None
        rows.append(
            {
                "runId": entry.get("runId"),
                "turnRef": ref or None,
                "recordedPaise": recorded,
                "tracedSettledPaise": settled,
                "overstatementPaise": None if settled is None else round(recorded - settled, 2),
                "state": "UNRECONCILED" if settled is None else "RECONCILED",
            }
        )
    return {
        "unsettledEntries": len(rows),
        "recordedPaise": round(sum(float(r["recordedPaise"]) for r in rows), 2),
        "unreconciled": sum(1 for r in rows if r["state"] == "UNRECONCILED"),
        "rows": rows,
    }
