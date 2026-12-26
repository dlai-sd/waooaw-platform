# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R022 to R027 (C1 to C6)
# Constitutional basis: C-059, C-101
"""Skill planning on the real DMA skill library (reused, not copied) and on a synthetic library, to show the mechanism is the catalogue's and not a profession's."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from intelligence.skill_planning import (
    ANY_OF_UNSATISFIABLE,
    CYCLE,
    NO_KEYWORD_MATCH,
    UNAVAILABLE_PREREQUISITE,
    UNKNOWN_SKILL,
    catalogue_size,
    compact_catalogue,
    plan_for,
    replan,
    shortlist,
    validate_sequence,
)
from intelligence.skill_readiness import (
    HELD_STATE,
    NOT_IMPLEMENTED,
    RECOMMEND_ONLY,
    RUNNABLE_NOW,
    SkillInfo,
    skill_catalogue_from,
)

CONTRACTS = Path(__file__).resolve().parents[2] / "src/digital-marketing-agent/contracts"
LIBRARY = skill_catalogue_from(CONTRACTS)
ALL_RUNNABLE = {skill: RUNNABLE_NOW for skill in LIBRARY}


def test_the_real_library_is_read_with_its_prerequisites_and_any_of_groups() -> None:
    assert len(LIBRARY) >= 40
    assert LIBRARY["CONTENT_STRATEGY_AND_CALENDAR"].any_of and LIBRARY["CUSTOMER_PROFILING"].needs == ()


def test_a_goal_is_planned_prerequisites_first_and_the_plan_is_a_valid_composition() -> None:
    plan = plan_for(LIBRARY, ["CONTENT_STRATEGY_AND_CALENDAR"], availability=ALL_RUNNABLE)

    assert plan.ok and plan.order[0] == "CUSTOMER_PROFILING" and plan.order[-1] == "CONTENT_STRATEGY_AND_CALENDAR"
    assert {"MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE"} <= set(plan.order)
    assert validate_sequence(LIBRARY, plan.order) == []
    assert any(member in plan.order for member in ("ACCOUNT_SETUP_AND_HEALTH", "PRESENCE_BUILDER", "PRESENCE_REPAIR"))


def test_a_verified_prerequisite_is_not_planned_again_and_alternatives_are_offered() -> None:
    plan = plan_for(
        LIBRARY,
        ["CONTENT_STRATEGY_AND_CALENDAR"],
        availability=ALL_RUNNABLE,
        done={"CUSTOMER_PROFILING", "ACCOUNT_SETUP_AND_HEALTH"},
    )

    assert plan.steps[0].status == "DONE"
    assert "ACCOUNT_SETUP_AND_HEALTH" in plan.order and plan.alternatives["ACCOUNT_SETUP_AND_HEALTH"] == [
        "PRESENCE_BUILDER",
        "PRESENCE_REPAIR",
    ]


def test_when_a_skill_is_unavailable_another_member_of_the_any_of_group_is_chosen() -> None:
    availability = {**ALL_RUNNABLE, "ACCOUNT_SETUP_AND_HEALTH": HELD_STATE}

    plan = plan_for(LIBRARY, ["CONTENT_STRATEGY_AND_CALENDAR"], availability=availability)

    assert plan.ok and "PRESENCE_BUILDER" in plan.order and "ACCOUNT_SETUP_AND_HEALTH" not in plan.order


def test_an_unavailable_required_skill_is_a_conflict_that_names_what_needs_it() -> None:
    plan = plan_for(LIBRARY, ["SEARCH_DISCOVERABILITY"], availability={**ALL_RUNNABLE, "WEBSITE_DEVELOPMENT": NOT_IMPLEMENTED})

    assert not plan.ok
    assert {
        "kind": UNAVAILABLE_PREREQUISITE,
        "skill": "WEBSITE_DEVELOPMENT",
        "neededBy": "SEARCH_DISCOVERABILITY",
        "status": NOT_IMPLEMENTED,
    } in plan.conflicts


def test_an_any_of_group_with_no_usable_member_is_a_conflict_not_a_guess() -> None:
    availability = {
        **ALL_RUNNABLE,
        **{skill: HELD_STATE for skill in ("ACCOUNT_SETUP_AND_HEALTH", "PRESENCE_BUILDER", "PRESENCE_REPAIR")},
    }

    plan = plan_for(LIBRARY, ["CONTENT_STRATEGY_AND_CALENDAR"], availability=availability)

    assert any(item["kind"] == ANY_OF_UNSATISFIABLE for item in plan.conflicts)


def test_a_skill_the_library_does_not_hold_is_reported_missing_not_invented() -> None:
    plan = plan_for(LIBRARY, ["TELEPORTATION"], availability=ALL_RUNNABLE)

    assert plan.missing == ["TELEPORTATION"] and plan.steps == []


def test_a_recommend_only_skill_is_planned_but_never_counted_as_startable() -> None:
    plan = plan_for(
        LIBRARY, ["MARKET_RESEARCH_AND_MATURITY"], availability={**ALL_RUNNABLE, "MARKET_RESEARCH_AND_MATURITY": RECOMMEND_ONLY}
    )

    assert plan.order == ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"] and plan.can_start_now() == ["CUSTOMER_PROFILING"]


def test_a_cycle_between_prerequisites_is_detected_and_explained() -> None:
    library = {"ONE": SkillInfo("one", needs=("TWO",)), "TWO": SkillInfo("two", needs=("ONE",))}

    plan = plan_for(library, ["ONE"], availability={"ONE": RUNNABLE_NOW, "TWO": RUNNABLE_NOW})

    assert any(item["kind"] == CYCLE for item in plan.conflicts)


def test_conflicting_prerequisites_across_two_goals_are_both_reported() -> None:
    plan = plan_for(
        LIBRARY,
        ["SEARCH_DISCOVERABILITY", "CONVERSION_OPTIMISATION"],
        availability={**ALL_RUNNABLE, "WEBSITE_DEVELOPMENT": HELD_STATE},
    )

    assert sum(1 for item in plan.conflicts if item["skill"] == "WEBSITE_DEVELOPMENT") == 2


def test_a_proposed_order_is_checked_against_the_catalogue() -> None:
    assert validate_sequence(LIBRARY, ["CONTENT_STRATEGY_AND_CALENDAR", "CUSTOMER_PROFILING"])
    bad = validate_sequence(LIBRARY, ["CUSTOMER_PROFILING", "FLYING"], availability=ALL_RUNNABLE)
    assert {"kind": UNKNOWN_SKILL, "skill": "FLYING"} in bad
    assert (
        validate_sequence(LIBRARY, ["CONTENT_STRATEGY_AND_CALENDAR"], done=set(LIBRARY) - {"CONTENT_STRATEGY_AND_CALENDAR"}) == []
    )


def test_a_changed_objective_drops_every_stale_step_and_keeps_what_is_done() -> None:
    first = plan_for(LIBRARY, ["CONTENT_STRATEGY_AND_CALENDAR"], availability=ALL_RUNNABLE)

    second, stale = replan(LIBRARY, first.order, ["WEBSITE_DEVELOPMENT"], availability=ALL_RUNNABLE, done={"CUSTOMER_PROFILING"})

    assert second.order == ["CUSTOMER_PROFILING", "WEBSITE_DEVELOPMENT"]
    assert "CAMPAIGN_THEME_ENGINE" in stale and "CUSTOMER_PROFILING" not in stale
    assert not set(stale) & set(second.order)


def test_a_skill_found_unavailable_during_the_work_is_replanned_around() -> None:
    first = plan_for(LIBRARY, ["CONTENT_STRATEGY_AND_CALENDAR"], availability=ALL_RUNNABLE)
    chosen = next(skill for skill in first.order if skill in ("ACCOUNT_SETUP_AND_HEALTH", "PRESENCE_BUILDER", "PRESENCE_REPAIR"))

    second, stale = replan(LIBRARY, first.order, ["CONTENT_STRATEGY_AND_CALENDAR"], availability=ALL_RUNNABLE, avoid={chosen})

    assert second.ok and chosen not in second.order and chosen in stale


def test_the_shortlist_is_bounded_reasoned_and_says_no_fit_rather_than_forcing_a_skill() -> None:
    found = shortlist(LIBRARY, "my website is old and needs to be rebuilt", limit=3)

    assert found["match"] == "KEYWORD_MATCH" and found["authoritative"] is False
    assert len(found["skills"]) <= 3 and "WEBSITE_DEVELOPMENT" in found["skills"]  # type: ignore[operator]
    assert found["reasons"]["WEBSITE_DEVELOPMENT"]  # type: ignore[index]
    empty = shortlist(LIBRARY, "zzzz qqqq", limit=3)
    assert empty["match"] == NO_KEYWORD_MATCH and empty["authoritative"] is False


@pytest.mark.parametrize("limit", [1, 3, 5])
def test_a_shortlist_is_far_smaller_than_the_library(limit: int) -> None:
    assert len(shortlist(LIBRARY, "plan a month of posts for my customers", limit=limit)["skills"]) <= limit  # type: ignore[arg-type]


def test_the_mechanism_is_the_catalogues_and_works_for_a_library_that_is_not_marketing() -> None:
    library = {
        "INTAKE": SkillInfo("collect the patient intake form"),
        "SCHEDULE": SkillInfo("book the appointment", needs=("INTAKE",)),
        "REMIND": SkillInfo("send the appointment reminder", needs=("SCHEDULE",), any_of=(("SMS", "EMAILING"),)),
        "SMS": SkillInfo("text message"),
        "EMAILING": SkillInfo("email message"),
    }
    availability = {name: RUNNABLE_NOW for name in library}

    assert plan_for(library, ["REMIND"], availability=availability).order == ["INTAKE", "SCHEDULE", "SMS", "REMIND"]
    assert plan_for(library, ["REMIND"], availability={**availability, "SMS": HELD_STATE}).order[-2:] == ["EMAILING", "REMIND"]


# Review corrections: readiness, conflicts, recommend-only dependencies and what a keyword aid may and may not claim.
def test_a_step_with_a_prerequisite_not_yet_done_cannot_start_now() -> None:
    plan = plan_for(LIBRARY, ["MARKET_RESEARCH_AND_MATURITY"], availability=ALL_RUNNABLE)

    assert plan.executable and plan.can_start_now() == ["CUSTOMER_PROFILING"]
    assert next(step for step in plan.steps if step.skill == "MARKET_RESEARCH_AND_MATURITY").waiting_on == ("CUSTOMER_PROFILING",)
    done = plan_for(LIBRARY, ["MARKET_RESEARCH_AND_MATURITY"], availability=ALL_RUNNABLE, done={"CUSTOMER_PROFILING"})
    assert done.can_start_now() == ["MARKET_RESEARCH_AND_MATURITY"]


def test_a_plan_with_an_unresolved_conflict_is_never_executable_and_starts_nothing() -> None:
    plan = plan_for(LIBRARY, ["SEARCH_DISCOVERABILITY"], availability={**ALL_RUNNABLE, "WEBSITE_DEVELOPMENT": NOT_IMPLEMENTED})

    assert plan.steps and not plan.executable and plan.can_start_now() == []


def test_a_missing_skill_makes_the_plan_not_executable() -> None:
    plan = plan_for(LIBRARY, ["TELEPORTATION", "CUSTOMER_PROFILING"], availability=ALL_RUNNABLE)

    assert not plan.executable and plan.can_start_now() == []


def test_a_dependent_of_a_recommend_only_step_is_flagged_when_runnable_is_required() -> None:
    availability = {**ALL_RUNNABLE, "MARKET_RESEARCH_AND_MATURITY": RECOMMEND_ONLY}
    order = ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE"]

    assert validate_sequence(LIBRARY, order, availability=availability) == []
    strict = validate_sequence(LIBRARY, order, availability=availability, require_runnable=True)
    assert {
        "kind": "DEPENDS_ON_RECOMMEND_ONLY",
        "skill": "CAMPAIGN_THEME_ENGINE",
        "needs": "MARKET_RESEARCH_AND_MATURITY",
    } in strict


def test_an_invalid_or_unavailable_step_does_not_satisfy_what_comes_after_it() -> None:
    availability = {**ALL_RUNNABLE, "CUSTOMER_PROFILING": HELD_STATE}

    violations = validate_sequence(LIBRARY, ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"], availability=availability)

    kinds = {item["kind"] for item in violations}
    assert UNAVAILABLE_PREREQUISITE in kinds and "NEEDS_FIRST" in kinds


def test_a_repeated_step_is_an_invalid_composition() -> None:
    assert {"kind": "DUPLICATE_STEP", "skill": "CUSTOMER_PROFILING"} in validate_sequence(
        LIBRARY, ["CUSTOMER_PROFILING", "CUSTOMER_PROFILING"]
    )


def test_an_any_of_member_already_placed_is_a_dependency_of_the_next_step() -> None:
    plan = plan_for(LIBRARY, ["PRESENCE_REPAIR", "CONTENT_STRATEGY_AND_CALENDAR"], availability=ALL_RUNNABLE)

    step = next(step for step in plan.steps if step.skill == "CONTENT_STRATEGY_AND_CALENDAR")
    assert {"ACCOUNT_SETUP_AND_HEALTH", "PRESENCE_REPAIR"} & set(step.waiting_on) and plan.executable


def test_the_compact_catalogue_carries_every_skill_with_status_and_its_size_is_measured() -> None:
    entries = compact_catalogue(LIBRARY, ALL_RUNNABLE)
    size = catalogue_size(entries)

    assert len(entries) == len(LIBRARY) and all({"skillId", "does", "status"} == set(entry) for entry in entries)
    assert size["skills"] == len(LIBRARY) and size["estimatedTokens"] == -(-size["characters"] // 4)
    assert catalogue_size(compact_catalogue(LIBRARY, ALL_RUNNABLE, line_characters=0))["characters"] < size["characters"]


def test_a_keyword_aid_misses_paraphrase_and_other_languages_and_never_claims_that_nothing_fits() -> None:
    hindi = shortlist(LIBRARY, "मेरी वेबसाइट पुरानी है", limit=5)

    assert hindi["authoritative"] is False and "WEBSITE_DEVELOPMENT" not in hindi["skills"]  # type: ignore[operator]


class _Step:
    def __init__(self, action: str, candidates: tuple[str, ...]) -> None:
        self.action, self.candidate_skills = action, candidates


def _check(availability: dict[str, str] | None = None, done: set[str] | None = None):  # type: ignore[no-untyped-def]
    from intelligence.skill_planning import skill_plan_check

    return skill_plan_check(LIBRARY, lambda: availability or ALL_RUNNABLE, lambda: done or set())


def test_the_model_s_plan_is_governed_by_the_planner_valid_invalid_and_conflicting() -> None:
    check = _check()

    assert check(_Step("PLAN", ("CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"))) == []
    assert check(_Step("PLAN", ("MARKET_RESEARCH_AND_MATURITY", "CUSTOMER_PROFILING"))) == ["SKILL_PLAN_INVALID"]
    assert check(_Step("PLAN", ("CUSTOMER_PROFILING", "TELEPORTATION"))) == ["SKILL_PLAN_INVALID"]
    assert check(_Step("WAIT", ("TELEPORTATION",))) == [] and check(_Step("PLAN", ())) == []


def test_a_plan_that_names_a_skill_the_professional_does_not_hold_is_refused() -> None:
    held = {"CUSTOMER_PROFILING": RUNNABLE_NOW}

    assert _check(held)(_Step("PLAN", ("CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"))) == ["SKILL_PLAN_INVALID"]


def test_a_plan_whose_goal_cannot_be_reached_is_a_conflict_the_model_is_told_about() -> None:
    availability = {**ALL_RUNNABLE, "WEBSITE_DEVELOPMENT": HELD_STATE}

    assert _check(availability, done={"CUSTOMER_PROFILING"})(_Step("PLAN", ("SEARCH_DISCOVERABILITY",))) != []


def test_the_refusal_of_a_plan_comes_with_the_exact_cause_in_closed_words() -> None:
    check = _check()

    assert check.detail(_Step("PLAN", ("MARKET_RESEARCH_AND_MATURITY", "CUSTOMER_PROFILING"))) == [
        "NEEDS_FIRST:MARKET_RESEARCH_AND_MATURITY:CUSTOMER_PROFILING"
    ]
    assert check.detail(_Step("PLAN", ("CUSTOMER_PROFILING", "TELEPORTATION"))) == ["UNKNOWN_SKILL:TELEPORTATION"]
    assert check.detail(_Step("WAIT", ("TELEPORTATION",))) == [] and check.detail(_Step("PLAN", ())) == []
    assert all(
        re.fullmatch(r"[A-Z][A-Z0-9_:]{1,63}", word)
        for word in check.detail(_Step("PLAN", ("CUSTOMER_PROFILING", "TELEPORTATION")))
    )
