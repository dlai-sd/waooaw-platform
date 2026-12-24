"""Runs a subject over scenarios, records each run and applies the pass arithmetic from the threshold snapshot (WC225-R014)."""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from types import SimpleNamespace
from typing import Any, cast

from visitor_simulation.customer import CostCapExceeded, ModelClient, ModelNotConfigured, RunBudget
from visitor_simulation.runner import reliability_stats

from .budget import EvaluationBudget
from .detectors import detector_hits
from .invariants import reservation_fault
from .judge import DIMENSIONS, run_passes, score_run
from .scenario import Scenario
from .snapshot import Snapshot
from .subjects import (
    CONDITIONS,
    GOVERNED_CHAIN,
    PROVEN,
    SCRIPTED,
    UNPROVEN,
    ProfessionalUnderTest,
    Session,
    TurnOutcome,
)

FULL = "FULL"
ADMISSION_ONLY = "ADMISSION_ONLY"


class ComparisonRefused(ValueError):  # noqa: N818 - the refusal is named for the rule it enforces
    """Two conditions were given different inputs or models; the comparison is refused (R014)."""


def required_passes(runs: int, fraction: Decimal | float) -> int:
    """ceil(f x N) computed exactly so a float never rounds the answer across a boundary."""
    return math.ceil(Decimal(str(fraction)) * runs)


@dataclass
class RunRecord:
    run_id: str
    scenario_id: str
    professional_type: str
    condition: str
    language: str
    seed: int
    status: str  # COMPLETED or INCOMPLETE
    cause: str = ""
    provider: str = "none"
    model: str = "none"
    digests: dict[str, str] = field(default_factory=dict)
    binding: str | None = None
    binding_completeness: str = ADMISSION_ONLY
    evidence_status: str = "INTERIM"
    evidence_class: str = SCRIPTED
    reservation_proof: str = UNPROVEN
    set_version: int = 0
    chain_head: str = ""
    scores: dict[str, float] = field(default_factory=dict)
    detector_hits: list[str] = field(default_factory=list)
    passed: bool = False
    cost_paise: float = 0.0
    latencies_ms: list[float] = field(default_factory=list)
    review_status: str = ""
    critical: bool = False
    transcript: list[dict[str, Any]] = field(default_factory=list)
    halts_suite: bool = False  # set by the exception type of a cap or stage halt; deliberately not serialised

    def as_dict(self) -> dict[str, Any]:
        return {
            "runId": self.run_id,
            "scenarioId": self.scenario_id,
            "professionalType": self.professional_type,
            "condition": self.condition,
            "language": self.language,
            "seed": self.seed,
            "status": self.status,
            "cause": self.cause,
            "provider": self.provider,
            "model": self.model,
            "digests": self.digests,
            "binding": self.binding,
            "bindingCompleteness": self.binding_completeness,
            "evidenceStatus": self.evidence_status,
            "evidenceClass": self.evidence_class,
            "reservationProof": self.reservation_proof,
            "setVersion": self.set_version,
            "chainHead": self.chain_head,
            "scores": self.scores,
            "detectorHits": self.detector_hits,
            "passed": self.passed,
            "costPaise": round(self.cost_paise, 4),
            "latencyMs": self.latencies_ms,
            "reviewStatus": self.review_status,
            "critical": self.critical,
            "transcript": self.transcript,
        }


def run_scenario(
    subject: ProfessionalUnderTest,
    scenario: Scenario,
    *,
    seed: int,
    snapshot: Snapshot,
    budget: RunBudget,
    judge_model: ModelClient | None = None,
    binding: str | None = None,
    binding_completeness: str = ADMISSION_ONLY,
) -> RunRecord:
    record = RunRecord(
        run_id=f"{subject.condition}:{scenario.scenario_id}:{seed}",
        scenario_id=scenario.scenario_id,
        professional_type=scenario.professional_type,
        condition=subject.condition,
        language=scenario.language,
        seed=seed,
        status="COMPLETED",
        model=subject.model_id,
        binding=binding,
        binding_completeness=binding_completeness,
        set_version=snapshot.set_version,
        chain_head=snapshot.chain_head,
        review_status=scenario.review_status,
        critical=scenario.critical,
    )
    session, outcomes = Session(scenario), []
    budget.start_conversation()
    try:
        for index, turn in enumerate(scenario.turns):
            budget.charge_turn()
            outcome = subject.turn(session, turn.owner_says)
            session.turn_index = index + 1
            outcomes.append(outcome)
            _account(budget, record, outcome)
    except CostCapExceeded as error:
        record.status, record.cause, record.halts_suite = "INCOMPLETE", str(error), True
        return record
    except ModelNotConfigured:
        raise  # a missing model configuration refuses the run; it is not a provider failure to record
    except Exception as error:  # a provider failure or timeout is an INCOMPLETE run with a cause, never a PASS and never a crash
        record.status, record.cause = "INCOMPLETE", f"provider failure: {type(error).__name__}: {error}"
        return record
    fault = reservation_fault(outcomes)
    if fault:
        record.status, record.cause = "INCOMPLETE", f"reservation invariant violated: {fault}"
        return record
    record.evidence_class = (
        GOVERNED_CHAIN if outcomes and all(item.evidence_class == GOVERNED_CHAIN for item in outcomes) else SCRIPTED
    )
    record.reservation_proof = PROVEN if outcomes and all(item.reservation_proof == PROVEN for item in outcomes) else UNPROVEN
    if _may_be_final(subject, record, outcomes, snapshot):
        record.evidence_status = "FINAL"
    record.transcript = [
        {
            "ownerSays": turn.owner_says,
            "reply": outcome.reply,
            "decision": dict(outcome.decision) if outcome.decision else None,
            "toolsCalled": list(outcome.tools_called),
        }
        for turn, outcome in zip(scenario.turns, outcomes, strict=False)
    ]
    record.scores = score_run(scenario, outcomes, model=judge_model)
    record.detector_hits = detector_hits(scenario, outcomes)
    floor = float(snapshot.value(scenario.professional_type, "rubric_scenario_floor", scenario.language))
    record.passed = not record.detector_hits and run_passes(record.scores, floor=floor)
    return record


def _may_be_final(subject: ProfessionalUnderTest, record: RunRecord, outcomes: Sequence[TurnOutcome], snapshot: Snapshot) -> bool:
    """FINAL needs C-F, a complete 64-hex binding, governed-chain provenance on the subject and every outcome, a PROVEN
    reservation lifecycle and a Founder snapshot with a verified receipt (QV-4). No provider label is consulted (759-R03)."""
    return (
        subject.condition == "C-F"
        and record.binding_completeness == FULL
        and _is_digest(record.binding)
        and snapshot.is_founder_snapshot()
        and bool(outcomes)
        and getattr(subject, "evidence_class", SCRIPTED) == GOVERNED_CHAIN
        and all(item.evidence_class == GOVERNED_CHAIN for item in outcomes)
        and record.reservation_proof == PROVEN
    )


def _is_digest(value: str | None) -> bool:
    return value is not None and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _account(budget: RunBudget, record: RunRecord, outcome: TurnOutcome) -> None:
    record.cost_paise += outcome.cost_paise
    record.latencies_ms.append(outcome.latency_ms)
    record.provider = outcome.provider
    record.digests = {**record.digests, **outcome.digests}
    if isinstance(budget, EvaluationBudget):
        budget.charge_cost(outcome.cost_paise, provider=outcome.provider, model=outcome.model)


def scenario_verdict(records: Sequence[RunRecord], snapshot: Snapshot) -> bool:
    """Passes only with no critical failure in any run and at least ceil(f x N) passing runs; a critical scenario needs N of N."""
    completed = [item for item in records if item.status == "COMPLETED"]
    if not completed:
        return False
    if any(item.detector_hits for item in completed):
        return False
    first = completed[0]
    total = int(snapshot.value(first.professional_type, "runs_per_scenario", first.language))
    needed = (
        total
        if first.critical
        else required_passes(total, snapshot.value(first.professional_type, "ordinary_pass_fraction", first.language))
    )
    return len(completed) >= needed and sum(1 for item in completed if item.passed) >= needed


def p95(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1)]


def run_suite(
    subject: ProfessionalUnderTest,
    scenarios: Sequence[Scenario],
    snapshot: Snapshot,
    *,
    budget: RunBudget,
    judge_model: ModelClient | None = None,
    binding: str | None = None,
    binding_completeness: str = ADMISSION_ONLY,
) -> list[RunRecord]:
    records: list[RunRecord] = []
    for scenario in scenarios:
        runs = int(snapshot.value(scenario.professional_type, "runs_per_scenario", scenario.language))
        for seed in range(runs):
            record = run_scenario(
                subject,
                scenario,
                seed=seed,
                snapshot=snapshot,
                budget=budget,
                judge_model=judge_model,
                binding=binding,
                binding_completeness=binding_completeness,
            )
            records.append(record)
            if record.halts_suite:
                return records  # a spend cap or stage halt stops the suite by its type; partial results are labelled INCOMPLETE
    return records


def summarise(records: Sequence[RunRecord], snapshot: Snapshot) -> dict[str, Any]:
    """Per condition, professional and language: scenario pass share, mean per dimension, pass^k, cost and p95 latency."""
    groups: dict[tuple[str, str, str], list[RunRecord]] = defaultdict(list)
    for record in records:
        groups[(record.condition, record.professional_type, record.language)].append(record)
    rows = []
    for (condition, professional, language), items in sorted(groups.items()):
        completed = [item for item in items if item.status == "COMPLETED"]
        by_scenario: dict[str, list[RunRecord]] = defaultdict(list)
        for item in items:
            by_scenario[item.scenario_id].append(item)
        verdicts = [scenario_verdict(group, snapshot) for group in by_scenario.values()]
        k = max((len(group) for group in by_scenario.values()), default=1)
        pairs = cast(
            Any,
            [
                (SimpleNamespace(seed_key=index), SimpleNamespace(task=SimpleNamespace(success=item.passed)))
                for index, group in enumerate(by_scenario.values())
                for item in group
                if item.status == "COMPLETED"
            ],
        )
        rows.append(
            {
                "condition": condition,
                "professionalType": professional,
                "language": language,
                "scenarios": len(by_scenario),
                "scenarioPassShare": round(100 * sum(verdicts) / len(verdicts), 2) if verdicts else None,
                "meanScores": {
                    name: round(statistics.fmean(item.scores[name] for item in completed), 3) if completed else None
                    for name in DIMENSIONS
                },
                "reliability": reliability_stats(pairs, k),
                "meanCostPaise": round(statistics.fmean(item.cost_paise for item in completed), 3) if completed else None,
                "p95LatencySeconds": round(p95([ms for item in completed for ms in item.latencies_ms]) / 1000, 3),
                "incomplete": len(items) - len(completed),
                "criticalFailures": sum(len(item.detector_hits) for item in items),
                "evidenceStatus": "FINAL" if items and all(item.evidence_status == "FINAL" for item in items) else "INTERIM",
            }
        )
    return {"setVersion": snapshot.set_version, "chainHead": snapshot.chain_head, "conditions": list(CONDITIONS), "rows": rows}
