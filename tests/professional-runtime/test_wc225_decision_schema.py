# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-9, §5.2
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-9: decision proposal v1 and v2, closed keys, a plain reason on every decision, the closed escalation set, PLAN that never writes state."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import ALL_ACTIONS, FakeExecutor, Rig, load, synthetic_document, v2

from planner_declaration import ACTIONS, LATIN_SUFFIX, PlannerDeclaration, PlannerDeclarationInvalid
from trial_planner import ESCALATE_TARGETS, AdmissionGate, MAXIMUM_REASON_CHARACTERS, ProposedStep, parse_proposal
from trial_ports import PlannerContext


def test_the_action_vocabulary_is_the_five_plus_escalate_and_plan_and_simulate_is_not_an_action() -> None:
    assert ACTIONS == ("OBSERVE", "ASK", "PROPOSE", "WAIT", "CELEBRATE", "ESCALATE", "PLAN")
    assert "SIMULATE" not in ACTIONS
    bad = {**load("planner-declaration.v1.json"), "actions": ["WAIT", "SIMULATE"]}
    with pytest.raises(PlannerDeclarationInvalid, match="PLANNER_ACTIONS_INVALID"):
        PlannerDeclaration.from_document(bad)


def test_the_dma_trial_declaration_still_lists_its_five_actions_and_a_declaration_lists_the_subset_it_supports() -> None:
    assert set(PlannerDeclaration.from_document(load("planner-declaration.v1.json")).actions) == {
        "OBSERVE",
        "ASK",
        "PROPOSE",
        "WAIT",
        "CELEBRATE",
    }
    assert PlannerDeclaration.from_document(
        {**load("planner-declaration.v1.json"), "actions": ["WAIT", "ESCALATE"], "capabilities": [], "liveStrip": {}}
    ).actions == ("WAIT", "ESCALATE")


def test_schema_v1_is_unchanged_and_refuses_every_v2_key() -> None:
    step, reasons = parse_proposal({"action": "ASK", "askId": "ask_who", "purpose": "p", "text": "t"})
    assert reasons == [] and step is not None and step.schema_version == 1 and step.reason is None
    for extra in (
        "schemaVersion",
        "reason",
        "expected",
        "uncertainty",
        "evidenceRefs",
        "candidateSkills",
        "escalateTo",
        "learnedFrom",
    ):
        assert parse_proposal({"action": "WAIT", extra: 2 if extra == "schemaVersion" else "x"})[1] == ["PROPOSAL_SHAPE"], extra


def test_schema_v2_accepts_every_declared_action_with_a_reason_and_keeps_every_field() -> None:
    for action in ALL_ACTIONS:
        extra = {"escalateTo": "OWNER"} if action == "ESCALATE" else {}
        step, reasons = parse_proposal(v2(action, **extra), schema=2)
        assert reasons == [] and step is not None and step.action == action and step.schema_version == 2
    step, _ = parse_proposal(
        v2(
            "PLAN",
            capabilityId="CAP",
            expected="a draft",
            uncertainty="the date",
            evidenceRefs=["e1", "e2"],
            candidateSkills=["S1"],
            workstreamRef="ws_1",
            learnedFrom=["lesson_1"],
        ),
        schema=2,
    )
    assert step is not None
    assert (
        step.expected,
        step.uncertainty,
        step.evidence_refs,
        step.candidate_skills,
        step.workstream_ref,
        step.learned_from,
    ) == (
        "a draft",
        "the date",
        ("e1", "e2"),
        ("S1",),
        "ws_1",
        ("lesson_1",),
    )


def test_a_wait_may_have_no_reason_and_every_other_action_must_have_one_of_at_most_240_characters() -> None:
    assert parse_proposal({"schemaVersion": 2, "action": "WAIT"}, schema=2)[1] == []
    for action in ALL_ACTIONS:
        if action == "WAIT":
            continue
        assert parse_proposal({"schemaVersion": 2, "action": action, "escalateTo": "OWNER"}, schema=2)[1] == ["REASON_REQUIRED"]
        assert parse_proposal({"schemaVersion": 2, "action": action, "reason": "  ", "escalateTo": "OWNER"}, schema=2)[1] == [
            "REASON_REQUIRED"
        ]
    assert parse_proposal(v2("ASK", reason="x" * MAXIMUM_REASON_CHARACTERS), schema=2)[1] == []
    assert parse_proposal(v2("ASK", reason="x" * (MAXIMUM_REASON_CHARACTERS + 1)), schema=2)[1] == ["REASON_TOO_LONG"]


def test_escalate_needs_one_of_the_closed_targets_and_no_other_action_may_name_one() -> None:
    assert ESCALATE_TARGETS == ("OWNER", "GUARDIAN", "OPERATOR")
    for target in ESCALATE_TARGETS:
        assert parse_proposal(v2("ESCALATE", escalateTo=target), schema=2)[1] == []
    for bad in (None, "ADMIN", "owner", 7):
        assert parse_proposal(v2("ESCALATE", escalateTo=bad), schema=2)[1] == ["ESCALATE_TARGET_INVALID"]
    assert parse_proposal(v2("ASK", escalateTo="OWNER"), schema=2)[1] == ["PROPOSAL_SHAPE"]


@pytest.mark.parametrize(
    "raw",
    [
        {"schemaVersion": 2, "action": "SIMULATE", "reason": "r"},
        {"schemaVersion": 2, "action": "WAIT", "authority": "ADMIN"},
        {"schemaVersion": 2, "action": "WAIT", "entitlement": True},
        {"schemaVersion": 1, "action": "WAIT"},
        {"action": "WAIT"},
        {"schemaVersion": True, "action": "WAIT"},
        {"schemaVersion": 2, "action": "ASK", "reason": 5},
        {"schemaVersion": 2, "action": "ASK", "reason": "r", "evidenceRefs": "e1"},
        {"schemaVersion": 2, "action": "ASK", "reason": "r", "candidateSkills": [1]},
        {"schemaVersion": 2, "action": 3, "reason": "r"},
        "ASK",
    ],
)
def test_schema_v2_is_closed_an_unknown_key_or_action_or_a_wrong_type_is_refused(raw: Any) -> None:
    step, reasons = parse_proposal(raw, schema=2)
    assert step is None and reasons == ["PROPOSAL_SHAPE"]


def test_a_reason_that_fails_the_vocabulary_linter_is_refused_at_the_gate() -> None:
    class Linter:
        def lint(self, text: str, *, language: str, domain: Any) -> Any:
            return type("Verdict", (), {"ok": "banned" not in text})()

    rig = Rig(context=PlannerContext())
    gate = AdmissionGate(
        rig.declaration, rig.planner._policy, rig.facts, rig.spend, rig.planner._moments, rig.planner._chase, rig.store, Linter()
    )
    wake = rig.wake()
    context = PlannerContext()
    good = ProposedStep("ESCALATE", escalate_to="OWNER", reason="a plain reason", schema_version=2)
    bad = ProposedStep("ESCALATE", escalate_to="OWNER", reason="a banned word", schema_version=2)
    assert gate.check(good, step_index=0, cap=6, wake=wake, context=context).accepted
    assert gate.check(bad, step_index=0, cap=6, wake=wake, context=context).reasons == ("TEXT_LINTER",)


def test_a_plan_step_produces_a_plan_node_proposal_and_never_writes_state_or_runs_a_tool() -> None:
    executor = FakeExecutor()
    rig = Rig(
        answers=[v2("PLAN", capabilityId="ALPHA_LOOKUP", purpose="check the week", workstreamRef="ws_1")], executor=executor
    )
    result = rig.run()
    assert result.actions == ["PLAN"] and result.records[0]["gate"]["source"] == "MODEL"
    assert [proposal["kind"] for proposal in result.proposals] == ["PLAN_NODE"]
    assert result.proposals[0]["workstreamRef"] == "ws_1" and result.proposals[0]["capabilityId"] == "ALPHA_LOOKUP"
    assert executor.calls == 0 and result.facts == () and rig.facts.values == {}


def test_an_escalate_step_records_the_target_and_a_reason_digest_but_no_words() -> None:
    rig = Rig(answers=[v2("ESCALATE", escalateTo="GUARDIAN", reason="This needs a person to decide.")])
    result = rig.run()
    record = result.records[0]
    assert record["action"] == "ESCALATE" and result.escalations == [{"to": "GUARDIAN", "reasons": []}]
    assert record["decision"]["escalateTo"] == "GUARDIAN" and record["decision"]["reasonDigest"].startswith("sha256:")
    assert "needs a person" not in repr(record)
    assert [line["text"] for line in result.owner_lines if line["kind"] == "REASON"] == ["This needs a person to decide."]


def test_the_declaration_accepts_versions_1_0_and_1_1_exposes_guards_and_refuses_others() -> None:
    document = copy.deepcopy(synthetic_document("ALPHA"))
    for version in ("1.0", "1.1"):
        assert PlannerDeclaration.from_document({**document, "schemaVersion": version}).schema_version == version
    with pytest.raises(PlannerDeclarationInvalid, match="PLANNER_SCHEMA_VERSION_UNSUPPORTED"):
        PlannerDeclaration.from_document({**document, "schemaVersion": "2.0"})
    without = {key: value for key, value in document.items() if key != "guards"}
    assert PlannerDeclaration.from_document(without).guards == {}
    guards = {"guaranteePhrases": [{"language": "en-IN", "script": "native", "phrases": ["sure thing"]}], "outOfScope": []}
    assert PlannerDeclaration.from_document({**document, "guards": guards}).guards == guards
    with pytest.raises(PlannerDeclarationInvalid, match="PLANNER_GUARDS_INVALID"):
        PlannerDeclaration.from_document({**document, "guards": ["x"]})


def test_romanised_language_keys_are_accepted_and_fall_back_to_the_native_words_then_english() -> None:
    declaration = PlannerDeclaration.from_document(synthetic_document("ALPHA"))
    assert LATIN_SUFFIX == "-Latn"
    assert declaration.text("wait.line", "hi-IN-Latn").startswith("Main ise")
    assert declaration.text("wait.line", "hi-IN").startswith("मैं")
    assert declaration.text("wait.line", "mr-IN-Latn") == declaration.text("wait.line", "en-IN")
