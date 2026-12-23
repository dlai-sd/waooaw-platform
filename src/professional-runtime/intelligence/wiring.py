"""The production readers of the employed loop: what was admitted, what the relationship remembers, what the ledger learned."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-21, SD-31
# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13
# Constitutional basis: C-059 (Implementation Traceability)
#
# Nothing here adds a route, a grant or a Business Platform call. The admitted pair is the one the Business Platform pinned in the mandate; context
# and ledger are read through the delivered `context.read` and `ledger.read` handlers under their own scope check and switch states, over the signed
# routes the runtime already holds. A reader that is off, refused or failing answers nothing, and the caller says it is not available: no entry is
# ever invented and nothing raises into the customer turn.

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from intelligence.continuity import ledger_answer_from, snapshot_from
from tool_handlers import ToolContext
from tool_handlers.context import ContextPort, ContextToolHandler, LedgerPort, LedgerToolHandler

EMPLOYED_OPERATION = "EMPLOYED_TURN"
ContextFor = Callable[[str], ToolContext]


def admitted_from_mandate(mandate: Any) -> dict[str, str]:
    """The (skill id, version) the mandate pins. Admission resolved it from Business Platform; nothing else is admitted."""
    skill, version = getattr(mandate, "skill_id", None), getattr(mandate, "skill_version", None)
    return {str(skill): str(version)} if skill and version else {}


class UnservedContextPort:
    """The context port when no signed context route is held: every read fails, so the handler answers `context_unavailable`."""

    def read(self, context: ToolContext, kinds: list[str]) -> dict[str, list[dict[str, Any]]]:
        raise RuntimeError("CONTEXT_ROUTE_NOT_HELD")


class LedgerClientPort:
    """LedgerPort over the signed ledger-context route the planner client already holds (`ledger_context(relationship id, skill)`)."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def read(self, context: ToolContext, skill: str, days: int | None) -> dict[str, Any]:
        answer = self._client.ledger_context(context.relationship_id, skill)
        return dict(answer) if isinstance(answer, Mapping) else {}


def context_reader(
    port: ContextPort, context_for: ContextFor, *, enabled: bool
) -> Callable[[str, Any], Mapping[str, Sequence[Mapping[str, Any]]]]:
    """`context_entries` of the loop over the delivered `context.read` handler. A kind that is not served is left out of the snapshot."""
    handler = ContextToolHandler(port, enabled=enabled)

    def read(relationship_id: str, now: Any) -> Mapping[str, Sequence[Mapping[str, Any]]]:
        try:
            context = context_for(relationship_id)
        except Exception:
            return {}
        return snapshot_from(lambda kinds: handler.handle(context, {"args": {"kinds": kinds}}))

    return read


def ledger_reader(port: LedgerPort, context_for: ContextFor, *, enabled: bool) -> Callable[[str, str], Mapping[str, Any]]:
    """`ledger_answer` of the loop over the delivered `ledger.read` handler: the answer, or an empty one when it refused."""
    handler = LedgerToolHandler(port, enabled=enabled)

    def read(relationship_id: str, skill: str) -> Mapping[str, Any]:
        try:
            context = context_for(relationship_id)
            return ledger_answer_from(handler.handle(context, {"args": {"skill": skill, "days": None}}))
        except Exception:
            return {}

    return read


__all__ = [
    "LedgerClientPort",
    "UnservedContextPort",
    "admitted_from_mandate",
    "context_reader",
    "ledger_reader",
]
