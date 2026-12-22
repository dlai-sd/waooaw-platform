"""The cumulative evaluation spend cap: INR 5,000 across every real-provider run (Founder decision D5, entry check 8)."""

from __future__ import annotations

import json
from pathlib import Path

from visitor_simulation.customer import CostCapExceeded, RunBudget

CAP_PAISE = 500_000  # INR 5,000
LEDGER_SCHEMA = "waooaw.evaluation-spend-ledger/v1"


class SpendCapExceeded(CostCapExceeded):
    """The next charge would take cumulative evaluation spend past the cap; the run stops before the call."""


class SpendLedger:
    """A committed record of cumulative spend that starts at zero; a missing or malformed ledger refuses a real-provider run."""

    def __init__(self, path: Path, cap_paise: int = CAP_PAISE) -> None:
        self.path = path
        self.cap_paise = cap_paise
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

    def remaining_paise(self) -> float:
        return self.cap_paise - self.spent_paise

    def charge(self, cost_paise: float, *, run_id: str, provider: str, model: str) -> None:
        if cost_paise < 0:
            raise ValueError("a charge cannot be negative")
        if self.spent_paise + cost_paise > self.cap_paise:
            raise SpendCapExceeded(f"cumulative evaluation spend would pass the cap of {self.cap_paise} paise")
        self.spent_paise += cost_paise
        self.entries.append({"runId": run_id, "provider": provider, "model": model, "costPaise": cost_paise})

    def save(self) -> None:
        body = {
            "schema": LEDGER_SCHEMA,
            "capPaise": self.cap_paise,
            "spentPaise": round(self.spent_paise, 2),
            "entries": self.entries,
        }
        self.path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")


class EvaluationBudget(RunBudget):
    """``RunBudget`` plus the cumulative paise cap. A real provider needs a ledger; scripted runs cost nothing."""

    def __init__(
        self, ledger: SpendLedger | None = None, *, real_provider: bool = False, run_id: str = "run", **caps: int
    ) -> None:
        super().__init__(**caps)
        if real_provider and ledger is None:
            raise SpendCapExceeded("a real-provider run needs the spend ledger; the cap is wired before any real call")
        self.ledger = ledger
        self.run_id = run_id
        self.run_cost_paise = 0.0

    def charge_cost(self, cost_paise: float, *, provider: str, model: str) -> None:
        if self.ledger is not None:
            self.ledger.charge(cost_paise, run_id=self.run_id, provider=provider, model=model)
        self.run_cost_paise += cost_paise
