"""WC-229 P4.2 (WC229-R018): measured values compare only on equal unit, population and interval; corrections replace; missing is never zero; cumulative and
unique counts are never summed."""

from datetime import datetime, timedelta, timezone

import pytest

from intelligence.measurement import (
    INTERVAL_LENGTH_DIFFERS,
    INTERVALS_OVERLAP,
    KIND_DIFFERS,
    NOT_ADDITIVE,
    NOTHING_TO_COMBINE,
    POPULATION_DIFFERS,
    UNIT_DIFFERS,
    VALUE_MISSING,
    Measurement,
    combine,
    compare,
    current,
)

DAY0 = datetime(2026, 12, 1, tzinfo=timezone.utc)


def week(n: int, value: float | None, **extra: object) -> Measurement:
    start = DAY0 + timedelta(days=7 * n)
    return Measurement(
        **{
            "metric": "bookings",
            "unit": "COUNT",
            "population": "all",
            "start": start,
            "end": start + timedelta(days=7),
            "value": value,
            **extra,
        }
    )  # type: ignore[arg-type]


def test_two_measurements_compare_only_when_they_are_the_same_thing_over_equal_intervals() -> None:
    result = compare(week(0, 10), week(1, 15))
    assert result.comparable and result.difference == 5 and result.ratio == 1.5
    assert compare(week(0, 0), week(1, 4)).ratio is None  # no ratio against zero, and no pretence of one


@pytest.mark.parametrize(
    ("other", "reason"),
    [
        (week(1, 15, unit="INR"), UNIT_DIFFERS),
        (week(1, 15, population="walk_ins"), POPULATION_DIFFERS),
        (week(1, 15, kind="CUMULATIVE"), KIND_DIFFERS),
        (
            Measurement("bookings", "COUNT", "all", DAY0 + timedelta(days=7), DAY0 + timedelta(days=21), 15),
            INTERVAL_LENGTH_DIFFERS,
        ),
        (week(1, None), VALUE_MISSING),
    ],
)
def test_a_difference_in_unit_population_kind_interval_length_or_a_missing_value_is_not_comparable_and_says_why(
    other: Measurement, reason: str
) -> None:
    result = compare(week(0, 10), other)
    assert not result.comparable and reason in result.reasons and result.difference is None


def test_a_correction_replaces_the_value_it_corrects_and_a_retraction_is_missing_not_zero() -> None:
    corrected = current([week(0, 10, revision=0), week(1, 20), week(0, 12, revision=1)])
    assert [m.value for m in corrected] == [12, 20]
    retracted = current([week(0, 10), week(0, None, revision=1)])
    assert retracted[0].value is None
    assert combine([week(0, 10), week(0, 12, revision=1)]).value == 12  # not 22: a correction never adds


def test_a_total_over_disjoint_incremental_intervals_is_the_sum_and_a_gap_is_named_not_filled_with_zero() -> None:
    whole = combine([week(0, 10), week(1, 15), week(2, 5)])
    assert whole.value == 30 and whole.complete and whole.missing == () and whole.used == 3
    gapped = combine([week(0, 10), week(1, None), week(2, 5)])
    assert gapped.value == 15 and not gapped.complete and len(gapped.missing) == 1 and gapped.used == 2
    nothing = combine([week(0, None)])
    assert nothing.value is None and not nothing.complete


def test_cumulative_and_unique_counts_are_never_summed_and_overlapping_or_mixed_measurements_are_refused() -> None:
    assert NOT_ADDITIVE in combine([week(0, 10, kind="CUMULATIVE"), week(1, 15, kind="CUMULATIVE")]).reasons
    assert NOT_ADDITIVE in combine([week(0, 40, kind="UNIQUE"), week(1, 38, kind="UNIQUE")]).reasons
    overlap = combine(
        [week(0, 10), Measurement("bookings", "COUNT", "all", DAY0 + timedelta(days=3), DAY0 + timedelta(days=10), 4)]
    )
    assert INTERVALS_OVERLAP in overlap.reasons and overlap.value is None
    mixed = combine([week(0, 10), week(1, 15, unit="INR"), week(2, 5, population="walk_ins")])
    assert UNIT_DIFFERS in mixed.reasons and POPULATION_DIFFERS in mixed.reasons and mixed.value is None
    assert combine([]).reasons == (NOTHING_TO_COMBINE,)


def test_an_interval_that_ends_before_it_starts_or_a_nan_value_cannot_be_a_measurement() -> None:
    with pytest.raises(ValueError):
        Measurement("m", "u", "p", DAY0, DAY0, 1)
    with pytest.raises(ValueError):
        week(0, float("nan"))


def test_an_outcome_counts_for_a_goal_only_on_the_same_population_and_kind_of_count_when_both_say_them() -> None:
    from intelligence.goal_progress import accept_outcome

    now = datetime(2026, 12, 20, tzinfo=timezone.utc)
    goal = {
        "id": "g1",
        "measure": "bookings",
        "unit": "bookings",
        "skill": "S",
        "population": "all customers",
        "countKind": "incremental",
        "confirmedAt": "2026-12-01T00:00:00+00:00",
        "cadence": "WEEKLY",
    }
    outcome = {
        "goalRef": "g1",
        "metric": "bookings",
        "unit": "bookings",
        "value": 12,
        "computedAt": "2026-12-19T00:00:00+00:00",
        "population": "all customers",
        "countKind": "incremental",
    }
    assert accept_outcome(goal, outcome, now) == (True, "")
    assert accept_outcome(goal, {**outcome, "population": "walk-ins"}, now) == (False, "POPULATION_MISMATCH")
    assert accept_outcome(goal, {**outcome, "countKind": "cumulative"}, now) == (False, "COUNT_KIND_MISMATCH")
    stated_only_by_the_goal = {k: v for k, v in outcome.items() if k not in ("population", "countKind")}
    assert accept_outcome(goal, stated_only_by_the_goal, now) == (
        True,
        "",
    )  # an outcome that does not say leaves the check where it was
