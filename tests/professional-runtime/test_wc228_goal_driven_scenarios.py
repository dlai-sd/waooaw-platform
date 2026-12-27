# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R029 and the Founder's goal-driven direction (2026-12-26)
# Constitutional basis: C-059, C-101
"""Executable acceptance scenarios for the four-question cycle: what am I trying to achieve, where do I stand, what stands in the way, what do I do next.

Each scenario is a sequence of conversations over changing records (the goal the platform confirmed, the skills it reports available, the skills with a
verified outcome, the proposals waiting on the owner, the ledger's observed outcomes, the knowledge still missing). Each turn the reading is recomputed from
those records, nothing is remembered here, and the next move is asserted. These show that the reading drives the next move correctly across turns, a
change of circumstances and a blocked objective; they do not show that the live model acts on it, which is the integrated live obligation."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from intelligence.goal_progress import (
    BLOCKED,
    IN_PROGRESS,
    NEEDS_DEFINITION,
    NEEDS_REVISION,
    NOT_STARTED,
    QUALITATIVE_REVIEW,
    TARGET_MET,
    TARGET_NOT_MET_REASSESS,
    WORK_DONE_AWAITING_EVIDENCE,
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


def finished(done: set[str], goal_id: str = "goal-1") -> list[Any]:
    """Verified skills as the platform records them: the goal's own skill scoped to the goal, the prerequisites for the business."""
    own = "CONTENT_STRATEGY_AND_CALENDAR"
    return [{"skill": own, "goalRef": goal_id} if name == own else name for name in done]


def outcome(value: float, **extra: Any) -> dict[str, Any]:
    now = datetime.now(UTC).isoformat()
    return {
        "metric": "weekly_bookings",
        "value": value,
        "unit": "bookings",
        "skill": "CONTENT_STRATEGY_AND_CALENDAR",
        "computedAt": now,
        **extra,
    }


def reading(goals: list[dict[str, Any]], **records: Any) -> dict[str, Any]:
    availability = records.pop("availability", RUNNABLE)
    return goal_focus(goals, LIBRARY, availability, **records)[0]


def test_conversation_by_conversation_the_next_move_follows_the_records_from_a_goal_with_no_target_to_the_target_met() -> None:
    # 1. the goal is confirmed but has no baseline, target or measure: ask for exactly the first missing thing, nothing else
    turn1 = reading([goal()])
    assert (turn1["state"], turn1["next"]) == (NEEDS_DEFINITION, {"kind": "ASK", "about": "target"})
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
    turn5 = reading([goal(**DEFINED)], verified=done, outcomes=[outcome(31)])
    assert (turn5["state"], turn5["next"]) == (TARGET_MET, {"kind": "REVIEW_WITH_OWNER"})


def test_an_outcome_that_does_not_reach_the_target_or_measures_something_else_is_not_target_met() -> None:
    below = reading([goal(**DEFINED)], outcomes=[outcome(24)])
    other = reading([goal(**DEFINED)], outcomes=[outcome(99, metric="reviews")])

    assert below["state"] != TARGET_MET and other["state"] != TARGET_MET


def test_a_falling_target_is_met_when_the_observed_value_is_at_or_below_it() -> None:
    falling = goal(baseline="40", target="25", measure="complaints", unit="complaints")

    assert reading([falling], outcomes=[outcome(22, metric="complaints", unit="complaints")])["state"] == TARGET_MET
    assert reading([falling], outcomes=[outcome(30, metric="complaints", unit="complaints")])["state"] != TARGET_MET


def test_evidence_that_is_stale_in_another_unit_before_the_goal_or_for_another_goal_establishes_nothing() -> None:
    mine = goal(**DEFINED, unit="bookings", confirmedAt="2026-11-01T00:00:00Z", cadence="WEEKLY")
    bad = {
        "STALE": outcome(35, computedAt="2026-12-01T00:00:00Z"),
        "UNIT_MISMATCH": outcome(35, unit="euros"),
        "BEFORE_GOAL": outcome(35, computedAt="2026-10-01T00:00:00Z"),
        "OTHER_GOAL": outcome(35, goalRef="goal-9"),
        "UNBOUND": {**outcome(35), "skill": "SOMETHING_ELSE"},
        "UNDATED": {**outcome(35), "computedAt": None},
    }
    for why, row in bad.items():
        result = reading([mine], outcomes=[row])
        assert result["state"] != TARGET_MET and result["evidenceRejected"][0]["why"] == why, why
    assert reading([mine], outcomes=[outcome(35)])["state"] == TARGET_MET


def test_finished_work_is_not_a_met_target_and_an_unmet_target_is_reassessed_not_repeated() -> None:
    done = {
        "CUSTOMER_PROFILING",
        "MARKET_RESEARCH_AND_MATURITY",
        "CAMPAIGN_THEME_ENGINE",
        "ACCOUNT_SETUP_AND_HEALTH",
        "CONTENT_STRATEGY_AND_CALENDAR",
    }

    nothing_yet = reading([goal(**DEFINED)], verified=finished(done))
    short = reading([goal(**DEFINED)], verified=finished(done), outcomes=[outcome(22)])

    assert (nothing_yet["state"], nothing_yet["next"]["kind"]) == (WORK_DONE_AWAITING_EVIDENCE, "WAIT_FOR_EVIDENCE")
    assert (short["state"], short["next"]["kind"]) == (TARGET_NOT_MET_REASSESS, "REASSESS_WITH_OWNER")


def test_a_qualitative_or_ambiguous_objective_invents_no_measurement() -> None:
    qualitative = goal(target="customers describe us as the friendly option")
    ambiguous = goal(target="more", baseline="a few")

    q, a = (
        reading([qualitative]),
        reading(
            [
                ambiguous,
            ]
        ),
    )
    assert q["measurement"] == "QUALITATIVE" and q["state"] != NEEDS_DEFINITION and "evidence" not in q
    assert a["measurement"] == "INCOMPLETE" and a["next"] == {"kind": "ASK", "about": "target"}
    done = {
        "CUSTOMER_PROFILING",
        "MARKET_RESEARCH_AND_MATURITY",
        "CAMPAIGN_THEME_ENGINE",
        "ACCOUNT_SETUP_AND_HEALTH",
        "CONTENT_STRATEGY_AND_CALENDAR",
    }
    assert reading([qualitative], verified=finished(done))["state"] == QUALITATIVE_REVIEW


def test_a_skill_verified_for_another_goal_does_not_complete_this_one() -> None:
    done = {"CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE", "ACCOUNT_SETUP_AND_HEALTH"}
    elsewhere = [
        *done,
        {"skill": "CONTENT_STRATEGY_AND_CALENDAR", "goalRef": "goal-2"},
        {"skill": "CONTENT_STRATEGY_AND_CALENDAR"},
    ]

    result = reading([goal(**DEFINED)], verified=elsewhere)

    assert result["next"] == {"kind": "PROPOSE_SKILL", "skill": "CONTENT_STRATEGY_AND_CALENDAR"}


def test_the_latest_accepted_outcome_decides_and_an_earlier_success_does_not_survive_a_regression() -> None:
    older = outcome(35, computedAt="2026-12-20T00:00:00+00:00")
    newer = outcome(22, computedAt="2026-12-24T00:00:00+00:00")
    now = datetime(2026, 12, 26, tzinfo=UTC)
    mine = goal(**DEFINED, unit="bookings", cadence="MONTHLY")

    regressed = goal_focus([mine], LIBRARY, RUNNABLE, outcomes=[newer, older], now=now)[0]
    recovered = goal_focus(
        [mine], LIBRARY, RUNNABLE, outcomes=[older, outcome(36, computedAt="2026-12-25T00:00:00+00:00")], now=now
    )[0]

    assert regressed["state"] != TARGET_MET and recovered["state"] == TARGET_MET


def test_an_outcome_naming_no_goal_belongs_to_one_goal_only() -> None:
    first = goal(id="g1", **DEFINED, unit="bookings", confirmedAt="2026-11-01T00:00:00+00:00")
    second = goal(id="g2", **DEFINED, unit="bookings", confirmedAt="2026-12-01T00:00:00+00:00")
    twin = goal(id="g3", **DEFINED, unit="bookings", confirmedAt="2026-12-01T00:00:00+00:00")
    row = outcome(40)
    now = datetime(2026, 12, 26, tzinfo=UTC)
    row["computedAt"] = "2026-12-25T00:00:00+00:00"

    two = {item["goalId"]: item for item in goal_focus([first, second], LIBRARY, RUNNABLE, outcomes=[row], now=now)}
    tied = {item["goalId"]: item for item in goal_focus([second, twin], LIBRARY, RUNNABLE, outcomes=[row], now=now)}

    assert two["g2"]["state"] == TARGET_MET and two["g1"]["state"] != TARGET_MET
    assert all(item["state"] != TARGET_MET for item in tied.values())
    assert tied["g2"]["evidenceRejected"][0]["why"] == "AMBIGUOUS_GOAL"


def test_a_range_an_alternative_or_an_approximation_is_never_read_as_a_number() -> None:
    for target in ("3 or 4 bookings a week", "10-15 a week", "about 30", "between 20 and 30"):
        result = reading([goal(**{**DEFINED, "target": target})])
        assert (result["measurement"], result["next"]) == ("INCOMPLETE", {"kind": "ASK", "about": "target"}), target
    assert reading([goal(**{**DEFINED, "baseline": "somewhere between 15 and 20"})])["next"] == {
        "kind": "ASK",
        "about": "baseline",
    }


def test_gaps_and_approvals_count_only_against_the_goal_they_are_scoped_to() -> None:
    mine, other = goal(**DEFINED), goal(id="goal-2", **DEFINED)
    focus = {
        item["goalId"]: item
        for item in goal_focus(
            [mine, other],
            LIBRARY,
            RUNNABLE,
            gaps_by_goal={"goal-1": ["REGULATION"]},
            pending=[{"goalRef": "goal-2", "skill": "CUSTOMER_PROFILING"}],
        )
    }

    assert focus["goal-1"]["next"] == {"kind": "ACQUIRE_KNOWLEDGE", "about": "REGULATION"}
    assert {"kind": "APPROVAL_PENDING", "skill": "CUSTOMER_PROFILING"} not in focus["goal-1"].get("blockers", [])
    assert focus["goal-2"]["next"]["kind"] == "WAIT_FOR_APPROVAL" and not any(
        b["kind"] == "KNOWLEDGE_GAP" for b in focus["goal-2"].get("blockers", [])
    )


def test_the_reasoner_is_offered_options_with_reasons_not_one_forced_move() -> None:
    result = reading([goal(**DEFINED)], gaps_by_goal={"goal-1": ["REGULATION"]})

    assert [option["kind"] for option in result["options"]] == ["ACQUIRE_KNOWLEDGE", "PROPOSE_SKILL"]
    assert all(option["why"] for option in result["options"])


def test_a_waiting_goal_is_not_starved_by_an_always_busy_one() -> None:
    goals = [goal(id=f"g-{n}", **DEFINED) for n in range(7)]
    attended = {f"g-{n}": datetime(2026, 12, 20, tzinfo=UTC) for n in range(6)}

    focus = goal_focus(goals, LIBRARY, RUNNABLE, attended=attended)

    assert focus[0]["goalId"] == "g-6"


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
    gaps = {"goal-1": ["REGULATION", "CUSTOMER_BEHAVIOUR"]}

    blocked = reading([goal(**DEFINED)], gaps_by_goal=gaps)
    assert blocked["next"] == {"kind": "ACQUIRE_KNOWLEDGE", "about": "REGULATION"}
    assert {"kind": "KNOWLEDGE_GAP", "about": "CUSTOMER_BEHAVIOUR"} in blocked["blockers"]

    covered = reading([goal(**DEFINED)], gaps_by_goal={})
    assert covered["next"]["kind"] == "PROPOSE_SKILL"


def test_a_proposal_waiting_on_the_owner_is_waited_for_and_not_proposed_again() -> None:
    waiting = reading([goal(**DEFINED)], pending=[{"goalRef": "goal-1", "skill": "CUSTOMER_PROFILING"}])

    assert waiting["next"] == {"kind": "WAIT_FOR_APPROVAL", "skill": "CUSTOMER_PROFILING"}
    assert {"kind": "APPROVAL_PENDING", "skill": "CUSTOMER_PROFILING"} in waiting["blockers"]


def test_the_agent_leads_when_the_owner_says_nothing_new_because_the_reading_exists_without_any_owner_message() -> None:
    # the reading is computed from records, not from the owner's words, so a passive "ok" turn still has a next move to lead with
    assert reading([goal(**DEFINED)])["next"]["kind"] == "PROPOSE_SKILL"
    assert reading([goal()])["next"]["kind"] == "ASK"


def test_several_goals_are_read_the_one_needing_definition_first_and_bounded() -> None:
    goals = [goal(id="g-b", **DEFINED), goal(id="g-a"), *(goal(id=f"g-{n}", **DEFINED) for n in range(8))]

    focus = goal_focus(goals, LIBRARY, RUNNABLE)

    assert focus[0]["goalId"] == "g-a" and focus[0]["state"] == NEEDS_DEFINITION
    assert sum(1 for item in focus if not item.get("summary")) == 5 and len(focus) == 10


def test_a_goal_the_professionals_skills_cannot_serve_is_revised_with_the_owner_not_forced() -> None:
    result = reading([goal(skill="TELEPORTATION", **DEFINED)])

    assert (result["state"], result["next"]["kind"]) == (NEEDS_REVISION, "REVISE_WITH_OWNER")


def test_the_reading_derives_authority_from_nothing_and_changes_nothing() -> None:
    goals = [goal(**DEFINED)]
    snapshot = [dict(item) for item in goals]

    goal_focus(goals, LIBRARY, RUNNABLE, verified={"CUSTOMER_PROFILING"})

    assert goals == snapshot
