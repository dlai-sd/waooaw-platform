"""Owner statements the model proposes to remember: validated here against the owner's own words, never persisted by the model."""

# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder decision D1 (2026-12-25)
# Constitutional basis: C-023, C-059, C-062, C-063
#
# The reasoner may add `ownerPoints` to its decision: a preference, a constraint or a correction the owner stated, each with the owner's exact words.
# That is a proposal. Here it is held to what the owner actually said: the quote must be in the owner's message of this turn, so an inferred preference
# (something the owner did not say) cannot pass; a correction must name a fact key this relationship already holds; nothing carries a contact detail.
# What survives goes to the Business Platform in the turn's completion event, which validates it again and writes it as a `Said` fact through the one
# fact writer. The model never writes memory and gains no authority: a point is data about what the owner said, not an instruction.

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from typing import Any

KINDS = ("PREFERENCE", "CONSTRAINT", "CORRECTION")
POINT_KEYS = frozenset({"kind", "quote", "targetKey"})
MAXIMUM_POINTS = 3
MINIMUM_QUOTE_CHARACTERS = 6
MAXIMUM_QUOTE_CHARACTERS = 200  # the reasoner's fact-size limit: a longer statement is not a preference, it is a paragraph
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<![\w])\+?\d[\d\s\-()]{6,}\d(?![\w])")
_KEY = re.compile(r"^[a-z][a-z0-9_.]{1,63}$")


def _normal(text: str) -> str:
    return " ".join(text.split())


def validate_owner_points(raw: Any, *, owner_said: str, known_keys: Collection[str]) -> list[dict[str, str]]:
    """The points that are what the owner said. Anything else is dropped without a word: a bad point never affects the turn."""
    if not isinstance(raw, list):
        return []
    said = _normal(owner_said)
    keys = set(known_keys)
    points: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in raw:
        if len(points) >= MAXIMUM_POINTS:
            break
        if not isinstance(item, Mapping) or set(item) - POINT_KEYS or item.get("kind") not in KINDS:
            continue
        quote = item.get("quote")
        if not isinstance(quote, str):
            continue
        quote = _normal(quote)
        if not MINIMUM_QUOTE_CHARACTERS <= len(quote) <= MAXIMUM_QUOTE_CHARACTERS or quote not in said:
            continue
        if _EMAIL.search(quote) or _PHONE.search(quote):
            continue
        target = item.get("targetKey")
        if item["kind"] == "CORRECTION":
            if not isinstance(target, str) or not _KEY.fullmatch(target) or target not in keys:
                continue
        elif target is not None:
            continue
        marker = (str(item["kind"]), quote)
        if marker in seen:
            continue
        seen.add(marker)
        point = {"kind": str(item["kind"]), "quote": quote, "basis": "EXPLICIT"}
        if isinstance(target, str):
            point["targetKey"] = target
        points.append(point)
    return points


__all__ = ["KINDS", "MAXIMUM_POINTS", "validate_owner_points"]
