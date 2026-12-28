# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1 (WC229-R017)
# Constitutional basis: C-059
"""The daily collector's source over the observation gateway: only the named metric, only as a plain number, evidence as the receipt, and no read that did not happen is recorded."""

from datetime import date
from typing import Any
from uuid import UUID

from observation.cadence import DailyCollector, Target
from observation.gateway_source import GatewaySourcePort
from observation.results_port import PlatformLedgerPort

TARGET = Target("b1f0c9a2-0000-4000-8000-000000000001", "google.place_public", "calls", "calls", "all callers")
DAY = date(2026, 12, 20)
TENANT = UUID("a1f0c9a2-0000-4000-8000-000000000009")


class Gateway:
    def __init__(self, result: dict[str, Any]) -> None:
        self.result, self.calls = result, []  # type: ignore[var-annotated]

    def call(self, tool_name: str, args: dict[str, Any], context: Any) -> dict[str, Any]:
        self.calls.append((tool_name, args))
        return self.result


def port(result: dict[str, Any]) -> tuple[GatewaySourcePort, Gateway]:
    gateway = Gateway(result)
    return GatewaySourcePort(gateway, lambda rid: object(), lambda target: {"placeId": "p1"}), gateway  # type: ignore[arg-type]


def test_the_metric_is_read_through_the_gateway_as_a_plain_number_with_its_evidence_as_the_receipt() -> None:
    source, gateway = port(
        {
            "status": "ok",
            "facts": [{"key": "calls", "value": 12, "evidence": "ev_calls_1234"}, {"key": "other", "value": 3, "evidence": "e2"}],
        }
    )
    assert source.read(TARGET, DAY) == {"value": 12.0, "receipt": "ev_calls_1234"}
    assert (
        gateway.calls[0][0] == "observe.read"
        and gateway.calls[0][1]["windowDays"] == 1
        and gateway.calls[0][1]["source"] == "google.place_public"
    )


def test_a_boolean_text_or_absent_metric_is_a_missing_value_never_a_number_or_zero() -> None:
    for facts in ([{"key": "calls", "value": True, "evidence": "e1"}], [{"key": "calls", "value": "12", "evidence": "e1"}], []):
        source, _ = port({"status": "ok", "facts": facts})
        assert source.read(TARGET, DAY)["value"] is None


def test_a_read_that_did_not_happen_keeps_the_day_pending_and_a_good_read_is_recorded_on_the_platforms_receipt() -> None:
    down, _ = port({"status": "source_unavailable", "facts": []})
    assert DailyCollector(down, PlatformLedgerPort(TENANT, lambda *a: {"receiptId": "r"})).collect([TARGET], DAY).pending == [
        ("calls", "SOURCE_DOWN")
    ]
    sent: list[Any] = []
    good, _ = port({"status": "ok", "facts": [{"key": "calls", "value": 12, "evidence": "ev_calls_1234"}]})
    out = DailyCollector(good, PlatformLedgerPort(TENANT, lambda t, r, m: sent.append(m) or {"receiptId": "res_1"})).collect(
        [TARGET], DAY
    )
    assert out.recorded == [("calls", DAY)] and sent[0]["evidenceId"] == "ev_calls_1234" and sent[0]["value"] == 12.0
