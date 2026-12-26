# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R003 (A3: numerical support: units, inputs, relevance and legitimate targets and budgets)
# Constitutional basis: C-059 (Implementation Traceability)
"""Numeric support for owner-facing text: every figure a draft states must be supported, in the sense the figure is used.

A figure has a *dimension*: a currency amount, a percentage, a rating, or a count of something (with the words that name it). It is supported when
the same kind of quantity is held by this relationship's records (stated by the owner, or a fact, goal, decision, lesson or earlier message), or is
derived from such quantities by ONE recomputed step that keeps the units meaningful: a sum or difference of two like quantities, a calendar multiple
or fraction of one (per week, per year), a percentage of a count or an amount, a share (one count or amount as a percent of another), or parts that
add up to a stated total. A figure that merely equals some other kind of stated number (4.3 reviews against a 4.3 rating) is NOT supported.

How a figure is used decides what else is allowed. Which clauses are *targets* (what the professional proposes to aim for) and which are *budgets*
(what the professional proposes to spend) comes from the professional's own declaration (`figureContexts`), because those words differ by language and
profession; this module owns none. A budget up to the largest stated amount is a proposal, and one above it is a conflict; with no stated amount a
proposed budget is allowed. A target is allowed when it is anchored to a stated quantity of the same kind within an order of magnitude. A forecast of
results is neither: "expect 47 percent more" must be derived, whatever hedge surrounds it. Structural numbers (a small count, a time-box next to a
time unit, a time of day, a year, a step number) are exempt.

The tolerance is the rounding the draft shows and never more than half a percent of the figure. The check is deterministic and reads only the text it is given.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import combinations

CURRENCY, PERCENT, RATING, COUNT, PLAIN = "CURRENCY", "PERCENT", "RATING", "COUNT", "PLAIN"
FACT, TARGET, BUDGET = "FACT", "TARGET", "BUDGET"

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
_CURRENCY_BEFORE = re.compile(r"(?:\u20b9|rs\.?|inr)\s*$", re.IGNORECASE)
_CURRENCY_AFTER = re.compile(r"^\s*(?:rupees?|rs\b|inr\b|\u20b9)", re.IGNORECASE)
_RATING_AFTER = re.compile(r"^\s*[-\u2010-\u2013]?\s*(?:stars?\b|star rating|ratings?\b|out of\b)", re.IGNORECASE)
# a rating word then only filler words up to the figure ("rating is stuck at 4.1"), never another noun ("rating across 112 reviews")
_RATING_BEFORE = re.compile(
    r"(?:rating|rated|score)\b(?:\s+(?:of|is|was|at|to|from|stuck|around|about|near|over|under|above|below|up|down|just|only|now|currently|today|still|already|improved|rose|risen|climbed|dropped|fell|reached|increased|went|moved|grew|slipped|jumped|raised|changed|became|hit|touched|crossed|organically|slowly|steadily))*\s*[:=]?\s*$",
    re.IGNORECASE,
)
_RATING_NEAR = re.compile(r"(?:rating|rated|score)\b(?:\s+[^\W\d_]+){0,3}\s*[:=]?\s*$", re.IGNORECASE)
_HYPHEN_STAR = re.compile(r"^[-\u2010-\u2013]\s*stars?\b", re.IGNORECASE)
_MONEY_BEFORE = re.compile(
    r"\b(?:budget|spend|spending|cost|costs|price|prices|fee|fees|pay|paid|charge|rupees?|revenue|sales|salary|income|invest(?:ment)?)\b[^.\d]{0,30}$",
    re.IGNORECASE,
)
MINIMUM_MONEY_FIGURE = 100
_RANGE_BEFORE = re.compile(r"\d[\d.,]*\s*(?:to|and|-|\u2013)\s*$", re.IGNORECASE)
_WORD = re.compile(r"[^\W\d_]{4,}")
_NEUTRAL_WORDS = frozenset(
    {"this", "that", "from", "with", "month", "week", "year", "today", "last", "next", "every", "each", "more", "than"}
    | {"your", "their", "about", "over", "some", "only", "those", "these", "them", "they", "have", "been", "were", "which"}
    | {"would", "could", "should", "also", "just", "still", "even", "well"}
)
_SCALES = {"k": 1e3, "thousand": 1e3, "lakh": 1e5, "lakhs": 1e5, "million": 1e6, "crore": 1e7, "crores": 1e7}
CALENDAR_FACTORS = (2, 3, 4, 7, 12, 30, 52)
MAXIMUM_SUPPORT_FIGURES = 40
MAXIMUM_STRUCTURAL = 12
MAXIMUM_PART_FIGURES = 6
ANCHOR_RATIO = 10.0
_RELATIVE_TOLERANCE = 0.005


@dataclass(frozen=True)
class Figure:
    token: str
    value: float
    dimension: str
    nouns: frozenset[str]
    decimals: int


def _nouns(after: str) -> frozenset[str]:
    """The words that name what is counted: the first few words after the figure, up to the next punctuation mark or figure."""
    phrase = re.split(r"[,.;:!?()\u0964\d]", after, maxsplit=1)[0]
    words = [w.lower().rstrip("s") for w in _WORD.findall(phrase[:48])[:3]]
    return frozenset(w for w in words if w not in _NEUTRAL_WORDS and w + "s" not in _NEUTRAL_WORDS)


def _counts_something(after: str, decimals: int) -> bool:
    """A whole number that is followed at once by the thing it counts ("112 reviews") is a count, even when a rating word stands before it ("4.1 rating from
    112 reviews"): the preposition there introduces the population the rating rests on, not a second rating. A decimal, or a number followed by a rating
    word, a star word or a connective, is read as before."""
    if decimals:
        return False
    word = re.match(r"\s+([^\W\d_]+)", after)
    if word is None:
        return False
    return len(word.group(1)) >= 4 and word.group(1).lower() not in _NOT_A_COUNTED_THING


_NOT_A_COUNTED_THING = frozenset(
    {"stars", "star", "rating", "ratings", "rated", "score", "scores", "points", "percent", "with", "when", "then", "that"}
)


def figures(text: str) -> list[Figure]:
    """Every figure of the text with its dimension and the words that name it; times of day are removed first."""
    cleaned = _TIME_OF_DAY.sub(" ", text or "")
    found: list[Figure] = []
    for match in _FIGURE.finditer(cleaned):
        number, unit = match.group("number"), (match.group("unit") or "").strip().lower()
        before, after = cleaned[: match.start()], cleaned[match.end() :]
        value = float(number.replace(",", "")) * _SCALES.get(unit, 1.0)
        decimals = len(number.split(".")[1]) if "." in number else 0
        nouns: frozenset[str] = frozenset()
        if unit in {"%", "percent", "per cent"}:
            dimension = PERCENT
        elif _CURRENCY_BEFORE.search(before[-8:]) or _CURRENCY_AFTER.match(after) or unit in {"lakh", "lakhs", "crore", "crores"}:
            dimension = CURRENCY
        elif _HYPHEN_STAR.match(after) and value.is_integer() and value <= 5:
            dimension = PLAIN  # "a 5-star review": the scale of a review, not a rating the professional claims
        elif _RATING_AFTER.match(after) or (_RATING_BEFORE.search(before[-48:]) and not _counts_something(after, decimals)):
            dimension = RATING
        elif _RATING_NEAR.search(before[-48:]) and (decimals > 0 or not _nouns(after)):
            dimension = RATING  # "rating sits at 4.1": a decimal near a rating word, or a bare figure there, is that rating
        elif _RANGE_BEFORE.search(before[-16:]) and found:
            previous = found[-1]
            dimension, nouns = previous.dimension, previous.nouns
        else:
            nouns = _nouns(after)
            dimension = COUNT if nouns else PLAIN
            # a bare figure of money size right after a money word ("budget fell to 10000") is an amount whether or not the rupee sign is written
            if dimension == PLAIN and value >= MINIMUM_MONEY_FIGURE and _MONEY_BEFORE.search(before[-48:]):
                dimension = CURRENCY
        found.append(Figure(match.group(0).strip(), value, dimension, nouns, decimals))
    return found


def _structural(text: str, figure: Figure) -> bool:
    digits = figure.token.rstrip("+").replace(",", "")
    if figure.dimension == PERCENT:
        return False
    if len(digits.split(".")[0]) >= 6:
        return True  # a long digit run is an identifier, which the personal-data check owns
    if figure.value.is_integer() and 1900 <= figure.value <= 2100 and len(digits) == 4 and "," not in figure.token:
        return True
    if figure.dimension in (CURRENCY, RATING):
        return False
    if figure.value.is_integer() and 0 <= figure.value <= MAXIMUM_STRUCTURAL:
        return True
    index = text.find(figure.token)
    if index < 0:
        return False
    after, before = text[index + len(figure.token) :], text[:index]
    return bool(_TIME_UNIT.match(after) or _TIME_BEFORE.search(before)) and figure.value.is_integer() and figure.value <= 366


def compatible(a: Figure, b: Figure) -> bool:
    """Whether two figures measure the same kind of thing: the same dimension and, for counts, a shared noun (or none stated)."""
    if a.dimension != b.dimension and {a.dimension, b.dimension} != {COUNT, PLAIN}:
        return False
    if a.dimension == COUNT and b.dimension == COUNT:
        return not a.nouns or not b.nouns or bool(a.nouns & b.nouns)
    return True


def _near(figure: Figure, candidate: float) -> bool:
    tolerance = max(0.5 * 10 ** (-figure.decimals), abs(figure.value) * _RELATIVE_TOLERANCE)
    return abs(candidate - figure.value) <= tolerance


def derived(figure: Figure, base: Sequence[Figure]) -> bool:
    """Whether the figure is held, or one recomputed step from held figures, with the units kept meaningful."""
    like = [b for b in base if compatible(figure, b)]
    if any(_near(figure, b.value) for b in like):
        return True
    if figure.dimension == PERCENT:
        pairs = [(a, b) for a in like for b in like]
        if any(_near(figure, a.value + b.value) or _near(figure, abs(a.value - b.value)) for a, b in pairs):
            return True
        # a share: one count or amount as a percent of another of its own kind
        parts = [b for b in base if b.dimension in (COUNT, CURRENCY, PLAIN)]
        return any(
            a is not b and b.value and compatible(a, b) and _near(figure, a.value / b.value * 100.0) for a in parts for b in parts
        )
    if figure.dimension == RATING:
        return any(_near(figure, abs(a.value - b.value)) for a in like for b in like)
    if any(_near(figure, a.value * k) or _near(figure, a.value / k) for a in like for k in CALENDAR_FACTORS):
        return True
    if any(_near(figure, a.value + b.value) or _near(figure, abs(a.value - b.value)) for a in like for b in like):
        return True
    shares = [b for b in base if b.dimension == PERCENT]
    return any(_near(figure, a.value * p.value / 100.0) for a in like for p in shares)


def _proposal_allowed(figure: Figure, role: str, base: Sequence[Figure]) -> bool:
    like = [b for b in base if compatible(figure, b)]
    if role == BUDGET and figure.dimension == CURRENCY:
        stated = [b.value for b in like]
        return not stated or figure.value <= max(stated) * (1 + _RELATIVE_TOLERANCE)
    if role == TARGET and figure.dimension in (PERCENT, COUNT, PLAIN, CURRENCY):
        return any(b.value and 1.0 / ANCHOR_RATIO <= figure.value / b.value <= ANCHOR_RATIO for b in like)
    return False


_CAP_BEFORE = re.compile(
    r"\b(?:under|below|up to|within|at most|no more than|not more than|less than|capped at|maximum of)\s*$", re.IGNORECASE
)


def _spend_cap(clause: str, figure: Figure, base: Sequence[Figure]) -> bool:
    """An upper bound on what a proposed step may cost ("under ₹1,000"), inside the largest amount the owner stated, is a proposal the owner can
    accept or change, not a claim about the world. It needs a stated amount to sit inside, and it is never a forecast of results."""
    if figure.dimension != CURRENCY:
        return False
    index = clause.find(figure.token)
    if index < 0 or not _CAP_BEFORE.search(
        re.sub(r"[\u20b9]|rs\.?|inr", "", clause[max(0, index - 28) : index], flags=re.IGNORECASE).rstrip()
    ):
        return False
    stated = [b.value for b in base if b.dimension == CURRENCY]
    return bool(stated) and figure.value <= max(stated) * (1 + _RELATIVE_TOLERANCE)


def _clauses(text: str) -> list[str]:
    return [clause for clause in re.split(r"(?<=[.;!?\u0964])\s+|\n+", text or "") if clause.strip()]


def explain_figures(text: str, support: Sequence[str], role_of: Callable[[str], str] | None = None) -> list[dict[str, str]]:
    """The figures of `text` that are not supported, each with its dimension, role and the reason. `role_of(clause)` names a clause FACT, TARGET or BUDGET."""
    base: list[Figure] = []
    for item in support:
        base += figures(str(item))
    base = base[:MAXIMUM_SUPPORT_FIGURES]
    candidates: list[tuple[Figure, str, str]] = []
    for clause in _clauses(text):
        role = role_of(clause) if role_of else FACT
        for figure in figures(clause):
            if role == BUDGET and figure.dimension in (COUNT, PLAIN):
                figure = Figure(
                    figure.token, figure.value, CURRENCY, frozenset(), figure.decimals
                )  # a loose figure in a spending clause is an amount
            if _structural(clause, figure) or derived(figure, base):
                continue
            if role in (TARGET, BUDGET) and _proposal_allowed(figure, role, base):
                continue
            if _spend_cap(clause, figure, base):
                continue
            mismatch = any(_near(figure, b.value) and not compatible(figure, b) for b in base)
            candidates.append((figure, role, "UNIT_MISMATCH" if mismatch else "NO_SUPPORT"))
    parts: set[int] = set()
    if 2 <= len(candidates) <= MAXIMUM_PART_FIGURES:  # figures that are the parts of a stated total support one another
        for size in range(2, len(candidates) + 1):
            for chosen in combinations(range(len(candidates)), size):
                members = [candidates[i][0] for i in chosen]
                if len({m.dimension for m in members}) != 1:
                    continue
                total = sum(m.value for m in members)
                targets = [100.0] if members[0].dimension == PERCENT else [b.value for b in base if compatible(members[0], b)]
                if any(abs(total - t) <= max(0.5, abs(t) * _RELATIVE_TOLERANCE) for t in targets):
                    parts.update(chosen)
    refused: list[dict[str, str]] = []
    for index, (figure, role, reason) in enumerate(candidates):
        if index not in parts:
            refused.append({"token": figure.token, "dimension": figure.dimension, "role": role, "reason": reason})
    return refused


def unsupported_figures(text: str, support: Sequence[str], role_of: Callable[[str], str] | None = None) -> list[str]:
    return list(dict.fromkeys(item["token"] for item in explain_figures(text, support, role_of)))


__all__ = ["BUDGET", "FACT", "TARGET", "Figure", "compatible", "derived", "explain_figures", "figures", "unsupported_figures"]
