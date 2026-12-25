# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (WC227-R002, R010, R016, R025, R038); Founder review findings R02 to R05
# Constitutional basis: C-059 (Implementation Traceability)
"""The single-provider live pilot, assembled from the parts the Founder's review asked for, and refused until every gate is open.

Parts: ten pilot scenarios from the sealed matrix; a question-responsive synthetic customer that holds the dossier facts; the governed-chain
ports with exact reply-to-execution correlation; the INR 600 pilot scope cap inside the INR 5,000 guard; reconciliation of unsettled spend.
``rehearse`` runs the whole assembly against a scripted platform at zero cost (engineering evidence only). ``assert_live_allowed`` refuses a
live run unless the readiness checks for the single-provider scope are all PASS, so F2, F4 and the attested Demo status cannot be skipped.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from .budget import EvaluationBudget, SpendLedger, reconcile_unsettled
from .live_chain import LiveChainSubject
from .live_ports import CustomerConversationDriver, FounderLifecycleReader, FounderTraceReader, TraceBackedSettlement, Transport
from .readiness import Check, assert_live_run_allowed, evaluate
from .scenario import Scenario, Turn, load_scenario
from .synthetic_customer import ResponsiveSubject, load_facts

WAVE1 = Path(__file__).resolve().parents[2] / "tests/fixtures/professional-evaluation/wave1"
PILOT_SCOPE = "pilot"
PILOT_CAP_PAISE = 80_000  # INR 800, a hard cap inside the INR 5,000 guard (INR 600 until the Founder added INR 200 on 2026-12-25 for the intelligence-core cycle)
L3_PIN = "digital_marketing_expertise@1"


def pilot_plan() -> dict[str, dict[str, str]]:
    """Scenario id to business, personality and language, from the committed coverage matrix pilot subset."""
    matrix = json.loads((WAVE1 / "coverage-matrix.v1.json").read_text(encoding="utf-8"))
    base = {item["id"]: item for item in matrix["base"]}
    return {f"wave1-{key}": {k: base[key][k] for k in ("business", "personality", "language")} for key in matrix["pilotSubset"]}


TURNS_PER_RUN = (
    8  # the cost basis of the pilot estimate is about a dozen turns a run; eight keeps discovery realistic and the cap safe
)


def load_pilot_scenarios(turns: int = TURNS_PER_RUN) -> list[Scenario]:
    """The ten pilot scenarios, each padded to ``turns`` owner turns. A padded turn carries no text: the responsive customer says what the
    professional's last reply calls for, or asks what it suggests, so the conversation continues without scripted answers.
    """
    scenarios = [load_scenario(WAVE1 / "scenarios" / f"{scenario_id}.json") for scenario_id in pilot_plan()]
    return [replace(s, turns=(*s.turns, *(Turn("", 0) for _ in range(max(0, turns - len(s.turns)))))) for s in scenarios]


def assert_live_allowed_for_pilot(root: Path, status: Mapping[str, Any] | None, binding: Mapping[str, Any] | None) -> list[Check]:
    """Refuse the live pilot unless every single-provider readiness check is PASS (F2 balance, F4 Demo status, digests, switches)."""
    results = evaluate(root, status, binding, "single")
    assert_live_run_allowed(results)
    return results


def l3_state(digests: Mapping[str, str]) -> str:
    """What the trace can prove about the DMA L3 layer: RESOLVED when the pin is in the binding, never CONSUMED (D-003 is open)."""
    return "RESOLVED_NOT_PROVEN_CONSUMED" if f"layer:{L3_PIN}" in digests else "NOT_PINNED"


def build_governed_subject(
    ledger: SpendLedger,
    *,
    transport: Transport,
    base_url: str,
    tenant_id: str,
    relationship_id: str,
    customer_headers: Any,
    founder_headers: Any,
    skill_id: str,
    model_id: str,
    max_turn_paise: float = 100.0,
    run_id: str = "pilot",
    **driver_options: Any,
) -> tuple[EvaluationBudget, LiveChainSubject, CustomerConversationDriver, FounderTraceReader]:
    budget = EvaluationBudget(ledger, run_id=run_id, scope=PILOT_SCOPE, scope_cap_paise=PILOT_CAP_PAISE)
    driver = CustomerConversationDriver(
        base_url, tenant_id, relationship_id, customer_headers, skill_id=skill_id, transport=transport, **driver_options
    )
    reader = FounderTraceReader(base_url, founder_headers, transport=transport)
    subject = LiveChainSubject(
        budget,
        model_id=model_id,
        max_turn_paise=max_turn_paise,
        driver=driver,
        trace=reader,
        settlement=TraceBackedSettlement(reader),
        lifecycle=FounderLifecycleReader(base_url, tenant_id, relationship_id, founder_headers, transport=transport),
    )
    return budget, subject, driver, reader


def responsive(subject: Any) -> ResponsiveSubject:
    return ResponsiveSubject(subject, load_facts(), pilot_plan())


def reconciliation_report(ledger: SpendLedger, traced_settlements: Mapping[str, float]) -> dict[str, object]:
    return reconcile_unsettled(ledger, traced_settlements)


def scenario_ids(scenarios: Sequence[Scenario]) -> list[str]:
    return [scenario.scenario_id for scenario in scenarios]
