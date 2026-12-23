# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-21, SD-31
# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 PR E wiring: the three readers of the employed loop are supplied from what the platform already holds (the mandate's pinned skill, the
delivered `context.read` and `ledger.read` handlers), and each one that is off, refused or failing leaves its part out and says so."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import OTHER_RELATIONSHIP
from wc225_support import NOW, RELATIONSHIP, TENANT, synthetic_declaration

from intelligence.continuity import read_continuity
from intelligence.discovery import HELD, NOT_ADMITTED, discover, eligible_ids
from intelligence.employed_runtime import EmployedLoopRuntime
from intelligence.fact_classes import DECIDED, DECIDED_KINDS, base_label
from intelligence.learning import AGENT_STATED, INDEPENDENT
from intelligence.wiring import (
    LedgerClientPort,
    UnservedContextPort,
    admitted_from_mandate,
    context_reader,
    ledger_reader,
)
from tool_handlers import ToolContext
from tool_handlers.context import ScopeDeniedError

MANDATE = SimpleNamespace(skill_id="ALPHA_SKILL", skill_version="1.0.0")
SERVED = {
    "facts": [{"key": "city", "provenance": "SAID", "value": "Pune", "observedAt": "2026-12-01T09:00:00Z"}],
    "goals": [{"id": "g1", "title": "More weekend enquiries", "state": "ACTIVE"}],
    "approved_offers": [],
    "workstreams": [{"id": "ws1", "title": "Festive push", "state": "APPROVED"}],
}


def tool_context(relationship_id: str) -> ToolContext:
    return ToolContext(
        environment="test",
        tenant_ref=str(TENANT),
        relationship_id=relationship_id,
        agent_instance_id="agent-1",
        skill_id="ALPHA_SKILL",
        skill_version="1.0.0",
        operation="EMPLOYED_TURN",
        invocation_id="inv-1",
        step_number=0,
        ce_decision_ref="ce-1",
        evidence_context_ref="ev-1",
        correlation_id="inv-1",
        mode="LIVE",
    )


class ContextPort:
    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer = answer
        self.calls: list[tuple[str, list[str]]] = []

    def read(self, context: ToolContext, kinds: list[str]) -> dict[str, Any]:
        self.calls.append((context.relationship_id, list(kinds)))
        if isinstance(self.answer, Exception):
            raise self.answer
        return {kind: self.answer[kind] for kind in kinds if kind in self.answer}


class LedgerPort:
    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer = answer

    def read(self, context: ToolContext, skill: str, days: int | None) -> dict[str, Any]:
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def lesson(lesson_id: str, **more: Any) -> dict[str, Any]:
    return {"lessonId": lesson_id, "skillId": "ALPHA_SKILL", "text": f"Lesson {lesson_id}.", **more}


def runtime(**readers: Any) -> EmployedLoopRuntime:
    return EmployedLoopRuntime(
        declaration=synthetic_declaration("ALPHA"),
        scope=None,
        client=None,
        facts=None,
        timeline=None,
        store=None,
        chase=None,
        observation=None,
        contexts=None,
        mint=lambda relationship_id, body: {},
        generation=None,
        policy_port=None,
        estimator=lambda text: 1,
        enabled=lambda: True,
        environment="test",
        **readers,
    )


# admitted


def test_the_admitted_pair_is_the_one_the_mandate_pins() -> None:
    assert admitted_from_mandate(MANDATE) == {"ALPHA_SKILL": "1.0.0"}
    assert admitted_from_mandate(SimpleNamespace()) == {}
    declaration = synthetic_declaration("ALPHA")
    assert eligible_ids(discover(declaration, admitted=admitted_from_mandate(MANDATE))) != []
    other = discover(declaration, admitted=admitted_from_mandate(SimpleNamespace(skill_id="ALPHA_SKILL", skill_version="2.0.0")))
    assert eligible_ids(other) == [] and all(item.reasons == (NOT_ADMITTED,) for item in other)


def test_the_skill_kill_switch_state_still_holds_an_admitted_skill() -> None:
    built = runtime(admitted=admitted_from_mandate)
    stop = SimpleNamespace(skill_held=lambda skill, relationship_id: True)
    found = built._discover(MANDATE, stop, RELATIONSHIP, frozenset())
    assert eligible_ids(found) == [] and all(item.reasons == (HELD,) for item in found)


def test_an_admission_that_cannot_answer_admits_nothing_and_does_not_raise() -> None:
    def broken(mandate: Any) -> dict[str, str]:
        raise RuntimeError("resolution down")

    stop = SimpleNamespace(skill_held=lambda skill, relationship_id: False)
    found = runtime(admitted=broken)._discover(MANDATE, stop, RELATIONSHIP, frozenset())
    assert found and all(item.reasons == (NOT_ADMITTED,) for item in found)


# context_entries


def test_the_context_reader_serves_the_five_kinds_the_handler_allows() -> None:
    port = ContextPort(SERVED)
    snapshot = context_reader(port, tool_context, enabled=True)(RELATIONSHIP, NOW)
    assert set(snapshot) == {"facts", "goals", "approved_offers", "workstreams"}
    assert port.calls == [(RELATIONSHIP, ["facts", "goals", "approved_offers"]), (RELATIONSHIP, ["workstreams"])]
    memory = read_continuity(snapshot, now=NOW, relationship_id=RELATIONSHIP)
    assert memory.unavailable == () and [item["id"] for item in memory.workstreams] == ["ws1"]


def test_with_the_context_switch_off_the_kinds_are_not_available_and_nothing_is_invented() -> None:
    port = ContextPort(SERVED)
    snapshot = context_reader(port, tool_context, enabled=False)(RELATIONSHIP, NOW)
    assert snapshot == {} and port.calls == []
    memory = read_continuity(snapshot, now=NOW, relationship_id=RELATIONSHIP)
    assert memory.unavailable == ("FACTS", "GOALS", "APPROVED_OFFERS", "WORKSTREAMS")
    assert memory.facts == () and memory.goals == () and memory.workstreams == ()


def test_a_refused_scope_an_unreachable_platform_and_an_unheld_route_leave_every_kind_out() -> None:
    for port in (ContextPort(ScopeDeniedError()), ContextPort(RuntimeError("down")), UnservedContextPort()):
        assert context_reader(port, tool_context, enabled=True)(RELATIONSHIP, NOW) == {}


def test_a_context_that_cannot_be_bound_leaves_every_kind_out() -> None:
    def unbound(relationship_id: str) -> ToolContext:
        raise RuntimeError("RELATIONSHIP_NOT_BOUND")

    assert context_reader(ContextPort(SERVED), unbound, enabled=True)(RELATIONSHIP, NOW) == {}


def test_a_failing_context_reader_never_raises_into_the_turn_and_says_so() -> None:
    def broken(relationship_id: str, now: Any) -> dict[str, Any]:
        raise RuntimeError("down")

    inputs = runtime(context_entries=broken)._remembered(RELATIONSHIP, NOW, "hello")
    assert inputs.owner_said == "hello" and inputs.facts == ()
    assert set(inputs.unavailable) == {"FACTS", "GOALS", "APPROVED_OFFERS", "WORKSTREAMS"}


# ledger_answer


def test_the_ledger_reader_gives_lessons_of_independent_derivation_only() -> None:
    answer = {
        "skill": "ALPHA_SKILL",
        "lessons": [
            lesson("a", derivation=INDEPENDENT),
            lesson("b", derivation=AGENT_STATED),
            lesson("c", derivation=INDEPENDENT, relationshipId=OTHER_RELATIONSHIP),
        ],
    }
    reader = ledger_reader(LedgerPort(answer), tool_context, enabled=True)
    inputs = runtime(ledger_answer=reader)._remembered(RELATIONSHIP, NOW, "hello")
    assert [item["lessonId"] for item in inputs.lessons] == ["a"] and inputs.unavailable == ()


def test_a_ledger_that_has_not_enough_data_is_an_answer_not_an_outage() -> None:
    reader = ledger_reader(LedgerPort({"status": "not_enough_data", "lessons": []}), tool_context, enabled=True)
    inputs = runtime(ledger_answer=reader)._remembered(RELATIONSHIP, NOW, "hello")
    assert inputs.lessons == () and inputs.unavailable == ()


def test_a_ledger_that_is_off_refused_or_failing_is_not_available_and_never_raises() -> None:
    readers = (
        ledger_reader(LedgerPort({"lessons": [lesson("a", derivation=INDEPENDENT)]}), tool_context, enabled=False),
        ledger_reader(LedgerPort(ScopeDeniedError()), tool_context, enabled=True),
        ledger_reader(LedgerPort(RuntimeError("down")), tool_context, enabled=True),
        lambda relationship_id, skill: (_ for _ in ()).throw(RuntimeError("down")),
    )
    for reader in readers:
        inputs = runtime(ledger_answer=reader)._remembered(RELATIONSHIP, NOW, "hello")
        assert inputs.lessons == () and inputs.unavailable == ("LEDGER",)


def test_the_ledger_port_reads_the_delivered_ledger_context_route_for_the_one_relationship() -> None:
    calls: list[tuple[str, str]] = []

    def ledger_context(relationship_id: str, skill: str) -> dict[str, Any]:
        calls.append((relationship_id, skill))
        return {"lessons": []}

    client = SimpleNamespace(ledger_context=ledger_context)
    assert LedgerClientPort(client).read(tool_context(RELATIONSHIP), "ALPHA_SKILL", None) == {"lessons": []}
    assert calls == [(RELATIONSHIP, "ALPHA_SKILL")]


# decided kinds


def test_an_approved_workstream_is_a_decided_fact() -> None:
    assert "workstreams" in DECIDED_KINDS
    assert base_label({"kind": "workstreams", "state": "APPROVED"}) == DECIDED
