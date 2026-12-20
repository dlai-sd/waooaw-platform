"""What a plain reply means, and the plain words the agent answers with: cleaned places, short summaries, one exception question."""

# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R002 (a plain reply to the question just asked fills that tile)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R003 (one exception question for a concern or a name that differs)
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R004 (an answered question is not asked again)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `employment._load_json` (packaged contract loading) and `puzzle.localized`. Every word the agent says here, and every pattern that
# strips a lead-in such as "my customers are", is data in `understanding-checks.v1.json` (section `conversation`), in English, Hindi and Marathi.
# Nothing here decides what is true: it only cleans the customer's own words and words the question.

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from functools import cache, lru_cache
from typing import Any

from .employment import _load_json

LANGUAGES = ("en", "hi", "mr")
CONCERN_KINDS = ("CONFLICT", "UNVERIFIABLE", "AMBIGUOUS")
CONCERN_SOURCE = "CONCERN"
CHOICE_MARKER = ":choice"
MAXIMUM_CONCERNS = 5


@lru_cache(maxsize=1)
def _data() -> Mapping[str, Any]:
    return _load_json("understanding-checks.v1.json")["conversation"]


@cache
def _patterns(group: str, key: str) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(pattern, re.IGNORECASE) for pattern in _data()[group].get(key, []))


def _tokens(text: str) -> list[str]:
    lowered = unicodedata.normalize("NFC", text).lower().replace("'", "").replace("\u2019", "")
    return re.findall(r"[a-z0-9\u0900-\u0963\u0966-\u097f+]+", lowered)


def maximum_check_words() -> int:
    return int(_data()["maximumCheckWords"])


def is_choice_piece(piece_id: str) -> bool:
    return piece_id in _data()["choicePieces"]


def is_reconciled(state: Mapping[str, Any]) -> bool:
    """A tile the customer settled by choosing between two values; it is not asked about again."""
    reference = state.get("evidenceRef")
    return state.get("state") == "CONFIRMED" and isinstance(reference, str) and reference.endswith(CHOICE_MARKER)


def is_plain_answer(message: str, *, bare: str | None, skipping: bool) -> bool:
    """A message that can be the answer to the question just asked: some words, not a yes or a no, not a question, not a skip, not only a greeting,
    not a whole essay."""
    text = message.strip()
    if not text or bare is not None or skipping or "?" in text or "\uff1f" in text:
        return False
    data = _data()
    tokens = _tokens(text)
    if set(tokens) <= set(data["bare"]["noiseWords"]):
        return False
    asking = {word for words in data["questionWords"].values() for word in words}
    return not (tokens[:1] and tokens[0] in asking) and len(text.split()) <= int(data["maximumBareWords"])


def fits_piece(piece_id: str, text: str) -> bool:
    """Does a cleaned reply look like the answer a short-answer tile wants (a name, a kind, a place): few words, none of a sentence about something else."""
    rule = _data()["bare"]["pieces"].get(piece_id)
    if rule is None:
        return bool(text.strip())
    tokens = _tokens(text)
    rejected = set(_data()["bare"]["rejectWords"]) if rule.get("reject") else set()
    return bool(tokens) and len(tokens) <= int(rule["maximumWords"]) and not rejected & set(tokens)


def _tidy(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip().strip(" ,;:-\u2013\u2014")
    return text.rstrip(".!\u0964").strip(" ,;")


def _strip(text: str, leaders: Sequence[re.Pattern[str]], trailers: Sequence[re.Pattern[str]]) -> str:
    for _ in range(2):
        before = text
        for pattern in leaders:
            text = _tidy(pattern.sub("", text, count=1))
        for pattern in trailers:
            text = _tidy(pattern.sub("", text, count=1))
        if text == before:
            break
    return text


def _capitalise(text: str) -> str:
    return text[:1].upper() + text[1:] if text[:1].isascii() and text[:1].islower() else text


def _fit(text: str, maximum: int) -> str:
    """The text within the limit, cut at an item or a word and never inside a word; no ellipsis, the meaning stays whole."""
    if len(text) <= maximum:
        return text
    head = text[:maximum]
    boundary = max(head.rfind(", "), head.rfind("; "), head.rfind(". "))
    if boundary >= maximum // 2:
        head = head[:boundary]
    elif text[maximum] != " " and " " in head:
        head = head.rsplit(" ", 1)[0]
    words = head.split()
    tail = set(_data()["droppedTail"])
    while words and words[-1].lower().strip(",;") in tail:
        words.pop()
    return " ".join(words).rstrip(" ,;")


def split_items(text: str) -> list[str]:
    """The separate items of a list the customer wrote ("bridal makeup, nail art, hair style and saree draping"); one item when it is not a list."""
    data = _data()
    parts = [part.strip(" .") for part in re.split(data["listSeparators"], text, flags=re.IGNORECASE) if part and part.strip(" .")]
    items: list[str] = []
    for part in parts:
        part = re.sub(r"^(?:also|and|plus)\s+", "", part, flags=re.IGNORECASE)
        if part and part.lower() not in {item.lower() for item in items}:
            items.append(part)
    if len(items) > int(data["maximumItems"]) or any(len(item.split()) > int(data["maximumItemWords"]) for item in items):
        return [text]
    return items or [text]


def summarise(piece_id: str, text: str, maximum: int = 240) -> str:
    """The customer's meaning for a text tile, in their words: the lead-in ("my customers are", "we offer") dropped, a list kept item by item, cut
    only at an item or a word. Never longer than the limit and never ending in an ellipsis."""
    leaders = (*_patterns("leaders", piece_id), *_patterns("leaders", "default"))
    body = _strip(_tidy(text), leaders, _patterns("trailers", "text")) or _tidy(text)
    if piece_id in _data()["listPieces"]:
        items = split_items(body)
        if len(items) > 1:
            body = ", ".join(items)
    return _capitalise(_fit(body, maximum))


def clean_place(text: str) -> str:
    """A place from a bare answer: "in viman nagar, pune" and "we are in viman nagar, pune" both become "Viman Nagar, Pune"."""
    body = _strip(_tidy(text), _patterns("leaders", "place"), _patterns("trailers", "place")) or _tidy(text)
    if body.isascii() and body == body.lower():
        body = re.sub(r"(?<![\w'])[a-z]", lambda match: match.group().upper(), body)
    return body


def items_of(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def specifics(value: str, language: str, limit: int = 3) -> str:
    """Up to three of the things named in a value, so the reply says what was understood ("bridal makeup, nail art, hair style and 1 more")."""
    reflect = _data()["reflect"]
    language = _language(language)
    items = items_of(value)
    if len(items) < 2:
        return value
    shown, rest = items[:limit], len(items) - limit
    if rest > 0:
        return reflect["more"][language].format(items=", ".join(shown), n=rest)
    return ", ".join(shown[:-1]) + reflect["joiner"][language] + shown[-1]


def choice_side(message: str) -> str | None:
    """'first' or 'second' when a short reply picks one of two values (1, 2, registered, typed ...), otherwise None."""
    words = _data()["choiceWords"]
    tokens = set(_tokens(message))
    first, second = bool(tokens & set(words["first"])), bool(tokens & set(words["second"]))
    if tokens - set(words["first"]) - set(words["second"]) - set(words["filler"]):
        return None
    return "first" if first and not second else "second" if second and not first else None


def _language(language: str) -> str:
    return language if language in LANGUAGES else "en"


def ask_in(piece_id: str, language: str, default: str) -> str:
    """The question for a piece in the customer's language where the contract has it, otherwise the pack's own English words."""
    language = _language(language)
    found = _data()["asks"].get(piece_id, {}).get(language) if language != "en" else None
    return found if isinstance(found, str) else default


def example_for(piece_id: str, language: str) -> str | None:
    entry = _data()["examples"].get(piece_id)
    return entry.get(_language(language)) if isinstance(entry, Mapping) else None


def not_read_line(piece_label: str, ask: str, piece_id: str, language: str) -> str:
    """The question again, worded differently, after an answer that could not be read: what could not be made out, and an example."""
    language = _language(language)
    words = _data()["couldNotRead"]
    example = example_for(piece_id, language)
    if example:
        return words["example"][language].format(label=piece_label, ask=ask, example=example)
    return words["plain"][language].format(label=piece_label, ask=ask)


def still_need_line(reason: str | None, language: str, turn: int) -> str:
    """Why the same question comes again; the reason is the piece's own, and the line is plain when there is none in this language."""
    language = _language(language)
    words = _data()["stillNeed"]
    variants = words["reason"][language] if reason else words["plain"][language]
    return variants[turn % len(variants)].format(reason=reason or "")


def reflect_line(key: str, language: str, turn: int = 0, **fields: str) -> str:
    entry = _data()["reflect"][key][_language(language)]
    text = entry[turn % len(entry)] if isinstance(entry, list) else entry
    return text.format(**fields)


def answer_line_in(result: str, language: str) -> str | None:
    """The line for a yes or no said about a tile, in Hindi or Marathi; English keeps the lines of `replies`."""
    return _data()["answerLines"].get(result, {}).get(_language(language))


def concern_question(concern: Mapping[str, Any], language: str) -> str:
    """The one question for a detail that could not be verified, in plain words with the reason and a short way to answer."""
    language = _language(language)
    if concern["kind"] == "CHOICE":
        held = "registered" if concern.get("registered") else "held"
        return _data()["choice"][held][language].format(held=concern["value"], typed=concern["other"])
    form = "suggest" if concern.get("suggestion") else "plain"
    template = _data()["concern"][concern["kind"]][form][language]
    return template.format(value=concern["value"], reason=concern["reason"], suggestion=concern.get("suggestion") or "")
