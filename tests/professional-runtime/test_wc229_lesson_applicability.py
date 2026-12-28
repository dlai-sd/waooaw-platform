# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6 (WC229-R022: only relevant lessons change the next work)
# Constitutional basis: C-049, C-059
"""A lesson changes the next work only when it was learned under the active goal: its goal, revision, metric, and unit and population where it states them. Nothing is assumed
for a field the goal does not carry, and a lesson with no identity is never shown to apply once a goal is active."""

from datetime import datetime, timezone
from typing import Any

from intelligence.learning import applicable_to_goals, lesson_applies, lessons_from_ledger
from intelligence.wiring import ledger_from_snapshot

NOW = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
GOAL = {"id": "goal_a", "revision": 2, "measure": "weekly_enquiries", "unit": "enquiries", "population": "all customers"}


def lesson(**identity: Any) -> dict[str, Any]:
    return {
        "lessonId": "l1",
        "line": "A discount post brought no enquiries.",
        "skill": "S",
        "identity": {
            "goalRef": "goal_a",
            "goalRevision": 2,
            "metric": "weekly_enquiries",
            "unit": "enquiries",
            "population": "all customers",
            **identity,
        },
    }


def test_a_lesson_applies_only_under_the_same_goal_revision_metric_unit_and_population() -> None:
    assert lesson_applies(lesson(), GOAL)
    for change in (
        {"goalRef": "goal_b"},
        {"goalRevision": 3},
        {"metric": "bookings"},
        {"unit": "visits"},
        {"population": "walk-ins"},
    ):
        assert not lesson_applies(lesson(**change), GOAL), change


def test_nothing_is_assumed_for_what_the_goal_does_not_state_and_a_lesson_without_identity_never_applies_to_a_goal() -> None:
    assert not lesson_applies(
        lesson(), {k: v for k, v in GOAL.items() if k != "population"}
    )  # the lesson states a population the goal lacks
    assert not lesson_applies(lesson(), {k: v for k, v in GOAL.items() if k != "revision"})
    assert lesson_applies(
        lesson(population=None), {k: v for k, v in GOAL.items() if k != "population"}
    )  # the lesson states none: nothing to confirm
    assert not lesson_applies({"lessonId": "legacy", "line": "x", "skill": "S"}, GOAL)


def test_with_an_active_goal_only_matching_lessons_are_kept_and_the_rest_are_counted_and_with_no_goal_nothing_is_filtered() -> (
    None
):
    lessons = [lesson(), {**lesson(metric="bookings"), "lessonId": "l2"}, {"lessonId": "l3", "line": "x", "skill": "S"}]
    kept, withheld = applicable_to_goals(lessons, [GOAL])
    assert [item["lessonId"] for item in kept] == ["l1"] and withheld == 2
    all_kept, none_withheld = applicable_to_goals(lessons, [])
    assert len(all_kept) == 3 and none_withheld == 0


def test_the_identity_travels_from_the_served_snapshot_to_the_runtime_lesson_and_is_never_invented() -> None:
    snapshot = {
        "generatedAt": NOW.isoformat(), "maxAgeSeconds": 600,
        "ledger": {"generatedAt": NOW.isoformat(), "lessons": [
            {"lessonId": "l1", "line": "Discounts did not help.", "skill": "S", "evidenceRef": "ledger:r1", "derivation": "INDEPENDENT",
             "identity": {"goalRef": "goal_a", "goalRevision": 2, "metric": "weekly_enquiries", "unit": "enquiries", "population": "all customers"}},
            {"lessonId": "l2", "line": "Old lesson.", "skill": "S", "evidenceRef": "ledger:r2", "derivation": "INDEPENDENT"},
        ]},
    }  # fmt: skip
    answer = ledger_from_snapshot(snapshot, NOW)("rel-1", "S")
    served = lessons_from_ledger(answer, "rel-1", "S")
    assert served[0]["identity"]["goalRef"] == "goal_a" and "identity" not in served[1]
    kept, withheld = applicable_to_goals(served, [GOAL])
    assert [item["lessonId"] for item in kept] == ["l1"] and withheld == 1
