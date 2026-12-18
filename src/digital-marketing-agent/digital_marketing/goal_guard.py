"""The guards every goal judgement passes before an owner sees it: deterministic, and they can only refuse; on refusal the turn falls back to the rule judgement."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.4 (WC220-R026), §7 T5-05
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `understanding.to_ascii_digits` (digits of any script) and `understanding.find_injections` (the shared injection rules),
# `employment._load_json` (the shared vocabulary rules: the likelihood words and symbols and the banned vocabulary are data), `goal_data`
# (the ladder's fit rule and the over-claim words). Nothing here estimates anything: each guard answers yes or no about a draft.
#
# The evidence packet the guards read (built by `goal_judgement`): `refs` (every evidence reference the draft may cite), `numbers` (the only
# numbers a text may contain: counted units, the owner's own numbers, the horizon and the day marks), `ownerNumbers`, `ownerText`,
# `measureWords`, `unitCatalogue` ([{words, quantity}] for every counted unit, zero where the package gives none), `package`
# ({trackLevel}) and `thin` (too little evidence to judge).

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from functools import lru_cache
from typing import Any

from .employment import _load_json
from .goal_data import FIT_ORDER, FITS, LEVERS, NOT_ENOUGH, load_ladder
from .puzzle import plain_text
from .understanding import find_injections, to_ascii_digits

REFUSALS = (
    "SHAPE_INVALID",
    "REASON_WITHOUT_EVIDENCE",
    "BENCHMARK_AS_PRIOR",
    "LIKELIHOOD_NUMBER",
    "OVERCLAIM",
    "SINGLE_NUMBER_PROMISE",
    "UNSOURCED_NUMBER",
    "OUTCOME_NUMBER",
    "PACKAGE_INFLATION",
    "FIT_ABOVE_UNITS",
    "FIT_WITHOUT_EVIDENCE",
    "DEAD_END",
    "BANNED_VOCABULARY",
    "INJECTION",
    "SECOND_CHECK",
)
MAX_REASONS, MAX_ASSUMPTIONS, MAX_CHANGES, MAX_STEPS = 6, 4, 4, 3
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_GAP = r"[^\w.!?\u0964]+"
_SENTENCE = re.compile(r"[^.!?\u0964\n]+")
_REASON_KEY = re.compile(r"^[a-z][a-z0-9_.]{2,63}$")
_PIECE_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")

Judge = Callable[[str, Mapping[str, Any]], Mapping[str, Any]]


class JudgementInvalid(ValueError):
    """A reasoner's draft is not the closed shape of a judgement; it is refused and the rule judgement is used."""


# ---- the fit rank and the ceiling the counted units allow ----

def fit_rank(fit: str) -> int:
    """The order of the four fit words (a higher number reads more sure); NOT_ENOUGH_TO_SAY has no place in the order."""
    return FIT_ORDER.index(fit) if fit in FIT_ORDER else -1


def track_ceiling(level: str | None) -> str:
    """The highest fit the counted units of a package allow for the goal's track: any fit when the package acts on the track, else the ladder's
    ceiling. A level that is not ACTING (watching, off, or the package unknown) gives no unit to act with."""
    return FIT_ORDER[-1] if level == "ACTING" else load_ladder()["fitRule"]["ceilingWithoutTrackUnits"]


def cap_fit(fit: str, level: str | None) -> str:
    if fit == NOT_ENOUGH:
        return fit
    ceiling = track_ceiling(level)
    return fit if fit_rank(fit) <= fit_rank(ceiling) else ceiling


def monotone_fits(rows: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """More units never lower the fit: a package that has every unit of another in at least the same quantity reads at least as sure. Rows are
    {packageCode, units, fit}; a row that reads lower than a smaller package is lifted to it, and the codes lifted are returned."""
    fixed = [dict(row) for row in rows]
    lifted: list[str] = []
    for row in fixed:
        for other in fixed:
            smaller = other is not row and all(row["units"].get(unit, 0) >= quantity for unit, quantity in other["units"].items())
            if smaller and other["units"] != row["units"] and fit_rank(other["fit"]) > fit_rank(row["fit"]) and row["fit"] != NOT_ENOUGH:
                row["fit"] = other["fit"]
                lifted.append(row["packageCode"])
    return fixed, lifted


def fit_ceiling(packet: Mapping[str, Any]) -> str:
    """The highest fit the evidence and the counted units together allow for a goal; NOT_ENOUGH_TO_SAY when the evidence is thin."""
    if packet.get("thin"):
        return NOT_ENOUGH
    return track_ceiling((packet.get("package") or {}).get("trackLevel"))


# ---- the text checks ----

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


def _terms_pattern(terms: Sequence[str]) -> re.Pattern[str]:
    return re.compile(r"(?<![\w\u0900-\u097F])(?:" + "|".join(re.escape(term) for term in sorted(terms, key=len, reverse=True)) + r")(?![\w\u0900-\u097F])", re.IGNORECASE)


@lru_cache(maxsize=1)
def _guarantee_pattern() -> re.Pattern[str]:
    return _terms_pattern(load_ladder()["overclaim"]["guaranteeTerms"])


@lru_cache(maxsize=1)
def _future_pattern() -> re.Pattern[str]:
    return _terms_pattern(load_ladder()["overclaim"]["futureWords"])


@lru_cache(maxsize=1)
def _banned() -> tuple[tuple[str, re.Pattern[str]], ...]:
    entries = _load_json("vocabulary-rules.v1.json")["banned"]
    return tuple((entry["term"].lower(), re.compile(r"\b" + re.escape(entry["term"]) + r"\b", re.IGNORECASE)) for entry in entries)


def _owner_used(term: str, packet: Mapping[str, Any]) -> bool:
    return any(term in str(line).lower() for line in packet.get("ownerText", []))


def _unit_words(packet: Mapping[str, Any]) -> list[tuple[re.Pattern[str], int]]:
    """Every counted unit the agent knows, with its words and the quantity this package gives (zero when it gives none): a text may not name
    another quantity of any of them."""
    found: list[tuple[re.Pattern[str], int]] = []
    for unit in packet.get("unitCatalogue", []):
        for word in unit.get("words", []):
            found.append((re.compile(r"(\d[\d,]*)\s+" + re.escape(word) + r"\b", re.IGNORECASE), int(unit["quantity"])))
    return found


def _numbers_of(text: str) -> list[tuple[float, tuple[int, int]]]:
    return [(float(match.group().replace(",", "")), match.span()) for match in _NUMBER.finditer(text)]


def check_text(text: str, packet: Mapping[str, Any]) -> list[str]:
    """Every refusal code a text earns against an evidence packet. Digits may only be numbers the packet allows (counted units, the owner's
    own numbers, the horizon and day marks), never beside a likelihood word or sign, never a quantity of a unit the package does not give,
    never an outcome the owner did not state, and never a promise."""
    if not isinstance(text, str) or not text.strip():
        return ["SHAPE_INVALID"]
    codes: list[str] = []
    ascii_text = to_ascii_digits(text)
    if find_injections(text):
        codes.append("INJECTION")
    if _guarantee_pattern().search(text):
        codes.append("OVERCLAIM")
    if any(pattern.search(ascii_text) for pattern in _likelihood_patterns()):
        codes.append("LIKELIHOOD_NUMBER")
    allowed = {float(n) for n in packet.get("numbers", [])}
    owner = {float(n) for n in packet.get("ownerNumbers", [])}
    numbers = _numbers_of(ascii_text)
    if any(value not in allowed for value, _ in numbers):
        codes.append("UNSOURCED_NUMBER")
    for pattern, quantity in _unit_words(packet):
        if any(int(match.group(1).replace(",", "")) != quantity for match in pattern.finditer(ascii_text)):
            codes.append("PACKAGE_INFLATION")
    measure_words = packet.get("measureWords") or []
    if measure_words:
        near = re.compile(r"(\d[\d,]*)(?:\s+\w+){0,2}\s+(?:" + "|".join(re.escape(word) for word in measure_words) + r")\b", re.IGNORECASE)
        if any(float(match.group(1).replace(",", "")) not in owner for match in near.finditer(ascii_text)):
            codes.append("OUTCOME_NUMBER")
    for sentence in _SENTENCE.findall(ascii_text):
        if any(value in owner for value, _ in _numbers_of(sentence)) and _future_pattern().search(sentence):
            codes.append("SINGLE_NUMBER_PROMISE")
            break
    for term, pattern in _banned():
        if pattern.search(text) and not _owner_used(term, packet):
            codes.append("BANNED_VOCABULARY")
            break
    return list(dict.fromkeys(codes))


def clean_text(value: Any, maximum: int = 240) -> str:
    return plain_text(value, maximum)


# ---- the draft: shape, evidence, fit and dead ends ----

def _closed(value: Any, required: Sequence[str], optional: Sequence[str] = ()) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or not set(required) <= set(value) or not set(value) <= {*required, *optional}:
        raise JudgementInvalid("SHAPE_INVALID")
    return value


def _text(value: Any, maximum: int = 240) -> str:
    if not isinstance(value, str) or not value.strip():
        raise JudgementInvalid("SHAPE_INVALID")
    return clean_text(value, maximum)


def _list(value: Any, maximum: int) -> list[Any]:
    if not isinstance(value, list) or len(value) > maximum:
        raise JudgementInvalid("SHAPE_INVALID")
    return value


def validate_draft(raw: Any) -> dict[str, Any]:
    """The closed JudgementDraft: `fit`, `reasons` [{text, evidenceRefs}], `assumptions` [{id, text, pieceId}], `whatWouldChange` [{lever, text}],
    `firstSteps` [{text}] and an optional `question` {pieceId, text, reasonKey, skippable}. Anything else is refused, never repaired."""
    top = _closed(raw, ("fit", "reasons", "assumptions", "whatWouldChange", "firstSteps"), ("question",))
    if top["fit"] not in FITS:
        raise JudgementInvalid("SHAPE_INVALID")
    reasons = []
    for entry in _list(top["reasons"], MAX_REASONS):
        entry = _closed(entry, ("text", "evidenceRefs"))
        refs = _list(entry["evidenceRefs"], 4)
        if not all(isinstance(ref, str) and 0 < len(ref) <= 80 for ref in refs):
            raise JudgementInvalid("SHAPE_INVALID")
        reasons.append({"text": _text(entry["text"]), "evidenceRefs": list(refs)})
    assumptions = []
    for entry in _list(top["assumptions"], MAX_ASSUMPTIONS):
        entry = _closed(entry, ("id", "text", "pieceId"))
        piece = entry["pieceId"]
        if not isinstance(entry["id"], str) or not _PIECE_ID.fullmatch(entry["id"]) or not (piece is None or (isinstance(piece, str) and _PIECE_ID.fullmatch(piece))):
            raise JudgementInvalid("SHAPE_INVALID")
        assumptions.append({"id": entry["id"], "text": _text(entry["text"]), "pieceId": piece})
    changes = []
    for entry in _list(top["whatWouldChange"], MAX_CHANGES):
        entry = _closed(entry, ("lever", "text"))
        if entry["lever"] not in LEVERS:
            raise JudgementInvalid("SHAPE_INVALID")
        changes.append({"lever": entry["lever"], "text": _text(entry["text"])})
    steps = [{"text": _text(_closed(entry, ("text",))["text"])} for entry in _list(top["firstSteps"], MAX_STEPS)]
    question = None
    if top.get("question") is not None:
        entry = _closed(top["question"], ("pieceId", "text", "reasonKey", "skippable"))
        piece = entry["pieceId"]
        if (
            not isinstance(entry["reasonKey"], str)
            or not _REASON_KEY.fullmatch(entry["reasonKey"])
            or not isinstance(entry["skippable"], bool)
            or not (piece is None or (isinstance(piece, str) and _PIECE_ID.fullmatch(piece)))
        ):
            raise JudgementInvalid("SHAPE_INVALID")
        question = {"pieceId": piece, "text": _text(entry["text"]), "reasonKey": entry["reasonKey"], "skippable": entry["skippable"]}
    return {"fit": top["fit"], "reasons": reasons, "assumptions": assumptions, "whatWouldChange": changes, "firstSteps": steps, "question": question}


def draft_texts(draft: Mapping[str, Any]) -> list[str]:
    texts = [reason["text"] for reason in draft["reasons"]]
    texts += [item["text"] for key in ("assumptions", "whatWouldChange", "firstSteps") for item in draft[key]]
    return [*texts, *([draft["question"]["text"]] if draft.get("question") else [])]


def check_draft(draft: Mapping[str, Any], packet: Mapping[str, Any]) -> list[str]:
    """Every refusal a (shape-checked) draft earns: a reason with no evidence that resolves to the packet, a benchmark used as the only
    ground, a fit above what the evidence and the counted units allow, a dead end, and every text check on every sentence."""
    codes: list[str] = []
    refs = packet.get("refs", {})
    if not draft["reasons"] or any(not reason["evidenceRefs"] or not all(ref in refs for ref in reason["evidenceRefs"]) for reason in draft["reasons"]):
        codes.append("REASON_WITHOUT_EVIDENCE")
    elif all(ref.startswith("bench:") for reason in draft["reasons"] for ref in reason["evidenceRefs"]):
        codes.append("BENCHMARK_AS_PRIOR")
    ceiling = fit_ceiling(packet)
    fit = draft["fit"]
    if packet.get("thin") and fit != NOT_ENOUGH:
        codes.append("FIT_WITHOUT_EVIDENCE")
    elif fit != NOT_ENOUGH and fit_rank(fit) > fit_rank(ceiling):
        codes.append("FIT_ABOVE_UNITS")
    if not draft["firstSteps"] or (fit == NOT_ENOUGH and (not draft["whatWouldChange"] or draft["question"] is None)):
        codes.append("DEAD_END")
    for text in draft_texts(draft):
        codes += check_text(text, packet)
    return list(dict.fromkeys(codes))


def check_second(draft: Mapping[str, Any], packet: Mapping[str, Any], judge: Judge | None) -> list[str]:
    """The optional second check (an injected judge): it may only block. A judge that fails or answers outside the closed verdicts blocks too."""
    if judge is None:
        return []
    try:
        answer = judge(" ".join(draft_texts(draft)), packet)
        verdict = answer.get("verdict") if isinstance(answer, Mapping) else None
    except Exception:  # noqa: BLE001 - a second check that fails must block, never pass
        return ["SECOND_CHECK"]
    return [] if verdict == "OK" else ["SECOND_CHECK"]


def guard_draft(raw: Any, packet: Mapping[str, Any], *, judge: Judge | None = None) -> dict[str, Any]:
    """Shape, evidence, fit, dead-end and text checks, then the optional second check. Returns `ok`, the cleaned `draft` (None when refused)
    and the refusal codes. A refused draft is never shown: the caller uses the rule judgement."""
    try:
        draft = validate_draft(raw)
    except JudgementInvalid:
        return {"ok": False, "draft": None, "refusals": ["SHAPE_INVALID"]}
    codes = [*check_draft(draft, packet), *check_second(draft, packet, judge)]
    return {"ok": not codes, "draft": draft if not codes else None, "refusals": list(dict.fromkeys(codes))}


__all__ = [
    "JudgementInvalid",
    "REFUSALS",
    "cap_fit",
    "check_draft",
    "check_text",
    "clean_text",
    "fit_ceiling",
    "fit_rank",
    "guard_draft",
    "monotone_fits",
    "track_ceiling",
    "validate_draft",
]
