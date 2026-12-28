# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1, P4.2 (WC229-R017, WC229-R018)
# Constitutional basis: C-059
"""The daily collector over the platform's observation-result route: a value counts as recorded only on the platform's receipt, the same day is one event, a missing value is not
sent, and the wire message matches the shape the platform's intake accepts."""

from datetime import date
from typing import Any
from uuid import UUID

from observation.cadence import DailyCollector, Target
from observation.results_port import PlatformLedgerPort, evidence_id, event_id, result_message

RELATIONSHIP = "b1f0c9a2-0000-4000-8000-000000000001"
TENANT = UUID("a1f0c9a2-0000-4000-8000-000000000009")
TARGET = Target(RELATIONSHIP, "google.place_public", "calls", "calls", "all callers")
DAY = date(2026, 12, 20)


class Source:
    def read(self, target: Target, day: date) -> dict[str, Any]:
        return {"value": 12, "receipt": f"rcpt-{day}"}


def test_the_message_is_the_one_the_platform_intake_accepts_and_the_same_day_is_one_event() -> None:
    message = result_message(TARGET, DAY, 12.0, "rcpt-2026-12-20")
    assert message["windowStart"] == "2026-12-20T00:00:00+00:00" and message["windowEnd"] == "2026-12-21T00:00:00+00:00"
    assert set(message) == {
        "eventId",
        "sequence",
        "source",
        "metric",
        "value",
        "unit",
        "population",
        "windowStart",
        "windowEnd",
        "evidenceId",
    }
    assert message["eventId"] == event_id(TARGET, DAY) != event_id(TARGET, date(2026, 12, 21)) and "derivation" not in message
    assert (
        evidence_id("rcpt-2026-12-20") == "rcpt-2026-12-20" and evidence_id("x").startswith("rcpt-") and len(evidence_id("x")) > 8
    )


def test_a_value_is_recorded_only_on_the_platforms_receipt_and_a_refusal_or_outage_stays_pending() -> None:
    sent: list[dict[str, Any]] = []

    def good(tenant: UUID, relationship: UUID, message: dict[str, Any]) -> dict[str, Any]:
        sent.append(message)
        return {"receiptId": "res_1", "duplicate": False}

    assert (
        DailyCollector(Source(), PlatformLedgerPort(TENANT, good)).collect([TARGET], DAY).recorded == [("calls", DAY)]
        and len(sent) == 1
    )
    for bad in (lambda *a: None, lambda *a: {"receiptId": ""}, lambda *a: (_ for _ in ()).throw(RuntimeError("down"))):
        out = DailyCollector(Source(), PlatformLedgerPort(TENANT, bad)).collect([TARGET], DAY)
        assert out.recorded == [] and out.pending == [("calls", "RECORD_NOT_ACKNOWLEDGED")]


def test_a_missing_value_is_not_sent_and_with_no_history_reader_no_anomaly_is_flagged() -> None:
    class Missing:
        def read(self, target: Target, day: date) -> dict[str, Any]:
            return {"value": None, "receipt": "rcpt-2026-12-20"}

    sent: list[Any] = []
    out = DailyCollector(Missing(), PlatformLedgerPort(TENANT, lambda *a: sent.append(a) or {"receiptId": "x"})).collect(
        [TARGET], DAY
    )
    assert sent == [] and ("calls", "VALUE_MISSING") in out.skipped
    assert PlatformLedgerPort(TENANT, lambda *a: None).history(TARGET, 28) == []


def test_the_shared_fixture_equals_the_message_built_now_so_both_cores_read_the_same_record() -> None:
    import json
    from pathlib import Path

    fixture = json.loads(
        (Path(__file__).resolve().parents[2] / "tests/fixtures/wc229/observation-result-message.json").read_text(encoding="utf-8")
    )
    target = Target(
        **{
            "relationship_id": fixture["target"]["relationshipId"],
            **{k: v for k, v in fixture["target"].items() if k != "relationshipId"},
        }
    )
    assert result_message(target, date.fromisoformat(fixture["day"]), 12.0, "rcpt-2026-12-20") == fixture["message"]
