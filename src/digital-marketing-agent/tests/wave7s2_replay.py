"""Replay harness of the wave 7 skills 16 and P5: answers each tool request from a fixture, follows every step and fails on any other request."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §3, §5 and §9 of skills 16 and P5
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R084 to WC219-R113
# Constitutional basis: C-041, C-059, C-062

from __future__ import annotations

from typing import Any

import pytest
from wave6f_replay import (
    FIXTURES,
    Wave6F,
    block_with_digests,
    codes,
    kinds,
    load,
    load_fragment,
    schema_path,
    strings,
    types,
    walk,
)

from digital_marketing import skill_lifecycle as lifecycle
from digital_marketing import skill_reputation as reputation
from digital_marketing import tool_loop
from digital_marketing.skill_manifest import build_registry
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolDeclarations

__all__ = [
    "ALLOW",
    "CREDIT",
    "FIXTURES",
    "THIN",
    "Wave6F",
    "build_wave7",
    "card",
    "codes",
    "context",
    "kinds",
    "ledger",
    "load",
    "load_fragment",
    "model",
    "ok",
    "schema_path",
    "strings",
    "types",
    "visit",
    "walk",
]  # fmt: skip

SKILLS = (lifecycle, reputation)
SKILL_IDS = tuple(module.SKILL_ID for module in SKILLS)
CREDIT = {"status": "OK", "data": {"decision": "PROCEED"}}
ALLOW = {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "customer_message@1"}}
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}


def ok(data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "OK", "data": data}


def model(**fields: Any) -> dict[str, Any]:
    return ok({"modelUsed": "mid-1", "json": fields})


def visit(contact: str, day: str = "2026-10-20", status: str = "completed") -> dict[str, Any]:
    """One visit the owner told: a dated fact of the visit record."""
    return {
        "id": f"fact_visit_{contact}",
        "key": "visit",
        "contactId": contact,
        "visitedOn": day,
        "status": status,
        "provenance": "OWNER_SAID",
        "observedAt": "2026-12-02",
    }


def context(
    visits: tuple[str, ...] = ("c1", "c2", "c3"),
    *,
    channel: str = "whatsapp",
    state: str = "FAKE",
    facts: tuple[dict[str, Any], ...] = (),
    offers: tuple[dict[str, Any], ...] = (),
    brand: tuple[dict[str, Any], ...] = (),
) -> dict[str, Any]:
    """A `context.read` answer: the visit record, one messaging connection, the approved offers and the brand rules."""
    return ok(
        {
            "facts": [*(visit(contact) for contact in visits), *facts],
            "connections": [{"id": "conn_1", "channel": channel, "state": state}] if state else [],
            "approved_offers": list(offers),
            "brand": list(brand),
            "goals": [],
            "profile": [],
        }
    )


def card(
    contact: str,
    purposes: tuple[str, ...] = ("reminder",),
    *,
    channel: str = "whatsapp",
    thread_state: str = "CLOSED",
    summary: str = "asked about timing",
    **extra: Any,
) -> dict[str, Any]:
    """A `contact.read` answer shaped as the pack J card: one live consent entry per purpose, the thread and its last summary."""
    consent = [
        {
            "ref": f"consent_{contact}_{purpose}",
            "channel": channel,
            "purpose": purpose,
            "recordedAt": "2026-11-01",
            "revoked": False,
        }
        for purpose in purposes
    ]
    data = {
        "contactId": contact,
        "observedAt": "2026-12-09",
        "language": "en-IN",
        "consent": consent,
        "thread": {"id": f"th_{contact}", "state": thread_state, "summary": summary},
        **extra,
    }
    return ok(data)


def ledger(*results: dict[str, Any]) -> dict[str, Any]:
    """A ledger with data: the results given, one reconciliation to learn against."""
    return ok(
        {
            "status": "ok",
            "results": list(results),
            "lessons": [],
            "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-12-08"}],
        }
    )


def build_wave7(monkeypatch: pytest.MonkeyPatch) -> Wave6F:
    """Skills 16 and P5 wired into the router as the adapter wires them after the lead merges the fragments."""
    operations: dict[tuple[str, str], Any] = {}
    for module in SKILLS:
        operations.update(module.OPERATIONS)
        for key, steps in module.STEPPED_OPERATIONS.items():
            monkeypatch.setitem(tool_loop.STEPPED_OPERATIONS, key, steps)
        for key, payload_types in module.PAYLOAD_TYPES.items():
            monkeypatch.setitem(tool_loop.PAYLOAD_TYPES, key, payload_types)
    declarations = ToolDeclarations(
        {"declarations": [entry for skill_id in SKILL_IDS for entry in load_fragment(skill_id)["declarations"]]}
    )
    registry = build_registry([{"skills": [block_with_digests(skill_id) for skill_id in SKILL_IDS]}])
    return Wave6F(SkillOperationRouter(registry, declarations, operations), OutputGuard(registry), declarations, operations)
