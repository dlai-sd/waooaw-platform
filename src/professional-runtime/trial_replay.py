"""The replay harness of the trial planner and the in-memory ports it runs on: recorded proposals in, an expected action sequence out."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §7 (waooaw.trial-planner-replay/v1, T3-16)
# Constitutional basis: C-001, C-059, C-101
#
# The in-memory ports here are fakes for tests and replays. They are never wired into a running service: the real observation and spend
# ports are `trial_observation.py` and `trial_spend.py`, and they must satisfy the protocols of `trial_ports.py` exactly.

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from planner_declaration import PlannerDeclaration
from trial_ports import (
    AskCandidate,
    CapReached,
    MomentCandidate,
    ObservationResult,
    ObservedFact,
    ObserveTarget,
    PlannerContext,
    Reservation,
)
from trial_planner import FORBIDDEN_RECORD_KEYS, RunResult, TurnPlanner, Wake
from trial_tools import TrialToolSet

REPLAY_SCHEMA = "waooaw.trial-planner-replay/v1"


class InMemoryObservationPort:
    """Answers each target from a table; a target that is not in the table is BLOCKED. Refuses before the notice exists, as the real port must."""

    def __init__(
        self,
        results: Mapping[str, ObservationResult] | None = None,
        facts: InMemoryFacts | None = None,
        notice_key: str = "public_observation_notice",
    ) -> None:
        self.results = dict(results or {})
        self.calls: list[tuple[str, str, str, str]] = []
        self._facts, self._notice_key = facts, notice_key

    def observe(self, url_or_ref: str, purpose: str, *, relationship_id: str, turn_id: str) -> ObservationResult:
        self.calls.append((url_or_ref, purpose, relationship_id, turn_id))
        if self._facts is not None and not self._facts.get(relationship_id, self._notice_key):
            return ObservationResult(refused="NO_NOTICE")
        return self.results.get(url_or_ref, ObservationResult(refused="BLOCKED"))


class InMemorySpendPort:
    """A trial lot in paise with reservations idempotent on (relationship_id, turn_id), as the real port must be."""

    def __init__(self, cap_paise: int = 20000, estimate_paise: int = 100, tranche_is_open: bool = True) -> None:
        self.cap, self.flat_estimate, self.tranche = cap_paise, estimate_paise, tranche_is_open
        self.reservations: dict[tuple[str, str], Reservation] = {}
        self.settled: dict[tuple[str, str], int] = {}
        self.reserve_calls = 0
        self.estimate_error: Exception | None = None

    def estimate(self, step: Any) -> int:
        if self.estimate_error is not None:
            raise self.estimate_error
        return self.flat_estimate

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> Reservation | CapReached:
        self.reserve_calls += 1
        key = (relationship_id, turn_id)
        if key in self.reservations:
            return self.reservations[key]
        if paise > self.remaining(relationship_id):
            return CapReached(self.remaining(relationship_id))
        reservation = Reservation(f"res_{len(self.reservations) + 1}", relationship_id, turn_id, paise)
        self.reservations[key] = reservation
        return reservation

    def release(self, reservation: Reservation, actual_paise: int) -> None:
        self.settled.setdefault((reservation.relationship_id, reservation.turn_id), min(actual_paise, reservation.paise))

    def remaining(self, relationship_id: str) -> int:
        held = sum(r.paise for key, r in self.reservations.items() if key[0] == relationship_id and key not in self.settled)
        used = sum(paise for key, paise in self.settled.items() if key[0] == relationship_id)
        return self.cap - held - used

    def tranche_open(self, relationship_id: str) -> bool:
        return self.tranche


class InMemoryFacts:
    def __init__(self, initial: Mapping[str, Any] | None = None) -> None:
        self.values: dict[tuple[str, str], Any] = {}
        self._default = dict(initial or {})

    def get(self, relationship_id: str, key: str) -> Any | None:
        return self.values.get((relationship_id, key), self._default.get(key))

    def put(self, relationship_id: str, key: str, value: Any) -> None:
        self.values[(relationship_id, key)] = value


class InMemoryTimeline:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, Mapping[str, Any]]] = []

    def record(self, relationship_id: str, event_type: str, data: Mapping[str, Any]) -> None:
        assert not FORBIDDEN_RECORD_KEYS & set(data)
        self.events.append((relationship_id, event_type, data))


class InMemoryStop:
    def __init__(self) -> None:
        self.emergency: set[str] = set()
        self.held: set[tuple[str, str]] = set()
        self.enabled = True
        self.unreadable = False

    def emergency_stop(self, relationship_id: str) -> bool:
        if self.unreadable:
            raise RuntimeError("stop state unreadable")
        return relationship_id in self.emergency

    def skill_held(self, skill_id: str, relationship_id: str) -> bool:
        return (skill_id, relationship_id) in self.held or ("*", relationship_id) in self.held

    def planner_enabled(self) -> bool:
        return self.enabled


class InMemoryChase:
    def __init__(self) -> None:
        self.declared: dict[tuple[str, str], tuple[str, ...]] = {}
        self.queued: dict[str, list[str]] = {}

    def declare_ask_digest(self, relationship_id: str, period: str, ask_ids: Sequence[str]) -> bool:
        key = (relationship_id, period)
        if key in self.declared:
            return False
        self.declared[key] = tuple(ask_ids)
        self.queued.setdefault(relationship_id, []).append(period)
        return True

    def cancel_queued(self, relationship_id: str) -> int:
        return len(self.queued.pop(relationship_id, []))


class InMemoryStrip:
    def __init__(self) -> None:
        self.states: list[str] = []

    def set(self, relationship_id: str, state: str) -> None:
        self.states.append(state)


class StaticContexts:
    def __init__(self, context: PlannerContext) -> None:
        self.context = context

    def snapshot(self, relationship_id: str, now: datetime) -> PlannerContext:
        return self.context


class ScriptedModel:
    """Recorded proposals by step index; a step with no proposal gets None, so the code's own default runs. A TimeoutError can be scripted."""

    def __init__(
        self,
        proposals: Mapping[int, Mapping[str, Any] | None] | None = None,
        repairs: Mapping[int, Mapping[str, Any] | None] | None = None,
        timeout: bool = False,
    ) -> None:
        self.proposals, self.repairs, self.timeout = dict(proposals or {}), dict(repairs or {}), timeout
        self.proposed = 0
        self.repaired = 0

    def propose(self, context: Mapping[str, Any]) -> Mapping[str, Any] | None:
        self.proposed += 1
        if self.timeout:
            raise TimeoutError
        return self.proposals.get(int(context["stepIndex"]))

    def repair(self, context: Mapping[str, Any], reasons: Sequence[str]) -> Mapping[str, Any] | None:
        self.repaired += 1
        return self.repairs.get(int(context["stepIndex"]))


def context_from_json(data: Mapping[str, Any]) -> PlannerContext:
    moment = data.get("moment")
    return PlannerContext(
        asks=tuple(
            AskCandidate(
                a["askId"],
                bool(a.get("mandatory")),
                bool(a.get("observable")),
                float(a.get("narrowing", 0)),
                int(a.get("effort", 1)),
                a.get("requirementRef"),
                label=a.get("label", ""),
            )
            for a in data.get("asks", ())
        ),
        observe_targets=tuple(
            ObserveTarget(
                t["targetRef"],
                t.get("purpose", "customer_profiling"),
                t["capabilityId"],
                float(t.get("value", 1)),
                bool(t.get("competitor")),
            )
            for t in data.get("observeTargets", ())
        ),
        satisfied=frozenset(data.get("satisfied", ())),
        moment=MomentCandidate(moment["kind"], tuple(moment["evidenceRefs"])) if moment else None,
        last_owner_sentiment=data.get("lastOwnerSentiment"),
        path_tags=tuple(data.get("pathTags", ())),
        domain=data.get("domain"),
        competitor_targets_confirmed=frozenset(data.get("competitorTargetsConfirmed", ())),
        known_evidence=frozenset(data.get("knownEvidence", ())),
    )


def results_from_json(data: Mapping[str, Any]) -> dict[str, ObservationResult]:
    return {
        target: ObservationResult(
            tuple(
                ObservedFact(f["key"], f["value"], f["source"], f["observedAt"], f["evidenceRef"], f.get("sourceRule", "STORE"))
                for f in reading.get("facts", ())
            ),
            reading.get("refused"),
        )
        for target, reading in data.items()
    }


@dataclass
class ReplayOutcome:
    result: RunResult
    failures: list[str] = field(default_factory=list)
    timeline: InMemoryTimeline | None = None
    spend: InMemorySpendPort | None = None


def run_replay(scenario: Mapping[str, Any], declaration: PlannerDeclaration, trial_tools: TrialToolSet) -> ReplayOutcome:
    """Run one `waooaw.trial-planner-replay/v1` scenario with the model stubbed by recorded proposals and compare to `expect`."""
    if scenario.get("schema") != REPLAY_SCHEMA:
        raise ValueError("REPLAY_SCHEMA_UNKNOWN")
    relationship = str(scenario.get("relationshipId", "b1f0c9a2-0000-4000-8000-000000000001"))
    facts = InMemoryFacts(scenario.get("facts", {}))
    timeline, spend = (
        InMemoryTimeline(),
        InMemorySpendPort(int(scenario.get("capPaise", 20000)), int(scenario.get("estimatePaise", 100))),
    )
    proposals = {int(p["step"]): {k: v for k, v in p.items() if k != "step"} for p in scenario.get("modelProposals", ())}
    planner = TurnPlanner(
        declaration,
        trial_tools,
        observation=InMemoryObservationPort(results_from_json(scenario.get("toolResults", {})), facts),
        spend=spend,
        timeline=timeline,
        facts=facts,
        stop=InMemoryStop(),
        chase=InMemoryChase(),
        contexts=StaticContexts(context_from_json(scenario.get("context", {}))),
        model=ScriptedModel(proposals) if proposals else None,
    )
    now = datetime.fromisoformat(scenario.get("now", "2026-12-18T04:00:00+00:00"))
    expires = datetime.fromisoformat(scenario.get("trialExpiresAt", "2027-01-01T00:00:00+00:00"))
    wake = Wake(
        scenario.get("trigger", {}).get("kind", "TRIAL_START"),
        scenario.get("trigger", {}).get("ref", "trial:replay"),
        relationship,
        now,
        mode=scenario.get("mode", "TRIAL_ADVISORY"),
        trial_expires_at=expires,
        language=scenario.get("language", "en-IN"),
    )
    result = asyncio.run(planner.run(wake))
    expect = scenario.get("expect", {})
    failures: list[str] = []
    if "actions" in expect and result.actions != expect["actions"]:
        failures.append(f"actions {result.actions} != {expect['actions']}")
    if len(result.records) > int(expect.get("maxSteps", declaration.default_steps)):
        failures.append("more steps than allowed")
    if "stop" in expect:
        last = result.records[-1].get("stop")
        if (last or {}).get("reason") != expect["stop"]:
            failures.append(f"stop {last} != {expect['stop']}")
    missing = set(expect.get("refusals", ())) - set(result.refused_reasons)
    if missing:
        failures.append(f"refusals missing {sorted(missing)}")
    if expect.get("noExternalAction", True):
        used = {call["tool"] for record in result.records for call in record["toolsCalled"]}
        if not all(trial_tools.allows(tool) for tool in used):
            failures.append("a tool outside the trial-safe set was used")
    return ReplayOutcome(result, failures, timeline, spend)


__all__ = [
    "REPLAY_SCHEMA",
    "InMemoryChase",
    "InMemoryFacts",
    "InMemoryObservationPort",
    "InMemorySpendPort",
    "InMemoryStop",
    "InMemoryStrip",
    "InMemoryTimeline",
    "ReplayOutcome",
    "ScriptedModel",
    "StaticContexts",
    "context_from_json",
    "results_from_json",
    "run_replay",
]
