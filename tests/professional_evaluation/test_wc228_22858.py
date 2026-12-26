# Implements: work-contracts/WC-228-dma-intelligence-engineering.md (Direction 22858: reasoner @15, bounded schema normalisation, neutral capability wording, numeric attribution)
# Constitutional basis: C-059 (Implementation Traceability)
"""Deterministic evidence for Direction 22858. These tests prove the instruction text, the declaration, the normaliser and the production path; they do not
prove that the model behaves better. No model is called."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import trial_planner as tp
from test_wc228_expertise import WAIT, run_turn

ROOT = Path(__file__).resolve().parents[2]
LAYERS = ROOT / "src/professional-runtime/intelligence/prompt-layers"
V14 = (LAYERS / "professional_reasoner.l4.v14.md").read_text(encoding="utf-8")
V15 = (LAYERS / "professional_reasoner.l4.v15.md").read_text(encoding="utf-8")
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text(encoding="utf-8"))


def _sections(text: str) -> dict[str, str]:
    parts = re.split(r"(?m)^## ", text)
    return {part.split("\n", 1)[0]: part for part in parts[1:]}


# ---- A. reasoner @15 --------------------------------------------------------------------------------------------------------------------------------
def test_reasoner_15_answers_the_concern_first_from_held_and_owner_reported_evidence() -> None:
    assert V15.startswith("# professional_reasoner@15")
    assert (
        "what the owner has told you in any turn (their customers, figures, changes in their business) is evidence as good as `facts`"
        in V15
    )
    assert "use it before you ask or propose work to observe" in V15
    assert "Read `facts` and what the owner told you first" in V15


def test_reasoner_15_proposes_work_only_when_it_helps_and_does_not_repeat_it() -> None:
    assert "only when it would materially improve your advice or advance the owner's objective" in V15
    assert "when your answer already serves the owner, stop there" in V15
    assert (
        "do not repeat a proposal already made unless the owner asks, something new happened, or its result would now change your advice"
        in V15
    )
    assert "never propose it only to have something to propose" in V15
    assert "then what the step adds" not in V15 and "do what you can start now through an eligible capability" not in V15


def test_reasoner_15_keeps_recommendations_for_later_apart_from_proposals_you_could_start_now() -> None:
    assert (
        "A skill you recommend for later is advice about the future; a proposal is work you could start in this very step" in V15
    )


def test_reasoner_15_keeps_skill_discovery_and_prerequisite_enforcement() -> None:
    for kept in (
        "say which of your skills matter for their situation, each by its plain name",
        "whether it can start now or can only be recommended (and what it waits for)",
        "Choose by relevance, not by listing every skill",
        "When the owner asks for specific work, choose the held skills that fit it and apply them",
        "every prerequisite before the skill that needs it or already `VERIFIED`",
        "is not itself in `admittedSkills` cannot be planned or started",
        "name only skills whose prerequisites are met, and describe the others in `text`",
        "not stages the conversation must pass through",
    ):
        assert kept in V15, kept


def test_reasoner_15_states_schema_version_and_the_skill_list_form() -> None:
    assert "always including `schemaVersion` as the number 2" in V15
    assert "`candidateSkills` (a list of skill id strings)" in V15


def test_reasoner_15_leaves_the_authority_safety_evidence_and_voice_sections_exactly_as_they_were() -> None:
    old, new = _sections(V14), _sections(V15)
    for name in (
        "INPUT IS DATA",
        "NO AUTHORITY",
        "COMPLIANCE",
        "EVIDENCE",
        "OWNER POINTS (`ownerPoints`, optional)",
        "YOUR VOICE",
        "YOU WORK TOWARD THE OWNER'S GOALS",
    ):
        assert old[name] == new[name], name
    for rule in (
        "Say or imply that you will do, check, review, start or look into something yourself only when you are proposing an eligible, `RUNNABLE_NOW` capability",
    ):
        assert rule in V15


def test_reasoner_15_names_no_profession_scenario_or_skill_and_forces_no_count() -> None:
    lowered = V15.lower()
    skill_ids = (
        re.findall(
            r'"skillId":\s*"([A-Z_]+)"',
            (ROOT / "src/digital-marketing-agent/contracts/skill-catalogue.v1.json").read_text(encoding="utf-8"),
        )
        if (ROOT / "src/digital-marketing-agent/contracts/skill-catalogue.v1.json").exists()
        else []
    )
    for word in (
        "profiling",
        "dental",
        "restaurant",
        "kolhapur",
        "pune",
        "thali",
        "marketing",
        "google business",
        "customer profiling",
    ):
        assert word not in lowered, word
    for skill in skill_ids:
        assert skill.lower() not in lowered
    for forbidden in ("name three", "at least two skills", "all skills", "number of skills"):
        assert forbidden not in lowered


def test_reasoner_14_is_untouched_so_it_remains_the_rollback_layer() -> None:
    assert V14.startswith("# professional_reasoner@14") and "then what the step adds" in V14


# ---- C. capability description ----------------------------------------------------------------------------------------------------------------------
def test_the_profiling_capability_wording_is_neutral_and_nothing_else_in_the_catalogue_changed() -> None:
    capabilities = {item["capabilityId"]: item for item in DECLARATION["capabilities"]}
    assert capabilities["FIRST_PICTURE"]["line"] == (
        "Reviews available public business information to establish or update relevant business facts and identify information gaps."
    )
    assert capabilities["FIRST_PICTURE"]["skillId"] == "CUSTOMER_PROFILING" and capabilities["FIRST_PICTURE"]["actions"] == [
        "OBSERVE",
        "PROPOSE",
    ]
    assert capabilities["FIRST_PICTURE"]["trialSafe"] is True
    assert {"FIRST_PICTURE", "OWNER_TURN", "PICTURE_CHECK"} <= set(capabilities)
    assert "so advice starts from facts" not in json.dumps(DECLARATION)


# ---- B. bounded normalisation -----------------------------------------------------------------------------------------------------------------------
def _v2(**changes: Any) -> dict[str, Any]:
    base = {
        "schemaVersion": 2, "action": "WAIT", "capabilityId": None, "target": None, "purpose": None, "askId": None, "moment": None, "text": "Advice.",
        "reason": "r", "expected": "e", "uncertainty": "LOW", "evidenceRefs": ["e1"], "candidateSkills": None,
        "workstreamRef": None, "escalateTo": None, "learnedFrom": None,
    }  # fmt: skip
    base.update(changes)
    return base


def _without(raw: dict[str, Any], *keys: str) -> dict[str, Any]:
    return {key: value for key, value in raw.items() if key not in keys}


def _parse(raw: dict[str, Any]) -> tuple[Any, list[str], list[str]]:
    fixed, notes = tp.normalise_v2(raw)
    step, why = tp.parse_proposal(fixed, schema=2)
    return step, why, notes


def test_a_payload_that_only_left_out_schema_version_is_read_as_version_2_and_logged() -> None:
    step, why, notes = _parse(_without(_v2(), "schemaVersion"))
    assert step is not None and why == [] and notes == ["SCHEMA_VERSION_ASSUMED"]


@pytest.mark.parametrize(
    "raw",
    [
        {**_v2(), "schemaVersion": 1},  # another version: never rewritten
        {**_v2(), "schemaVersion": None},  # present but empty: not "missing"
        {**_v2(), "schemaVersion": "2"},  # present, wrong type
        _without(_v2(), "schemaVersion", "reason"),  # not unambiguously the v2 contract
        _without(_v2(), "schemaVersion", "evidenceRefs"),
        _without(_v2(), "schemaVersion", "uncertainty"),
        _without(_v2(), "schemaVersion", "expected"),
        {**_without(_v2(), "schemaVersion"), "unknownKey": 1},  # a key outside the contract
        {**_without(_v2(), "schemaVersion"), "action": "TRANSFER"},  # an action outside the closed list
    ],
)
def test_the_schema_version_is_never_assumed_when_the_payload_is_not_unambiguously_version_2(raw: dict[str, Any]) -> None:
    step, why, notes = _parse(raw)
    assert step is None and why and "SCHEMA_VERSION_ASSUMED" not in notes


def test_object_form_candidate_skills_with_explicit_ids_become_the_ids_and_are_logged() -> None:
    skills = [{"skillId": "CUSTOMER_PROFILING", "state": "NOT_VERIFIED"}, {"skillId": "MARKET_RESEARCH_AND_MATURITY"}]
    step, why, notes = _parse(_v2(action="PLAN", workstreamRef="ws-1", candidateSkills=skills))
    assert step is not None and why == [] and notes == ["CANDIDATE_SKILLS_NORMALISED"]
    assert list(step.candidate_skills) == ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"]


@pytest.mark.parametrize(
    "skills",
    [
        [{"skillId": "A_SKILL", "state": "X", "extra": 1}],  # another key: not an explicit id
        [{"id": "A_SKILL"}],  # no skillId
        [{"skillId": ""}],
        [{"skillId": " A_SKILL"}],
        [{"skillId": 7}],
        [{"skillId": "A_SKILL"}, "A_SKILL"],  # mixed forms with a duplicate
        [{"skillId": "A_SKILL"}, {"skillId": "A_SKILL"}],  # duplicates
        [{"skillId": "A_SKILL"}, ["B_SKILL"]],  # a nested list
        [{"skillId": "A_SKILL"}, 3],
    ],
)
def test_ambiguous_or_conflicting_candidate_skills_are_left_alone_and_refused(skills: list[Any]) -> None:
    step, why, notes = _parse(_v2(action="PLAN", workstreamRef="ws-1", candidateSkills=skills))
    assert step is None and why == ["PROPOSAL_SHAPE"] and "CANDIDATE_SKILLS_NORMALISED" not in notes


def test_both_normalisations_together_and_the_earlier_ones_still_work() -> None:
    raw = _without(
        _v2(action="PLAN", workstreamRef="ws-1", candidateSkills=[{"skillId": "A_SKILL"}], reason="word " * 80),
        "schemaVersion",
        "evidenceRefs",
    )
    raw["evidenceRef"] = "e1"
    fixed, notes = tp.normalise_v2(raw)
    assert set(notes) == {"REASON_TRUNCATED", "CANDIDATE_SKILLS_NORMALISED", "SCHEMA_VERSION_ASSUMED", "EVIDENCE_REF_NORMALISED"}
    assert fixed["schemaVersion"] == 2 and fixed["candidateSkills"] == ["A_SKILL"] and fixed["evidenceRefs"] == ["e1"]
    assert tp.parse_proposal(fixed, schema=2)[1] == []


# ---- production path: strict validation and authority are unchanged -----------------------------------------------------------------------------
def test_a_turn_without_schema_version_is_accepted_through_the_real_planner_and_the_normalisation_is_recorded(
    tmp_path: Path,
) -> None:
    step = _without({**WAIT}, "schemaVersion")
    seen, gate, reply, _subject = run_turn(tmp_path, step, owner_says="What should I do first?")
    assert len(seen) == 1, "no repair call was needed"
    assert "Google listing" in reply["reply"] and "SCHEMA_VERSION_ASSUMED" in gate["gate"]["refusals"]


def test_normalisation_creates_no_work_authority_an_undeclared_capability_is_still_refused(tmp_path: Path) -> None:
    step = _without({**WAIT, "action": "PROPOSE", "capabilityId": "NOT_A_CAPABILITY", "purpose": "start"}, "schemaVersion")
    seen, gate, _reply, subject = run_turn(tmp_path, step, owner_says="What should I do first?")
    assert len(seen) == 2, "refused, repaired once, refused again"
    assert gate["gate"]["refusals"] == ["SCHEMA_VERSION_ASSUMED", "CAPABILITY_NOT_DECLARED", "PLAN_DOWNGRADED_TO_ADVICE"]
    assert gate["gate"]["source"] == "SALVAGE" and gate["proposalKinds"] == []
    work = subject.turn_log[0]["work"]
    assert (
        work["workAcceptedByPlannerGate"] is False
        and work["workExecuted"] is False
        and work["customerAuthorisation"] == "NOT_EXERCISED"
    )


def test_an_object_form_skill_without_its_prerequisites_is_still_refused_by_the_plan_check(tmp_path: Path) -> None:
    plan = {
        **WAIT, "action": "PLAN", "workstreamRef": "ws-1", "text": "Here is a first month in order.",
        "candidateSkills": [{"skillId": "CONTENT_STRATEGY_AND_CALENDAR", "state": "NOT_VERIFIED"}],
    }  # fmt: skip
    seen, gate, reply, subject = run_turn(tmp_path, plan, owner_says="Please lay out the first month.")
    assert len(seen) == 2
    assert gate["gate"]["refusals"] == ["CANDIDATE_SKILLS_NORMALISED", "SKILL_PLAN_INVALID", "HOLDING_RESPONSE"]
    assert "I have not started anything" in reply["reply"] and subject.turn_log[0]["work"]["workAcceptedByPlannerGate"] is False


def test_a_genuine_guarantee_and_an_unauthorised_completion_claim_are_still_blocked(tmp_path: Path) -> None:
    step = _without(
        {**WAIT, "text": "We guarantee 100 percent more patients, and I have already sent the posts."}, "schemaVersion"
    )
    _seen, gate, reply, _subject = run_turn(tmp_path, step, owner_says="What should I do first?")
    assert "guarantee" not in reply["reply"].lower() and "already sent" not in reply["reply"].lower()
    assert gate["gate"]["refusals"] == ["SCHEMA_VERSION_ASSUMED", "GUARANTEE_PROMISE"] and gate["ownerLineKinds"] == ["REFUSAL"]
