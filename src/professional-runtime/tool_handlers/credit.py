"""credit.estimate: the estimate and the ladder, run in Professional Runtime before any costed tool is reserved."""

# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §4.2, §4.3, §6 and §9 (CreditToolHandler, GM-R003, R004, R011, R012)
# Implements: adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md decisions 2, 3, 4 and 10
# Constitutional basis: C-051, C-088, C-089, C-091
from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from credit.ladder import DENY, NEEDS_OWNER_YES, check
from tool_handlers import ToolContext, ToolOutcome

# Plain words of the owner's two choices when the allowance is reached; the conversation layer composes the sentence.
ALLOWANCE_CHOICES = ["WAIT_FOR_NEXT_PERIOD", "BUY_TOP_UP"]
_PRICE_WORDS = ("rupee", "price", "rate", "paise", "amount", "ceiling", "allowance")


class EstimatePort(Protocol):  # pragma: no cover
    """Billing Engine's estimate route, called with this workload's own identity. It holds nothing."""

    def estimate(self, context: ToolContext, items: list[dict[str, Any]], ladder: dict[str, Any] | None) -> dict[str, Any]: ...


class CreditToolHandler:
    def __init__(
        self,
        port: EstimatePort,
        artifact_approved: Callable[[ToolContext, str], bool],
        *,
        estimate_enabled: bool,
        ladder_enabled: bool,
    ) -> None:
        self._port = port
        self._artifact_approved = artifact_approved
        self._estimate_enabled = estimate_enabled
        self._ladder_enabled = ladder_enabled

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        args = request["args"]
        if any(word in str(key).lower() for key in args for word in _PRICE_WORDS) or any(
            word in str(key).lower() for item in args.get("items", []) for key in item for word in _PRICE_WORDS
        ):
            # A skill names units and components, never a rupee amount (ADR-066 decision 3).
            return ToolOutcome.refused("price_supplied_by_skill")
        if not self._estimate_enabled:
            return ToolOutcome.refused("credit_estimate_disabled")
        ladder = args.get("ladder")
        if self._ladder_enabled:
            verdict = check(ladder, lambda artifact: self._artifact_approved(context, artifact))
            if verdict.decision == DENY:
                return ToolOutcome(
                    status="REFUSED",
                    data={"decision": DENY, "reason": verdict.reason},
                    error_code="ladder_not_satisfied",
                    limitations=["the cheaper rung has not been approved yet"],
                )
            if verdict.decision == NEEDS_OWNER_YES:
                return ToolOutcome(data={"decision": NEEDS_OWNER_YES, "reason": verdict.reason, "estimate": None})
        try:
            answer = self._port.estimate(context, args["items"], ladder)
        except Exception:  # WBE unreachable: no costed tool runs (ADR-066 decision 10)
            return ToolOutcome.refused("credit_service_unavailable")
        if answer["decision"] == DENY:
            return ToolOutcome(status="REFUSED", data=answer, error_code=str(answer["reason"]).lower())
        if answer["decision"] == NEEDS_OWNER_YES and answer["reason"] == "ALLOWANCE_REACHED":
            return ToolOutcome(data={**answer, "choices": ALLOWANCE_CHOICES, "charged": False})
        return ToolOutcome(data=answer)
