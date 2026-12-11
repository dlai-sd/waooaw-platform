"""media.estimate and media.render: the gateway side of the media job. The estimate holds nothing; a render runs only with a reserved receipt."""

# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §4, §8 and §11 (MediaToolHandler; WC218-R010, R020, R022)
# Constitutional basis: C-051, C-058, C-061, C-088
from __future__ import annotations

from typing import Any, Protocol

from tool_handlers import ToolContext, ToolOutcome

RESERVED = "RESERVED"
# Clip, avatar and voice stay off in every environment until their registry rows are enabled (GE-R014).
FIRST_BUILD_KINDS = frozenset({"image"})


class MediaGatewayPort(Protocol):  # pragma: no cover
    """The signed route to AI Runtime's media job and to the offering reservation. It raises when it cannot answer."""

    def scanner_healthy(self, context: ToolContext) -> bool: ...

    def estimate(self, context: ToolContext, args: dict[str, Any]) -> dict[str, Any]: ...

    def reserve(self, context: ToolContext, args: dict[str, Any], estimate: dict[str, Any]) -> dict[str, Any]: ...

    def render(self, context: ToolContext, args: dict[str, Any], receipt: dict[str, Any]) -> dict[str, Any]: ...


def _outcome(answer: dict[str, Any], ok_state: str) -> ToolOutcome:
    state = answer.get("state")
    return ToolOutcome(
        status="OK" if state == ok_state else "REFUSED" if state == "REFUSED" else "FAILED",
        data=answer,
        cost_rupees=float(answer.get("costRupees", 0.0)) if state == "READY" else 0.0,
        error_code=answer.get("errorCode"),
    )


class MediaToolHandler:
    def __init__(self, port: MediaGatewayPort, *, enabled: bool) -> None:
        self._port = port
        self._enabled = enabled

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        if not self._enabled:
            return ToolOutcome.refused("not_enabled")
        args = request["args"]
        if args.get("kind") not in FIRST_BUILD_KINDS:
            return ToolOutcome.refused("vendor_not_enabled")
        try:
            if request["tool"] == "media.estimate":
                return _outcome(self._port.estimate(context, args), "ESTIMATED")
            return self._render(context, args)
        except Exception:  # AI Runtime or billing unreachable: nothing was spent, and nothing is guessed
            return ToolOutcome.refused("media_service_unavailable")

    def _render(self, context: ToolContext, args: dict[str, Any]) -> ToolOutcome:
        # The scanner's health is checked here, before the reservation, so an unavailable scanner costs nothing (GE-R016).
        if not self._port.scanner_healthy(context):
            return ToolOutcome.refused("safety_unavailable")
        estimate = self._port.estimate(context, args)
        if estimate.get("state") != "ESTIMATED":
            return _outcome(estimate, "ESTIMATED")
        receipt = self._port.reserve(context, args, estimate)
        if receipt.get("status") != RESERVED:
            return ToolOutcome(
                status="REFUSED",
                data={"decision": receipt.get("decision")},
                error_code=str(receipt.get("reason", "reservation_missing")).lower(),
            )
        return _outcome(self._port.render(context, args, receipt), "READY")
