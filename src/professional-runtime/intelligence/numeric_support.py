# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R003 (A3: numerical support including legitimate calculations)
# Constitutional basis: C-059 (Implementation Traceability)
"""Numeric support for owner-facing text: every figure a draft states must be supported.

A figure is supported when it is (a) stated by the owner or held as a fact, history entry, goal, decision or lesson of this relationship;
(b) derived from ONE supported figure or TWO by a single recomputed step: a sum, a difference, a ratio, a percentage of, a percent, or a
multiple or fraction by a calendar factor (2, 3, 4, 7, 12, 30, 52); (c) one of several figures in the draft whose sum is a supported total
(a budget split into parts); or (d) structural: a small count, a time-box next to a time unit, a time of day, a year, a step or list number.
Anything else is unsupported. The tolerance is the rounding the draft shows, and never more than half a percent of the figure, so an
invented figure cannot be "derived" from a handful of stated ones by chance. The check is deterministic, owns no professional's vocabulary and
reads only the text it is given: the caller supplies the supporting text.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from itertools import combinations

_FIGURE = re.compile(
    r"(?<![\w./:-])(?P<number>\d[\d,]*(?:\.\d+)?)\+?(?P<unit>\s*(?:%|percent|per cent|lakh|lakhs|crore|crores|thousand|million|k)(?![a-z]))?",
    re.IGNORECASE,
)
_TIME_OF_DAY = re.compile(r"\b\d{1,2}[:.]\d{2}\s*(?:am|pm)?\b", re.IGNORECASE)
_TIME_UNIT = re.compile(
    r"^\s*[-\u2013]?\s*(?:day|days|week|weeks|month|months|hour|hours|minute|minutes|step|steps|option|options|phase|point|points|time|times)\b",
    re.IGNORECASE,
)
_TIME_BEFORE = re.compile(
    r"\b(?:week|day|month|step|option|phase|point|stage|item|number|no\.?|top|first|next|last)\s*$", re.IGNORECASE
)
_PERCENT_UNITS = {"%", "percent", "per cent"}
_SCALES = {"k": 1e3, "thousand": 1e3, "lakh": 1e5, "lakhs": 1e5, "million": 1e6, "crore": 1e7, "crores": 1e7}
CALENDAR_FACTORS = (2, 3, 4, 7, 12, 30, 52)
MAXIMUM_SUPPORT_FIGURES = 30
MAXIMUM_STRUCTURAL = 12
MAXIMUM_PART_FIGURES = 6
_RELATIVE_TOLERANCE = 0.005


def _value(number: str, unit: str | None) -> float:
    return float(number.replace(",", "")) * _SCALES.get((unit or "").strip().lower(), 1.0)


def _decimals(token: str) -> int:
    digits = re.sub(r"[^\d.]", "", token.split()[0] if token.split() else token)
    return len(digits.split(".")[1]) if "." in digits else 0


def figures(text: str) -> list[tuple[str, float, bool]]:
    """(raw token, value, is_percentage) for every figure in the text, with times of day removed first."""
    cleaned = _TIME_OF_DAY.sub(" ", text or "")
    found: list[tuple[str, float, bool]] = []
    for match in _FIGURE.finditer(cleaned):
        unit = (match.group("unit") or "").strip().lower()
        found.append((match.group(0).strip(), _value(match.group("number"), unit), unit in _PERCENT_UNITS))
    return found


def _structural(text: str, token: str, value: float, percent: bool) -> bool:
    if percent:
        return False
    digits = token.rstrip("+").replace(",", "")
    if len(digits.split(".")[0]) >= 6:
        return True  # a long digit run is an identifier, which the personal-data check owns
    if value.is_integer() and 1900 <= value <= 2100 and len(digits) == 4:
        return True
    if value.is_integer() and 0 <= value <= MAXIMUM_STRUCTURAL:
        return True
    index = text.find(token)
    if index < 0:
        return False
    after, before = text[index + len(token) :], text[:index]
    return bool(_TIME_UNIT.match(after) or _TIME_BEFORE.search(before)) and value.is_integer() and value <= 366


def _tolerance(value: float, token: str) -> float:
    return max(0.5 * 10 ** (-_decimals(token)), abs(value) * _RELATIVE_TOLERANCE)


def _calendar(a: float) -> list[float]:
    return [a * factor for factor in CALENDAR_FACTORS] + [a / factor for factor in CALENDAR_FACTORS]


def supported(value: float, base: Sequence[float | tuple[float, bool]], token: str = "", percent: bool = False) -> bool:
    """Whether `value` is one of `base`, or one recomputed step from it, comparing like with like: a percentage comes from percentages or from a
    ratio of two counts, a count from counts or from a percentage of a count. `base` items are numbers or (number, is_percentage) pairs."""
    pairs = [item if isinstance(item, tuple) else (float(item), False) for item in base][:MAXIMUM_SUPPORT_FIGURES]
    counts = sorted({v for v, p in pairs if not p})
    shares = sorted({v for v, p in pairs if p})
    tolerance = _tolerance(value, token or str(value))
    near = lambda candidate: abs(candidate - value) <= tolerance  # noqa: E731
    if percent:
        if any(near(p) for p in shares):
            return True
        if any(near(a + b) or near(abs(a - b)) for index, a in enumerate(shares) for b in shares[index:]):
            return True
        return any(near(a / b * 100.0) for a in counts for b in counts if b and a != b)
    if any(near(a) for a in counts):
        return True
    if any(near(c) for a in counts for c in _calendar(a)):
        return True
    if any(near(a + b) or near(abs(a - b)) or (b and near(a / b)) for index, a in enumerate(counts) for b in counts[index:]):
        return True
    if any(near(b / a) for a in counts for b in counts if a):
        return True
    return any(near(a * p / 100.0) for a in counts for p in shares)


def unsupported_figures(text: str, support: Sequence[str]) -> list[str]:
    """The figures of `text` that are neither supported by the supporting texts, derived from them, parts of a supported total, nor structural."""
    known: list[tuple[float, bool]] = []
    for item in support:
        known += [(value, percent) for _, value, percent in figures(str(item))]
    candidates: list[tuple[str, float, bool]] = []
    for token, value, percent in figures(text):
        if _structural(text, token, value, percent) or supported(value, known, token, percent):
            continue
        candidates.append((token, value, percent))
    # figures that are the parts of a supported total (a budget split, shares that make 100 percent) support one another
    parts: set[int] = set()
    if 2 <= len(candidates) <= MAXIMUM_PART_FIGURES:
        totals = [value for value, percent in known if not percent] if not all(p for _, _, p in candidates) else [100.0]
        for size in range(2, len(candidates) + 1):
            for chosen in combinations(range(len(candidates)), size):
                if len({candidates[i][2] for i in chosen}) != 1:
                    continue
                total = sum(candidates[i][1] for i in chosen)
                if any(abs(total - t) <= max(0.5, abs(t) * _RELATIVE_TOLERANCE) for t in totals):
                    parts.update(chosen)
    refused = [token for index, (token, _value_, _percent) in enumerate(candidates) if index not in parts]
    return list(dict.fromkeys(refused))


__all__ = ["figures", "supported", "unsupported_figures"]
