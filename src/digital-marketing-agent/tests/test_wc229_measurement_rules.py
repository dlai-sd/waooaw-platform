# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.2 (WC229-R018)
# Constitutional basis: C-059
"""WC229-R018 in the real aggregation code: counts of different windows are not added, and a share is not computed across them."""

from digital_marketing.skill_support_d import UNSOURCED, same_window, sourced_share, total_of


def entry(value: int, window: str, ident: str = "f") -> dict[str, object]:
    return {"value": value, "window": window, "id": ident, "observedAt": "2026-12-20T00:00:00Z", "date": "2026-12-20"}


def test_counts_of_the_same_window_are_added_and_a_share_is_computed() -> None:
    counts = {"google": {"enquiries": entry(30, "2026-W50", "a")}, UNSOURCED: {"enquiries": entry(10, "2026-W50", "b")}}
    assert total_of(counts, "enquiries") == 40
    share = sourced_share(counts)
    assert share is not None and share[0] == 75.0


def test_counts_of_different_windows_are_not_added_and_no_share_is_made_from_them() -> None:
    counts = {"google": {"enquiries": entry(30, "2026-W49", "a")}, UNSOURCED: {"enquiries": entry(10, "2026-W50", "b")}}
    assert total_of(counts, "enquiries") is None and sourced_share(counts) is None
    mixed = {"google": {"enquiries": entry(30, "2026-W50", "a")}, "walk_in": {"enquiries": entry(5, "", "c")}}
    assert total_of(mixed, "enquiries") is None


def test_records_that_name_no_window_at_all_keep_adding_as_before_and_a_single_source_is_unaffected() -> None:
    legacy = {"google": {"enquiries": entry(30, "", "a")}, "walk_in": {"enquiries": entry(5, "", "c")}}
    assert total_of(legacy, "enquiries") == 35 and same_window([entry(1, "")])
    assert total_of({"google": {"enquiries": entry(7, "2026-W50")}}, "enquiries") == 7
    assert total_of({}, "enquiries") is None
