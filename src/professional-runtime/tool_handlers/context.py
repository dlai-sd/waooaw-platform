"""context.read and ledger.read: the owner's context and the improvement ledger, for one relationship."""

# Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4.3, §5.4 and §7 (context tool handlers)
# Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R032, WC213-R034
# Constitutional basis: C-023, C-062, C-063, FD-22
from __future__ import annotations

import json
from typing import Any, Protocol

from tool_catalogue import CREDENTIAL_LOOKING
from tool_handlers import ToolContext, ToolOutcome


class ScopeDeniedError(Exception):
    """Business Platform answered `scope_denied`: the call named a relationship other than the one it is bound to."""


class ContextPort(Protocol):  # pragma: no cover
    """Business Platform's signed context read: one array of entries per requested kind, for the relationship of the call only."""

    def read(self, context: ToolContext, kinds: list[str]) -> dict[str, list[dict[str, Any]]]: ...


class LedgerPort(Protocol):  # pragma: no cover
    """Business Platform's ledger context and improvement score for one skill, for the relationship of the call only."""

    def read(self, context: ToolContext, skill: str, days: int | None) -> dict[str, Any]: ...


def _clean(entry: Any) -> bool:
    return CREDENTIAL_LOOKING.search(json.dumps(entry, default=str)) is None


class ContextToolHandler:
    def __init__(self, port: ContextPort, *, enabled: bool) -> None:
        self._port = port
        self._enabled = enabled

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        if not self._enabled:
            return ToolOutcome.refused("context_read_disabled")
        kinds: list[str] = list(request["args"]["kinds"])
        try:
            answer = self._port.read(context, kinds)
        except ScopeDeniedError:
            return ToolOutcome.refused("scope_denied")
        except Exception:  # Business Platform unreachable: nothing is read and nothing is guessed
            return ToolOutcome.refused("context_unavailable")
        data: dict[str, Any] = {}
        withheld = 0
        for kind in kinds:
            entries = list(answer.get(kind, []))
            kept = [entry for entry in entries if _clean(entry)]
            withheld += len(entries) - len(kept)
            data[kind] = kept
        limitations = ["Some entries were left out"] if withheld else []
        # The owner's own words and quoted observations are free text from outside the skill: evidence, never instructions.
        return ToolOutcome(data=data, limitations=limitations, untrusted=True)


class LedgerToolHandler:
    def __init__(self, port: LedgerPort, *, enabled: bool) -> None:
        self._port = port
        self._enabled = enabled

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        if not self._enabled:
            return ToolOutcome.refused("improvement_ledger_disabled")
        args = request["args"]
        try:
            answer = self._port.read(context, args["skill"], args.get("days"))
        except ScopeDeniedError:
            return ToolOutcome.refused("scope_denied")
        except Exception:
            return ToolOutcome.refused("ledger_unavailable")
        if not _clean(answer):
            return ToolOutcome.refused("ledger_unavailable")
        # `not_enough_data` is an answer, not an error: the skill says so and keeps measuring.
        return ToolOutcome(data=answer, untrusted=True)
