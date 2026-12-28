"""Shared building blocks of skills LDS, 15 and B: contact-detail screens, owner facts, the domain of a sender and the policy hold reading."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §5 (SH7-1 contact references only, SH7-9 counsel carrier)
# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §4 (SH4-3 consent and counsel carrier)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R114 to WC219-R154
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .skill_support_b import usable_data
from .skill_wave3_common import entries, evidence_of
from .skill_wave6f_common import owner_entries
from .skills import SkillInputDenied

EMAIL_ADDRESS = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
PHONE = re.compile(r"(?<![\w])\+?(?:\d[\s().-]?){9,}\d(?![\w])")
HANDLE = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{2,}")
DOMAIN = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+")
REMOVED = "(contact detail removed)"
RECIPIENT_KEYS = frozenset({"recipients", "recipientList", "emails", "emailAddresses", "contactIds", "contacts", "customers"})
TIME_OF_DAY = re.compile(r"\b\d{1,2}(?::\d{2})?\s*(?:am|pm)\b|\b(?:[01]?\d|2[0-3]):[0-5]\d\b", re.IGNORECASE)
TOKEN = re.compile(r"[a-z][a-z0-9_]{1,39}")


def contact_detail(text: str) -> bool:
    """An email address, a phone number or a handle: none of them is ever written into a proposal (pack J GJ-R010)."""
    return any(pattern.search(text) for pattern in (EMAIL_ADDRESS, PHONE, HANDLE))


def scrub_contact_detail(text: str) -> str:
    for pattern in (EMAIL_ADDRESS, PHONE, HANDLE):
        text = pattern.sub(REMOVED, text)
    return text


def refuse_recipient_data(payload: Mapping[str, Any], code: str) -> None:
    """A recipient list, name or address in an invocation is refused: these skills draft wording and never see who receives it."""
    for name, value in payload.items():
        if name == "toolResults":
            continue
        if name in RECIPIENT_KEYS or _holds_address(value):
            raise SkillInputDenied(code)


def _holds_address(value: Any) -> bool:
    if isinstance(value, str):
        return EMAIL_ADDRESS.search(value) is not None
    if isinstance(value, Mapping):
        return any(str(key) in RECIPIENT_KEYS or _holds_address(child) for key, child in value.items())
    if isinstance(value, (list, tuple)):
        return any(_holds_address(child) for child in value)
    return False


def owner_fact(context: Mapping[str, Any] | None, key: str) -> dict[str, Any] | None:
    """The first fact the owner said under a key, with its evidence; a fact without provenance and a date is not used."""
    for entry in owner_entries(context, "facts"):
        if entry.get("key") == key:
            evidence = evidence_of(entry)
            assert evidence is not None
            return {**entry, "evidence": evidence}
    return None


def domain_of(value: Any) -> str | None:
    """The sending domain only: the part after an address's `@`, never the local part, or a bare domain."""
    if not isinstance(value, str):
        return None
    candidate = value.strip().lower().rsplit("@", 1)[-1]
    return candidate if DOMAIN.fullmatch(candidate) else None


def system_hold(result: Any) -> bool:
    """The policy service could not answer at all: no text is kept, not even for the owner to read."""
    data = usable_data(result)
    return data is not None and (data.get("verdict") == "HOLD_SYSTEM" or data.get("systemHold") is True)


def token_of(value: Any) -> str | None:
    return value if isinstance(value, str) and TOKEN.fullmatch(value) else None


def open_question(known: set[str], code: str) -> str:
    """A fact the owner gave in a form nobody can use is asked again under its own code, never as a question about a held fact."""
    return f"{code}_again" if code.removeprefix("ask.") in known else code


def eligible_audiences(context: Mapping[str, Any] | None, purpose: str = "marketing") -> list[dict[str, Any]]:
    """What the platform counted as eligible for this purpose, per channel, each with the fact it came from (P1.2). Only a platform-observed `audience_eligibility` fact with a
    whole count counts: an owner's word is not a count, a malformed fact is no count, and zero is a count (an empty audience is reported empty, never padded)."""
    found: dict[str, dict[str, Any]] = {}
    for entry in entries(context, "facts"):
        value = entry.get("value")
        if (
            entry.get("key") == "audience_eligibility"
            and entry.get("provenance") == "OBSERVED"
            and isinstance(value, dict)
            and isinstance(value.get("channel"), str)
            and value.get("purpose") == purpose
            and isinstance(value.get("eligibleCount"), int)
            and not isinstance(value.get("eligibleCount"), bool)
            and value["eligibleCount"] >= 0
            and (evidence := evidence_of(entry)) is not None
        ):
            found.setdefault(value["channel"], {"channel": value["channel"], "count": value["eligibleCount"], "evidence": evidence})
    return list(found.values())


def eligible_audience(context: Mapping[str, Any] | None, channel: str, purpose: str = "marketing") -> dict[str, Any] | None:
    """The eligible count for one channel, or None when the platform did not count it."""
    return next((entry for entry in eligible_audiences(context, purpose) if entry["channel"] == channel), None)
