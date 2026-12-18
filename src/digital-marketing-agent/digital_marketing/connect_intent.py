"""Whether the owner's own words ask to connect their Google page: the agent then offers the connection card, and nothing is connected by words."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R067)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import re
import unicodedata
from typing import Any, Final

OFFER_GOOGLE: Final = "google"
MAXIMUM_CHARACTERS: Final = 4000

# Hindi and Marathi "join" and "connect", and "Google" in Devanagari. The text is normalised first, so the nukta is always its own letter.
_CONNECT = re.compile(
    r"(?<![a-z])(?:connect(?:ed|ing)?|link(?:ed|ing)?|attach|hook\s+up)(?![a-z])|जोड|कनेक्ट|लिंक",
    re.IGNORECASE,
)
_GOOGLE = re.compile(r"(?<![a-z])google(?![a-z])|गूगल|गुगल|गूगळ", re.IGNORECASE)
_NEGATION = re.compile(r"(?<![a-z])(?:don'?t|do\s+not|not|never|without|cannot|can'?t)(?![a-z])|नहीं|नही|नको|मत(?!\w)", re.IGNORECASE)


def asks_to_connect(text: Any) -> str | None:
    """`"google"` when the words ask to connect or link Google, in English, Hindi or Marathi; None otherwise. A message that also says no
    ("do not connect Google", "नहीं जोड़ना") is never an offer."""
    if not isinstance(text, str) or not text.strip():
        return None
    words = unicodedata.normalize("NFC", text[:MAXIMUM_CHARACTERS])
    if _NEGATION.search(words):
        return None
    return OFFER_GOOGLE if _CONNECT.search(words) and _GOOGLE.search(words) else None


__all__ = ["OFFER_GOOGLE", "asks_to_connect"]
