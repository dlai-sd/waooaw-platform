# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 (R062, isolation surfaces)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R062 (PR side): context, evidence, model requests, cost, workflow state and configuration are separate across two tenants and two
relationships. Each test puts a distinct synthetic marker on one side and proves the other side cannot see it."""

from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import OTHER_RELATIONSHIP, ERig, propose
from wc225_support import Rig, v2

from execution_state_persistence import InMemoryExecutionState
from intelligence.continuity import read_continuity
from intelligence.reasoning_contract import TurnInputs, canonical_digest
from intelligence.wiring import RuntimeKillSwitch, SnapshotContextPort
from tool_loop import KillSwitchUnknownError
from trial_planner import run_id_for
from trial_ports import CapReached
from trial_replay import InMemoryFacts, InMemorySpendPort

TENANT_A, TENANT_B = str(uuid.uuid4()), str(uuid.uuid4())
REL_1, REL_2 = uuid.uuid4(), uuid.uuid4()
OWNER_SAID = "Please help me with this week."


def snapshot_of(marker: str) -> dict[str, Any]:
    return {
        "kinds": {
            "facts": [{"key": f"fact_{marker}", "provenance": "OWNER", "value": marker}],
            "profile": [],
            "goals": [{"id": f"goal-{marker}", "title": marker, "state": "ACTIVE"}],
            "approved_offers": [],
            "workstreams": [],
        }
    }


# --- context ---------------------------------------------------------------------------------------------------------------------
def test_context_is_read_only_from_the_snapshot_of_its_own_dispatch() -> None:
    mine, theirs = SnapshotContextPort(snapshot_of("marker-one")), SnapshotContextPort(snapshot_of("marker-two"))
    context: Any = SimpleNamespace()
    own = json.dumps(mine.read(context, ["facts", "goals"]))
    other = json.dumps(theirs.read(context, ["facts", "goals"]))
    assert "marker-one" in own and "marker-two" not in own and "marker-two" in other and "marker-one" not in other


def test_a_dispatch_without_a_snapshot_or_a_kind_has_no_context_and_nothing_is_borrowed() -> None:
    context: Any = SimpleNamespace()
    for port in (SnapshotContextPort(None), SnapshotContextPort({"kinds": None}), SnapshotContextPort({})):
        with pytest.raises(RuntimeError, match="CONTEXT_NOT_IN_ENVELOPE"):
            port.read(context, ["facts"])
    with pytest.raises(RuntimeError, match="CONTEXT_NOT_IN_ENVELOPE"):
        SnapshotContextPort({"kinds": {"facts": []}}).read(context, ["facts", "workstreams"])


def test_a_snapshot_entry_that_names_another_relationship_is_not_read() -> None:
    entries = [
        {"key": "k1", "provenance": "OWNER", "value": "own-value", "relationshipId": str(REL_1)},
        {"key": "k2", "provenance": "OWNER", "value": "foreign-value", "relationshipId": str(REL_2)},
    ]
    now = datetime(2026, 12, 22, tzinfo=timezone.utc)
    read = read_continuity({"facts": entries}, now=now, relationship_id=str(REL_1))
    assert "own-value" in json.dumps(read.facts, default=str) and "foreign-value" not in json.dumps(read.facts, default=str)


# --- evidence --------------------------------------------------------------------------------------------------------------------
def test_facts_and_stored_step_records_are_keyed_by_relationship() -> None:
    facts = InMemoryFacts()
    facts.put(str(REL_1), "evidence_key", "evidence-one")
    assert facts.get(str(REL_2), "evidence_key") is None and facts.get(str(REL_1), "evidence_key") == "evidence-one"
    rig = Rig(answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT")] * 2)
    first = rig.run(rig.wake("turn-1", relationship_id=str(REL_1)))
    assert rig.store.get(run_id_for(str(REL_2), "OWNER_TURN", "turn-1"), 0) is None
    assert rig.store.get(first.run_id, 0) is not None and {event[0] for event in rig.timeline.events} == {str(REL_1)}


# --- model requests --------------------------------------------------------------------------------------------------------------
def test_the_request_each_relationship_sends_the_model_carries_only_its_own_markers() -> None:
    requests = []
    for marker in ("marker-one", "marker-two"):
        inputs = TurnInputs(
            owner_said=OWNER_SAID,
            facts=[{"key": f"fact_{marker}", "provenance": "OWNER", "value": marker}],
            goals=[{"id": f"goal-{marker}", "line": marker, "status": "ACTIVE"}],
        )
        rig = ERig(lambda _request: propose("ALPHA_DRAFT"), inputs=inputs)
        rig.run()
        requests.append(rig.last_request)
    one, two = (json.dumps(request, sort_keys=True) for request in requests)
    assert "marker-one" in one and "marker-two" not in one and "marker-two" in two and "marker-one" not in two
    assert canonical_digest(requests[0]) != canonical_digest(requests[1])
    assert str(TENANT_A) not in one + two and str(TENANT_B) not in one + two


# --- cost ------------------------------------------------------------------------------------------------------------------------
def test_cost_is_held_and_spent_per_relationship_and_per_turn() -> None:
    spend = InMemorySpendPort(cap_paise=150, estimate_paise=100)
    first = spend.reserve(str(REL_1), "turn-1", 100)
    assert not isinstance(first, CapReached) and spend.remaining(str(REL_1)) == 50
    assert spend.remaining(str(REL_2)) == 150 and not isinstance(spend.reserve(str(REL_2), "turn-1", 100), CapReached)
    assert isinstance(spend.reserve(str(REL_1), "turn-2", 100), CapReached) and spend.remaining(str(REL_2)) == 50


def test_the_allowance_of_one_turn_is_never_drawn_by_another() -> None:
    first, second = Rig(answers=[v2("WAIT")], cost_paise=40), Rig(answers=[v2("WAIT")], cost_paise=10)
    first.run()
    second.run(second.wake("turn-1", relationship_id=OTHER_RELATIONSHIP))
    assert first.port.spent_paise == 40 and second.port.spent_paise == 10
    assert first.port.remaining_paise == 460 and second.port.remaining_paise == 490
    assert first.settler is not second.settler and first.mint.bodies is not second.mint.bodies


# --- workflow state --------------------------------------------------------------------------------------------------------------
def test_execution_state_is_separate_across_two_tenants_and_two_relationships() -> None:
    state, item = InMemoryExecutionState(), uuid.uuid4()
    scopes = [(TENANT_A, REL_1), (TENANT_A, REL_2), (TENANT_B, REL_1), (TENANT_B, REL_2)]
    for index, (tenant, relationship) in enumerate(scopes):
        with state.transaction(tenant, relationship) as tx:
            tx.put_work_item(relationship, item, 1, f"body-{index}")
            tx.put_trial(relationship, item, f"trial-{index}")
    for index, (tenant, relationship) in enumerate(scopes):
        with state.transaction(tenant, relationship) as tx:
            assert tx.get_work_item(relationship, item) == f"body-{index}" and tx.list_work_items(relationship) == [
                f"body-{index}"
            ]
            assert tx.get_trial(relationship) == f"trial-{index}"
    with state.transaction(TENANT_A, REL_1) as tx:
        assert tx.get_work_item(uuid.uuid4(), item) is None and tx.get_projection(REL_2) is None


# --- configuration ---------------------------------------------------------------------------------------------------------------
def test_two_professionals_declarations_share_no_capability_and_a_change_to_one_is_not_seen_by_the_other() -> None:
    alpha, bravo = Rig("ALPHA"), Rig("BRAVO")
    assert set(alpha.declaration.capabilities).isdisjoint(bravo.declaration.capabilities)
    assert alpha.declaration is not bravo.declaration and alpha.declaration.capabilities is not bravo.declaration.capabilities


def test_the_kill_switch_of_one_relationship_in_one_tenant_does_not_hold_another() -> None:
    turns = {
        str(REL_1): SimpleNamespace(tenant_id=TENANT_A, stopped=False),
        str(REL_2): SimpleNamespace(tenant_id=TENANT_B, stopped=False),
    }
    barrier = {(TENANT_A, str(REL_1))}
    gateway = SimpleNamespace(is_relationship_stopped=lambda tenant, relationship: (tenant, relationship) in barrier)
    switch = RuntimeKillSwitch(lambda relationship: turns[relationship], gateway)
    assert switch.held("SKILL", str(REL_1)) is True and switch.held("SKILL", str(REL_2)) is False
    turns[str(REL_2)].stopped = True
    assert switch.held("SKILL", str(REL_2)) is True and switch.held("SKILL", str(REL_1)) is True
    with pytest.raises(KillSwitchUnknownError):
        switch.held("SKILL", str(uuid.uuid4()))
