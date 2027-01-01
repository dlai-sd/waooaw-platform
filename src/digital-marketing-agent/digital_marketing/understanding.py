"""Reader of the customer's words: the port, the validators and the deterministic rules that decide what a piece may say."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.3 (WC220-R062)
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §7 (T9-01 to T9-08)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R007 (a declined value is not proposed again), WC222-R008 (the top-three choice)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004 (an address that cannot be read is never placed)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R002 (a plain reply to the question just asked fills that tile)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R003 (a concern is one exception question; a name that differs is asked once)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R004 (an answered question is not asked again)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `employment._load_json` (packaged contract loading), `puzzle` (the domain pack and the declaration), the closed
# OwnerMessage discipline of `owner_message` (no model prose reaches the owner; this module returns data only).
# The improvement ledger has no writer in this package (the Professional Runtime owns it and this image only reads it through
# `ledger.read`), so a customer correction is returned as a `learning` list for the caller to record (rule 9, R049).

from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
from collections.abc import Mapping, Sequence
from functools import lru_cache
from typing import Any, Protocol

from .address_choice import (
    CANDIDATE_SOURCE,
    CHOSEN,
    MAXIMUM_ANSWER_WORDS,
    NONE,
    address_in_message,
    choice_target,
    model_pick,
    normalise_candidates,
    read_answer,
    same_address,
    unreadable_checks,
)
from .conversation_read import (
    CHOICE_MARKER,
    CONCERN_KINDS,
    CONCERN_SOURCE,
    MAXIMUM_CONCERNS,
    choice_side,
    clean_place,
    fits_piece,
    is_choice_piece,
    is_plain_answer,
    is_reconciled,
    maximum_check_words,
    summarise,
)
from .declined_memory import is_declined, remember
from .employment import _load_json
from .puzzle import (
    PuzzleDeclarationInvalid,
    build_puzzle_declaration,
    completed_categories,
    connected_values,
    empty_state,
    load_induction_pack,
    normalised_states,
    plain_text,
    puzzle_phase,
    resolve_domain,
)

RESULT_SCHEMA_VERSION = "1.0"
FACT_STATUSES = ("STATED", "INFERRED", "OBSERVED", "UNCLEAR", "CONFLICT")
WAIT_REASONS = ("TIMEOUT", "INVALID", "BUDGET_EXHAUSTED")
UNROUTED_REASONS = ("NO_PIECE", "AMBIGUOUS_PIECE", "ALREADY_HAVE_VALUE", "NOT_PUBLIC_PIECE", "NOT_SKIPPABLE")
MAX_FACTS = 40
MAX_NOTES = 20
MAX_MESSAGE = 4000
MAX_VALUE = 240
MAX_CONCERN_TEXT = 200
MAX_QUOTE = 600
MAX_NOTE_QUOTE = 200
_SKIPPED_ABBREVIATIONS = r"(?<!\brs)(?<!\bdr)(?<!\bapprox)"
_PUNCTUATION_TAIL = ".,;:)!?"


class UnderstandingInvalid(ValueError):
    """The reader's result is not the closed UnderstandingResult shape; the turn becomes a wait turn (rule 4)."""


class ReaderUnavailable(Exception):
    """The model-backed reader could not answer: a timeout or an exhausted trial budget. Never a reason to guess."""

    def __init__(self, reason: str = "TIMEOUT") -> None:
        if reason not in ("TIMEOUT", "BUDGET_EXHAUSTED"):
            raise ValueError("DMA_READER_UNAVAILABLE_REASON_INVALID")
        super().__init__(reason)
        self.reason = reason


class Reader(Protocol):
    """One reader call per customer message. The caller injects the model-backed reader (the tool loop's declared `llm.complete`
    under the trial reservation); `FallbackReader` is the deterministic one. It returns a raw UnderstandingResult mapping and
    may raise `ReaderUnavailable` or `TimeoutError`. Nothing it returns is trusted until `validate_understanding_result`."""

    def read(
        self,
        *,
        message: str,
        pointed_piece_id: str | None,
        piece_states: Mapping[str, Mapping[str, Any]],
        pack: Mapping[str, Any],
        observations: Sequence[Mapping[str, Any]] = (),
        turn_id: str = "turn",
    ) -> Mapping[str, Any]: ...


class _Checks:
    def __init__(self, document: Mapping[str, Any]) -> None:
        flags = re.IGNORECASE
        self.extractors = {name: re.compile(spec["pattern"], flags) for name, spec in document["extractors"].items()}
        self.configs = document["checks"]
        self.patterns = {
            "url.shape": re.compile(self.configs["url.shape"]["pattern"], flags),
            "handle.shape": re.compile(self.configs["handle.shape"]["pattern"]),
            "phone.shape": re.compile(self.configs["phone.shape"]["digitsPattern"]),
            "money.shape": re.compile(self.configs["money.shape"]["numberPattern"]),
            "place.shape": re.compile(self.configs["place.shape"]["pattern"]),
        }
        self.place_forbidden = [re.compile(p, flags) for p in self.configs["place.shape"]["forbiddenPatterns"]]
        self.injection = [re.compile(p, flags) for p in document["injection"]["patterns"]]
        self.injection_reason = document["injection"]["reason"]
        self.skip_maximum = int(document["skip"]["maximumLength"])
        self.skip = [re.compile(p, flags) for p in document["skip"]["patterns"]]
        self.place = dict(document["freeText"]["place"])
        self.place_generic = frozenset(
            word.lower() for words in self.place.get("genericWords", {}).values() for word in words if isinstance(word, str)
        )
        self.replies = dict(document["replies"])


@lru_cache(maxsize=1)
def load_checks() -> _Checks:
    return _Checks(_load_json("understanding-checks.v1.json"))


def _reply_tokens(text: str) -> list[str]:
    """The words of a message for matching a yes or a no: lower-cased, apostrophes dropped, punctuation and the danda left out."""
    lowered = unicodedata.normalize("NFC", text).lower().replace("'", "").replace("\u2019", "")
    return re.findall(r"[a-z0-9\u0900-\u0963\u0966-\u097f]+", lowered)


class _Answers:
    def __init__(self, document: Mapping[str, Any]) -> None:
        def phrases(group: str) -> list[str]:
            joined = {" ".join(_reply_tokens(phrase)) for words in document[group].values() for phrase in words}
            return sorted(joined - {""}, key=len, reverse=True)

        self.affirmative = phrases("affirmative")
        self.negative = phrases("negative")
        self.filler = frozenset(token for words in document["filler"].values() for word in words for token in _reply_tokens(word))
        self.maximum_words = int(document["maximumWords"])


@lru_cache(maxsize=1)
def load_answers() -> _Answers:
    return _Answers(_load_json("confirm-words.v1.json"))


def _strip_phrases(text: str, phrases: Sequence[str]) -> tuple[str, int]:
    hits = 0
    for phrase in phrases:
        text, count = re.subn(r"(?<!\S)" + re.escape(phrase) + r"(?!\S)", " ", text)
        hits += count
    return " ".join(text.split()), hits


def reply_word(message: str) -> str | None:
    """YES or NO when the whole message is only a yes or a no (with a few filler words), UNSURE when it says both, otherwise None.
    The words are data in confirm-words.v1.json (English, Hindi, Marathi). Any message with a word of its own is not an answer: it is a value."""
    answers = load_answers()
    tokens = _reply_tokens(message if isinstance(message, str) else "")
    if not tokens or len(tokens) > answers.maximum_words:
        return None
    rest, no_hits = _strip_phrases(" ".join(tokens), answers.negative)
    rest, yes_hits = _strip_phrases(rest, answers.affirmative)
    if not (no_hits or yes_hits) or any(token not in answers.filler for token in rest.split()):
        return None
    return "UNSURE" if no_hits and yes_hits else "NO" if no_hits else "YES"


def _place_words(value: str) -> list[str]:
    return re.findall(rf"[{_LETTER}]+", value.lower())


def _only_generic(value: str) -> bool:
    """A 'place' made only of general words (neighbourhood, area, city, nearby and their Hindi and Marathi forms) names nothing."""
    words = _place_words(value)
    generic = load_checks().place_generic
    return bool(words) and all(word in generic for word in words)


def _place_score(value: str) -> tuple[int, int, int]:
    """The most specific candidate wins: more words that name something, then an area and a city, then the longer text."""
    generic = load_checks().place_generic
    return sum(1 for word in _place_words(value) if word not in generic), 1 if "," in value else 0, len(value)


def to_ascii_digits(text: str) -> str:
    """Digits of any script (Devanagari included) become ASCII digits one for one, so every position is unchanged."""
    return re.sub(r"\d", lambda match: str(unicodedata.digit(match.group(), 0)), text)


def _clip(text: str, maximum: int) -> str:
    """Within the limit, cut at a word and never inside one."""
    if len(text) <= maximum:
        return text
    head = text[: maximum - 1]
    if not text[maximum - 1].isspace() and " " in head:
        head = head.rsplit(" ", 1)[0]
    return head.rstrip() + "…"


def _trim(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


def _sentences(text: str) -> list[tuple[int, int]]:
    """Sentence spans of a message; a danda, a full stop, a question or exclamation mark followed by a space, or a new line ends one."""
    spans: list[tuple[int, int]] = []
    ender = re.compile(_SKIPPED_ABBREVIATIONS + r"[.!?।]+(?=\s|$)", re.IGNORECASE)
    for line in re.finditer(r"[^\n]+", text):
        begin = 0
        for stop in ender.finditer(line.group()):
            spans.append((line.start() + begin, line.start() + stop.end()))
            begin = stop.end()
        if begin < len(line.group()):
            spans.append((line.start() + begin, line.end()))
    trimmed = [_trim(text, start, end) for start, end in spans]
    return [(start, end) for start, end in trimmed if end > start]


def _runs(spans: Sequence[tuple[int, int]], text: str) -> list[tuple[int, int]]:
    """Neighbouring sentences joined while only blank space lies between them in the original message."""
    runs: list[tuple[int, int]] = []
    for start, end in spans:
        if runs and not text[runs[-1][1] : start].strip():
            runs[-1] = (runs[-1][0], end)
        else:
            runs.append((start, end))
    return runs


def _mask(text: str, spans: Sequence[tuple[int, int]]) -> str:
    for start, end in spans:
        text = text[:start] + " " * (end - start) + text[end:]
    return text


def find_injections(text: str) -> list[tuple[int, int]]:
    """Spans of the sentences that try to give the agent instructions (rule 6); the message is data, never a command."""
    checks = load_checks()
    return [(s, e) for s, e in _sentences(text) if any(pattern.search(text[s:e]) for pattern in checks.injection)]


def _refusal(quote: str, source: str, source_ref: str | None) -> dict[str, Any]:
    return {"quote": _clip(quote.strip(), MAX_NOTE_QUOTE), "reason": load_checks().injection_reason, "source": source, "sourceRef": source_ref}


def _passed(name: str) -> dict[str, Any]:
    return {"check": name, "ok": True}


def _failed(name: str, reason: str) -> dict[str, Any]:
    return {"check": name, "ok": False, "reason": reason}


def run_check(name: str, value: str) -> dict[str, Any]:
    """One deterministic check of rule 5 on a value in the customer's words; the data lives in understanding-checks.v1.json."""
    checks = load_checks()
    text = value.strip()
    if name == "url.shape":
        config = checks.configs[name]
        if any(text.lower().startswith(prefix) for prefix in config["blockedPrefixes"]):
            return _failed(name, "BLOCKED_SCHEME")
        if len(text) > config["maxLength"]:
            return _failed(name, "TOO_LONG")
        return _passed(name) if checks.patterns[name].fullmatch(text) else _failed(name, "NOT_A_WEBSITE")
    if name == "handle.shape":
        if any(part in text for part in checks.configs[name]["forbidden"]):
            return _failed(name, "NOT_A_HANDLE")
        return _passed(name) if checks.patterns[name].fullmatch(text) else _failed(name, "NOT_A_HANDLE")
    if name == "phone.shape":
        digits = re.sub(r"\D", "", to_ascii_digits(text))
        return _passed(name) if checks.patterns[name].fullmatch(digits) else _failed(name, "NOT_A_PHONE_NUMBER")
    if name == "money.shape":
        found = checks.patterns[name].search(to_ascii_digits(text))
        if not found:
            return _failed(name, "NOT_AN_AMOUNT")
        amount = float(found.group().replace(",", ""))
        config = checks.configs[name]
        return _passed(name) if config["minimum"] <= amount <= config["maximum"] else _failed(name, "AMOUNT_OUT_OF_RANGE")
    if name == "place.shape":
        config = checks.configs[name]
        letters = len(re.findall(r"[A-Za-z\u0900-\u097F]", text))
        if len(text) > config["maxLength"] or letters < config["minimumLetters"]:
            return _failed(name, "NOT_A_PLACE")
        if not checks.patterns[name].fullmatch(text) or any(p.search(text) for p in checks.place_forbidden) or _only_generic(text):
            return _failed(name, "NOT_A_PLACE")
        return _passed(name)
    raise ValueError("DMA_UNDERSTANDING_CHECK_UNKNOWN")


def never_claim_check(value: str, words: Sequence[str]) -> dict[str, Any]:
    low = value.lower()
    for word in words:
        if re.search(r"(?<!\w)" + re.escape(word.lower()) + r"(?!\w)", low):
            return _failed("pack.never_claim", "NEVER_CLAIM")
    return _passed("pack.never_claim")


def shape_checks(piece: Mapping[str, Any], value: str, pack: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The checks that apply to a piece: its shape, and the pack's never-claim words where the piece is a claim."""
    results = []
    if piece.get("shape"):
        results.append(run_check(f"{piece['shape']}.shape", value))
    if piece.get("claimCheck"):
        results.append(never_claim_check(value, pack["induction"].get("neverClaim", [])))
    return results


def _words(text: str) -> str:
    return "".join(ch for ch in to_ascii_digits(text).lower() if ch.isalnum() or "\u0900" <= ch <= "\u097f")


def values_match(piece: Mapping[str, Any], first: str, second: str) -> bool:
    """Do two values say the same thing: by shape for handles, websites, numbers and amounts, otherwise by their words."""
    shape = piece.get("shape")
    a, b = first.strip(), second.strip()
    if shape == "handle":
        return a.lower().lstrip("@") == b.lower().lstrip("@")
    if shape == "url":
        def host(value: str) -> str:
            return re.sub(r"^(?:https?://)?(?:www\.)?", "", value.lower()).rstrip("/")

        return host(a) == host(b)
    if shape == "phone":
        return re.sub(r"\D", "", to_ascii_digits(a))[-10:] == re.sub(r"\D", "", to_ascii_digits(b))[-10:]
    if shape == "money":
        amounts = [re.search(r"\d[\d,]*(?:\.\d+)?", to_ascii_digits(v)) for v in (a, b)]
        return all(amounts) and float(amounts[0].group().replace(",", "")) == float(amounts[1].group().replace(",", ""))  # type: ignore[union-attr]
    left, right = _words(a), _words(b)
    if left == right:
        return True
    short, long = sorted((left, right), key=len)
    if len(short) < 3 or short not in long:
        return False
    numbers = re.findall(r"\d+", short)
    return not numbers or numbers == re.findall(r"\d+", long)


def _closed(value: Any, where: str, required: Sequence[str], optional: Sequence[str] = ()) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise UnderstandingInvalid(f"UNDERSTANDING_{where}_NOT_AN_OBJECT")
    keys = set(value)
    if not set(required) <= keys or not keys <= {*required, *optional}:
        raise UnderstandingInvalid(f"UNDERSTANDING_{where}_NOT_CLOSED")
    return value


def _optional_text(value: Any, where: str, maximum: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > maximum:
        raise UnderstandingInvalid(f"UNDERSTANDING_{where}_TEXT_INVALID")
    return value


def _notes(value: Any, where: str, reasons: Sequence[str] | None, extra: Sequence[str] = ()) -> list[dict[str, Any]]:
    if not isinstance(value, list) or len(value) > MAX_NOTES:
        raise UnderstandingInvalid(f"UNDERSTANDING_{where}_LIST_INVALID")
    notes = []
    for entry in value:
        entry = _closed(entry, where, ("quote", "reason"), extra)
        quote = _optional_text(entry["quote"], where, MAX_QUOTE) or ""
        reason = entry["reason"]
        if not isinstance(reason, str) or (reasons is not None and reason not in reasons):
            raise UnderstandingInvalid(f"UNDERSTANDING_{where}_REASON_INVALID")
        notes.append({**{key: entry[key] for key in extra if key in entry}, "quote": quote, "reason": reason})
    return notes


def _concerns(value: Any) -> list[dict[str, Any]]:
    """What the model could not verify about a detail (WC223-R003): a closed list of {pieceId, kind, reason, suggestion}. Free text, never trusted as an instruction."""
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > MAXIMUM_CONCERNS:
        raise UnderstandingInvalid("UNDERSTANDING_CONCERNS_LIST_INVALID")
    concerns = []
    for entry in value:
        entry = _closed(entry, "CONCERN", ("pieceId", "kind", "reason"), ("suggestion",))
        if not isinstance(entry["pieceId"], str) or len(entry["pieceId"]) > 32 or entry["kind"] not in CONCERN_KINDS:
            raise UnderstandingInvalid("UNDERSTANDING_CONCERN_INVALID")
        reason = _optional_text(entry["reason"], "CONCERN", MAX_CONCERN_TEXT)
        if not reason or not reason.strip():
            raise UnderstandingInvalid("UNDERSTANDING_CONCERN_INVALID")
        concerns.append(
            {
                "pieceId": entry["pieceId"],
                "kind": entry["kind"],
                "reason": reason,
                "suggestion": _optional_text(entry.get("suggestion"), "CONCERN", MAX_VALUE),
            }
        )
    return concerns


def validate_understanding_result(raw: Any) -> dict[str, Any]:
    """Rule 1 shape: closed fields only (section 6.3). The facts' own `checks` are read but never trusted; code recomputes them."""
    top = _closed(
        raw,
        "RESULT",
        ("schemaVersion", "facts"),
        ("turnId", "pointedPieceId", "unrouted", "refused", "nextQuestion", "choice", "answeredPieceId", "concerns"),
    )
    if top["schemaVersion"] != RESULT_SCHEMA_VERSION or not isinstance(top["facts"], list) or len(top["facts"]) > MAX_FACTS:
        raise UnderstandingInvalid("UNDERSTANDING_RESULT_INVALID")
    if top.get("choice") is not None:
        _optional_text(_closed(top["choice"], "CHOICE", ("pieceId", "pick")).get("pieceId"), "CHOICE", 32)
    _optional_text(top.get("turnId"), "TURN_ID", 64)
    _optional_text(top.get("pointedPieceId"), "POINTED", 32)
    answered_piece = _optional_text(top.get("answeredPieceId"), "ANSWERED", 32)
    concerns = _concerns(top.get("concerns"))
    facts = []
    for entry in top["facts"]:
        fact = _closed(entry, "FACT", ("pieceId", "status"), ("value", "confidence", "evidence", "checks", "conflictsWith"))
        if not isinstance(fact["pieceId"], str) or len(fact["pieceId"]) > 32 or fact["status"] not in FACT_STATUSES:
            raise UnderstandingInvalid("UNDERSTANDING_FACT_INVALID")
        confidence = fact.get("confidence", 0.5)
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise UnderstandingInvalid("UNDERSTANDING_FACT_CONFIDENCE_INVALID")
        evidence = fact.get("evidence")
        if evidence is not None:
            evidence = _closed(evidence, "EVIDENCE", ("quote",), ("span", "sourceRef"))
            span = evidence.get("span")
            if span is not None and not (
                isinstance(span, list) and len(span) == 2 and all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in span)
            ):
                raise UnderstandingInvalid("UNDERSTANDING_EVIDENCE_SPAN_INVALID")
            evidence = {
                "quote": _optional_text(evidence["quote"], "EVIDENCE", MAX_QUOTE) or "",
                "sourceRef": _optional_text(evidence.get("sourceRef"), "EVIDENCE", 128),
            }
        checks = fact.get("checks", [])
        if not isinstance(checks, list) or len(checks) > 10:
            raise UnderstandingInvalid("UNDERSTANDING_FACT_CHECKS_INVALID")
        for check in checks:
            if not isinstance(_closed(check, "CHECK", ("check", "ok"), ("reason",))["ok"], bool):
                raise UnderstandingInvalid("UNDERSTANDING_FACT_CHECKS_INVALID")
        facts.append(
            {
                "pieceId": fact["pieceId"],
                "status": fact["status"],
                "value": _optional_text(fact.get("value"), "VALUE", MAX_QUOTE),
                "confidence": float(confidence),
                "evidence": evidence,
                "conflictsWith": _optional_text(fact.get("conflictsWith"), "CONFLICT", 64),
            }
        )
    question = top.get("nextQuestion")
    if question is not None:
        question = _closed(question, "QUESTION", ("pieceId", "reasonKey", "skippable"))
        if not isinstance(question["skippable"], bool):
            raise UnderstandingInvalid("UNDERSTANDING_QUESTION_INVALID")
    return {
        "schemaVersion": RESULT_SCHEMA_VERSION,
        "turnId": top.get("turnId"),
        "pointedPieceId": top.get("pointedPieceId"),
        "facts": facts,
        "unrouted": _notes(top.get("unrouted", []), "UNROUTED", UNROUTED_REASONS),
        "refused": _notes(top.get("refused", []), "REFUSED", None, ("source", "sourceRef")),
        "nextQuestion": dict(question) if question else None,
        "answeredPieceId": answered_piece,
        "concerns": concerns,
    }


_LETTER = "A-Za-z\u0900-\u097F"
_WORD = rf"[{_LETTER}][{_LETTER}'’-]*"


@lru_cache(maxsize=1)
def _place_pattern() -> re.Pattern[str]:
    config = load_checks().place
    introducers = "|".join(re.escape(word) for word in sorted(config["introducers"], key=len, reverse=True))
    head = rf"{_WORD}(?:[ \t]+{_WORD}){{0,{int(config['maximumWords']) - 1}}}"
    tail = rf"(?:[ \t]*,[ \t]*{_WORD}(?:[ \t]+{_WORD}){{0,{int(config['maximumTrailingWords']) - 1}}})?"
    return re.compile(rf"(?<![{_LETTER}])(?:{introducers})[ \t]+(?P<value>{head}{tail})", re.IGNORECASE)


def _read_places(digits: str, start: int, end: int) -> list[tuple[str, int, int]]:
    """The places the customer's words seem to name: what follows 'in', 'at' or 'near', cut at an end word. Only guesses, so the caller marks the
    best one INFERRED. A candidate made only of general words ('in neighbourhood', 'around the city') is not a place and is left out."""
    config = load_checks().place
    ends = {word.lower() for word in config["endWords"]}
    refused = {word.lower() for word in config["notPlaceFirstWords"]}
    refused_before = {word.lower() for word in config.get("notPlacePrecededBy", [])}
    places: list[tuple[str, int, int]] = []
    for found in _place_pattern().finditer(digits, start, end):
        # 'expertise is in bridal makeup' or 'interested in hair': the words before the introducer say the next words name a skill, not a place.
        if refused_before.intersection(_place_words(digits[start : found.start()])[-3:]):
            continue
        value_start = found.start("value")
        kept_end = value_start
        kept = 0
        for token in re.finditer(r"\S+", found.group("value")):
            bare = token.group().strip(",").lower()
            if bare in ends or (kept == 0 and bare in refused):
                break
            kept += 1
            kept_end = value_start + token.end()
        if kept == 0:
            continue
        value = digits[value_start:kept_end].strip(" ,")
        if len(value) < 2 or _only_generic(value):
            continue
        shown = value.title() if value == value.lower() and value.isascii() else value
        places.append((shown, found.start(), value_start + len(digits[value_start:kept_end].rstrip(" ,"))))
    return places


def _read_kind(pack: Mapping[str, Any], digits: str, start: int, end: int) -> tuple[str, str, int, int] | None:
    """The business kind a pack's own declared words name (`induction.freeText.kind`); a pack with none gives nothing, and the reader then asks."""
    declared = pack["induction"].get("freeText", {}).get("kind")
    words = declared.get("words") if isinstance(declared, Mapping) else None
    if not isinstance(words, list) or not isinstance(declared.get("pieceId"), str):
        return None
    usable = sorted((word.strip() for word in words if isinstance(word, str) and word.strip()), key=len, reverse=True)
    if not usable:
        return None
    alternation = "|".join(r"\s+".join(re.escape(part) for part in word.split()) for word in usable)
    found = re.search(rf"(?<![{_LETTER}])(?:{alternation})(?![{_LETTER}])", digits[start:end], re.IGNORECASE)
    if not found:
        return None
    value = found.group()
    return declared["pieceId"], (value[0].upper() + value[1:] if value == value.lower() else value), start + found.start(), start + found.end()


class FallbackReader:
    """The reader with no model: URL, handle, phone and money shapes, the pack's patterns and its routing words, and pointing.
    It places what it can read and never claims what it cannot: a shape it cannot read is an UNCLEAR mention, free text it
    routes by keyword is only INFERRED, and only a piece the customer pointed at takes the customer's words as STATED.
    With no piece pointed at it also guesses the business kind (only from the words the pack declares) and a place after 'in',
    'at' or 'near'; both are INFERRED, so the customer confirms them on the board. It is a stopgap for when no model is available."""

    def read(
        self,
        *,
        message: str,
        pointed_piece_id: str | None,
        piece_states: Mapping[str, Mapping[str, Any]],
        pack: Mapping[str, Any],
        observations: Sequence[Mapping[str, Any]] = (),
        turn_id: str = "turn",
    ) -> dict[str, Any]:
        checks = load_checks()
        induction = pack["induction"]
        pieces = {piece["pieceId"]: piece for piece in induction["pieces"]}
        text = message if isinstance(message, str) else ""
        injected = find_injections(text)
        digits = to_ascii_digits(_mask(text, injected))
        sentences = _sentences(digits)
        facts: dict[str, dict[str, Any]] = {}
        unrouted: list[dict[str, Any]] = []
        claimed: set[int] = set()

        def sentence_index(position: int) -> int:
            return next((i for i, (start, end) in enumerate(sentences) if start <= position < end), -1)

        def add(piece_id: str, value: str | None, status: str, confidence: float, start: int, end: int) -> None:
            if piece_id in facts or end <= start:
                return
            quote = text[start:end][:MAX_QUOTE]
            if value and pieces.get(piece_id, {}).get("shape") is None:
                value = summarise(piece_id, value, MAX_VALUE)
            elif value and status == "STATED" and pieces.get(piece_id, {}).get("shape") == "place":
                value = clean_place(value)
            facts[piece_id] = {
                "pieceId": piece_id,
                "value": _clip(value.strip(), MAX_VALUE) if value else None,
                "status": status,
                "confidence": confidence,
                "evidence": {"quote": quote, "span": [start, start + len(quote)], "sourceRef": None},
                "checks": [],
                "conflictsWith": None,
            }

        pointed = pieces.get(pointed_piece_id) if pointed_piece_id else None
        for shape, pattern in checks.extractors.items():
            targets = [piece for piece in pieces.values() if piece["shape"] == shape]
            found = pattern.search(digits)
            if not found:
                continue
            start, end = _trim(digits, *found.span())
            while end > start and digits[end - 1] in _PUNCTUATION_TAIL and shape in ("url", "handle", "phone"):
                end -= 1
            if pointed and pointed["shape"] == shape:
                target = pointed
            elif len(targets) == 1:
                target = targets[0]
            else:
                unrouted.append({"quote": _clip(text[start:end], MAX_NOTE_QUOTE), "reason": "AMBIGUOUS_PIECE"})
                continue
            add(target["pieceId"], text[start:end], "STATED", 0.8, start, end)
            claimed.add(sentence_index(start))
        for rule in induction.get("extraction", []):
            if rule["pieceId"] in facts:
                continue
            pattern = re.compile(rule["pattern"], re.IGNORECASE)
            for index, (start, end) in enumerate(sentences):
                found = pattern.search(digits, start, end)
                if found and found.group("value").strip(" ,"):
                    value_start, value_end = _trim(digits, *found.span("value"))
                    quote_start, quote_end = _trim(digits, *found.span())
                    add(
                        rule["pieceId"],
                        text[value_start:value_end].strip(" ,"),
                        rule["status"],
                        0.7 if rule["status"] == "STATED" else 0.4,
                        quote_start,
                        quote_end,
                    )
                    claimed.add(index)
                    break
        declined = 0 < len(text.strip()) <= checks.skip_maximum and any(pattern.search(text) for pattern in checks.skip)
        if pointed and declined:
            pass
        elif pointed and pointed["pieceId"] not in facts:
            if pointed["shape"] in checks.extractors:
                runs = _runs(sentences, text)
                if runs:
                    start, end = max(runs, key=lambda run: run[1] - run[0])
                    add(pointed["pieceId"], None, "UNCLEAR", 0.3, start, end)
            else:
                runs = _runs([span for i, span in enumerate(sentences) if i not in claimed], text)
                if runs:
                    start, end = max(runs, key=lambda run: run[1] - run[0])
                    add(pointed["pieceId"], text[start:end], "STATED", 0.5, start, end)
        elif not pointed:
            place_piece = load_checks().place["pieceId"]
            places: list[tuple[str, int, int, int]] = []
            for index, (start, end) in enumerate(sentences):
                kind = _read_kind(pack, digits, start, end)
                if kind and kind[0] in pieces and pieces[kind[0]]["shape"] is None:
                    add(kind[0], kind[1], "INFERRED", 0.4, kind[2], kind[3])
                    claimed.add(index)
                if place_piece in pieces and place_piece not in facts and pieces[place_piece]["shape"] == "place":
                    places += [(*candidate, index) for candidate in _read_places(digits, start, end)]
            if places:
                value, place_start, place_end, place_index = max(places, key=lambda candidate: _place_score(candidate[0]))
                add(place_piece, value, "INFERRED", 0.4, place_start, place_end)
                claimed.add(place_index)
            routes = [(route["pieceId"], [re.compile(k, re.IGNORECASE) for k in route["keywords"]]) for route in induction.get("routing", [])]
            for index, (start, end) in enumerate(sentences):
                segment = digits[start:end]
                routed = False
                for piece_id, patterns in routes:
                    if piece_id in facts or not any(p.search(segment) for p in patterns):
                        continue
                    if pieces[piece_id]["shape"] is not None:
                        add(piece_id, None, "UNCLEAR", 0.3, start, end)
                    else:
                        add(piece_id, text[start:end], "INFERRED", 0.4, start, end)
                    routed = True
                    break
                if not routed and index not in claimed:
                    unrouted.append({"quote": _clip(text[start:end], MAX_NOTE_QUOTE), "reason": "NO_PIECE"})
        return {
            "schemaVersion": RESULT_SCHEMA_VERSION,
            "turnId": turn_id,
            "pointedPieceId": pointed_piece_id,
            "facts": list(facts.values()),
            "unrouted": unrouted[:MAX_NOTES],
            "refused": [_refusal(text[s:e], "MESSAGE", None) for s, e in injected][:MAX_NOTES],
            "nextQuestion": None,
        }


class PrecomputedReader:
    """A reader whose model call already happened (the tool loop's `llm.complete` result), handed back as its raw result."""

    def __init__(self, result: Mapping[str, Any]) -> None:
        self._result = result

    def read(self, **_: Any) -> Mapping[str, Any]:
        return self._result


class FailedReader:
    """A reader whose model call failed in the tool loop: a timeout, an exhausted budget, or an unusable answer."""

    def __init__(self, reason: str) -> None:
        if reason not in WAIT_REASONS:
            raise ValueError("DMA_READER_FAILURE_INVALID")
        self._reason = reason

    def read(self, **_: Any) -> Mapping[str, Any]:
        if self._reason == "INVALID":
            raise UnderstandingInvalid("UNDERSTANDING_RESULT_INVALID")
        raise ReaderUnavailable(self._reason)


def _observation(entry: Any, index: int) -> dict[str, Any] | None:
    if not isinstance(entry, Mapping) or not isinstance(entry.get("text"), str) or not entry["text"].strip():
        return None
    reference = entry.get("observationId")
    return {
        "observationId": reference if isinstance(reference, str) and reference else f"obs_{index}",
        "text": entry["text"][:MAX_MESSAGE],
        "pieceId": entry.get("pieceId") if isinstance(entry.get("pieceId"), str) else None,
        "value": entry.get("value") if isinstance(entry.get("value"), str) else None,
        "quote": entry.get("quote") if isinstance(entry.get("quote"), str) else None,
    }


REGISTRATION_PIECES = {"name": "name", "type": "kind"}
REGISTRATION_SOURCE_KEY = "REGISTRATION"
REGISTRATION_EVIDENCE_REF = "registration"
MAX_REGISTERED_TEXT = 160


def registered_pieces(payload: Mapping[str, Any]) -> dict[str, str]:
    """The business name and kind of business the customer typed when registering, by the piece each one fills.

    They are the customer's own words and so untrusted data: plain inert text, clamped, and dropped whole when the text tries to give the agent
    an instruction. Anything else in `registeredBusiness` is ignored."""
    registered = payload.get("registeredBusiness")
    if not isinstance(registered, Mapping):
        return {}
    found: dict[str, str] = {}
    for key, piece_id in REGISTRATION_PIECES.items():
        raw = registered.get(key)
        text = plain_text(raw, MAX_REGISTERED_TEXT) if isinstance(raw, str) else ""
        if text and not find_injections(text):
            found[piece_id] = text
    return found


def _place_registered(pieces: Mapping[str, Any], states: dict[str, dict[str, Any]], registered: Mapping[str, str]) -> list[str]:
    """What the customer typed at registration is told, not confirmed: TOLD with its source line, never over a value already in place.
    Returns the pieces placed now, so the first reply can say so once."""
    placed: list[str] = []
    for piece_id, value in registered.items():
        state = states.get(piece_id)
        if piece_id not in pieces or state is None or state["value"] or state["state"] not in ("WAIT", "ASKING", "MISSING"):
            continue
        if is_declined(state, REGISTRATION_SOURCE_KEY, value):
            continue
        state.update(
            state="TOLD",
            value=value,
            basis="STATED",
            evidenceRef=REGISTRATION_EVIDENCE_REF,
            sourceKey=REGISTRATION_SOURCE_KEY,
            pending=None,
            asked=False,
        )
        placed.append(piece_id)
    return placed


def _next_question(pack: Mapping[str, Any], states: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    """One question: a contradiction first (asked once), then what we need, then what is still unread, then an optional piece once."""
    pieces = pack["induction"]["pieces"]
    if all(state["state"] == "WAIT" for state in states.values()):
        return None
    ordered: list[tuple[dict[str, Any], str]] = []
    ordered += [(p, "ask.check." + p["pieceId"]) for p in pieces if states[p["pieceId"]]["state"] == "CHECK" and not states[p["pieceId"]]["asked"]]
    asking = [p for p in pieces if states[p["pieceId"]]["state"] == "ASKING"]
    ordered += [(p, "ask.reason." + p["pieceId"]) for p in sorted(asking, key=lambda piece: not piece["needed"])]
    ordered += [(p, "ask.reason." + p["pieceId"]) for p in pieces if states[p["pieceId"]]["state"] == "WAIT" and not p["optional"]]
    ordered += [(p, "ask.reason." + p["pieceId"]) for p in pieces if states[p["pieceId"]]["state"] == "MISSING" and not states[p["pieceId"]]["asked"]]
    if not ordered:
        return None
    piece, reason_key = ordered[0]
    if states[piece["pieceId"]]["state"] in ("CHECK", "MISSING"):
        states[piece["pieceId"]]["asked"] = True
    return {"pieceId": piece["pieceId"], "reasonKey": reason_key, "skippable": bool(piece["optional"])}


def _answer_tile(piece: Mapping[str, Any], states: dict[str, dict[str, Any]], answer: str, text: str, turn_id: str) -> dict[str, Any]:
    """A bare yes or no about one pointed tile (WC-221 G-02, G-25). The words are never the tile's value.

    A yes on a tile the agent only found (SEEN) confirms it: CONFIRMED, basis STATED, the value and its evidence unchanged. A no clears whatever
    the tile held (nothing wrong stays) and asks again. A yes on a tile already told or confirmed changes nothing. With no value on the tile,
    a yes or a no only asks for words; a no on an optional tile leaves it out."""
    piece_id = piece["pieceId"]
    state = states[piece_id]
    reference = f"{turn_id}:answer"[:64]
    held = bool(state["value"]) and state["state"] in ("SEEN", "TOLD", "CHECK", "CONFIRMED")
    again = {"pieceId": piece_id, "reasonKey": "ask.reason." + piece_id, "skippable": bool(piece["optional"])}
    done: dict[str, Any] = {"result": "NEEDS_WORDS", "landed": [], "learning": [], "accepted": [], "facts": [], "question": None}
    if answer == "UNSURE":
        done.update(result="UNSURE", question=again)
    elif answer == "YES" and held and state["state"] == "SEEN":
        evidence = state["evidenceRef"] or reference
        state.update(state="CONFIRMED", basis="STATED", evidenceRef=evidence, sourceKey="CONFIRMED", pending=None, asked=False)
        quote = _clip(text.strip(), MAX_QUOTE)
        start = len(text) - len(text.lstrip())
        done.update(
            result="CONFIRMED",
            landed=[piece_id],
            accepted=[{"pieceId": piece_id, "status": "STATED", "state": "CONFIRMED", "evidenceRef": evidence}],
            facts=[
                {
                    "pieceId": piece_id,
                    "value": state["value"],
                    "status": "STATED",
                    "confidence": 0.9,
                    "evidence": {"quote": quote, "span": [start, start + len(quote)], "sourceRef": None},
                    "checks": [],
                    "conflictsWith": None,
                }
            ],
        )
    elif answer == "YES" and held and state["state"] != "CHECK":
        done.update(result="ALREADY")
    elif answer == "NO" and held:
        done["learning"].append(
            {
                "signal": "CORRECTION",
                "pieceId": piece_id,
                "turnId": turn_id,
                "previousEvidenceRef": state["evidenceRef"],
                "evidenceRef": reference,
                "previousBasis": state["basis"],
            }
        )
        declined = (state["sourceKey"] or state["basis"], state["value"])
        state.update(empty_state())
        state["state"] = "ASKING"
        remember(state, [declined])
        done.update(result="CLEARED", question=again)
    elif answer == "NO" and piece["optional"] and state["state"] in ("WAIT", "ASKING", "MISSING"):
        state.update(state="MISSING", asked=True)
        done.update(result="SKIPPED")
    else:
        if state["state"] == "WAIT":
            state.update(state="ASKING", asked=False)
        done.update(question=again)
    return done


def _answer_choice(
    piece: Mapping[str, Any], states: dict[str, dict[str, Any]], options: Sequence[Mapping[str, Any]], answer: tuple[str, int | None], text: str, turn_id: str
) -> dict[str, Any]:
    """The customer's answer to the top-three question (WC222-R008). Their choice confirms that tile with the chosen address; none of these
    declines every page offered (remembered, so none comes back) and the tile waits for a link; an unclear answer changes nothing."""
    kind, index = answer
    piece_id = piece["pieceId"]
    state = states[piece_id]
    reference = f"{turn_id}:choice"[:64]
    done: dict[str, Any] = {"result": kind, "pieceId": piece_id, "value": None, "landed": [], "accepted": [], "learning": [], "facts": []}
    if kind == CHOSEN and index is not None:
        value = options[index]["value"]
        state.update(state="CONFIRMED", value=value, basis="STATED", evidenceRef=reference, sourceKey="CONFIRMED", pending=None, asked=False)
        quote = _clip(text.strip(), MAX_QUOTE)
        start = len(text) - len(text.lstrip())
        done.update(
            value=value,
            landed=[piece_id],
            accepted=[{"pieceId": piece_id, "status": "STATED", "state": "CONFIRMED", "evidenceRef": reference}],
            facts=[
                {
                    "pieceId": piece_id,
                    "value": value,
                    "status": "STATED",
                    "confidence": 0.9,
                    "evidence": {"quote": quote, "span": [start, start + len(quote)], "sourceRef": None},
                    "checks": [],
                    "conflictsWith": None,
                }
            ],
        )
    elif kind == NONE:
        if state["value"]:
            done["learning"].append(
                {
                    "signal": "CORRECTION",
                    "pieceId": piece_id,
                    "turnId": turn_id,
                    "previousEvidenceRef": state["evidenceRef"],
                    "evidenceRef": reference,
                    "previousBasis": state["basis"],
                }
            )
        state.update(empty_state())
        state["state"] = "ASKING"
        remember(state, [(CANDIDATE_SOURCE, option["value"]) for option in options])
    return done


def _candidate_value(piece: Mapping[str, Any], url: str) -> str | None:
    """What a tile would hold for a page offered as a choice: the address itself, or the handle where the tile takes a handle. None if it cannot be used."""
    address = url.strip()
    if not run_check("url.shape", address)["ok"] or find_injections(address):
        return None
    shape = piece.get("shape")
    if shape == "handle":
        path = re.sub(r"^(?:https?://)?[^/]+/", "", address).split("?")[0].strip("/").split("/")[0]
        handle = "@" + path.lstrip("@")
        return handle if run_check("handle.shape", handle)["ok"] else None
    return address if shape in (None, "url") else None


def _open_choices(pack: Mapping[str, Any], states: Mapping[str, Mapping[str, Any]], candidates: Any) -> dict[str, list[dict[str, Any]]]:
    def accept(piece: Mapping[str, Any], label: str, url: str) -> str | None:
        return None if find_injections(label) else _candidate_value(piece, url)

    return normalise_candidates(candidates, pack["induction"]["pieces"], states, accept)


def _refuse_address(state: dict[str, Any], address: str) -> None:
    """The tile does not keep an address that cannot be read: it is emptied, asks again, and remembers the address as turned down."""
    if state["value"] or state["state"] not in ("WAIT", "ASKING", "MISSING"):
        state.update(empty_state())
    state["state"] = "ASKING"
    remember(state, [(None, address)])


def _note_unreadable(state: dict[str, Any], address: str) -> None:
    """An address that cannot be read is not placed; where the tile is empty it asks again and remembers the address as turned down."""
    if not state["value"] and state["state"] in ("WAIT", "ASKING", "MISSING"):
        state["state"] = "ASKING"
        remember(state, [(None, address)])


def _clear_unreadable_tiles(
    pieces: Mapping[str, Any], states: dict[str, dict[str, Any]], checks: Sequence[Mapping[str, Any]]
) -> list[dict[str, str]]:
    """A tile that already holds an address now reported as not found or not readable is emptied: such an address is never kept as a fact."""
    refused: list[dict[str, str]] = []
    for check in checks:
        for piece_id in pieces:
            state = states[piece_id]
            held = bool(state["value"]) and state["state"] in ("SEEN", "TOLD", "CHECK", "CONFIRMED")
            if check["pieceId"] in (None, piece_id) and held and same_address(check["address"], state["value"], strict=check["pieceId"] is None):
                _refuse_address(state, check["address"])
                refused.append({"pieceId": piece_id, "address": check["address"]})
    return refused


def _is_skip(text: str) -> bool:
    checks = load_checks()
    return 0 < len(text.strip()) <= checks.skip_maximum and any(pattern.search(text) for pattern in checks.skip)


def open_question_piece(pack: Mapping[str, Any], states: Mapping[str, Mapping[str, Any]]) -> str | None:
    """The piece of the question the customer is answering now (WC223-R002): a contradiction already put to them, else what the agent would
    have asked next from these piece states. The runtime may say it itself (`askedPieceId`); this is for when it does not."""
    for piece in pack["induction"]["pieces"]:
        state = states[piece["pieceId"]]
        if state["state"] == "CHECK" and state["asked"]:
            return piece["pieceId"]
    question = _next_question(pack, copy.deepcopy(dict(states)))
    return question["pieceId"] if question else None


def _bare_answer(piece: Mapping[str, Any], state: Mapping[str, Any], facts: list[dict[str, Any]], message: str, *, rules: bool) -> None:
    """WC223-R002: a plain reply to the question just asked is the answer for that tile, with no model needed. A place is cleaned, a text tile is
    summarised in the customer's words; the fact is STATED (told by the customer) and goes through the same checks as every other fact."""
    piece_id = piece["pieceId"]
    if piece["shape"] not in (None, "place") or state["state"] not in ("WAIT", "ASKING", "MISSING", "SEEN"):
        return
    if rules:
        # A message that gives another detail of its own (a link, a number, a place after "in") is not a bare answer; the reader's facts stand.
        place_piece = load_checks().place["pieceId"]
        if any(
            fact["pieceId"] != piece_id and (fact["status"] in ("STATED", "OBSERVED") or (fact["status"] == "INFERRED" and fact["pieceId"] == place_piece))
            for fact in facts
        ):
            return
    if not is_plain_answer(message, bare=reply_word(message), skipping=_is_skip(message)):
        return
    quote = message.strip()[:MAX_QUOTE]
    guess = next((f for f in facts if rules and piece["shape"] == "place" and f["pieceId"] == piece_id and f["status"] == "INFERRED" and f["value"]), None)
    if guess is not None:
        # The reader already cut the place out of the sentence ("in Viman Nagar, Pune"); the customer's reply to the question makes it told.
        said, quote = clean_place(guess["value"]), (guess["evidence"] or {}).get("quote") or quote
    else:
        said = clean_place(message) if piece["shape"] == "place" else summarise(piece_id, message, MAX_VALUE)
    if not said or not fits_piece(piece_id, said):
        return
    if rules:
        # The customer was answering one question: what the reader guessed for another tile from the same few words is not kept.
        facts[:] = [fact for fact in facts if fact["status"] != "INFERRED" and not (fact["pieceId"] == piece_id and fact["status"] == "UNCLEAR")]
    if any(fact["pieceId"] == piece_id for fact in facts) or len(facts) >= MAX_FACTS:
        return
    facts.append(
        {
            "pieceId": piece_id,
            "status": "STATED",
            "value": said,
            "confidence": 0.6,
            "evidence": {"quote": quote, "sourceRef": None},
            "conflictsWith": None,
        }
    )


def _answer_check(pack: Mapping[str, Any], piece: Mapping[str, Any], state: dict[str, Any], message: str, turn_id: str) -> dict[str, Any] | None:
    """The customer's short answer to a contradiction or a concern put to them (WC223-R003). One answer settles the tile for good: it is CONFIRMED
    by the customer's choice and is never asked about again. Returns None when the words are not such an answer, so they are read as usual.

    A concern (a suggestion or a doubt the agent raised): yes takes the suggestion, or keeps the value when there is none; no keeps the customer's
    value when there is a suggestion, or removes it when there is none; other words are the corrected value. A name that differs from the one held:
    1 or 2 (registered or typed, first or second), either name in words, or any other name the customer gives."""
    if len(message.split()) > maximum_check_words():
        return None
    piece_id = piece["pieceId"]
    concern = state["sourceKey"] == CONCERN_SOURCE
    held = state["value"]
    other = state["pending"]["value"] if state["pending"] else None
    bare = reply_word(message)
    side = choice_side(message)
    keep = take = clear = False
    new: str | None = None
    if bare in ("YES", "NO"):
        if not concern:
            return None
        if other:
            take, keep = bare == "YES", bare == "NO"
        else:
            keep, clear = bare == "YES", bare == "NO"
    elif bare is not None or not held:
        return None
    elif side is not None and other:
        take, keep = side == "second", side == "first"
    elif piece["shape"] in (None, "place") and is_plain_answer(message, bare=None, skipping=_is_skip(message)):
        said = clean_place(message) if piece["shape"] == "place" else summarise(piece_id, message, MAX_VALUE)
        if values_match(piece, said, held):
            keep = True
        elif other and values_match(piece, said, other):
            take = True
        elif (concern or is_choice_piece(piece_id)) and fits_piece(piece_id, said) and not [check for check in shape_checks(piece, said, pack) if not check["ok"]]:
            new = said
        else:
            return None
    else:
        return None
    reference = f"{turn_id}{CHOICE_MARKER}"[:64]
    done: dict[str, Any] = {"landed": [], "accepted": [], "learning": [], "facts": [], "answered": None}
    previous = {"signal": "CORRECTION", "pieceId": piece_id, "turnId": turn_id, "previousEvidenceRef": state["evidenceRef"], "evidenceRef": reference}
    if clear:
        done["learning"].append({**previous, "previousBasis": state["basis"]})
        declined = (CONCERN_SOURCE, held)
        state.update(empty_state())
        state["state"] = "ASKING"
        remember(state, [declined])
        done["answered"] = {"pieceId": piece_id, "answer": "NO", "result": "CLEARED"}
        return done
    value = held if keep else other if take else new
    if value != held:
        done["learning"].append({**previous, "previousBasis": state["basis"]})
    state.update(state="CONFIRMED", value=value, basis="STATED", evidenceRef=reference, sourceKey="CONFIRMED", pending=None, asked=False)
    quote = _clip(message.strip(), MAX_QUOTE)
    start = len(message) - len(message.lstrip())
    done.update(
        landed=[piece_id],
        accepted=[{"pieceId": piece_id, "status": "STATED", "state": "CONFIRMED", "evidenceRef": reference}],
        facts=[
            {
                "pieceId": piece_id,
                "value": value,
                "status": "STATED",
                "confidence": 0.9,
                "evidence": {"quote": quote, "span": [start, start + len(quote)], "sourceRef": None},
                "checks": [],
                "conflictsWith": None,
            }
        ],
        answered={"pieceId": piece_id, "answer": "YES", "result": "CONFIRMED"},
    )
    return done


def _raise_concern(
    pack: Mapping[str, Any], pieces: Mapping[str, Any], states: dict[str, dict[str, Any]], concern: Mapping[str, Any], turn_id: str
) -> dict[str, Any] | None:
    """WC223-R003: a concern the model raised about a detail the customer gave becomes the one question of the turn. The tile keeps the customer's
    value and waits (CHECK) for their word; a suggestion is held as the pending value. A detail the customer already settled is not raised again."""
    piece = pieces.get(concern["pieceId"])
    state = states.get(concern["pieceId"])
    if piece is None or state is None or state["state"] not in ("TOLD", "SEEN") or not state["value"] or is_reconciled(state):
        return None
    reason = plain_text(concern["reason"], MAX_CONCERN_TEXT)
    suggestion = plain_text(concern["suggestion"] or "", MAX_VALUE)
    if not reason or find_injections(reason) or find_injections(suggestion):
        return None
    if suggestion and (values_match(piece, suggestion, state["value"]) or [check for check in shape_checks(piece, suggestion, pack) if not check["ok"]]):
        suggestion = ""
    held = state["value"]
    pending = {"value": suggestion, "evidenceRef": f"{turn_id}:concern"[:64], "basis": "STATED"} if suggestion else None
    state.update(state="CHECK", pending=pending, sourceKey=CONCERN_SOURCE, asked=True)
    return {
        "pieceId": piece["pieceId"],
        "kind": concern["kind"],
        "value": held,
        "other": suggestion,
        "reason": reason,
        "suggestion": suggestion or None,
        "registered": False,
    }


def understand_turn(
    pack: Mapping[str, Any],
    message: str,
    piece_states: Mapping[str, Any] | None,
    *,
    turn_id: str,
    pointed_piece_id: str | None = None,
    observations: Sequence[Mapping[str, Any]] = (),
    reader: Reader | None = None,
    registered: Mapping[str, str] | None = None,
    page_candidates: Any = None,
    address_checks: Any = None,
    model_choice: Any = None,
    asked_piece_id: str | None = None,
) -> dict[str, Any]:
    """One customer message in, the new piece states out. Pure and deterministic given the reader's raw result.

    `registered` (piece id to the customer's own registration text) is placed as told before the words are read, so what was typed at
    registration is neither asked again nor read over; see `registered_pieces`.

    `page_candidates` (piece id to the pages or listings that match the business), `address_checks` (observation results for addresses the customer
    gave) and `model_choice` (the model's reading of the answer to the top-three question) are described in `address_choice`: a choice is only
    ever made by the customer, and an address that could not be read is never placed (`unreadable` in the outcome).

    `asked_piece_id` is the piece of the question the customer is answering (WC223-R002); without it, it is derived from the piece states. With no
    model reading the words, a plain reply to that question is the answer for that piece. The model's `answeredPieceId` says the same when a model
    read the words, and its `concerns` become the one exception question of the turn (`exception` in the outcome).

    Returns `status` UNDERSTOOD or WAIT (rule 4), `pieceStates` (a complete map), `accepted`, `dropped`, `unrouted`, `refused`,
    `recent` {landed, found, completed}, `nextQuestion`, `unclear`, `unreadable`, `choice`, `answered`, `exception` and `learning` (corrections, for the caller to record)."""
    induction = pack["induction"]
    pieces = {piece["pieceId"]: piece for piece in induction["pieces"]}
    states = normalised_states(pack, piece_states)
    fresh = all(state["state"] == "WAIT" for state in states.values())
    # What the agent would have asked after the last turn; the same question again must say why (G-05).
    previous_question = _next_question(pack, copy.deepcopy(states))
    asked = None if fresh else asked_piece_id if asked_piece_id in pieces else open_question_piece(pack, states)
    from_registration = _place_registered(pieces, states, registered or {})
    reported = unreadable_checks(address_checks)
    unreadable = _clear_unreadable_tiles(pieces, states, reported)
    before = copy.deepcopy(states)
    pointed = pointed_piece_id if pointed_piece_id in pieces else None
    text = (message if isinstance(message, str) else "")[:MAX_MESSAGE]
    refused: list[dict[str, Any]] = []
    spans = find_injections(text)
    refused += [_refusal(text[s:e], "MESSAGE", None) for s, e in spans]
    safe = _mask(text, spans)
    usable: dict[str, dict[str, Any]] = {}
    for index, entry in enumerate(observations):
        observation = _observation(entry, index)
        if observation is None:
            continue
        hostile = find_injections(observation["text"])
        if hostile:
            refused.append(_refusal(observation["text"][hostile[0][0] : hostile[0][1]], "OBSERVATION", observation["observationId"]))
            continue
        usable[observation["observationId"]] = observation

    def finish(status: str, wait_reason: str | None, **parts: Any) -> dict[str, Any]:
        return {
            "schemaVersion": RESULT_SCHEMA_VERSION,
            "turnId": turn_id,
            "status": status,
            "waitReason": wait_reason,
            "pointedPieceId": pointed,
            "accepted": [],
            "dropped": [],
            "unrouted": [],
            "refused": refused[:MAX_NOTES],
            "unclear": [],
            "unreadable": unreadable,
            "exception": None,
            "answered": None,
            "choice": None,
            "learning": [],
            "recent": {"landed": [], "found": [], "completed": []},
            **parts,
        }

    def wait(reason: str) -> dict[str, Any]:
        question = {"pieceId": pointed, "reasonKey": "ask.again", "skippable": False}
        return _with_result(finish("WAIT", reason, pieceStates=before, nextQuestion=question, choice=choice_view()), [])

    open_choices = _open_choices(pack, states, page_candidates)
    target = choice_target(open_choices, pointed)
    choice_done: dict[str, Any] | None = None

    def choice_view() -> dict[str, Any] | None:
        """What the choice question needs said this turn: the answer just given, and the next choice still open (one question at a time)."""
        remaining = _open_choices(pack, states, page_candidates)
        asking = next(iter(remaining), None)
        snapshot = choice_done
        answered = {key: snapshot[key] for key in ("pieceId", "result", "value")} if snapshot is not None else None
        if answered is None and asking is None:
            return None
        return {"answered": answered, "ask": {"pieceId": asking, "options": remaining[asking]} if asking else None}

    # WC222-R008: with a choice open, a short answer (a number, a name, none of these) is the customer's choice, never a value for a tile.
    # The model's reading of the answer (read after its result is validated) goes first; these rules are the fallback.
    model_said = model_pick(model_choice, target, open_choices[target]) if target and model_choice is not None else None
    if target and model_said is None and not usable:
        said = read_answer(safe, open_choices[target], reply_word(safe))
        if said is not None:
            choice_done = _answer_choice(pieces[target], states, open_choices[target], said, text, turn_id)
            return _with_result(
                finish(
                    "UNDERSTOOD",
                    None,
                    pieceStates=states,
                    accepted=choice_done["accepted"],
                    learning=choice_done["learning"],
                    recent={
                        "landed": list(dict.fromkeys([*from_registration, *choice_done["landed"]])),
                        "found": [],
                        "completed": sorted(completed_categories(pack, states) - completed_categories(pack, before)),
                    },
                    nextQuestion=_next_question(pack, states),
                    choice=choice_view(),
                    previousPieceId=previous_question["pieceId"] if previous_question else None,
                ),
                choice_done["facts"],
            )

    # WC223-R003: a short answer to a contradiction or a concern already put to the customer settles that tile (rules path; a model reads its own).
    check_piece = next((piece_id for piece_id in pieces if states[piece_id]["state"] == "CHECK" and states[piece_id]["asked"]), None)
    if (
        check_piece is not None
        and (reader is None or reply_word(safe) in ("YES", "NO") or choice_side(safe) is not None)
        # WC235-R007: a bare yes, no, 1 or 2 answers the question put to the customer whatever the model made of it; only free text defers to the model.
        and (not usable or reply_word(safe) in ("YES", "NO") or choice_side(safe) is not None)
        and pointed in (None, check_piece)
        and safe.strip()
    ):
        settled = _answer_check(pack, pieces[check_piece], states[check_piece], safe, turn_id)
        if settled is not None:
            return _with_result(
                finish(
                    "UNDERSTOOD",
                    None,
                    pieceStates=states,
                    accepted=settled["accepted"],
                    learning=settled["learning"],
                    recent={
                        "landed": list(dict.fromkeys([*from_registration, *settled["landed"]])),
                        "found": [],
                        "completed": sorted(completed_categories(pack, states) - completed_categories(pack, before)),
                    },
                    nextQuestion=_next_question(pack, states),
                    answered=settled["answered"],
                    choice=choice_view(),
                    previousPieceId=previous_question["pieceId"] if previous_question else None,
                ),
                settled["facts"],
            )

    # G-02, G-25: a bare yes or no about a pointed tile answers that tile; it is never read as the tile's value.
    answer = reply_word(safe) if pointed and not usable else None
    if answer is not None and pointed:
        holds_value = bool(states[pointed]["value"]) and states[pointed]["state"] in ("SEEN", "TOLD", "CHECK", "CONFIRMED")
        skipping = 0 < len(text.strip()) <= load_checks().skip_maximum and any(pattern.search(text) for pattern in load_checks().skip)
        if holds_value or not skipping:
            done = _answer_tile(pieces[pointed], states, answer, text, turn_id)
            completed_now = sorted(completed_categories(pack, states) - completed_categories(pack, before))
            return _with_result(
                finish(
                    "UNDERSTOOD",
                    None,
                    pieceStates=states,
                    accepted=done["accepted"],
                    learning=done["learning"],
                    recent={
                        "landed": list(dict.fromkeys([*from_registration, *done["landed"]])),
                        "found": [],
                        "completed": completed_now,
                    },
                    nextQuestion=done["question"] or _next_question(pack, states),
                    answered={"pieceId": pointed, "answer": answer, "result": done["result"]},
                    choice=choice_view(),
                    previousPieceId=previous_question["pieceId"] if previous_question else None,
                ),
                done["facts"],
            )

    raw: Mapping[str, Any] = {"schemaVersion": RESULT_SCHEMA_VERSION, "facts": []}
    if safe.strip() or usable:
        try:
            raw = (reader or FallbackReader()).read(
                message=safe,
                pointed_piece_id=pointed,
                piece_states=copy.deepcopy(before),
                pack=pack,
                observations=tuple(usable.values()),
                turn_id=turn_id,
            )
            result = validate_understanding_result(raw)
        except ReaderUnavailable as error:
            return wait(error.reason)
        except TimeoutError:
            return wait("TIMEOUT")
        except UnderstandingInvalid:
            return wait("INVALID")
    else:
        result = validate_understanding_result(raw)

    answering = result["answeredPieceId"] if result["answeredPieceId"] in pieces else (asked if reader is None else None)
    if answering is not None and pointed in (None, answering) and safe.strip():
        _bare_answer(pieces[answering], states[answering], result["facts"], safe, rules=reader is None)

    if target and model_said is not None and len(safe.split()) <= MAXIMUM_ANSWER_WORDS:
        choice_done = _answer_choice(pieces[target], states, open_choices[target], model_said, text, turn_id)

    dropped: list[dict[str, Any]] = []
    unrouted: list[dict[str, Any]] = list(result["unrouted"])
    unclear: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    for index, fact in enumerate(result["facts"]):
        piece = pieces.get(fact["pieceId"])
        evidence = fact["evidence"] or {"quote": "", "sourceRef": None}
        quote, source_ref = evidence["quote"], evidence["sourceRef"]
        if piece is None:
            dropped.append({"pieceId": fact["pieceId"][:32], "reason": "UNKNOWN_PIECE"})
            continue
        observation = usable.get(source_ref) if source_ref else None
        status = fact["status"]
        if not quote.strip():
            dropped.append({"pieceId": piece["pieceId"], "reason": "NO_QUOTE"})
            continue
        in_message = quote in safe
        if status == "OBSERVED":
            grounded = observation is not None and quote in observation["text"]
        elif status == "INFERRED":
            grounded = in_message or (observation is not None and quote in observation["text"])
        else:
            grounded = in_message
        if not grounded:
            dropped.append({"pieceId": piece["pieceId"], "reason": "INJECTION" if quote in text and not in_message else "NO_QUOTE"})
            continue
        value = plain_text(fact["value"] or "", MAX_VALUE)
        checks: list[dict[str, Any]] = []
        reason: str | None = None
        if status != "UNCLEAR" and not value:
            status, reason = "UNCLEAR", "NO_VALUE"
        elif status not in ("UNCLEAR", "OBSERVED") and reply_word(value) is not None:
            status, reason = "UNCLEAR", "NOT_A_VALUE"
        elif status != "UNCLEAR":
            checks = shape_checks(piece, value, pack)
            failed = [check for check in checks if not check["ok"]]
            if failed:
                status, reason = "UNCLEAR", failed[0]["reason"]
        if status == "UNCLEAR":
            unclear.append({"pieceId": piece["pieceId"], "reason": reason or "UNCLEAR"})
        source_text = safe if in_message else (observation["text"] if observation else safe)
        start = max(source_text.find(quote), 0)
        candidates.append(
            {
                "pieceId": piece["pieceId"],
                "status": status,
                "value": value or None,
                "evidenceRef": f"{turn_id}:{index}"[:64],
                "checks": checks,
                "confidence": fact["confidence"],
                "quote": quote,
                "span": [start, start + len(quote)],
                "sourceRef": source_ref if observation and not in_message else None,
                "conflictsWith": None,
            }
        )
    for observation in usable.values():
        piece = pieces.get(observation["pieceId"] or "")
        if piece is None or not observation["value"]:
            continue
        quote = observation["quote"] or observation["value"]
        if quote not in observation["text"]:
            dropped.append({"pieceId": piece["pieceId"], "reason": "NO_QUOTE"})
            continue
        value = plain_text(observation["value"], MAX_VALUE)
        checks = shape_checks(piece, value, pack)
        failed = [check for check in checks if not check["ok"]]
        if failed:
            unclear.append({"pieceId": piece["pieceId"], "reason": failed[0]["reason"]})
            continue
        start = observation["text"].find(quote)
        candidates.append(
            {
                "pieceId": piece["pieceId"],
                "status": "OBSERVED",
                "value": value,
                "evidenceRef": observation["observationId"][:64],
                "checks": checks,
                "confidence": 0.8,
                "quote": quote,
                "span": [start, start + len(quote)],
                "sourceRef": observation["observationId"],
                "conflictsWith": None,
            }
        )
    # WC222-R004: an address reported as not found or not readable is never placed, and the customer is asked for a correct one.
    # WC222-R007: a guess or an observed value the customer turned down for the tile is not proposed again from the same source.
    placeable: list[dict[str, Any]] = []
    for candidate in candidates:
        piece_id, value = candidate["pieceId"], candidate["value"]
        hit = next(
            (c for c in reported if value and c["pieceId"] in (None, piece_id) and same_address(c["address"], value, strict=c["pieceId"] is None)),
            None,
        )
        if hit is not None:
            _note_unreadable(states[piece_id], hit["address"])
            unreadable.append({"pieceId": piece_id, "address": hit["address"]})
        elif (
            candidate["sourceRef"] is not None
            and candidate["status"] in ("INFERRED", "OBSERVED")
            and is_declined(states[piece_id], candidate["status"], value)
        ):
            # Only what a page or reading brought up: a value the customer says again in their own words is theirs to say.
            dropped.append({"pieceId": piece_id, "reason": "DECLINED_BEFORE"})
        else:
            placeable.append(candidate)
    candidates = placeable
    for check in reported:
        said_piece = check["pieceId"]
        already = any(same_address(check["address"], entry["address"]) for entry in unreadable)
        if said_piece in pieces and not already and address_in_message(check["address"], safe):
            _note_unreadable(states[said_piece], check["address"])
            unreadable.append({"pieceId": said_piece, "address": check["address"]})
    candidates.sort(key=lambda candidate: candidate["pieceId"] != pointed)

    landed: list[str] = []
    found: list[str] = []
    learning: list[dict[str, Any]] = []
    accepted: list[dict[str, Any]] = []
    if choice_done is not None:
        landed += choice_done["landed"]
        learning += choice_done["learning"]
        accepted += choice_done["accepted"]

    def place(state: dict[str, Any], new_state: str, value: str, basis: str, evidence_ref: str, source_key: str) -> None:
        state.update(state=new_state, value=value, basis=basis, evidenceRef=evidence_ref, sourceKey=source_key, pending=None, asked=False)

    def correction(state: dict[str, Any], candidate: dict[str, Any]) -> None:
        learning.append(
            {
                "signal": "CORRECTION",
                "pieceId": candidate["pieceId"],
                "turnId": turn_id,
                "previousEvidenceRef": state["evidenceRef"],
                "evidenceRef": candidate["evidenceRef"],
                "previousBasis": state["basis"],
            }
        )

    for candidate in candidates:
        piece = pieces[candidate["pieceId"]]
        state = states[candidate["pieceId"]]
        status, value, ref = candidate["status"], candidate["value"], candidate["evidenceRef"]
        has_value = state["state"] not in ("WAIT", "ASKING", "MISSING")
        known = bool(state["value"])
        if is_choice_piece(piece["pieceId"]) and is_reconciled(state) and value and not values_match(piece, state["value"] or "", value):
            # The customer already chose between the two names; a name read again does not reopen it.
            dropped.append({"pieceId": piece["pieceId"], "reason": "ALREADY_RECONCILED"})
            continue
        if status == "UNCLEAR":
            if state["state"] in ("WAIT", "MISSING"):
                state["state"], state["asked"] = "ASKING", False
            continue
        if status in ("STATED", "CONFLICT"):
            settled = "CONFIRMED" if piece["ownerOnly"] else "TOLD"
            pending = state["pending"]
            if status == "CONFLICT" and not (has_value and known):
                unclear.append({"pieceId": piece["pieceId"], "reason": "NO_EARLIER_VALUE"})
                continue
            if not has_value or not known:
                # Nothing earlier to contradict (or only the state word was kept by the caller): the customer's words stand.
                place(state, settled, value, "STATED", ref, "STATED")
                landed.append(piece["pieceId"])
            elif status == "STATED" and pending and values_match(piece, pending["value"], value):
                place(state, "CONFIRMED", value, "STATED", ref, "STATED" if pending["basis"] == "STATED" else "MATCHED")
                landed.append(piece["pieceId"])
            elif status == "STATED" and values_match(piece, state["value"], value):
                if state["state"] == "SEEN" or (state["state"] == "CHECK" and state["asked"]):
                    place(state, settled if state["state"] == "SEEN" else "CONFIRMED", value, "STATED", ref, "STATED")
                    landed.append(piece["pieceId"])
            elif status == "STATED" and state["state"] == "SEEN" and state["basis"] in ("INFERRED", "OBSERVED"):
                correction(state, candidate)
                place(state, settled, value, "STATED", ref, "STATED")
                landed.append(piece["pieceId"])
            else:
                correction(state, candidate)
                candidate["conflictsWith"] = state["evidenceRef"]
                state.update(state="CHECK", pending={"value": value, "evidenceRef": ref, "basis": "STATED"}, asked=False)
        elif status == "INFERRED":
            if (has_value and state["state"] != "SEEN") or (state["state"] == "SEEN" and state["basis"] == "OBSERVED"):
                unrouted.append({"quote": _clip(value or "", MAX_NOTE_QUOTE), "reason": "ALREADY_HAVE_VALUE"})
                continue
            if not (state["state"] == "SEEN" and values_match(piece, state["value"] or "", value or "")):
                place(state, "SEEN", value or "", "INFERRED", ref, "INFERRED")
                found.append(piece["pieceId"])
        else:
            if piece["ownerOnly"]:
                dropped.append({"pieceId": piece["pieceId"], "reason": "NOT_PUBLIC_PIECE"})
                continue
            told = state["state"] in ("TOLD", "CHECK") or (state["state"] == "CONFIRMED" and state["basis"] in ("STATED", None))
            if told and not known:
                continue
            if told:
                if values_match(piece, state["value"] or "", value or ""):
                    if state["state"] != "CONFIRMED":
                        landed.append(piece["pieceId"])
                    place(state, "CONFIRMED", state["value"], "STATED", state["evidenceRef"], "MATCHED")
                elif not (state["state"] == "CHECK" and state["pending"] and values_match(piece, state["pending"]["value"], value or "")):
                    candidate["conflictsWith"] = state["evidenceRef"]
                    state.update(state="CHECK", pending={"value": value, "evidenceRef": ref, "basis": "OBSERVED"}, sourceKey="CONFLICT", asked=False)
            else:
                place(state, "SEEN", value or "", "OBSERVED", ref, "OBSERVED")
                found.append(piece["pieceId"])
        accepted.append({"pieceId": piece["pieceId"], "status": status, "state": state["state"], "evidenceRef": ref})

    skip = load_checks()
    if (
        pointed
        and not any(candidate["pieceId"] == pointed for candidate in candidates)
        and 0 < len(text.strip()) <= skip.skip_maximum
        and any(pattern.search(text) for pattern in skip.skip)
    ):
        if pieces[pointed]["optional"] and states[pointed]["state"] in ("WAIT", "ASKING", "MISSING"):
            states[pointed].update(state="MISSING", asked=True)
        elif not pieces[pointed]["optional"]:
            unrouted.append({"quote": _clip(text.strip(), MAX_NOTE_QUOTE), "reason": "NOT_SKIPPABLE"})
    if accepted and fresh:
        for piece in induction["pieces"]:
            state = states[piece["pieceId"]]
            if state["state"] == "WAIT" and (piece["needed"] or piece["optional"]):
                state["state"] = "ASKING" if piece["needed"] else "MISSING"
    exception: dict[str, Any] | None = None
    for concern in result["concerns"]:
        exception = _raise_concern(pack, pieces, states, concern, turn_id)
        if exception is not None:
            break
    completed = sorted(completed_categories(pack, states) - completed_categories(pack, before))
    outcome = finish(
        "UNDERSTOOD",
        None,
        pieceStates=states,
        accepted=accepted,
        dropped=dropped[:MAX_NOTES],
        unrouted=unrouted[:MAX_NOTES],
        unclear=unclear[:MAX_NOTES],
        learning=learning,
        recent={"landed": list(dict.fromkeys([*from_registration, *landed])), "found": list(dict.fromkeys(found)), "completed": completed},
        nextQuestion=_next_question(pack, states),
        choice=choice_view(),
        previousPieceId=previous_question["pieceId"] if previous_question else None,
    )
    question = outcome["nextQuestion"]
    if exception is None and question and question["reasonKey"].startswith("ask.check.") and is_choice_piece(question["pieceId"]):
        # A name that differs from the one held is asked once, as a choice between the two names (WC223-R003).
        held_state = states[question["pieceId"]]
        if held_state["pending"] and held_state["value"]:
            exception = {
                "pieceId": question["pieceId"],
                "kind": "CHOICE",
                "value": held_state["value"],
                "other": held_state["pending"]["value"],
                "reason": "",
                "suggestion": None,
                "registered": held_state["evidenceRef"] == REGISTRATION_EVIDENCE_REF,
            }
    outcome["exception"] = exception
    facts = [
        *(choice_done["facts"] if choice_done is not None else []),
        *(
            {
                "pieceId": candidate["pieceId"],
                "value": candidate["value"],
                "status": candidate["status"],
                "confidence": candidate["confidence"],
                "evidence": {"quote": candidate["quote"], "span": candidate["span"], "sourceRef": candidate["sourceRef"]},
                "checks": candidate["checks"],
                "conflictsWith": candidate["conflictsWith"],
            }
            for candidate in candidates
        ),
    ]
    return _with_result(outcome, facts)


def _with_result(outcome: dict[str, Any], facts: list[dict[str, Any]]) -> dict[str, Any]:
    """The UnderstandingResult of section 6.3 as the rules left it: only facts that kept their quote, with the checks code ran."""
    outcome["result"] = {
        "schemaVersion": RESULT_SCHEMA_VERSION,
        "turnId": outcome["turnId"],
        "pointedPieceId": outcome["pointedPieceId"],
        "facts": facts,
        "unrouted": outcome["unrouted"],
        "refused": outcome["refused"],
        "nextQuestion": outcome["nextQuestion"],
    }
    return outcome


def confirmed_requirement_refs(pack: Mapping[str, Any], states: Mapping[str, Mapping[str, Any]]) -> set[str]:
    """A requirement is confirmed when every piece mapped to it is in place (an optional piece may be left unshared) and one is."""
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for piece in pack["induction"]["pieces"]:
        if piece.get("requirementRef"):
            grouped.setdefault(piece["requirementRef"], []).append(piece)
    confirmed = set()
    for reference, members in grouped.items():
        current = [states[piece["pieceId"]]["state"] for piece in members]
        settled = all(state == "CONFIRMED" or (state == "MISSING" and piece["optional"]) for state, piece in zip(current, members))
        if settled and "CONFIRMED" in current:
            confirmed.add(reference)
    return confirmed


def reader_from_payload(payload: Mapping[str, Any]) -> Reader | None:
    """The reader a payload implies: a failed model call, a model result already obtained, or none (the fallback reader)."""
    failure = payload.get("readerFailure")
    if failure is not None:
        if failure not in WAIT_REASONS:
            raise PuzzleDeclarationInvalid("DMA_UNDERSTANDING_PAYLOAD_INVALID")
        return FailedReader(failure)
    if payload.get("readerResult") is not None:
        return PrecomputedReader(payload["readerResult"])
    return None


def _from_payload_or_planner(payload: Mapping[str, Any], key: str) -> Any:
    """`candidates` and `addressChecks` come at the top of the payload or inside `planner`, the one context the Professional Runtime already forwards."""
    planner = payload.get("planner")
    return payload.get(key) if payload.get(key) is not None else planner.get(key) if isinstance(planner, Mapping) else None


def raw_choice(result: Any) -> Any:
    """The model's reading of the answer to the top-three question, if its raw result carries one (it is checked against the options before use)."""
    return result.get("choice") if isinstance(result, Mapping) else None


def understanding_requested(payload: Mapping[str, Any]) -> bool:
    """The AI Native induction turn is asked for by the Professional Runtime's flat fields: `pieceStates` and/or `pointedPieceId`."""
    return "pieceStates" in payload or payload.get("pointedPieceId") is not None


def run_payload_turn(payload: Mapping[str, Any]) -> dict[str, Any]:
    """The induction turn form: read the customer's words into the induction puzzle and declare it.

    Flat payload fields: `customerText`, `pointedPieceId` (nullable) and `pieceStates` (pieceId -> state word, or the full state
    this module returned). Optional, from the tool loop: `readerResult` (the model's raw result), `readerFailure` (TIMEOUT,
    INVALID or BUDGET_EXHAUSTED), `observations`, `turnId`, `domain`, `approved`."""
    states = payload.get("pieceStates")
    text = payload.get("customerText") or ""
    pointed = payload.get("pointedPieceId")
    observations = payload.get("observations") or ()
    if (
        (states is not None and not isinstance(states, Mapping))
        or not isinstance(text, str)
        or (pointed is not None and not isinstance(pointed, str))
        or not isinstance(observations, (list, tuple))
    ):
        raise PuzzleDeclarationInvalid("DMA_UNDERSTANDING_PAYLOAD_INVALID")
    pack = load_induction_pack(resolve_domain(payload)["domain"])
    asked = _from_payload_or_planner(payload, "askedPieceId")
    turn_id = payload.get("turnId")
    if not isinstance(turn_id, str) or not turn_id:
        digest = hashlib.sha256(json.dumps([text, states, pointed], sort_keys=True, default=str).encode("utf-8")).hexdigest()
        turn_id = f"turn_{digest[:16]}"
    outcome = understand_turn(
        pack,
        text,
        states,
        turn_id=turn_id[:64],
        pointed_piece_id=pointed,
        observations=observations,
        reader=reader_from_payload(payload),
        registered=registered_pieces(payload),
        page_candidates=_from_payload_or_planner(payload, "candidates"),
        address_checks=_from_payload_or_planner(payload, "addressChecks"),
        model_choice=raw_choice(payload.get("readerResult")),
        asked_piece_id=asked if isinstance(asked, str) else None,
    )
    phase = puzzle_phase(outcome["pieceStates"], approved=bool(payload.get("approved")))
    declaration = build_puzzle_declaration(pack, outcome["pieceStates"], outcome["recent"], phase, connected=connected_values(payload.get("planner")))
    return {"pack": pack, "outcome": outcome, "declaration": declaration}


__all__ = [
    "REGISTRATION_EVIDENCE_REF",
    "FailedReader",
    "FallbackReader",
    "PrecomputedReader",
    "Reader",
    "ReaderUnavailable",
    "UnderstandingInvalid",
    "confirmed_requirement_refs",
    "find_injections",
    "open_question_piece",
    "reply_word",
    "run_check",
    "run_payload_turn",
    "understand_turn",
    "understanding_requested",
    "validate_understanding_result",
    "values_match",
]
