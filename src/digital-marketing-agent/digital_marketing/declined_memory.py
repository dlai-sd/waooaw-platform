"""A value the customer turned down is remembered for the conversation and is not proposed again from the same source."""

# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R007
# Constitutional basis: C-001, C-059, C-101
#
# Where it is kept: the piece state is a closed object (state, value, basis, evidenceRef, sourceKey, pending, asked) that the Business Platform stores
# and validates key by key, so no key can be added here. A tile that was turned down is empty, and an empty tile has no use for its `sourceKey`
# (a source line is only drawn for a tile that holds a value). The memory lives there as `DEC:<source>.<digest>,...` (at most five entries within
# the 64 characters the platform allows). It is lost when the customer states a new value for the tile, which is the "unless the customer says it
# again in their own words" rule; a value turned down earlier is not remembered once the tile has been filled and cleared again (needs a platform field).
# WC-223 (R004): checked again. `OutputDeclarationShape.PieceStateIsValid` refuses any key outside the seven, so a `declined` list cannot be sent
# until the Business Platform accepts it; this scheme stays.

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any

PREFIX = "DEC:"
MAXIMUM_ENTRIES = 5
ANY_SOURCE = "ANY"
# Values the customer put there themselves: turning one down says nothing about where it came from.
_CUSTOMER_SOURCES = frozenset({"STAT", "CONF", "MATC"})
_SCHEME = re.compile(r"^(?:https?://)?(?:www\.)?")


def normalise(value: str) -> str:
    """The words of a value, lower-cased, with the scheme, `www.`, a leading `@` and the punctuation left out, so one address is one key."""
    text = _SCHEME.sub("", unicodedata.normalize("NFC", value).casefold().strip()).lstrip("@")
    return " ".join(re.findall(r"[a-z0-9\u0900-\u097f]+", text))


def value_key(value: str) -> str:
    return hashlib.sha256(normalise(value).encode("utf-8")).hexdigest()[:6]


def source_code(source: str | None) -> str:
    """Four letters of the source (REGISTRATION, OBSERVED, INFERRED, CAND...); a customer's own words are not a source and count as any."""
    code = re.sub(r"[^A-Z0-9]", "", (source or "").upper())[:4]
    return ANY_SOURCE if not code or code in _CUSTOMER_SOURCES else code


def entries(state: Mapping[str, Any]) -> list[str]:
    """What an empty tile remembers; a tile that holds a value remembers nothing."""
    key = state.get("sourceKey")
    if state.get("value") or not isinstance(key, str) or not key.startswith(PREFIX):
        return []
    return [entry for entry in key[len(PREFIX) :].split(",") if entry]


def is_declined(state: Mapping[str, Any], source: str | None, value: str | None) -> bool:
    """True when this value, from this source (or from any source), was turned down for this tile."""
    held = entries(state)
    if not held or not value or not value.strip():
        return False
    digest = value_key(value)
    return f"{source_code(source)}.{digest}" in held or f"{ANY_SOURCE}.{digest}" in held


def remember(state: dict[str, Any], declined: Sequence[tuple[str | None, str]]) -> None:
    """Add what was turned down to an empty tile, keeping the newest five. Call after the tile has been emptied."""
    kept = entries(state)
    for source, value in declined:
        if not value or not value.strip():
            continue
        entry = f"{source_code(source)}.{value_key(value)}"
        kept = [*[other for other in kept if other != entry], entry]
    if kept:
        state["sourceKey"] = PREFIX + ",".join(kept[-MAXIMUM_ENTRIES:])
