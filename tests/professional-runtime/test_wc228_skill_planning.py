# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R022 to R027 (C1 to C6)
# Constitutional basis: C-059, C-101
"""Skill planning on the real DMA skill library (reused, not copied) and on a synthetic library, to show the mechanism is the catalogue's and not a profession's."""

from __future__ import annotations

from pathlib import Path

import pytest

from intelligence.skill_planning import (
    ANY_OF_UNSATISFIABLE,
    CYCLE,
    NO_FIT,
    UNAVAILABLE_PREREQUISITE,
    UNKNOWN_SKILL,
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

    assert found["fit"] == "FIT" and len(found["skills"]) <= 3 and "WEBSITE_DEVELOPMENT" in found["skills"]  # type: ignore[operator]
    assert found["reasons"]["WEBSITE_DEVELOPMENT"]  # type: ignore[index]
    assert shortlist(LIBRARY, "zzzz qqqq", limit=3)["fit"] == NO_FIT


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
