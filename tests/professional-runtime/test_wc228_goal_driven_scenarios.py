# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R029 and the Founder's goal-driven direction (2026-12-26)
# Constitutional basis: C-059, C-101
"""Executable acceptance scenarios for the four-question cycle: what am I trying to achieve, where do I stand, what stands in the way, what do I do next.

Each scenario is a sequence of conversations over changing records (the goal the platform confirmed, the skills it reports available, the skills with a
verified outcome, the proposals waiting on the owner, the ledger's observed outcomes, the knowledge still missing). Each turn the reading is recomputed from
those records, nothing is remembered here, and the next move is asserted. These show that the reading drives the next move correctly across turns, a
change of circumstances and a blocked objective; they do not show that the live model acts on it, which is the integrated live obligation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from intelligence.goal_progress import (
    BLOCKED,
    IN_PROGRESS,
    NEEDS_DEFINITION,
    NEEDS_REVISION,
    NOT_STARTED,
    TARGET_MET,
    goal_focus,
)
from intelligence.skill_readiness import HELD_STATE, RUNNABLE_NOW, skill_catalogue_from

CONTRACTS = Path(__file__).resolve().parents[2] / "src/digital-marketing-agent/contracts"
LIBRARY = skill_catalogue_from(CONTRACTS)
RUNNABLE = {skill: RUNNABLE_NOW for skill in LIBRARY}


def goal(**extra: Any) -> dict[str, Any]:
    return {
        "id": "goal-1",
        "line": "More weekday bookings",
        "status": "CONFIRMED",
        "skill": "CONTENT_STRATEGY_AND_CALENDAR",
        **extra,
    }


DEFINED = {"baseline": "20 bookings a week", "target": "30 bookings a week", "measure": "weekly_bookings"}


def reading(goals: list[dict[str, Any]], **records: Any) -> dict[str, Any]:
    availability = records.pop("availability", RUNNABLE)
    return goal_focus(goals, LIBRARY, availability, **records)[0]


def test_conversation_by_conversation_the_next_move_follows_the_records_from_a_goal_with_no_target_to_the_target_met() -> None:
    # 1. the goal is confirmed but has no baseline, target or measure: ask for exactly the first missing thing, nothing else
    turn1 = reading([goal()])
    assert (turn1["state"], turn1["next"]) == (NEEDS_DEFINITION, {"kind": "ASK", "about": "baseline"})
    assert [b["kind"] for b in turn1["blockers"]] == ["MISSING_INFORMATION"] * 3

    # 2. the owner has answered: the goal is defined, so the professional moves to the first step the library allows
    turn2 = reading([goal(**DEFINED)])
    assert (turn2["state"], turn2["next"]) == (NOT_STARTED, {"kind": "PROPOSE_SKILL", "skill": "CUSTOMER_PROFILING"})

    # 3. profiling has a verified outcome: progress is recognised from the platform's record, and the next step follows
    turn3 = reading([goal(**DEFINED)], verified={"CUSTOMER_PROFILING"})
    assert turn3["state"] == IN_PROGRESS and turn3["verifiedSteps"] == ["CUSTOMER_PROFILING"]
    assert turn3["next"] == {"kind": "PROPOSE_SKILL", "skill": "MARKET_RESEARCH_AND_MATURITY"}

    # 4. the prerequisites are verified: the goal's own skill is next (the plan ends at it)
    done = {"CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE", "ACCOUNT_SETUP_AND_HEALTH"}
    turn4 = reading([goal(**DEFINED)], verified=done)
    assert turn4["next"] == {"kind": "PROPOSE_SKILL", "skill": "CONTENT_STRATEGY_AND_CALENDAR"}

    # 5. the platform has observed an outcome for the goal's own measure that reaches the target: review it with the owner, never announce it as done
    turn5 = reading([goal(**DEFINED)], verified=done, outcomes=[{"metric": "weekly_bookings", "actual": 31, "unit": "bookings"}])
    assert (turn5["state"], turn5["next"]) == (TARGET_MET, {"kind": "REVIEW_WITH_OWNER"})


def test_an_outcome_that_does_not_reach_the_target_or_measures_something_else_is_not_target_met() -> None:
    below = reading([goal(**DEFINED)], outcomes=[{"metric": "weekly_bookings", "actual": 24}])
    other = reading([goal(**DEFINED)], outcomes=[{"metric": "reviews", "actual": 99}])

    assert below["state"] != TARGET_MET and other["state"] != TARGET_MET


def test_a_falling_target_is_met_when_the_observed_value_is_at_or_below_it() -> None:
    falling = goal(baseline="40", target="25", measure="complaints")

    assert reading([falling], outcomes=[{"metric": "complaints", "actual": 22}])["state"] == TARGET_MET
    assert reading([falling], outcomes=[{"metric": "complaints", "actual": 30}])["state"] != TARGET_MET


def test_changing_business_circumstances_replace_the_goal_and_the_old_plan_does_not_linger() -> None:
    before = reading([goal(**DEFINED)])
    # the owner changes direction: the platform supersedes the goal with a new one for another skill
    after = reading(
        [
            {
                "id": "goal-2",
                "line": "A new website",
                "status": "CONFIRMED",
                "skill": "WEBSITE_DEVELOPMENT",
                **DEFINED,
                "measure": "enquiries",
            }
        ]
    )

    assert "CAMPAIGN_THEME_ENGINE" in before["plan"] and "CAMPAIGN_THEME_ENGINE" not in after["plan"]
    assert after["goalId"] == "goal-2" and after["plan"] == ["CUSTOMER_PROFILING", "WEBSITE_DEVELOPMENT"]


def test_a_blocked_objective_is_named_not_pushed_and_recovers_when_the_block_lifts() -> None:
    held = {**RUNNABLE, "WEBSITE_DEVELOPMENT": HELD_STATE}
    site = goal(skill="SEARCH_DISCOVERABILITY", **DEFINED)

    blocked = reading([site], availability=held)
    assert blocked["state"] in (BLOCKED, NEEDS_REVISION) and blocked["next"]["kind"] in (
        "REVISE_WITH_OWNER",
        "EXPLAIN_BLOCK_AND_OFFER_ALTERNATIVE",
    )
    assert any(item["kind"] == "UNAVAILABLE" for item in blocked["blockers"])
    assert "plan" not in blocked or blocked["next"]["kind"] != "PROPOSE_SKILL"

    recovered = reading([site], availability=RUNNABLE)
    assert recovered["state"] in (NOT_STARTED, IN_PROGRESS) and recovered["next"]["kind"] == "PROPOSE_SKILL"


def test_a_knowledge_gap_that_obstructs_the_skill_is_acquired_before_the_skill_is_advised() -> None:
    gaps = {"CUSTOMER_PROFILING": ["REGULATION", "CUSTOMER_BEHAVIOUR"]}

    blocked = reading([goal(**DEFINED)], gaps_by_skill=gaps)
    assert blocked["next"] == {"kind": "ACQUIRE_KNOWLEDGE", "about": "REGULATION"}
    assert {"kind": "KNOWLEDGE_GAP", "about": "CUSTOMER_BEHAVIOUR"} in blocked["blockers"]

    covered = reading([goal(**DEFINED)], gaps_by_skill={})
    assert covered["next"]["kind"] == "PROPOSE_SKILL"


def test_a_proposal_waiting_on_the_owner_is_waited_for_and_not_proposed_again() -> None:
    waiting = reading([goal(**DEFINED)], pending_skills={"CUSTOMER_PROFILING"})

    assert waiting["next"] == {"kind": "WAIT_FOR_APPROVAL", "skill": "CUSTOMER_PROFILING"}
    assert {"kind": "APPROVAL_PENDING", "skill": "CUSTOMER_PROFILING"} in waiting["blockers"]


def test_the_agent_leads_when_the_owner_says_nothing_new_because_the_reading_exists_without_any_owner_message() -> None:
    # the reading is computed from records, not from the owner's words, so a passive "ok" turn still has a next move to lead with
    assert reading([goal(**DEFINED)])["next"]["kind"] == "PROPOSE_SKILL"
    assert reading([goal()])["next"]["kind"] == "ASK"


def test_several_goals_are_read_the_one_needing_definition_first_and_bounded() -> None:
    goals = [goal(id="g-b", **DEFINED), goal(id="g-a"), *(goal(id=f"g-{n}", **DEFINED) for n in range(8))]

    focus = goal_focus(goals, LIBRARY, RUNNABLE)

    assert focus[0]["goalId"] == "g-a" and focus[0]["state"] == NEEDS_DEFINITION and len(focus) == 5


def test_a_goal_the_professionals_skills_cannot_serve_is_revised_with_the_owner_not_forced() -> None:
    result = reading([goal(skill="TELEPORTATION", **DEFINED)])

    assert (result["state"], result["next"]["kind"]) == (NEEDS_REVISION, "REVISE_WITH_OWNER")


def test_the_reading_derives_authority_from_nothing_and_changes_nothing() -> None:
    goals = [goal(**DEFINED)]
    snapshot = [dict(item) for item in goals]

    goal_focus(goals, LIBRARY, RUNNABLE, verified={"CUSTOMER_PROFILING"})

    assert goals == snapshot
