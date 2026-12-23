# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13 (R036, R037)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-13: discovery is admitted at the pinned version, not held, requires satisfied; each other outcome carries a closed reason."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import TOOLS, FakeDeclarations, Rig, synthetic_document, v2

from intelligence.discovery import (
    HELD,
    NOT_ADMITTED,
    NOT_DECLARED,
    REASONS,
    REQUIRES_UNMET,
    discover,
    discovery_record,
    eligible_ids,
)
from intelligence.turn_record import build_binding, build_turn_record
from planner_declaration import PlannerDeclaration

PINNED = {"ALPHA_SKILL": "1.0.0"}


def declaration(requires: list[str] | None = None) -> PlannerDeclaration:
    document: dict[str, Any] = synthetic_document("ALPHA")
    if requires is not None:
        document["capabilities"][2]["requires"] = requires
    return PlannerDeclaration.from_document(document, FakeDeclarations(TOOLS))


def test_every_capability_is_eligible_when_admitted_at_the_pinned_version() -> None:
    results = discover(declaration(), admitted=PINNED)
    assert eligible_ids(results) == ["ALPHA_DRAFT", "ALPHA_LOOKUP", "ALPHA_READ"]
    assert all(result.reasons == () and result.skill_version == "1.0.0" for result in results)


def test_a_skill_admitted_at_another_version_is_not_admitted() -> None:
    results = discover(declaration(), admitted={"ALPHA_SKILL": "2.0.0"})
    assert eligible_ids(results) == [] and all(result.reasons == (NOT_ADMITTED,) for result in results)
    assert eligible_ids(discover(declaration(), admitted=[("ALPHA_SKILL", "1.0.0")])) != []


def test_a_held_skill_is_held_and_a_switch_that_cannot_answer_holds_too() -> None:
    held = discover(declaration(), admitted=PINNED, skill_held=lambda skill: skill == "ALPHA_SKILL")
    assert all(result.reasons == (HELD,) for result in held)

    def broken(skill: str) -> bool:
        raise RuntimeError("KILL_SWITCH_UNKNOWN")

    assert all(result.reasons == (HELD,) for result in discover(declaration(), admitted=PINNED, skill_held=broken))


def test_requires_are_checked_against_the_satisfied_states() -> None:
    results = {item.capability_id: item for item in discover(declaration(["PICTURE_READY"]), admitted=PINNED)}
    assert results["ALPHA_DRAFT"].reasons == (REQUIRES_UNMET,) and results["ALPHA_LOOKUP"].eligible
    ready = discover(declaration(["PICTURE_READY"]), admitted=PINNED, satisfied={"PICTURE_READY"})
    assert "ALPHA_DRAFT" in eligible_ids(ready)


def test_an_undeclared_capability_is_not_declared_and_reasons_stay_closed() -> None:
    results = discover(
        declaration(["PICTURE_READY"]), admitted={}, skill_held=lambda skill: True, requested=["ALPHA_DRAFT", "NOPE"]
    )
    by_id = {item.capability_id: item for item in results}
    assert by_id["NOPE"].reasons == (NOT_DECLARED,) and by_id["NOPE"].skill_id is None
    assert by_id["ALPHA_DRAFT"].reasons == (NOT_ADMITTED, HELD, REQUIRES_UNMET)
    assert {reason for item in results for reason in item.reasons} <= set(REASONS)


def test_the_result_is_ids_and_reasons_only_and_is_kept_in_the_turn_record() -> None:
    results = discover(declaration(), admitted={"ALPHA_SKILL": "2.0.0"})
    document = discovery_record(results)
    assert set(document[0]) == {"capabilityId", "skillId", "skillVersion", "eligible", "reasons"}
    rig = Rig("ALPHA", answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="draft it", evidenceRefs=["e1"])])
    planner_record = rig.run().records[0]
    built = build_turn_record(planner_record, binding=build_binding(), discovery=document)
    assert built["discovery"] == document
    assert build_turn_record(planner_record, binding=build_binding())["discovery"] == []


def test_the_verifies_field_is_accepted_and_checked() -> None:
    from planner_declaration import PlannerDeclarationInvalid

    document: dict[str, Any] = synthetic_document("ALPHA")
    document["capabilities"][1]["verifies"] = "ALPHA_DRAFT"
    assert (
        PlannerDeclaration.from_document(document, FakeDeclarations(TOOLS)).capabilities["ALPHA_READ"].verifies == "ALPHA_DRAFT"
    )
    document["capabilities"][1]["verifies"] = "NOWHERE"
    with pytest.raises(PlannerDeclarationInvalid):
        PlannerDeclaration.from_document(document, FakeDeclarations(TOOLS))
