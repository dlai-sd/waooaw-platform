# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 (Story 6)
# Constitutional basis: C-059 (Implementation Traceability)
"""Support of the WC-225 PR F tests: one employed runtime over in-memory ports, with synthetic professionals only. A scripted model proves the
mechanism (INTERIM); it is not behavioural qualification."""

from __future__ import annotations

import sys
import uuid
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from test_wc225_dispatch_loop import Client, Generation, Policy, Store, mandate, reservation
from wc225_support import NOW, TOOLS, FakeDeclarations, FakeMint, synthetic_document, v2

from intelligence.employed_runtime import EmployedLoopRuntime, EmployedOutcome
from intelligence.verification_gate import BoundVerdict
from intelligence.wiring import admitted_from_mandate
from planner_declaration import PlannerDeclaration
from trial_planner import StepResult
from trial_planner_runtime import TenantScope
from trial_ports import PlannerContext
from trial_replay import (
    InMemoryChase,
    InMemoryFacts,
    InMemoryObservationPort,
    InMemoryTimeline,
    StaticContexts,
)

VERIFIER = "ALPHA_CHECK"
SUBJECT = "ALPHA_DRAFT"
RAN = [{"tool": "observe.read", "source": "own_page", "outcome": "OK"}]


def declaration(*, verifier: bool = True, costed: bool = False) -> PlannerDeclaration:
    """A synthetic professional with one proposing capability, optionally a verifying one and optionally one that uses a costed tool."""
    document = synthetic_document("ALPHA")
    tools = {**TOOLS, "CHECK": {"observe.read": True}}
    if verifier:
        document["capabilities"].append(
            {
                "capabilityId": VERIFIER,
                "skillId": "ALPHA_SKILL",
                "skillVersion": "1.0.0",
                "operation": "CHECK",
                "actions": ["OBSERVE"],
                "trialSafe": False,
                "requires": [],
                "verifies": SUBJECT,
            }
        )
    if costed:
        for entry in document["capabilities"]:
            if entry["capabilityId"] == SUBJECT:
                entry["operation"] = "READ"
                entry["actions"] = ["PROPOSE"]
    return PlannerDeclaration.from_document(document, FakeDeclarations(tools))


class Executor:
    def __init__(self, tools: list[dict[str, Any]] | None = None, settled: int = 0) -> None:
        self.tools, self.settled, self.calls = RAN if tools is None else tools, settled, 0

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> StepResult:
        self.calls += 1
        return StepResult(tools_called=list(self.tools), settled_paise=self.settled)


class Verifier:
    def __init__(self, answer: Any) -> None:
        self.answer, self.requests = answer, []

    def __call__(self, request: Any) -> Any:
        self.requests.append(dict(request))
        if isinstance(self.answer, Exception):
            raise self.answer
        return BoundVerdict(request["claimRef"], request["executionRef"], self.answer)


def body(
    text: str = "Please help me with this week.",
    language: str = "en",
    mandate_changes: dict[str, Any] | None = None,
    **extra: Any,
) -> SimpleNamespace:
    """A runtime request: the mandate (with the given changes) and the owner's words; `extra` are envelope fields such as `binding`."""
    return SimpleNamespace(
        operational_mandate=mandate(**(mandate_changes or {})),
        content=SimpleNamespace(text=text, language=language),
        **extra,
    )


def build(
    decl: PlannerDeclaration,
    answers: Sequence[Any],
    **extra: Any,
) -> EmployedLoopRuntime:
    facts = InMemoryFacts({"public_observation_notice": True})
    options: dict[str, Any] = {
        "declaration": decl,
        "scope": TenantScope(),
        "client": Client(),
        "facts": facts,
        "timeline": InMemoryTimeline(),
        "store": Store(),
        "chase": InMemoryChase(),
        "observation": InMemoryObservationPort({}, facts),
        "contexts": StaticContexts(PlannerContext()),
        "mint": FakeMint(),
        "generation": Generation(list(answers)),
        "policy_port": Policy(),
        "estimator": lambda _text: 50,
        "enabled": lambda: True,
        "environment": "demo",
        "admitted": admitted_from_mandate,
    }
    options.update(extra)
    return EmployedLoopRuntime(**options)


def run(runtime: EmployedLoopRuntime, request: Any | None = None) -> EmployedOutcome:
    return runtime.run(request or body(), reservation(), uuid.uuid4(), NOW)


def propose_then_wait(capability: str = SUBJECT) -> list[Any]:
    return [v2("PROPOSE", capabilityId=capability, purpose="prepare it", text="We offer check-ups."), v2("WAIT")]
