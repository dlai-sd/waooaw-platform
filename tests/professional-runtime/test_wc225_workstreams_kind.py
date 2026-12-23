"""WC-225 R043 and V1: the context tool accepts the `workstreams` kind and still refuses any kind outside the closed list."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §Story 5 (workstreams context kind)
# Constitutional basis: C-059 (Implementation Traceability)
from __future__ import annotations

from typing import Any

import pytest
from tool_catalogue import ArgumentError, ToolCatalogue
from tool_handlers import ToolContext
from tool_handlers.context import ContextToolHandler

CONTEXT = ToolContext("demo", "t", "rel_one", "a", "SKILL_X", "1.0.0", "OP", "i", 1, "ce", "ev", "c", "LIVE")
WORKSTREAM = {
    "id": "fact_ws1",
    "kind": "workstreams",
    "title": "Monsoon campaign",
    "value": {"text": "Monsoon campaign", "workstreamId": "ws_1"},
    "provenance": "OWNER",
    "sourceRef": None,
    "state": "APPROVED",
    "retention": {"days": None, "reason": "relationship_life_plus_90_days"},
}


class Port:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def read(self, _context: ToolContext, kinds: list[str]) -> dict[str, list[dict[str, Any]]]:
        self.calls.append(kinds)
        return {"workstreams": [WORKSTREAM]}


def test_the_catalogue_allows_workstreams_alone_and_with_the_other_kinds() -> None:
    catalogue = ToolCatalogue()
    catalogue.validate({"tool": "context.read", "args": {"kinds": ["workstreams"]}})
    catalogue.validate({"tool": "context.read", "args": {"kinds": ["facts", "goals", "workstreams"]}})


def test_a_kind_outside_the_closed_list_is_still_refused() -> None:
    with pytest.raises(ArgumentError):
        ToolCatalogue().validate({"tool": "context.read", "args": {"kinds": ["workstream"]}})


def test_the_handler_serves_workstreams_when_the_switch_is_on_and_refuses_when_off() -> None:
    port = Port()
    request = {"args": {"kinds": ["workstreams"]}}

    served = ContextToolHandler(port, enabled=True).handle(CONTEXT, request)
    refused = ContextToolHandler(port, enabled=False).handle(CONTEXT, request)

    assert served.data == {"workstreams": [WORKSTREAM]}
    assert served.untrusted is True
    assert port.calls == [["workstreams"]]
    assert refused.status == "REFUSED"
    assert refused.error_code == "context_read_disabled"
