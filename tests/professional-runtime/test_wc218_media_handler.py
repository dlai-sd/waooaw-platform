"""WC218 pack E, Professional Runtime: the media.estimate and media.render handler."""

# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §4, §8 and §11 (GE-R004, R014, R016; WC218-R010, R020, R022)
# Constitutional basis: C-051, C-058, C-061, C-088
from __future__ import annotations

from typing import Any

from tool_handlers import ToolContext
from tool_handlers.media import MediaToolHandler

CONTEXT = ToolContext("demo", "t", "r", "a", "SKILL_X", "1.0.0", "OP", "i", 1, "ce", "ev", "c", "LIVE")
ARGS = {
    "rung": "preview",
    "kind": "image",
    "count": 2,
    "brief": {"artifactId": "x", "digest": "0" * 64},
    "rights": {"usesPersonLikeness": False},
}


class Port:
    def __init__(
        self, *, healthy: bool = True, receipt: dict[str, Any] | None = None, estimate: dict[str, Any] | None = None
    ) -> None:
        self.calls: list[str] = []
        self.healthy = healthy
        self.receipt = receipt if receipt is not None else {"status": "RESERVED", "reservationId": "res-1"}
        self.answer = estimate if estimate is not None else {"state": "ESTIMATED", "costRupees": 7.2}
        self.fail = False

    def scanner_healthy(self, context: ToolContext) -> bool:
        self.calls.append("health")
        return self.healthy

    def estimate(self, context: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
        self.calls.append("estimate")
        if self.fail:
            raise OSError("down")
        return self.answer

    def reserve(self, context: ToolContext, args: dict[str, Any], estimate: dict[str, Any]) -> dict[str, Any]:
        self.calls.append("reserve")
        return self.receipt

    def render(self, context: ToolContext, args: dict[str, Any], receipt: dict[str, Any]) -> dict[str, Any]:
        self.calls.append("render")
        return {"state": "READY", "jobId": "mj_1", "assets": [], "costRupees": 7.2}


def handle(port: Port, tool: str, args: dict[str, Any] | None = None, *, enabled: bool = True) -> Any:
    return MediaToolHandler(port, enabled=enabled).handle(CONTEXT, {"id": "r1", "tool": tool, "args": args or ARGS})


def test_wc218_r010_the_estimate_reserves_and_renders_nothing() -> None:
    port = Port()
    outcome = handle(port, "media.estimate")
    assert outcome.status == "OK" and outcome.data["state"] == "ESTIMATED" and outcome.cost_rupees == 0.0
    assert port.calls == ["estimate"]
    refused = handle(Port(estimate={"state": "REFUSED", "errorCode": "price_unknown"}), "media.estimate")
    assert (refused.status, refused.error_code) == ("REFUSED", "price_unknown")


def test_wc218_r010_a_render_runs_only_after_a_reserved_receipt_and_reports_its_cost() -> None:
    port = Port()
    outcome = handle(port, "media.render")
    assert outcome.status == "OK" and outcome.cost_rupees == 7.2 and port.calls == ["health", "estimate", "reserve", "render"]
    for receipt in (
        {"status": "EXPIRED"},
        {"status": "REFUSED", "reason": "ALLOWANCE_REACHED", "decision": "NEEDS_OWNER_YES"},
        {},
    ):
        port = Port(receipt=receipt)
        outcome = handle(port, "media.render")
        assert outcome.status == "REFUSED" and "render" not in port.calls
    assert (
        handle(Port(receipt={"status": "REFUSED", "reason": "ALLOWANCE_REACHED"}), "media.render").error_code
        == "allowance_reached"
    )
    assert handle(Port(receipt={}), "media.render").error_code == "reservation_missing"
    stopped = handle(Port(estimate={"state": "REFUSED", "errorCode": "brief_not_approved"}), "media.render")
    assert stopped.error_code == "brief_not_approved"


def test_wc218_r022_an_unavailable_scanner_is_refused_before_the_reservation() -> None:
    port = Port(healthy=False)
    outcome = handle(port, "media.render")
    assert outcome.error_code == "safety_unavailable" and port.calls == ["health"]


def test_wc218_r020_clip_avatar_and_voice_are_refused_here_too_and_a_switched_off_handler_does_nothing() -> None:
    for kind in ("clip", "avatar", "voice"):
        port = Port()
        assert handle(port, "media.render", {**ARGS, "kind": kind}).error_code == "vendor_not_enabled" and port.calls == []
    off = Port()
    assert handle(off, "media.render", enabled=False).error_code == "not_enabled" and off.calls == []


def test_wc218_r010_an_unreachable_service_spends_nothing_and_says_so() -> None:
    port = Port()
    port.fail = True
    outcome = handle(port, "media.estimate")
    assert outcome.error_code == "media_service_unavailable" and outcome.status == "REFUSED"
    assert handle(port, "media.render").error_code == "media_service_unavailable"
