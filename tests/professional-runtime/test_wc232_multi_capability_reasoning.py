# Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005, EA-1 gate G1)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-232 S05 qualification: an owner intent that matches a NON-anchor skill's capability reaches that capability through the real loop, without the
customer naming a skill. What the code does about authority for that capability under the anchor mandate is asserted as it is (gate G1)."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import wc225_support
from wc225_support import FakeDeclarations, FakeExecutor, Rig, synthetic_document, v2

from intelligence.discovery import NOT_AUTHORIZED, discover
from intelligence.skill_authority import SkillAuthority
from intelligence.wiring import admitted_from_descriptor
from planner_declaration import PlannerDeclaration

ANCHOR, SECOND, THIRD = "ANCHOR_SKILL", "ENQUIRY_SKILL", "REVIEW_SKILL"
ALL_SKILLS = {ANCHOR: "1.0.0", SECOND: "1.0.0", THIRD: "1.0.0"}
MANDATE = SimpleNamespace(
    mandate_id="mandate-1",
    tenant_id="c2a1d0b3-0000-4000-8000-000000000002",
    relationship_id=wc225_support.RELATIONSHIP,
    agent_instance_id="a1",
    professional_type="TYPE_ALPHA",
    professional_version="1.0.0",
    admission_content_digest="sha256:" + "1" * 64,
    artifact_digest="sha256:" + "2" * 64,
    customer_contract_digest="sha256:" + "3" * 64,
    engagement_mode="LIVE",
    constitutional_decision_ref="decision:1",
    constitutional_evidence_ref="evidence:1",
    skill_id=ANCHOR,
    skill_version="1.0.0",
    permitted_actions=("CONVERSATION_TURN",),
    exclusions=("UNDECLARED_ACTION",),
)


def multi_skill_declaration(label: str, tools: Any = None) -> PlannerDeclaration:
    document = synthetic_document(label)
    base = document["capabilities"][0]
    document["capabilities"] = [
        {**base, "capabilityId": "ANCHOR_DRAFT", "skillId": ANCHOR, "operation": "DRAFT"},
        {**base, "capabilityId": "ENQUIRY_DRAFT", "skillId": SECOND, "operation": "LOOKUP"},
        {**base, "capabilityId": "REVIEW_DRAFT", "skillId": THIRD, "operation": "READ", "actions": ["PROPOSE"]},
    ]
    return PlannerDeclaration.from_document(document, FakeDeclarations(wc225_support.TOOLS))


class RecordingExecutor(FakeExecutor):
    def __init__(self) -> None:
        super().__init__()
        self.capabilities: list[str] = []

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> Any:
        self.capabilities.append(str(step.capability_id))
        return await super().execute(step, wake, context, facts)


def descriptor_gateway(listed: dict[str, str]) -> Any:
    client = SimpleNamespace(describe=lambda: SimpleNamespace(skill_versions=listed))
    return SimpleNamespace(resolve_and_verify=lambda environment, activation: SimpleNamespace(client=client))


def grant(
    skill: str, state: str = "GRANTED", actions: tuple[str, ...] = ("PROPOSE_ENQUIRY_REPLY",), **extra: Any
) -> dict[str, Any]:
    return {
        "skillId": skill,
        "skillVersion": "1.0.0",
        "authorityState": state,
        "permittedActions": list(actions),
        "exclusions": ["UNDECLARED_ACTION"],
        **extra,
    }


GRANTED = [grant(SECOND), grant(THIRD)]


def rig_over(
    monkeypatch: pytest.MonkeyPatch,
    listed: dict[str, str],
    answers: list[Any],
    executor: FakeExecutor,
    authority: Any = GRANTED,
) -> Rig:
    monkeypatch.setattr(wc225_support, "synthetic_declaration", multi_skill_declaration)
    admitted = admitted_from_descriptor(descriptor_gateway(listed), "test", lambda mandate: object())(MANDATE)
    granted = SkillAuthority(authority, MANDATE.skill_id, MANDATE.exclusions).permits
    return Rig(
        "ALPHA",
        answers=answers,
        owner_said="How are my enquiries trending and what should I do next?",
        executor=executor,
        skill_eligible=lambda capability: (
            (capability.skill_id, capability.skill_version) in admitted.items() and granted(capability)
        ),
    )


# covers WC232-R005 (multi-capability reasoning without the customer naming a skill)
def test_an_owner_intent_for_a_non_anchor_skill_is_planned_and_selected_by_the_real_loop_not_the_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executor = RecordingExecutor()
    rig = rig_over(
        monkeypatch,
        ALL_SKILLS,
        [v2("PROPOSE", capabilityId="ENQUIRY_DRAFT", purpose="read the enquiry trend", evidenceRefs=["e1"])],
        executor,
    )
    result = rig.run()
    record = result.records[0]
    request = rig.generation.texts[0]
    # all three skills' capabilities were offered to the reasoner; none was named by the owner
    assert all(name in request for name in ("ANCHOR_DRAFT", "ENQUIRY_DRAFT", "REVIEW_DRAFT"))
    assert result.actions == ["PROPOSE"]
    assert record["gate"]["source"] == "MODEL" and record["gate"]["refusals"] == []
    assert record["capability"]["capabilityId"] == "ENQUIRY_DRAFT"
    assert executor.capabilities == ["ENQUIRY_DRAFT"]
    assert rig.declaration.capabilities["ENQUIRY_DRAFT"].skill_id != MANDATE.skill_id


def test_a_capability_of_a_skill_the_admission_does_not_list_is_refused_and_never_executed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executor = RecordingExecutor()
    rig = rig_over(
        monkeypatch,
        {ANCHOR: "1.0.0"},
        [v2("PROPOSE", capabilityId="ENQUIRY_DRAFT", purpose="read the enquiry trend", evidenceRefs=["e1"])],
        executor,
    )
    result = rig.run()
    assert "SKILL_INELIGIBLE" in result.refused_reasons and executor.capabilities == []
    assert "ENQUIRY_DRAFT" not in rig.generation.texts[0]


def refused_then_recovered(monkeypatch: pytest.MonkeyPatch, authority: Any, capability: str = "ENQUIRY_DRAFT") -> tuple[Any, Any]:
    """The reasoner first proposes the non-anchor capability; once refused it recovers with the anchor's own capability."""
    executor = RecordingExecutor()
    rig = rig_over(
        monkeypatch,
        ALL_SKILLS,
        [
            v2("PROPOSE", capabilityId=capability, purpose="read the enquiry trend", evidenceRefs=["e1"]),
            v2("PROPOSE", capabilityId="ANCHOR_DRAFT", purpose="draft the next step", evidenceRefs=["e1"]),
        ],
        executor,
        authority,
    )
    return rig.run(), executor


# covers WC232-R005, EA-1 gate G1 (authority binding): a skill the platform does not state as granted is refused, nothing is dispatched, the planner recovers
@pytest.mark.parametrize(
    "authority",
    [
        pytest.param([grant(SECOND, "NOT_GRANTED"), grant(THIRD)], id="not-granted"),
        pytest.param([grant(SECOND, actions=()), grant(THIRD)], id="no-permitted-action"),
        pytest.param([grant(THIRD)], id="skill-not-stated"),
        pytest.param(None, id="authority-data-absent"),
        pytest.param("malformed", id="authority-data-malformed"),
    ],
)
# covers R01-I05-01-a, R01-I05-02: a capability without granted authority is never dispatched and never substituted
def test_a_non_anchor_capability_without_granted_authority_is_refused_never_dispatched_and_the_planner_recovers(
    monkeypatch: pytest.MonkeyPatch, authority: Any
) -> None:
    result, executor = refused_then_recovered(monkeypatch, authority)
    assert "SKILL_INELIGIBLE" in result.refused_reasons
    assert "ENQUIRY_DRAFT" not in executor.capabilities
    assert executor.capabilities == ["ANCHOR_DRAFT"] and result.actions == ["PROPOSE"]


def test_an_action_the_skills_exclusions_name_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    excluded = grant(SECOND, exclusions=["UNDECLARED_ACTION", "LOOKUP"])
    result, executor = refused_then_recovered(monkeypatch, [excluded, grant(THIRD)])
    assert "SKILL_INELIGIBLE" in result.refused_reasons and "ENQUIRY_DRAFT" not in executor.capabilities


def test_a_constrained_skill_is_authorised_and_two_skills_are_coordinated_in_one_conversation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executor = RecordingExecutor()
    rig = rig_over(
        monkeypatch,
        ALL_SKILLS,
        [
            v2("PROPOSE", capabilityId="ENQUIRY_DRAFT", purpose="read the enquiry trend", evidenceRefs=["e1"]),
            v2("PROPOSE", capabilityId="ANCHOR_DRAFT", purpose="draft the next step", evidenceRefs=["e1"]),
        ],
        executor,
        [grant(SECOND, "CONSTRAINED"), grant(THIRD)],
    )
    result = rig.run()
    assert "SKILL_INELIGIBLE" not in result.refused_reasons
    assert executor.capabilities[0] == "ENQUIRY_DRAFT"


def test_discovery_does_not_offer_a_capability_of_a_skill_without_granted_authority() -> None:
    declaration = multi_skill_declaration("ALPHA")
    authority = SkillAuthority([grant(SECOND), grant(THIRD, "NOT_GRANTED")], ANCHOR, ("UNDECLARED_ACTION",))
    found = {item.capability_id: item for item in discover(declaration, admitted=ALL_SKILLS, authorized=authority.permits)}
    assert found["ANCHOR_DRAFT"].eligible and found["ENQUIRY_DRAFT"].eligible
    assert not found["REVIEW_DRAFT"].eligible and found["REVIEW_DRAFT"].reasons == (NOT_AUTHORIZED,)
    # no authority check supplied: discovery is exactly what it was
    assert all(item.eligible for item in discover(declaration, admitted=ALL_SKILLS))


def test_the_anchor_skill_is_judged_by_the_mandate_alone_whatever_the_envelope_states() -> None:
    declaration = multi_skill_declaration("ALPHA")
    for raw in (None, [], "x", [grant(ANCHOR, "NOT_GRANTED")]):
        assert SkillAuthority(raw, ANCHOR).permits(declaration.capabilities["ANCHOR_DRAFT"])
    assert not SkillAuthority(None, ANCHOR).permits(declaration.capabilities["ENQUIRY_DRAFT"])


def test_the_planner_alone_accepts_the_non_anchor_capability_when_the_set_is_admitted(monkeypatch: pytest.MonkeyPatch) -> None:
    executor = RecordingExecutor()
    rig = rig_over(
        monkeypatch, ALL_SKILLS, [v2("PROPOSE", capabilityId="REVIEW_DRAFT", purpose="review", evidenceRefs=["e1"])], executor
    )
    result = asyncio.run(rig.planner.run(rig.wake(), None))
    assert result.actions == ["PROPOSE"] and executor.capabilities == ["REVIEW_DRAFT"]
