# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R045 (knowledge acquired and verified inside a customer-initiated turn)
# Constitutional basis: C-059, C-063, C-101
"""Through the runtime's own step (`_with_turn_knowledge`) with a scripted model port: the turn names a gap, reads an admitted page, verifies, stores and gets the
verified fact. The MODEL is scripted here (deterministic mechanism validation); the live model's extraction quality is a separate, unpublished-layer obligation."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import test_wc228_runtime_goal_boundary as boundary
from intelligence import domain_knowledge as dk
from intelligence.employed_runtime import EmployedLoopRuntime
from intelligence.reasoning_contract import TurnInputs
from intelligence.turn_knowledge import TurnKnowledge
from trial_planner_runtime import load_agent_data

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
POLICY = dk.Policy.from_document(json.loads((CONTRACTS / "knowledge-policy.v1.json").read_text("utf-8")))
URL = "https://nrai.org/glossary"
PAGE = "An aligner is a removable appliance used to straighten teeth."
NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)


class Port:
    """The turn's model port: answers by the request's schema, counts calls, and can fail."""

    def __init__(self, *, supported: bool = True, fail: Exception | None = None, gaps: bool = True) -> None:
        self.calls, self.supported, self.fail, self.gaps = [], supported, fail, gaps

    def use_inputs(self, inputs: Any) -> None:
        self.used = inputs

    def complete(
        self,
        text: str,
        language: str,
        relationship_id: str,
        run_id: str,
        step: int,
        repairs: int,
        *,
        layer: str | None = None,
        prefix: str = "reason",
    ) -> str | None:
        request = json.loads(text)
        self.calls.append((request["schema"], layer, prefix, step))
        if self.fail:
            raise self.fail
        if request["schema"] == "waooaw.knowledge-gaps/v1":
            rows = (
                [{"goalId": "goal-1", "about": "what customers call it", "why": "wording", "sources": [URL]}] if self.gaps else []
            )
            return json.dumps({"gaps": rows})
        if request["schema"] == "waooaw.knowledge-claims/v1":
            row = {
                "text": "An aligner is removable.",
                "quote": "a removable appliance",
                "kind": "TERMINOLOGY",
                "scope": {},
                "sourceDate": "2026-01-01",
                "supported": self.supported,
            }
            return json.dumps({"claims": [row]})
        return json.dumps({"contradicting": []})


class Reader:
    def read(self, url: str) -> dict[str, Any]:
        return {"text": PAGE, "properties": []}


class Sink:
    def __init__(self) -> None:
        self.stored = []

    def store(self, fact: Any, key: str) -> bool:
        self.stored.append((key, fact))
        return True


def runtime(sink: Sink, pin: str = "professional_knowledge@1", switch: str = "on") -> EmployedLoopRuntime:
    handler = boundary.runtime()
    declaration, _ = load_agent_data(CONTRACTS)
    raw = {**declaration.raw, "intelligence": {"goalFocus": "on", "knowledgeAcquisition": switch}}
    knowledge = TurnKnowledge(POLICY, lambda relationship: Reader(), lambda relationship: sink, lambda facts: {}, pin)
    handler._declaration = replace(declaration, raw=raw)
    handler._turn_knowledge = knowledge
    return handler


def turn(handler: EmployedLoopRuntime) -> TurnInputs:
    served = boundary.snapshot()
    inputs = handler._remembered(boundary.RELATIONSHIP, NOW, "hello", served)
    from intelligence.skill_readiness import RUNNABLE_NOW

    inputs = replace(inputs, skills=[{"skillId": skill, "execution": RUNNABLE_NOW} for skill in boundary.CATALOGUE])
    return handler._with_goal_focus(inputs, served, set(boundary.PREREQUISITES), NOW)


def run(handler: EmployedLoopRuntime, port: Port, inputs: TurnInputs) -> TurnInputs:
    return handler._with_turn_knowledge(port, inputs, boundary.RELATIONSHIP, "run-1", "en-IN", NOW)  # type: ignore[arg-type]


def test_a_customer_turn_acquires_verifies_stores_and_uses_the_knowledge_under_the_turns_own_calls() -> None:
    sink, port = Sink(), Port()
    handler = runtime(sink)
    inputs = turn(handler)

    result = run(handler, port, inputs)

    assert [call[0] for call in port.calls] == ["waooaw.knowledge-gaps/v1", "waooaw.knowledge-claims/v1"]
    assert {call[1] for call in port.calls} == {"professional_knowledge@1"} and {call[2] for call in port.calls} == {"knowledge"}
    assert len(sink.stored) == 1 and sink.stored[0][0].startswith("industry.terminology.")
    added = [fact for fact in result.facts if str(fact.get("key", "")).startswith("industry.")]
    assert len(added) == 1 and added[0]["kind"] != "SAID"


def test_the_step_does_not_run_without_the_pin_the_declaration_switch_or_a_goal_reading() -> None:
    for handler in (runtime(Sink(), pin=""), runtime(Sink(), switch="off")):
        port = Port()
        inputs = turn(handler)
        assert run(handler, port, inputs) is inputs and port.calls == []
    handler = runtime(Sink())
    bare = replace(turn(handler), goal_focus=())
    port = Port()
    assert run(handler, port, bare) is bare and port.calls == []


def test_knowledge_already_held_is_not_acquired_again() -> None:
    handler, port = runtime(Sink()), Port()
    inputs = turn(handler)
    held = replace(inputs, facts=({"key": "industry.terminology.abc", "kind": "OBSERVED", "value": "x"}, *inputs.facts))

    assert run(handler, port, held) is held and port.calls == []


def test_an_unsupported_claim_is_not_stored_or_used_and_a_failing_or_stopped_model_leaves_the_turn_unchanged() -> None:
    sink = Sink()
    handler = runtime(sink)
    inputs = turn(handler)

    unsupported = run(handler, Port(supported=False), inputs)
    failed = run(handler, Port(fail=TimeoutError()), inputs)

    assert sink.stored == [] and unsupported is inputs and failed is inputs
