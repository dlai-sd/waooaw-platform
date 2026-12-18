"""The over-claim check: the gates every goal wording passes before an owner sees it. It can only block or ask for a rewrite."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.4 (WC220-R026), §7 T5-05
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `understanding.to_ascii_digits` (digits of any script), `employment._load_json` (the shared vocabulary rules, whose likelihood
# words and symbols are the data of the vocabulary gate (b)). Gate (a) is deterministic here; gate (c), the second model, is a port.

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import lru_cache
from typing import Any

from .employment import _load_json
from .goal_data import load_ladder, text as data_text
from .understanding import to_ascii_digits

VERDICTS = ("OK", "OVERCLAIM", "UNSOURCED")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_GAP = r"[^\w.!?\u0964]+"

Judge = Callable[[str, Mapping[str, Any]], Mapping[str, Any]]
Rewrite = Callable[[str, Mapping[str, Any]], str]


@lru_cache(maxsize=1)
def _likelihood_patterns() -> tuple[re.Pattern[str], ...]:
    rules = _load_json("vocabulary-rules.v1.json")["likelihoodNumbers"]
    words = [*rules["words"], *rules.get("indicWords", [])]
    word = "(?:" + "|".join(r"\s+".join(re.escape(part) for part in entry.split()) for entry in words) + ")"
    number = r"\d+(?:[.,]\d+)?"
    patterns = [
        rf"{number}\s*{word}",
        rf"{number}{_GAP}\w+{_GAP}{word}",
        rf"{word}(?:{_GAP}\w+)?{_GAP}{number}",
    ]
    patterns += [rf"{number}\s*{re.escape(symbol)}" for symbol in rules.get("symbols", [])]
    return tuple(re.compile(pattern, re.IGNORECASE) for pattern in patterns)


@lru_cache(maxsize=1)
def _guarantee_pattern() -> re.Pattern[str]:
    terms = load_ladder()["overclaim"]["guaranteeTerms"]
    return re.compile(r"(?<![\w\u0900-\u097F])(?:" + "|".join(re.escape(term) for term in terms) + r")(?![\w\u0900-\u097F])", re.IGNORECASE)


def _verdict(kind: str, spans: Sequence[tuple[int, int]], gate: str) -> dict[str, Any]:
    return {"verdict": kind, "spans": [list(span) for span in spans][:8], "gate": gate}


def _number_value(raw: str) -> float:
    return float(raw.replace(",", ""))


def check_overclaim(
    text: str,
    response: Mapping[str, Any] | None,
    *,
    known_numbers: Iterable[float] = (),
    judge: Judge | None = None,
) -> dict[str, Any]:
    """Gate (a) and the vocabulary gate (b) of section 6.4, then the optional second model (c). Returns the closed verdict OK, OVERCLAIM
    or UNSOURCED with the offending spans. `known_numbers` are the owner's own numbers (a goal, a stated count) that the text may repeat.

    OVERCLAIM: guarantee wording, a likelihood number, or a figure above the stated range. UNSOURCED: a number the response cannot trace,
    or a response with no range basis behind a claim. The judge can only turn OK into a block (and a judge that fails blocks: fail closed)."""
    if not isinstance(text, str) or not isinstance(response, Mapping) or response.get("status") not in ("OK", "NOT_ENOUGH_INFORMATION"):
        return _verdict("UNSOURCED", [], "DETERMINISTIC")
    guarantee = [match.span() for match in _guarantee_pattern().finditer(text)]
    if guarantee:
        return _verdict("OVERCLAIM", guarantee, "DETERMINISTIC")
    likelihood = [match.span() for pattern in _likelihood_patterns() for match in pattern.finditer(to_ascii_digits(text))]
    if likelihood:
        return _verdict("OVERCLAIM", sorted(set(likelihood)), "VOCABULARY")
    stated = response.get("range")
    if response["status"] == "OK" and (not isinstance(stated, Mapping) or not response.get("basis") or not stated.get("horizonDays")):
        return _verdict("UNSOURCED", [], "DETERMINISTIC")
    allowed = {float(n) for n in known_numbers}
    ceiling: float | None = None
    if isinstance(stated, Mapping):
        horizon = int(stated["horizonDays"])
        allowed |= {float(stated["low"]), float(stated["high"]), float(horizon), float(horizon // 30), float(horizon // 7)}
        ceiling = float(stated["high"])
    over: list[tuple[int, int]] = []
    untraced: list[tuple[int, int]] = []
    for match in _NUMBER.finditer(to_ascii_digits(text)):
        value = _number_value(match.group())
        if value in allowed:
            continue
        (over if ceiling is not None and value > ceiling else untraced).append(match.span())
    if over:
        return _verdict("OVERCLAIM", over, "DETERMINISTIC")
    if untraced:
        return _verdict("UNSOURCED", untraced, "DETERMINISTIC")
    if judge is not None:
        try:
            answer = judge(text, response)
            kind = answer.get("verdict") if isinstance(answer, Mapping) else None
        except Exception:  # noqa: BLE001 - a judge that fails must block, never pass
            return _verdict("UNSOURCED", [], "JUDGE_UNAVAILABLE")
        if kind not in VERDICTS:
            return _verdict("UNSOURCED", [], "JUDGE_UNAVAILABLE")
        if kind != "OK":
            spans = [tuple(span) for span in answer.get("spans", []) if isinstance(span, (list, tuple)) and len(span) == 2]
            return _verdict(kind, spans, "JUDGE")  # type: ignore[arg-type]
    return _verdict("OK", [], "DETERMINISTIC")


def guard_goal_text(
    text: str,
    response: Mapping[str, Any] | None,
    *,
    known_numbers: Iterable[float] = (),
    judge: Judge | None = None,
    rewrite: Rewrite | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """A failing wording is rewritten once, then replaced by the neutral wording; over-claiming text is never returned."""
    first = check_overclaim(text, response, known_numbers=known_numbers, judge=judge)
    if first["verdict"] == "OK":
        return {"text": text, "rewritten": False, "fellBack": False, "verdict": "OK", "spans": []}
    if rewrite is not None:
        candidate = rewrite(text, first)
        again = check_overclaim(candidate, response, known_numbers=known_numbers, judge=judge)
        if again["verdict"] == "OK":
            return {"text": candidate, "rewritten": True, "fellBack": False, "verdict": "OK", "spans": []}
    neutral = data_text(load_ladder()["texts"]["neutral"], language)
    return {"text": neutral, "rewritten": rewrite is not None, "fellBack": True, "verdict": first["verdict"], "spans": first["spans"]}


__all__ = ["VERDICTS", "check_overclaim", "guard_goal_text"]
