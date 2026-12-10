"""WC213 packs B and L, Professional Runtime: the context.read and ledger.read tool handlers."""

# Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R032, WC213-R034
# Constitutional basis: C-023, C-062, C-063, FD-22
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from tool_handlers import ToolContext
from tool_handlers.context import ContextToolHandler, LedgerToolHandler, ScopeDeniedError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from extract_dma_mesh_fixtures import load_scenario  # noqa: E402

CONTEXT = ToolContext("demo", "t", "rel_one", "a", "SKILL_X", "1.0.0", "OP", "i", 1, "ce", "ev", "c", "LIVE")
CREDENTIAL_LOOKING_TEXT = "api_" + "key" + "=" + "x" * 12


class ContextPort:
    def __init__(self, answer: dict[str, list[dict[str, Any]]] | Exception) -> None:
        self.answer = answer
        self.calls: list[list[str]] = []

    def read(self, _context: ToolContext, kinds: list[str]) -> dict[str, list[dict[str, Any]]]:
        self.calls.append(kinds)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


class LedgerPort:
    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer = answer
        self.calls: list[tuple[str, int | None]] = []

    def read(self, _context: ToolContext, skill: str, days: int | None) -> dict[str, Any]:
        self.calls.append((skill, days))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def entry(key: str, provenance: str, value: Any) -> dict[str, Any]:
    return {
        "id": "fact_" + key,
        "kind": "facts",
        "title": key,
        "value": value,
        "provenance": provenance,
        "sourceRef": "observation:obs_1",
        "state": "RECORDED",
        "retention": {"days": 90, "reason": "relationship_life_plus_90_days"},
    }


def request(args: dict[str, Any]) -> dict[str, Any]:
    return {"args": args}


def test_context_read_returns_only_the_kinds_asked_for_with_provenance_and_retention() -> None:
    """GB-R001, level 1 case 1: Said and Observed come back side by side."""
    observed = load_scenario(ROOT, 1, 1)["rs"]["facts"][0]
    port = ContextPort(
        {
            "facts": [
                entry("posting_rhythm", "SAID", "weekly"),
                entry(observed["key"], observed["provenance"], observed["value"]),
            ],
            "goals": [{"id": "fact_goal"}],
        }
    )

    outcome = ContextToolHandler(port, enabled=True).handle(CONTEXT, request({"kinds": ["facts", "profile"]}))

    assert outcome.status == "OK" and outcome.untrusted
    assert port.calls == [["facts", "profile"]]
    assert set(outcome.data) == {"facts", "profile"} and outcome.data["profile"] == []
    assert [(item["provenance"], item["retention"]["days"]) for item in outcome.data["facts"]] == [("SAID", 90), ("OBSERVED", 90)]


def test_an_entry_that_looks_like_a_credential_is_left_out_and_said_so() -> None:
    """GB-R006."""
    port = ContextPort({"facts": [entry("website", "SAID", CREDENTIAL_LOOKING_TEXT), entry("city", "SAID", "Pune")]})

    outcome = ContextToolHandler(port, enabled=True).handle(CONTEXT, request({"kinds": ["facts"]}))

    assert [item["title"] for item in outcome.data["facts"]] == ["city"]
    assert outcome.limitations == ["Some entries were left out"]


def test_another_relationships_context_is_scope_denied_and_a_failure_reads_nothing() -> None:
    """GB-R008, level 2 case 7: the denial is passed on as the code, never as data."""
    assert load_scenario(ROOT, 2, 7)["rs"]["error"]["code"] == "scope_denied"
    denied = ContextToolHandler(ContextPort(ScopeDeniedError()), enabled=True).handle(CONTEXT, request({"kinds": ["facts"]}))
    down = ContextToolHandler(ContextPort(RuntimeError("down")), enabled=True).handle(CONTEXT, request({"kinds": ["facts"]}))
    off = ContextToolHandler(ContextPort({}), enabled=False).handle(CONTEXT, request({"kinds": ["facts"]}))

    assert (denied.status, denied.error_code, denied.data) == ("REFUSED", "scope_denied", {})
    assert down.error_code == "context_unavailable" and off.error_code == "context_read_disabled"


def test_ledger_read_passes_not_enough_data_through_and_refuses_a_denied_scope() -> None:
    """GL-R003 and GB-R008 at the tool: no score is invented, and the other customer's results are not reachable."""
    fixture = load_scenario(ROOT, 2, 6)["rs"]
    port = LedgerPort({"context": {"lessons": []}, "score": {"status": fixture["status"], "need": fixture["need"]}})

    outcome = LedgerToolHandler(port, enabled=True).handle(CONTEXT, request({"skill": "SKILL_X", "days": 90}))
    denied = LedgerToolHandler(LedgerPort(ScopeDeniedError()), enabled=True).handle(CONTEXT, request({"skill": "SKILL_X"}))
    leaked = LedgerToolHandler(LedgerPort({"context": CREDENTIAL_LOOKING_TEXT}), enabled=True).handle(
        CONTEXT, request({"skill": "SKILL_X"})
    )

    assert port.calls == [("SKILL_X", 90)]
    assert outcome.status == "OK" and outcome.data["score"]["status"] == "not_enough_data"
    assert denied.error_code == "scope_denied" and leaked.error_code == "ledger_unavailable"
    assert LedgerToolHandler(port, enabled=False).handle(CONTEXT, request({"skill": "SKILL_X"})).error_code == (
        "improvement_ledger_disabled"
    )
