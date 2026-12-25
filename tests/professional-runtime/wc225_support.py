# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §9
# Constitutional basis: C-059 (Implementation Traceability)
"""Shared test rig of the WC-225 loop tests: four synthetic professionals built as data, scripted fakes for the ports and the text gate."""

from __future__ import annotations

import asyncio
import copy
import json
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from intelligence.employed_model_port import EmployedModelPort, ReasoningReservation
from intelligence.engagement_policy import EmployedEngagementPolicy
from intelligence.loop import DigestingModel, build_employed_planner, eligible_capabilities, employed_wake
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs
from planner_declaration import PlannerDeclaration
from trial_planner import InMemoryTrajectoryStore, StepResult, Wake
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

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-000000000001"
TENANT = UUID("c2a1d0b3-0000-4000-8000-000000000002")
RESERVATION_ID = "d3b2e1c4-0000-4000-8000-000000000003"
EXECUTION_REF = "e4c3f2d5-0000-4000-8000-000000000004"
NOW = datetime(2026, 12, 22, 9, 0, tzinfo=timezone.utc)
LABELS = ("ALPHA", "BRAVO", "CHARLIE", "DELTA")
ALL_ACTIONS = ["OBSERVE", "ASK", "PROPOSE", "WAIT", "CELEBRATE", "ESCALATE", "PLAN"]


def load(name: str) -> dict[str, Any]:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


class FakeDeclarations:
    """A declaration source: every operation of a synthetic professional declares the tools its test gives it."""

    def __init__(self, tools: Mapping[str, Mapping[str, bool]]) -> None:
        self._tools = tools

    def tools_for(self, skill_id: str, skill_version: str, operation: str) -> dict[str, bool]:
        return dict(self._tools.get(operation, {}))


TOOLS = {"LOOKUP": {"context.read": True}, "DRAFT": {"ledger.read": True}, "READ": {"observe.read": True}}


def synthetic_document(label: str) -> dict[str, Any]:
    """One professional as data: the shared limits and texts of the planner declaration with its own capabilities. Only the test names it."""
    document = copy.deepcopy(load("planner-declaration.v1.json"))
    document["agentType"] = f"SYNTHETIC_{label}"
    document["actions"] = list(ALL_ACTIONS)
    document["liveStrip"] = {**document["liveStrip"], "ESCALATE": "waiting", "PLAN": "preparing"}
    document["capabilities"] = [
        {
            "capabilityId": f"{label}_LOOKUP",
            "skillId": f"{label}_SKILL",
            "skillVersion": "1.0.0",
            "operation": "LOOKUP",
            "actions": ["PROPOSE", "PLAN"],
            "trialSafe": False,
            "requires": [],
        },
        {
            "capabilityId": f"{label}_READ",
            "skillId": f"{label}_SKILL",
            "skillVersion": "1.0.0",
            "operation": "READ",
            "actions": ["OBSERVE"],
            "trialSafe": False,
            "requires": [],
        },
        {
            "capabilityId": f"{label}_DRAFT",
            "skillId": f"{label}_SKILL",
            "skillVersion": "1.0.0",
            "operation": "DRAFT",
            "actions": ["PROPOSE", "PLAN"],
            "trialSafe": False,
            "requires": [],
        },
    ]
    document["texts"] = {
        **document["texts"],
        "wait.line": {
            "en-IN": "I could not finish that, so I am pausing.",
            "hi-IN": "मैं इसे पूरा नहीं कर सका, इसलिए रुक रहा हूँ।",
            "hi-IN-Latn": "Main ise poora nahin kar saka, isliye ruk raha hoon.",
        },
    }
    return document


def synthetic_declaration(label: str, tools: Mapping[str, Mapping[str, bool]] | None = None) -> PlannerDeclaration:
    return PlannerDeclaration.from_document(synthetic_document(label), FakeDeclarations(TOOLS if tools is None else tools))


def v2(action: str, **fields: Any) -> dict[str, Any]:
    """A well-formed decision proposal v2; every action but WAIT carries a plain reason, and it carries the words for the owner (D-020) unless a test says otherwise."""
    reason = fields.get("reason", "This is the next useful step.")
    return {"schemaVersion": 2, "action": action, "reason": reason, "text": reason, **fields}


class FakeGate:
    """The TextGate interface as a small fake: scripted reasons by phrase, a scripted line, a scripted escalation rule."""

    def __init__(self, table: Mapping[str, Sequence[str]] | None = None, *, raises: bool = False) -> None:
        self.table = dict(table or {})
        self.raises = raises
        self.calls: list[tuple[str, str, str]] = []

    def reasons(self, text: str, language: str, script: str) -> list[str]:
        self.calls.append((text, language, script))
        if self.raises:
            raise RuntimeError("gate down")
        return sorted({reason for phrase, found in self.table.items() if phrase in text for reason in found})

    def refusal_line(self, reasons: Sequence[str], language: str, script: str) -> str | None:
        return f"I cannot say that ({', '.join(reasons)}); here is what I can offer instead." if reasons else None

    def escalates(self, reasons: Sequence[str]) -> bool:
        return bool({"SCOPE_EXCEEDED", "TEXT_GATE_UNAVAILABLE"} & set(reasons))


class FakeMint:
    def __init__(self, *, refuse: bool = False) -> None:
        self.bodies: list[dict[str, Any]] = []
        self.refuse = refuse

    def __call__(self, relationship_id: str, body: dict[str, Any]) -> Mapping[str, Any]:
        self.bodies.append(body)
        if self.refuse:
            return {"status": "REFUSED"}
        return {"status": "MINTED", "mandate": {"mandateId": "m-1"}, "ceilingPaise": body["reservedPaise"]}


class FakeGeneration:
    """Answers each call from a queue of proposals (a mapping becomes its JSON text, a string is sent as it is); an Exception in the queue is raised."""

    def __init__(self, answers: Sequence[Any], cost_paise: int | None = 10) -> None:
        self.answers = list(answers)
        self.texts: list[str] = []
        self.cost = cost_paise

    def generate(self, grant: Any, text: str, language: str) -> Mapping[str, Any]:
        self.texts.append(text)
        answer = self.answers.pop(0) if self.answers else {}
        if isinstance(answer, Exception):
            raise answer
        body = answer if isinstance(answer, str) else json.dumps(answer)
        result: dict[str, Any] = {"text": body}
        if self.cost is not None:
            result["costPaise"] = self.cost
        return result


class FakeSettler:
    def __init__(self) -> None:
        self.calls: list[tuple[UUID, UUID, UUID, int]] = []

    def release(self, tenant_id: UUID, relationship_id: UUID, reservation_id: UUID, actual_paise: int) -> bool:
        self.calls.append((tenant_id, relationship_id, reservation_id, actual_paise))
        return True


class FakeExecutor:
    def __init__(self) -> None:
        self.calls = 0

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> Any:
        self.calls += 1
        return StepResult()


class Rig:
    """One employed planner over in-memory ports, with the model port wired to fakes unless a scripted model is given."""

    def __init__(
        self,
        label: str = "ALPHA",
        *,
        context: PlannerContext | None = None,
        answers: Sequence[Any] = (),
        reservation_paise: int = 500,
        estimate: int = 50,
        cost_paise: int | None = 10,
        gate: FakeGate | None = None,
        contexts: Any | None = None,
        owner_said: str = "Please help me with this week.",
        contacts: Sequence[str] = (),
        facts: Mapping[str, Any] | None = None,
        model: Any | None = None,
        mint: FakeMint | None = None,
        estimator: Any | None = None,
        declared_tools: Any | None = None,
        skill_eligible: Any | None = None,
        executor: FakeExecutor | None = None,
        tools: Mapping[str, Mapping[str, bool]] | None = None,
        expires_at: datetime | None = None,
    ) -> None:
        self.label = label
        self.declaration = synthetic_declaration(label, tools)
        self.gate = gate or FakeGate()
        self.mint, self.settler = mint or FakeMint(), FakeSettler()
        self.generation = FakeGeneration(answers, cost_paise)
        self.facts = InMemoryFacts({"public_observation_notice": True, **(facts or {})})
        self.timeline, self.stop, self.chase = InMemoryTimeline(), InMemoryStop(), InMemoryChase()
        self.spend, self.strip, self.store = InMemorySpendPort(), InMemoryStrip(), InMemoryTrajectoryStore()
        self.observation = InMemoryObservationPort({}, self.facts)
        self.executor = executor
        policy = EmployedEngagementPolicy(self.gate, declared_tools=declared_tools, skill_eligible=skill_eligible)
        expires = NOW.replace(year=2027) if expires_at is None else expires_at
        self.port = EmployedModelPort(
            reservation=ReasoningReservation(UUID(RESERVATION_ID), reservation_paise, expires, UUID(EXECUTION_REF)),
            identity={"tenantId": str(TENANT), "parentMandateId": "mandate-1", "parentMandateDigest": "sha256:" + "a" * 64},
            mint=self.mint,
            generation=self.generation,
            settler=self.settler,
            estimator=estimator or (lambda _text: estimate),
            builder=ReasoningRequestBuilder(f"TYPE_{label}", "1.0.0"),
            inputs=TurnInputs(owner_said=owner_said, contacts=contacts),
            eligible=lambda: eligible_capabilities(self.declaration, policy),
            actions=self.declaration.actions,
            now=lambda: NOW,
        )
        self.digesting = DigestingModel(model if model is not None else self.port)
        self.planner = build_employed_planner(
            self.declaration,
            text_gate=self.gate,
            observation=self.observation,
            spend=self.spend,
            timeline=self.timeline,
            facts=self.facts,
            stop=self.stop,
            chase=self.chase,
            contexts=contexts or StaticContexts(context or PlannerContext()),
            model=self.digesting,
            store=self.store,
            executor=executor,
            strip=self.strip,
            declared_tools=declared_tools,
            skill_eligible=skill_eligible,
        )
        self.owner_said = owner_said

    def wake(self, ref: str = "turn-1", language: str = "en-IN", **changes: Any) -> Wake:
        built = employed_wake(ref, RELATIONSHIP, NOW, self.owner_said, language)
        return Wake(**{**built.__dict__, **changes})

    def run(self, at: Wake | None = None, max_steps: int | None = None) -> Any:
        return asyncio.run(self.planner.run(at or self.wake(), max_steps))
