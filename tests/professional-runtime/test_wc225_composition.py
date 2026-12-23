# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13 (R037)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-13: a workstream is a graph of PLAN_NODE proposals; edges are the declaration's `requires`; one run holds at most 6 (12 hard) steps and
the turn record lists every contributing skill version."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import TOOLS, FakeDeclarations, synthetic_document, synthetic_declaration

from intelligence.composition import (
    WORKSTREAM_CYCLE,
    WORKSTREAM_NODE_UNDECLARED,
    WorkstreamInvalid,
    build_workstream,
    contributing_skill_versions,
    cumulative_skill_versions,
    fits_in_run,
    step_limit,
)
from intelligence.turn_record import build_binding, build_turn_record
from planner_declaration import PlannerDeclaration


def declaration(**requires: list[str]) -> PlannerDeclaration:
    document: dict[str, Any] = synthetic_document("ALPHA")
    for entry in document["capabilities"]:
        entry["requires"] = requires.get(entry["capabilityId"], [])
    document["capabilities"][1].update({"skillId": "OTHER_SKILL", "skillVersion": "2.0.0"})
    return PlannerDeclaration.from_document(document, FakeDeclarations(TOOLS))


def nodes(*ids: str) -> list[dict[str, str]]:
    return [{"kind": "PLAN_NODE", "workstreamRef": "ws-1", "capabilityId": item} for item in ids]


def test_a_capability_follows_the_ones_it_requires() -> None:
    plan = declaration(ALPHA_DRAFT=["ALPHA_READ"], ALPHA_READ=["ALPHA_LOOKUP"])
    stream = build_workstream(plan, "ws-1", nodes("ALPHA_DRAFT", "ALPHA_READ", "ALPHA_LOOKUP"))
    assert stream.order == ("ALPHA_LOOKUP", "ALPHA_READ", "ALPHA_DRAFT")
    assert set(stream.edges) == {("ALPHA_LOOKUP", "ALPHA_READ"), ("ALPHA_READ", "ALPHA_DRAFT")}


def test_a_state_word_is_not_an_edge_and_a_repeated_node_is_one_node() -> None:
    stream = build_workstream(declaration(ALPHA_DRAFT=["PICTURE_READY"]), "ws-1", nodes("ALPHA_DRAFT", "ALPHA_DRAFT"))
    assert stream.order == ("ALPHA_DRAFT",) and stream.edges == ()


def test_a_cycle_and_an_undeclared_node_are_refused() -> None:
    cyclic = declaration(ALPHA_DRAFT=["ALPHA_READ"], ALPHA_READ=["ALPHA_DRAFT"])
    with pytest.raises(WorkstreamInvalid, match=WORKSTREAM_CYCLE):
        build_workstream(cyclic, "ws-1", nodes("ALPHA_DRAFT", "ALPHA_READ"))
    with pytest.raises(WorkstreamInvalid, match=WORKSTREAM_NODE_UNDECLARED):
        build_workstream(declaration(), "ws-1", nodes("ALPHA_NOWHERE"))


def test_one_run_holds_six_steps_by_default_and_twelve_at_most() -> None:
    plan = synthetic_declaration("ALPHA")
    assert step_limit(plan) == 6 and step_limit(plan, 50) == 12 and step_limit(plan, 3) == 3
    stream = build_workstream(plan, "ws-1", nodes("ALPHA_LOOKUP", "ALPHA_READ", "ALPHA_DRAFT"))
    assert fits_in_run(plan, stream) and not fits_in_run(plan, stream, 2)


def test_the_turn_record_lists_every_contributing_skill_version() -> None:
    plan = declaration()
    assert contributing_skill_versions(plan, ["ALPHA_LOOKUP", "ALPHA_READ", "ALPHA_LOOKUP", "UNKNOWN"]) == [
        "ALPHA_SKILL@1.0.0",
        "OTHER_SKILL@2.0.0",
    ]
    records = [
        {"capability": {"capabilityId": "ALPHA_LOOKUP"}},
        {"capability": None},
        {"capability": {"capabilityId": "ALPHA_READ"}},
    ]
    steps = cumulative_skill_versions(plan, records)
    assert steps == [["ALPHA_SKILL@1.0.0"], ["ALPHA_SKILL@1.0.0"], ["ALPHA_SKILL@1.0.0", "OTHER_SKILL@2.0.0"]]
    planner_record = {"runId": "r", "stepIndex": 2, "action": "OBSERVE"}
    assert build_turn_record(planner_record, binding=build_binding(), skill_versions=steps[-1])["skillVersions"] == steps[-1]
