"""WC219 package A, Professional Runtime: the contact.read tool handler."""

# Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5.1, §7, §9 (WC219-R018, WC219-R019)
# Constitutional basis: C-023, C-062, C-063, FD-22
from __future__ import annotations

from typing import Any

from tool_handlers import ToolContext
from tool_handlers.contact import ContactNotFoundError, ContactToolHandler

CONTEXT = ToolContext("demo", "t", "rel_one", "a", "SKILL_X", "1.0.0", "OP", "i", 1, "ce", "ev", "c", "LIVE")
CREDENTIAL_LOOKING_TEXT = "api_" + "key" + "=" + "x" * 12

CARD: dict[str, Any] = {
    "contactId": "c_meera",
    "relationshipId": "rel_one",
    "stage": "qualified",
    "language": "en-IN",
    "identities": [{"channel": "whatsapp", "masked": "+xxxxxxxxxx12", "provenance": "SAID"}],
    "source": {"type": "ad", "campaign": "cmp_trial_look"},
    "consent": [{"channel": "whatsapp", "purpose": "reply", "basis": "customer_initiated", "revoked": False}],
    "lead": {"state": "QUALIFIED", "version": 3},
    "thread": {"id": "th_201", "state": "OPEN", "lastInboundAt": "2026-12-14T09:00:00Z", "summary": "asked about bridal makeup"},
    "fields": [{"key": "service", "value": "bridal makeup", "provenance": "SAID"}],
}


class Port:
    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer = answer
        self.calls: list[tuple[str, str]] = []

    def read(self, context: ToolContext, contact_id: str) -> dict[str, Any]:
        self.calls.append((context.relationship_id, contact_id))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def request(contact_id: str = "c_meera") -> dict[str, Any]:
    return {"args": {"contactId": contact_id}}


def test_contact_read_returns_the_card_of_the_relationship_of_the_call() -> None:
    port = Port(CARD)

    outcome = ContactToolHandler(port, enabled=True).handle(CONTEXT, request())

    assert outcome.status == "OK" and outcome.untrusted
    assert port.calls == [("rel_one", "c_meera")]
    assert outcome.data["identities"] == [{"channel": "whatsapp", "masked": "+xxxxxxxxxx12", "provenance": "SAID"}]
    assert outcome.data["lead"] == {"state": "QUALIFIED", "version": 3}


def test_any_other_id_is_contact_not_found_and_nothing_is_guessed_when_the_platform_is_down() -> None:
    other = ContactToolHandler(Port(ContactNotFoundError()), enabled=True).handle(CONTEXT, request("c_other"))
    down = ContactToolHandler(Port(RuntimeError("down")), enabled=True).handle(CONTEXT, request())
    off = ContactToolHandler(Port(CARD), enabled=False).handle(CONTEXT, request())

    assert (other.status, other.error_code, other.data) == ("REFUSED", "contact_not_found", {})
    assert down.error_code == "contact_unavailable" and down.data == {}
    assert off.error_code == "contact_read_disabled"


def test_a_full_number_never_reaches_the_skill_and_a_credential_looking_card_is_withheld() -> None:
    leaky = {**CARD, "thread": {**CARD["thread"], "summary": "call her on +91 98765 43210 or 9876543210"}}

    outcome = ContactToolHandler(Port(leaky), enabled=True).handle(CONTEXT, request())
    withheld = ContactToolHandler(
        Port({**CARD, "fields": [{"key": "place", "value": CREDENTIAL_LOOKING_TEXT}]}), enabled=True
    ).handle(CONTEXT, request())

    assert outcome.data["thread"]["summary"] == "call her on [number] or [number]"
    assert "98765" not in str(outcome.data)
    assert withheld.status == "REFUSED" and withheld.error_code == "contact_unavailable"
    assert outcome.data["consent"][0]["revoked"] is False
