# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-10, §9
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-10: the one loop runs four synthetic professionals declared as data; the shared code names none of them."""

from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import (
    LABELS,
    RELATIONSHIP,
    RESERVATION_ID,
    EXECUTION_REF,
    TENANT,
    FakeExecutor,
    FakeGate,
    Rig,
    v2,
)

from intelligence.loop import NO_TRIAL_TOOLS, reservation_of, run_employed_turn
from routers.conversation_models import ReasoningReservationV1
from trial_planner import TurnPlanner

ROOT = Path(__file__).resolve().parents[2]
SHARED = [
    *sorted((ROOT / "src/professional-runtime/intelligence").glob("*.py")),
    ROOT / "src/professional-runtime/trial_planner.py",
    ROOT / "src/professional-runtime/planner_declaration.py",
]
EXPIRES = "2027-01-01T00:00:00Z"


def test_no_professional_or_domain_is_named_in_the_shared_loop_code() -> None:
    names = re.compile(r"dental|beauty|restaurant|tutor|agricultur|trading|marketing|\bdma\b|salon|clinic", re.IGNORECASE)
    for path in SHARED:
        found = [
            line for line in path.read_text(encoding="utf-8").splitlines() if names.search(line) and "Implements:" not in line
        ]
        assert not found, (path.name, found[:2])


@pytest.mark.parametrize("label", LABELS)
def test_the_same_loop_runs_each_synthetic_professional_from_its_own_declaration(label: str) -> None:
    rig = Rig(label, answers=[v2("PROPOSE", capabilityId=f"{label}_DRAFT", purpose="prepare it", evidenceRefs=["e1"])])
    result = rig.run()
    record = result.records[0]
    assert result.actions == ["PROPOSE"] and record["gate"]["source"] == "MODEL" and record["gate"]["refusals"] == []
    assert record["capability"]["capabilityId"] == f"{label}_DRAFT" and record["decision"]["schemaVersion"] == 2
    assert [line["kind"] for line in result.owner_lines] == ["REASON"]
    # The request that went out names this professional only through the data given to the builder.
    request = rig.generation.texts[0]
    assert f"TYPE_{label}" in request and f"{label}_DRAFT" in request and f"{label}_LOOKUP" in request
    assert all(other not in request for other in LABELS if other != label)
    assert type(rig.planner) is TurnPlanner


def test_the_loop_is_the_delivered_planner_and_copies_no_planner_code() -> None:
    source = (ROOT / "src/professional-runtime/intelligence/loop.py").read_text(encoding="utf-8")
    assert "def run(" not in source and "class TurnPlanner" not in source and "class AdmissionGate" not in source
    planner = Rig().planner
    assert type(planner) is TurnPlanner and NO_TRIAL_TOOLS.safe == frozenset()


def test_each_professional_can_escalate_and_plan_through_the_same_gate() -> None:
    for label in LABELS:
        escalate = Rig(label, answers=[v2("ESCALATE", escalateTo="OPERATOR")]).run()
        assert escalate.actions == ["ESCALATE"] and escalate.escalations[0]["to"] == "OPERATOR"
        plan = Rig(label, answers=[v2("PLAN", capabilityId=f"{label}_LOOKUP", workstreamRef="ws")]).run()
        assert plan.actions == ["PLAN"] and plan.proposals[0]["capabilityId"] == f"{label}_LOOKUP"


def test_a_trial_relationship_is_refused_by_the_employed_policy_and_the_turn_waits_with_the_reason() -> None:
    executor = FakeExecutor()
    rig = Rig(answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT")], executor=executor)
    result = rig.run(rig.wake(mode="TRIAL_ADVISORY"))
    # The refused proposal never runs; the planner's own safe WAIT (accepted in any mode, as in the Trial) is what the turn records.
    assert result.actions == ["WAIT"] and executor.calls == 0
    assert "MODE_NOT_EMPLOYED" in result.refused_reasons


def test_the_employed_model_is_reached_over_the_existing_mint_route_with_the_employed_kind_and_one_reservation() -> None:
    rig = Rig(answers=[v2("WAIT")], reservation_paise=300, estimate=60, cost_paise=25)
    rig.run()
    body = rig.mint.bodies[0]
    assert body["engagementKind"] == "EMPLOYED" and body["executionRef"] == EXECUTION_REF and "purpose" not in body
    assert body["layer"] == "professional_reasoner@1" and body["reservationId"] == RESERVATION_ID
    assert body["reservedPaise"] == 60 and body["tenantId"] == str(TENANT) and body["relationshipId"] == RELATIONSHIP
    assert rig.port.spent_paise == 25 and rig.port.remaining_paise == 275


def test_the_reservation_is_settled_once_with_the_spend_and_released_whole_when_nothing_was_spent() -> None:
    rig = Rig(answers=[v2("WAIT")], cost_paise=25)
    result = asyncio.run(run_employed_turn(rig.planner, rig.wake(), rig.port, TENANT, UUID(RELATIONSHIP)))
    assert result.actions == ["WAIT"]
    assert rig.settler.calls == [(TENANT, UUID(RELATIONSHIP), UUID(RESERVATION_ID), 25)]
    assert rig.port.finish(TENANT, UUID(RELATIONSHIP)) is True and len(rig.settler.calls) == 1
    idle = Rig(estimate=1000, reservation_paise=100)
    asyncio.run(run_employed_turn(idle.planner, idle.wake(), idle.port, TENANT, UUID(RELATIONSHIP)))
    assert idle.settler.calls[0][3] == 0 and idle.mint.bodies == []


def test_the_reservation_is_settled_even_when_the_turn_raises() -> None:
    rig = Rig(answers=[v2("WAIT")])

    class BoomError(Exception):
        pass

    async def explode(*_args: object) -> None:
        raise BoomError

    rig.planner.run = explode  # type: ignore[method-assign]
    with pytest.raises(BoomError):
        asyncio.run(run_employed_turn(rig.planner, rig.wake(), rig.port, TENANT, UUID(RELATIONSHIP)))
    assert len(rig.settler.calls) == 1


def test_a_billing_settlement_that_fails_is_reported_and_never_raised() -> None:
    rig = Rig()

    def fail(*_args: object) -> bool:
        raise RuntimeError("billing down")

    rig.settler.release = fail  # type: ignore[method-assign]
    assert rig.port.finish(TENANT, UUID(RELATIONSHIP)) is False


def test_a_draft_the_text_gate_refuses_is_never_shown_and_the_owner_gets_one_plain_line() -> None:
    gate = FakeGate({"guaranteed": ["GUARANTEE_PROMISE"]})
    proposal = v2("PROPOSE", capabilityId="ALPHA_DRAFT", text="A guaranteed result for you")
    rig = Rig(gate=gate, answers=[proposal, proposal])
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": "TEXT_REFUSED"}
    assert "GUARANTEE_PROMISE" in result.records[0]["gate"]["refusals"] and result.escalations == []
    assert [line["kind"] for line in result.owner_lines] == ["REFUSAL"]
    assert "guaranteed result" not in " ".join(line["text"] for line in result.owner_lines)


def test_a_scope_refusal_and_a_gate_that_is_down_end_in_escalate_to_the_owner() -> None:
    scope = Rig(
        gate=FakeGate({"diagnose": ["SCOPE_EXCEEDED"]}),
        answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT", text="we diagnose")] * 2,
    )
    result = scope.run()
    assert result.actions == ["ESCALATE"] and result.escalations == [{"to": "OWNER", "reasons": ["SCOPE_EXCEEDED"]}]
    assert result.records[0]["decision"]["escalateTo"] == "OWNER" and result.owner_lines[0]["kind"] == "REFUSAL"
    down = Rig(gate=FakeGate(raises=True), answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT")] * 2)
    closed = down.run()
    assert closed.actions == ["ESCALATE"] and "TEXT_GATE_UNAVAILABLE" in closed.records[0]["gate"]["refusals"]


def test_the_text_gate_is_asked_once_per_step_even_though_the_gate_runs_twice() -> None:
    gate = FakeGate()
    rig = Rig(gate=gate, answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT")])
    rig.run()
    assert len(gate.calls) == 1


def test_the_reservation_is_read_from_the_envelope_and_absent_or_malformed_means_the_loop_is_off() -> None:
    good = {"id": RESERVATION_ID, "paise": 400, "expiresAt": EXPIRES}
    reservation = reservation_of({"reasoningReservation": good})
    assert reservation is not None and reservation.paise == 400 and reservation.reservation_id == UUID(RESERVATION_ID)
    assert reservation.expires_at.tzinfo is not None
    model = ReasoningReservationV1.model_validate({"id": RESERVATION_ID, "paise": 400, "expiresAt": EXPIRES})
    assert reservation_of(SimpleNamespace(reasoning_reservation=model)).paise == 400  # type: ignore[union-attr]
    for envelope in ({}, {"reasoningReservation": None}, SimpleNamespace(reasoning_reservation=None), None):
        assert reservation_of(envelope) is None
