# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.4 (WC229-R020)
# Constitutional basis: C-059
"""WC229-R020 (P4.4): the experiment brief predeclares everything that decides the outcome and the verdict never lets a metric or window be switched afterwards."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from digital_marketing.experiment_verdict import ADOPT, INCONCLUSIVE, INVALID, STOP, verdict

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[1] / "contracts/proposal-payloads/EXPERIMENT_BRIEF.schema.json").read_text(encoding="utf-8")
)
START, END = "2026-12-01T00:00:00+00:00", "2026-12-15T00:00:00+00:00"
BEFORE = ("2026-11-17T00:00:00+00:00", "2026-12-01T00:00:00+00:00")
LATE = datetime(2026, 12, 20, tzinfo=timezone.utc)
BRIEF: dict[str, Any] = {
    "type": "EXPERIMENT_BRIEF", "hypothesis": "A weekly offer post brings more enquiries than no offer post.",
    "metric": {"name": "enquiries", "unit": "enquiries", "population": "all_enquiries", "kind": "INCREMENTAL"},
    "window": {"start": START, "end": END}, "adoptIfAtLeast": 3, "stopIfAtMost": -3, "minimumObservations": 10,
    "costCeiling": {"value": 500, "unit": "spend units"}, "evidence": ["fact_1"], "limitations": [],
}  # fmt: skip


def observed(value: float, window: tuple[str, str] = (START, END), **changes: Any) -> dict[str, Any]:
    return {
        "metric": "enquiries",
        "unit": "enquiries",
        "population": "all_enquiries",
        "windowStart": window[0],
        "windowEnd": window[1],
        "value": value,
        **changes,
    }


def test_the_schema_requires_every_predeclared_part_and_forbids_extras_and_a_non_incremental_metric() -> None:
    assert set(SCHEMA["required"]) >= {
        "hypothesis",
        "metric",
        "window",
        "adoptIfAtLeast",
        "stopIfAtMost",
        "minimumObservations",
        "costCeiling",
    }
    assert SCHEMA["additionalProperties"] is False and SCHEMA["properties"]["metric"]["properties"]["kind"] == {
        "const": "INCREMENTAL"
    }
    assert set(BRIEF) == set(SCHEMA["properties"])


def test_a_comparable_improvement_at_the_threshold_within_the_ceiling_is_adopted() -> None:
    assert verdict(BRIEF, observed(20, BEFORE), observed(23), 400, 30, LATE) == (ADOPT, [])


def test_a_change_at_the_stop_threshold_or_spend_over_the_ceiling_stops_even_before_the_window_closes() -> None:
    assert verdict(BRIEF, observed(20, BEFORE), observed(17), 100, 30, datetime(2026, 12, 8, tzinfo=timezone.utc)) == (
        STOP,
        ["STOP_RULE_MET"],
    )
    assert verdict(BRIEF, observed(20, BEFORE), observed(40), 501, 30, LATE) == (STOP, ["COST_CEILING_EXCEEDED"])


def test_too_few_observations_an_open_window_or_a_small_gain_is_inconclusive_never_adopted() -> None:
    assert verdict(BRIEF, observed(20, BEFORE), observed(23), 100, 4, LATE) == (INCONCLUSIVE, ["TOO_FEW_OBSERVATIONS"])
    assert verdict(BRIEF, observed(20, BEFORE), observed(23), 100, 30, datetime(2026, 12, 10, tzinfo=timezone.utc)) == (
        INCONCLUSIVE,
        ["WINDOW_NOT_CLOSED"],
    )
    assert verdict(BRIEF, observed(20, BEFORE), observed(21), 100, 30, LATE) == (INCONCLUSIVE, ["BELOW_ADOPTION_THRESHOLD"])
    assert verdict(BRIEF, observed(20, BEFORE), observed(None), 100, 30, LATE)[0] == INCONCLUSIVE  # type: ignore[arg-type]


def test_a_different_metric_unit_population_or_window_is_invalid_so_a_better_looking_metric_cannot_be_swapped_in() -> None:
    for change in ({"metric": "followers"}, {"unit": "visits"}, {"population": "web_only"}):
        assert verdict(BRIEF, observed(20, BEFORE), observed(40, **change), 100, 30, LATE)[0] == INVALID, change
    shifted = ("2026-12-03T00:00:00+00:00", "2026-12-17T00:00:00+00:00")
    assert verdict(BRIEF, observed(20, BEFORE), observed(40, shifted), 100, 30, LATE) == (
        INVALID,
        ["RESULT_WINDOW_NOT_PREDECLARED"],
    )
    short_baseline = ("2026-11-24T00:00:00+00:00", "2026-12-01T00:00:00+00:00")
    assert verdict(BRIEF, observed(20, short_baseline), observed(40), 100, 30, LATE) == (INVALID, ["BASELINE_LENGTH_DIFFERS"])
