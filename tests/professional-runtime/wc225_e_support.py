# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-31, SD-21, SD-19
# Constitutional basis: C-059 (Implementation Traceability)
"""Support of the WC-225 PR E tests: a rig whose scripted model reads the request it was given, so the same situation can be put before and after
a lesson or a correction. A scripted model proves the mechanism only (INTERIM); it is not behavioural qualification."""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import (
    EXECUTION_REF,
    NOW,
    RELATIONSHIP,
    RESERVATION_ID,
    TENANT,
    FakeGate,
    FakeMint,
    FakeSettler,
    synthetic_declaration,
    v2,
)

from intelligence.composition import replan_check
from intelligence.employed_model_port import EmployedModelPort, ReasoningReservation
from intelligence.engagement_policy import EmployedEngagementPolicy
from intelligence.learning import citable_ids, learned_from_check
from intelligence.loop import DigestingModel, build_employed_planner, eligible_capabilities, employed_wake
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs
from planner_declaration import PlannerDeclaration
from trial_planner import InMemoryTrajectoryStore, Wake
from trial_ports import PlannerContext
from trial_replay import (
    InMemoryChase,
    InMemoryFacts,
    InMemoryObservationPort,
    InMemorySpendPort,
    InMemoryStop,
    InMemoryStrip,
    InMemoryTimeline,
    StaticContexts,
)

OTHER_RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000ff"
Decide = Callable[[dict[str, Any]], Mapping[str, Any] | str]


class ReadingGeneration:
    """A scripted model that decides from the request it was sent. It sees only what the allow-listed builder let through."""

    def __init__(self, decide: Decide) -> None:
        self._decide = decide
        self.requests: list[dict[str, Any]] = []

    def generate(self, grant: Any, text: str, language: str) -> Mapping[str, Any]:
        request = json.loads(text)
        self.requests.append(request)
        answer = self._decide(request)
        return {"text": answer if isinstance(answer, str) else json.dumps(answer), "costPaise": 10}


class ERig:
    """One employed planner whose model reads the request, with the learning and replan step checks wired as the runtime wires them."""

    def __init__(
        self,
        decide: Decide,
        *,
        label: str = "ALPHA",
        declaration: PlannerDeclaration | None = None,
        inputs: TurnInputs | None = None,
        facts: Mapping[str, Any] | None = None,
        declared_tools: Any | None = None,
        executor: Any | None = None,
    ) -> None:
        self.declaration = declaration or synthetic_declaration(label)
        self.inputs = inputs or TurnInputs(owner_said="Please help me with this week.")
        self.gate = FakeGate()
        self.facts = InMemoryFacts({"public_observation_notice": True, **(facts or {})})
        self.generation = ReadingGeneration(decide)
        self.executor = executor
        policy = EmployedEngagementPolicy(self.gate, declared_tools=declared_tools)
        self.port = EmployedModelPort(
            reservation=ReasoningReservation(UUID(RESERVATION_ID), 500, NOW.replace(year=2027), UUID(EXECUTION_REF)),
            identity={"tenantId": str(TENANT), "parentMandateId": "mandate-1", "parentMandateDigest": "sha256:" + "a" * 64},
            mint=FakeMint(),
            generation=self.generation,
            settler=FakeSettler(),
            estimator=lambda _text: 50,
            builder=ReasoningRequestBuilder(f"TYPE_{label}", "1.0.0"),
            inputs=self.inputs,
            eligible=lambda: eligible_capabilities(self.declaration, policy),
            actions=self.declaration.actions,
            now=lambda: NOW,
        )
        citable = citable_ids(self.inputs.lessons, self.inputs.corrections)
        self.planner = build_employed_planner(
            self.declaration,
            text_gate=self.gate,
            observation=InMemoryObservationPort({}, self.facts),
            spend=InMemorySpendPort(),
            timeline=InMemoryTimeline(),
            facts=self.facts,
            stop=InMemoryStop(),
            chase=InMemoryChase(),
            contexts=StaticContexts(PlannerContext()),
            model=DigestingModel(self.port),
            store=InMemoryTrajectoryStore(),
            executor=executor,
            strip=InMemoryStrip(),
            declared_tools=declared_tools,
            step_checks=(learned_from_check(lambda: citable), replan_check(self.facts, RELATIONSHIP)),
        )

    def wake(self) -> Wake:
        return employed_wake("turn-1", RELATIONSHIP, NOW, self.inputs.owner_said, "en-IN")

    def run(self) -> Any:
        return asyncio.run(self.planner.run(self.wake()))

    @property
    def last_request(self) -> dict[str, Any]:
        return self.generation.requests[-1]


def decision_of(result: Any) -> tuple[str, str | None]:
    """What the loop decided: the action and the capability it chose."""
    record = result.records[0]
    capability = record.get("capability")
    return str(record["action"]), None if capability is None else str(capability["capabilityId"])


def cited_by(result: Any) -> list[str]:
    return list(result.records[0].get("decision", {}).get("learnedFrom", ()))


def propose(capability: str, **fields: Any) -> dict[str, Any]:
    return v2("PROPOSE", capabilityId=capability, purpose="the next useful piece of work", evidenceRefs=["e1"], **fields)


def request_for(
    inputs: TurnInputs, label: str = "ALPHA", eligible: Sequence[str] = ("ALPHA_DRAFT",), language: str = "en-IN"
) -> dict[str, Any]:
    """A request built straight from the allow-listed builder."""
    return ReasoningRequestBuilder(f"TYPE_{label}", "1.0.0").build(
        inputs=inputs,
        relationship_ref=RELATIONSHIP,
        turn_ref="turn-1",
        run_id="run-1",
        step_index=0,
        language=language,
        script="native",
        observed_at="2026-12-22T09:00:00Z",
        actions=["PROPOSE", "WAIT"],
        eligible=list(eligible),
        steps_left=6,
        allowance_left_paise=400,
    )
