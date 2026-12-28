"""Observed change versus contribution: no change without comparable windows; an association is never called a cause."""

from intelligence.contribution import (
    CHANGE_NO_ACTION,
    FOLLOWED_ACTION,
    NEEDS_TWO_PERIODS,
    NOT_COMPARABLE,
    contribution,
    observed_change,
)


def row(ident: str, value: float, start: str, end: str, population: str = "all", unit: str = "count") -> dict[str, object]:
    return {
        "predictionId": ident,
        "metric": "enquiries",
        "value": value,
        "unit": unit,
        "population": population,
        "windowStart": start,
        "windowEnd": end,
    }


W1 = ("2026-11-01T00:00:00+00:00", "2026-11-08T00:00:00+00:00")
W2 = ("2026-11-08T00:00:00+00:00", "2026-11-15T00:00:00+00:00")


def test_a_change_is_reported_only_between_comparable_windows_and_names_its_evidence() -> None:
    change = observed_change([row("a", 10, *W1), row("b", 16, *W2)], "enquiries")
    assert change["state"] == "CHANGED" and change["difference"] == 6 and change["evidenceIds"] == ["a", "b"]
    assert observed_change([row("a", 10, *W1), row("b", 16, *W2, population="web")], "enquiries")["state"] == NOT_COMPARABLE
    assert observed_change([row("a", 10, *W1)], "enquiries")["state"] == NEEDS_TWO_PERIODS


def test_legacy_results_are_ignored_and_counted_never_compared() -> None:
    legacy = {"predictionId": "old", "metric": "enquiries", "value": 3}
    change = observed_change([legacy, row("a", 10, *W1)], "enquiries")
    assert change["state"] == NEEDS_TWO_PERIODS and change["legacyIgnored"] == 1


def test_a_change_without_a_preceding_action_is_not_a_contribution_and_an_association_is_not_causal() -> None:
    change = observed_change([row("a", 10, *W1), row("b", 16, *W2)], "enquiries")
    assert contribution(change, [])["claim"] == CHANGE_NO_ACTION
    after_window = {"id": "act2", "completedAt": "2026-11-10T00:00:00+00:00"}
    assert contribution(change, [after_window])["claim"] == CHANGE_NO_ACTION
    before_window = {"id": "act1", "completedAt": "2026-11-05T00:00:00+00:00"}
    made = contribution(change, [before_window, after_window])
    assert made["claim"] == FOLLOWED_ACTION and made["actionIds"] == ["act1"] and made["causal"] is False


def test_no_change_or_an_incomparable_one_has_no_contribution() -> None:
    same = observed_change([row("a", 10, *W1), row("b", 10, *W2)], "enquiries")
    assert contribution(same, [{"id": "x", "completedAt": "2026-11-01T00:00:00+00:00"}])["actionIds"] == []
    assert contribution({"state": NOT_COMPARABLE}, [])["claim"] == NOT_COMPARABLE


def test_the_runtime_reads_the_shared_served_ledger_contract() -> None:
    import json
    from pathlib import Path

    contract = json.loads(
        (Path(__file__).resolve().parents[2] / "tests/fixtures/wc229/ledger-served-reconciliation.json").read_text(
            encoding="utf-8"
        )
    )
    change = observed_change(contract["outcomes"], "weekly_enquiries")
    assert change["state"] == "CHANGED" and change["difference"] == 6
    assert {"population", "windowStart", "windowEnd"} <= set(contract["members"]) and "windowStart" in contract["optionalMembers"]
