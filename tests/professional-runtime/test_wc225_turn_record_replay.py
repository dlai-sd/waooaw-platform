# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §5.3 (R031)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R031: the turn record carries the full binding shape and empty learning slots, holds digests only, and replays to the same decision."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import Rig, v2

from intelligence.loop import DigestingModel
from intelligence.reasoning_contract import canonical_digest
from intelligence.turn_record import (
    ADMISSION_ONLY,
    BINDING_ELEMENTS,
    FULL,
    RECORD_KEYS,
    SCHEMA,
    build_binding,
    build_turn_record,
    replay_decision,
)
from trial_planner import GateVerdict, ProposedStep, TrialPlannerRecordInvalid
from trial_ports import PlannerContext

PROPOSAL = v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="prepare the week", evidenceRefs=["e1"], learnedFrom=[])
OWNER_SAID = "Please prepare my week for Asha Mehta on 9876543210."


def one_turn() -> tuple[Rig, dict, dict]:
    rig = Rig(owner_said=OWNER_SAID, answers=[PROPOSAL])
    result = rig.run()
    binding = build_binding(
        professionalTypeId="TYPE_ALPHA",
        professionalVersion="1.0.0",
        admissionContentDigest="sha256:" + "c" * 64,
        artifactDigest="sha256:" + "a" * 64,
    )
    record = build_turn_record(
        result.records[0],
        binding=binding,
        model_route={"provider": "p", "model": "m"},
        skill_versions=["ALPHA_SKILL@1.0.0"],
        prompt_layer_pins=[{"name": "professional_reasoner", "version": "1", "digest": "sha256:" + "b" * 64}],
        request_digest=rig.port.request_digests[0],
        proposal_digest=rig.digesting.proposal_digests[0],
        reservation_id="d3b2e1c4-0000-4000-8000-000000000003",
        latency_ms=12,
    )
    return rig, record, json.loads(rig.generation.texts[0])


def test_the_binding_has_all_eleven_elements_with_unavailable_ones_null_and_is_admission_only() -> None:
    assert len(BINDING_ELEMENTS) == 11
    _, record, _ = one_turn()
    binding = record["binding"]
    assert set(binding) == {*BINDING_ELEMENTS, "bindingCompleteness"} and binding["bindingCompleteness"] == ADMISSION_ONLY
    assert binding["professionalTypeId"] == "TYPE_ALPHA" and binding["artifactDigest"].startswith("sha256:")
    for element in (
        "policyVersion",
        "promptLayerPins",
        "domainBlockPins",
        "contextSchemaVersion",
        "toolRegistryDigest",
        "modelProfile",
        "costPolicyVersion",
    ):
        assert binding[element] is None, element
    assert record["typeId"] == "TYPE_ALPHA" and record["adapterDigest"] == binding["artifactDigest"]


def test_completing_the_binding_later_changes_values_and_never_the_shape() -> None:
    interim = build_binding(professionalTypeId="T")
    full = build_binding(**{name: "x" for name in BINDING_ELEMENTS}, bindingCompleteness=FULL)
    assert set(interim) == set(full) and full["bindingCompleteness"] == FULL and interim["bindingCompleteness"] == ADMISSION_ONLY
    with pytest.raises(ValueError, match="BINDING_ELEMENT_UNKNOWN"):
        build_binding(somethingElse=1)


def test_the_record_has_exactly_the_closed_keys_and_empty_capable_learning_and_verdict_slots() -> None:
    _, record, _ = one_turn()
    assert set(record) == RECORD_KEYS and record["schema"] == SCHEMA == "waooaw.turn-record/v1"
    assert (record["lessons"], record["corrections"], record["learnedFrom"], record["verdict"]) == ([], [], [], None)
    assert (
        record["action"] == "PROPOSE" and record["outcome"] == "EXECUTED" and record["gate"] == {"accepted": True, "refusals": []}
    )
    assert record["reservation"] == {"id": "d3b2e1c4-0000-4000-8000-000000000003", "estimatePaise": 0, "settledPaise": 0}
    assert record["modelRoute"] == {"provider": "p", "model": "m"} and record["latencyMs"] == 12


def test_the_learning_slots_accept_values_without_a_schema_change() -> None:
    rig = Rig(answers=[PROPOSAL])
    planner_record = rig.run().records[0]
    filled = build_turn_record(
        planner_record,
        binding=build_binding(),
        lessons=[{"lessonId": "l1", "line": "mornings", "skill": "S", "evidenceRef": "e"}],
        corrections=[{"key": "k", "was": "a", "now": "b", "at": "2026-12-01"}],
        learned_from=["l1"],
        verdict={"state": "PENDING"},
    )
    assert set(filled) == RECORD_KEYS and filled["learnedFrom"] == ["l1"]


def test_the_record_holds_digests_and_ids_only_never_the_owner_text() -> None:
    rig, record, _ = one_turn()
    stored = json.dumps([record, *[event[2] for event in rig.timeline.events]])
    for secret in ("Asha Mehta", "9876543210", "prepare my week", "prepare the week", "next useful step"):
        assert secret not in stored, secret
    assert record["requestDigest"].startswith("sha256:") and record["proposalDigest"].startswith("sha256:")


def test_a_record_that_would_carry_a_text_key_is_never_built() -> None:
    rig = Rig(answers=[PROPOSAL])
    planner_record = dict(rig.run().records[0])
    planner_record["saw"] = [{"text": "page words"}]
    with pytest.raises(TrialPlannerRecordInvalid):
        build_turn_record(planner_record, binding=build_binding())


def test_the_decision_is_rebuilt_from_the_record_and_the_stored_fixtures() -> None:
    rig, record, request = one_turn()
    context, wake = PlannerContext(), rig.wake()
    replay = replay_decision(
        record,
        request,
        PROPOSAL,
        gate_check=lambda step: rig.planner.gate.check(step, step_index=0, cap=6, wake=wake, context=context),
    )
    assert replay == {"matches": True, "mismatches": [], "action": "PROPOSE"}
    assert canonical_digest(request) == record["requestDigest"] and request["stepIndex"] == record["stepIndex"]


def test_a_replay_with_a_changed_request_or_proposal_or_gate_outcome_is_a_mismatch() -> None:
    rig, record, request = one_turn()
    altered = {**PROPOSAL, "purpose": "something else"}
    assert replay_decision(record, request, altered)["mismatches"] == ["PROPOSAL_DIGEST"]
    assert replay_decision(record, {**request, "stepIndex": 9}, PROPOSAL)["mismatches"] == ["REQUEST_DIGEST"]
    assert "PROPOSAL_SHAPE" in replay_decision(record, request, {"action": "WAIT"})["mismatches"]

    def beyond_the_cap(step: ProposedStep) -> GateVerdict:
        return rig.planner.gate.check(step, step_index=99, cap=6, wake=rig.wake(), context=PlannerContext())

    assert replay_decision(record, request, PROPOSAL, gate_check=beyond_the_cap)["mismatches"] == ["GATE_VERDICT"]


def test_a_replayed_wake_finds_its_own_record_and_makes_no_second_model_call() -> None:
    rig = Rig(answers=[PROPOSAL])
    first = rig.run()
    second = rig.run()
    assert rig.port.calls == 1 and len(rig.store.records) == 1 and second.records == first.records


def test_the_digesting_model_keeps_the_proposal_digest_by_step_and_not_the_proposal() -> None:
    class Inner:
        def propose(self, context: dict) -> dict | None:
            return {"action": "WAIT"}

        def repair(self, context: dict, reasons: list) -> None:
            return None

    model = DigestingModel(Inner())
    model.propose({"stepIndex": 2})
    model.repair({"stepIndex": 3}, ["X"])
    assert model.proposal_digests == {2: canonical_digest({"action": "WAIT"}), 3: None}
