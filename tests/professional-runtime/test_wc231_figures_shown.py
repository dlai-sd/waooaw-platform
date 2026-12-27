# Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R009 (figures shown to the owner are reported, failures never reach the turn)
# Constitutional basis: C-002, C-049, C-059, C-063
"""A figure counts as shown only when the turn verifiably cited a lesson the platform derived from a reconciliation; the report is bookkeeping and never fails the turn."""

from __future__ import annotations

from intelligence.figures_shown import ATTEMPTS, reconciliations_shown, report

LESSONS = [
    {"lessonId": "ls_a", "line": "Reels on weekdays", "skill": "S", "evidenceRef": "ledger:rc_1111111111111111"},
    {"lessonId": "ls_b", "line": "Another", "skill": "S", "evidenceRef": "ledger:rc_2222222222222222"},
    {"lessonId": "ls_c", "line": "No ledger source", "skill": "S", "evidenceRef": "ledger:ls_c"},
]


def test_only_verifiably_cited_lessons_with_a_reconciliation_source_count_as_shown() -> None:
    assert reconciliations_shown({"ls_a", "ls_c", "ls_unknown"}, LESSONS) == ["rc_1111111111111111"]
    assert reconciliations_shown(set(), LESSONS) == []
    assert reconciliations_shown({"ls_a", "ls_b"}, LESSONS + LESSONS) == ["rc_1111111111111111", "rc_2222222222222222"]


def test_a_report_sends_the_ids_once_and_sends_nothing_when_nothing_was_shown_or_nothing_is_wired() -> None:
    sent: list[tuple[str, list[str]]] = []
    assert report(lambda rid, ids: sent.append((rid, list(ids))), "rel_1", {"ls_a"}, LESSONS) == 1
    assert sent == [("rel_1", ["rc_1111111111111111"])]
    assert report(lambda rid, ids: sent.append((rid, list(ids))), "rel_1", {"ls_c"}, LESSONS) == 0
    assert report(None, "rel_1", {"ls_a"}, LESSONS) == 0
    assert len(sent) == 1


def test_a_failing_report_is_retried_then_counted_and_never_raised_into_the_turn() -> None:
    calls = {"n": 0}
    counted: list[str] = []

    def failing(_rid: str, _ids: object) -> None:
        calls["n"] += 1
        raise RuntimeError("platform unavailable")

    assert report(failing, "rel_1", {"ls_a"}, LESSONS, counted.append) == 0
    assert calls["n"] == ATTEMPTS and counted == ["figures_shown_report_failed"]

    flaky = {"n": 0}

    def recovers(_rid: str, _ids: object) -> None:
        flaky["n"] += 1
        if flaky["n"] < 2:
            raise RuntimeError("once")

    assert report(recovers, "rel_1", {"ls_a"}, LESSONS) == 1 and flaky["n"] == 2
