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

KINDS = ("PREFERENCE", "CONSTRAINT", "CORRECTION", "FIGURE")
POINT_KEYS = frozenset({"kind", "quote", "targetKey"})
FIGURE_KEYS = frozenset({"kind", "quote", "figureKey", "value", "unit"})
FIGURE_UNITS = frozenset({"INR", "PERCENT", "COUNT"})
_NUMBER_TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?")
MAXIMUM_POINTS = 3
MINIMUM_QUOTE_CHARACTERS = 6
MAXIMUM_QUOTE_CHARACTERS = 200  # the reasoner's fact-size limit: a longer statement is not a preference, it is a paragraph
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<![\w])\+?\d[\d\s\-()]{6,}\d(?![\w])")
_KEY = re.compile(r"^[a-z][a-z0-9_.]{1,63}$")


def _normal(text: str) -> str:
    return " ".join(text.split())


def _quoted_numbers(quote: str) -> set[float]:
    numbers: set[float] = set()
    for token in _NUMBER_TOKEN.findall(quote):
        try:
            numbers.add(float(token.replace(",", "")))
        except ValueError:
            continue
    return numbers


def validate_figure(item: Mapping[str, Any], said: str, figures: Mapping[str, Collection[str]]) -> dict[str, Any] | None:
    """A business figure the owner stated, as a typed point, or None. The key must be one the professional declares, the unit one that key allows, and the
    number must be written in the owner's own words (so the model can state no figure the owner did not): nothing is inferred, converted or summed here."""
    quote = item.get("quote")
    key, value, unit = item.get("figureKey"), item.get("value"), item.get("unit")
    if set(item) - FIGURE_KEYS or not isinstance(quote, str) or not isinstance(key, str) or not isinstance(unit, str):
        return None
    quote = _normal(quote)
    full = f"figure.{key}"  # the owner point names the figure without the custody prefix; the platform adds it
    if full not in figures or unit not in figures[full] or unit not in FIGURE_UNITS:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value != value or value in (float("inf"),):
        return None
    if (
        not MINIMUM_QUOTE_CHARACTERS <= len(quote) <= MAXIMUM_QUOTE_CHARACTERS
        or quote not in said
        or _EMAIL.search(quote)
        or _PHONE.search(quote)
    ):
        return None
    if float(value) not in _quoted_numbers(quote):
        return None
    return {"kind": "FIGURE", "quote": quote, "basis": "EXPLICIT", "figureKey": key, "value": value, "unit": unit}


def validate_owner_points(
    raw: Any, *, owner_said: str, known_keys: Collection[str], figures: Mapping[str, Collection[str]] | None = None
) -> list[dict[str, Any]]:
    """The points that are what the owner said. Anything else is dropped without a word: a bad point never affects the turn."""
    if not isinstance(raw, list):
        return []
    said = _normal(owner_said)
    keys = set(known_keys)
    points: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for item in raw:
        if len(points) >= MAXIMUM_POINTS:
            break
        if isinstance(item, Mapping) and item.get("kind") == "FIGURE":
            figure = validate_figure(item, said, figures or {}) if figures else None
            marker = ("FIGURE", f"{item.get('figureKey')}|{item.get('quote')}")
            if figure is not None and marker not in seen:
                seen.add(marker)
                points.append(figure)
            continue
        if not isinstance(item, Mapping) or set(item) - POINT_KEYS or item.get("kind") not in KINDS[:3]:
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
