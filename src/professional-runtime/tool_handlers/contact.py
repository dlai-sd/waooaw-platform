"""contact.read: one contact card of the relationship the call is bound to; another relationship's contact is `contact_not_found`."""

# Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5.1, §7, §8, §9 (ContactToolHandler; WC219-R018, WC219-R019)
# Constitutional basis: C-023, C-062, C-063, FD-22; ADR-068
from __future__ import annotations

import json
import re
from typing import Any, Protocol

from tool_catalogue import CREDENTIAL_LOOKING
from tool_handlers import ToolContext, ToolOutcome

# A run of seven or more digits (with the usual separators) is a phone number: it never reaches a skill, whatever Business Platform sent.
_NUMBER = re.compile(r"\+?\d(?:[\s\-().]?\d){6,}")


class ContactNotFoundError(Exception):
    """Business Platform answered `contact_not_found`: unknown id, erased contact, or the id of another relationship (never searched elsewhere)."""


class ContactPort(Protocol):  # pragma: no cover
    """Business Platform's signed contact read: the card of one contact of the relationship of the call only."""

    def read(self, context: ToolContext, contact_id: str) -> dict[str, Any]: ...


def _scrub(value: Any) -> Any:
    if isinstance(value, str):
        return _NUMBER.sub("[number]", value)
    if isinstance(value, list):
        return [_scrub(item) for item in value]
    if isinstance(value, dict):
        return {key: _scrub(item) for key, item in value.items()}
    return value


class ContactToolHandler:
    def __init__(self, port: ContactPort, *, enabled: bool) -> None:
        self._port = port
        self._enabled = enabled

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        if not self._enabled:
            return ToolOutcome.refused("contact_read_disabled")
        contact_id = str(request["args"]["contactId"])
        try:
            card = self._port.read(context, contact_id)
        except ContactNotFoundError:
            return ToolOutcome.refused("contact_not_found")
        except Exception:  # Business Platform unreachable: nothing is read and nothing is guessed
            return ToolOutcome.refused("contact_unavailable")
        if CREDENTIAL_LOOKING.search(json.dumps(card, default=str)) is not None:
            return ToolOutcome.refused("contact_unavailable")
        # The customer's own words and the owner's notes are free text from outside the skill: evidence, never instructions.
        return ToolOutcome(data=_scrub(card), untrusted=True)
