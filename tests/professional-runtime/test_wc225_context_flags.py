# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §3 V8 (R043, Python side)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-21, SD-31
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R043 (Python side): with each context switch on and off the loop reads what it is given, says what it could not read, and invents
nothing. Both switches default off."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import request_for
from wc225_support import NOW, RELATIONSHIP

from intelligence.continuity import ledger_answer_from, read_continuity, snapshot_from
from intelligence.learning import INDEPENDENT, lessons_from_ledger
from intelligence.reasoning_contract import TurnInputs
from tool_handlers import ToolContext, ToolOutcome
from tool_handlers.context import ContextToolHandler, LedgerToolHandler

CONTEXT = ToolContext("demo", "t", RELATIONSHIP, "a", "SKILL_X", "1.0.0", "OP", "i", 1, "ce", "ev", "c", "LIVE")
SERVED = {
    "facts": [
        {
            "id": "f1",
            "kind": "facts",
            "title": "weekly_budget",
            "value": 5000,
            "provenance": "OBSERVED",
            "observedAt": "2026-12-20T09:00:00Z",
        }
    ],
    "goals": [{"id": "g-1", "kind": "goals", "title": "More enquiries", "state": "ACTIVE", "provenance": "OWNER"}],
    "approved_offers": [],
    "workstreams": [{"id": "w-1", "kind": "workstreams", "title": "Festive push", "state": "ACTIVE", "provenance": "OWNER"}],
}
LEDGER = {
    "skill": "SKILL_X",
    "lessons": [{"lessonId": "l-1", "skillId": "SKILL_X", "text": "Short posts worked.", "derivation": INDEPENDENT}],
}


class Port:
    def __init__(self, served: dict[str, Any], unserved: frozenset[str] = frozenset()) -> None:
        self.served, self.unserved, self.calls = served, unserved, 0

    def read(self, _context: ToolContext, kinds: list[str]) -> dict[str, Any]:
        self.calls += 1
        if self.unserved & set(kinds):
            raise RuntimeError("kind not served")
        return {kind: self.served.get(kind, []) for kind in kinds}


class LedgerPort:
    def read(self, _context: ToolContext, skill: str, days: int | None) -> dict[str, Any]:
        return LEDGER


def snapshot(enabled: bool, unserved: frozenset[str] = frozenset()) -> dict[str, Any]:
    handler = ContextToolHandler(Port(SERVED, unserved), enabled=enabled)
    return snapshot_from(lambda kinds: handler.handle(CONTEXT, {"args": {"kinds": kinds}}))


def test_context_switch_off_reads_nothing_and_says_so() -> None:
    memory = read_continuity(snapshot(False), now=NOW)
    assert memory.facts == () and memory.goals == () and memory.workstreams == ()
    assert memory.unavailable == ("FACTS", "GOALS", "APPROVED_OFFERS", "WORKSTREAMS")
    notes = request_for(memory.apply(TurnInputs(owner_said="hello")))["policyContext"]["notes"]
    assert "UNAVAILABLE:GOALS" in notes and "UNAVAILABLE:WORKSTREAMS" in notes


def test_context_switch_on_reads_the_relationships_context() -> None:
    memory = read_continuity(snapshot(True), now=NOW, relationship_id=RELATIONSHIP)
    assert [goal["id"] for goal in memory.goals] == ["g-1"] and [stream["id"] for stream in memory.workstreams] == ["w-1"]
    assert memory.unavailable == () and [fact["key"] for fact in memory.facts] == ["weekly_budget"]


def test_a_platform_that_does_not_serve_workstreams_yet_loses_only_that_kind() -> None:
    memory = read_continuity(snapshot(True, frozenset({"workstreams"})), now=NOW)
    assert memory.unavailable == ("WORKSTREAMS",) and [goal["id"] for goal in memory.goals] == ["g-1"]


def test_ledger_switch_off_gives_no_lessons_and_on_gives_independent_ones() -> None:
    def lessons(enabled: bool) -> list[dict[str, Any]]:
        outcome = LedgerToolHandler(LedgerPort(), enabled=enabled).handle(CONTEXT, {"args": {"skill": "SKILL_X"}})
        return lessons_from_ledger(ledger_answer_from(outcome), RELATIONSHIP, "SKILL_X")

    assert lessons(False) == []
    assert [item["lessonId"] for item in lessons(True)] == ["l-1"]


def test_a_failed_or_malformed_outcome_is_an_empty_answer() -> None:
    assert ledger_answer_from(ToolOutcome.refused("ledger_unavailable")) == {}
    assert ledger_answer_from(None) == {}
    assert snapshot_from(lambda kinds: (_ for _ in ()).throw(RuntimeError("down"))) == {}
