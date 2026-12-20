"""The top-three choice between pages that match the business, and the plain refusal of an address that cannot be read."""

# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R008
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004 (the agent part: D4, a wrong address is said plainly and never processed)
# Constitutional basis: C-001, C-059, C-101
#
# Pure data in, data out. Nothing here picks a page for the customer: candidates are ranked by their evidence and the best three are offered with
# a reason each; only the customer's own answer (or the model's reading of it) confirms one, and "none of these" declines all of them. The words,
# the weights and every reply are data in `understanding-checks.v1.json` (section `addressChoice`), in English, Hindi and Marathi.

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from functools import lru_cache
from typing import Any

from .declined_memory import entries, is_declined, normalise
from .employment import _load_json
from .puzzle import plain_text

LANGUAGES = ("en", "hi", "mr")
CHOSEN = "CHOSEN"
NONE = "NONE"
UNCLEAR = "UNCLEAR"
CANDIDATE_SOURCE = "CAND"
MAXIMUM_CANDIDATES = 20
MAXIMUM_CHECKS = 20
MAXIMUM_ANSWER_WORDS = 30
# States in which a tile already holds what the customer told or confirmed: a choice is never offered over it.
_SETTLED = ("TOLD", "CONFIRMED", "CHECK")

Accept = Callable[[Mapping[str, Any], str, str], str | None]


@lru_cache(maxsize=1)
def _data() -> Mapping[str, Any]:
    return _load_json("understanding-checks.v1.json")["addressChoice"]


def _tokens(text: str) -> list[str]:
    digits = re.sub(r"\d", lambda match: str(unicodedata.digit(match.group(), 0)), text)
    lowered = unicodedata.normalize("NFC", digits).lower().replace("'", "").replace("\u2019", "")
    return re.findall(r"[a-z0-9\u0900-\u0963\u0966-\u097f]+", lowered)


def _phrases(groups: Mapping[str, Sequence[str]]) -> list[str]:
    joined = {" ".join(_tokens(phrase)) for words in groups.values() for phrase in words}
    return sorted(joined - {""}, key=len, reverse=True)


class _Words:
    def __init__(self, data: Mapping[str, Any]) -> None:
        answers = data["answers"]
        self.numbers = {number: _phrases(answers[str(number)]) for number in range(1, int(data["maximumOptions"]) + 1)}
        self.none = _phrases(answers["none"])
        self.filler = frozenset(token for words in answers["filler"].values() for word in words for token in _tokens(word))
        self.maximum = int(data["maximumWords"])


@lru_cache(maxsize=1)
def _words() -> _Words:
    return _Words(_data())


def _strip(text: str, phrases: Sequence[str]) -> tuple[str, int]:
    hits = 0
    for phrase in phrases:
        text, count = re.subn(r"(?<!\S)" + re.escape(phrase) + r"(?!\S)", " ", text)
        hits += count
    return " ".join(text.split()), hits


def language_of(value: Any) -> str:
    code = str(value or "en").lower()[:2]
    return code if code in LANGUAGES else "en"


def _clip(text: str, maximum: int) -> str:
    return text if len(text) <= maximum else text[: maximum - 1].rstrip() + "…"


def _tags(raw: Any) -> list[str]:
    aliases = {alias: tag for tag, names in _data()["evidenceTags"].items() for alias in names}
    found: list[str] = []
    for item in raw[:12] if isinstance(raw, list) else []:
        name = item.get("kind") if isinstance(item, Mapping) else item
        tag = aliases.get(re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")) if isinstance(name, str) else None
        if tag and tag not in found:
            found.append(tag)
    return found


def normalise_candidates(
    raw: Any, pieces: Sequence[Mapping[str, Any]], states: Mapping[str, Mapping[str, Any]], accept: Accept
) -> dict[str, list[dict[str, Any]]]:
    """The choices still open, by piece in the pack's order: at most three each, best evidence first, only where more than one is left.

    A piece is not offered a choice when the customer has told or confirmed it, when they already said none of these for it, or for a page
    they turned down. `accept(piece, label, url)` returns the value the tile would hold, or None for an address that may not be used."""
    if not isinstance(raw, Mapping):
        return {}
    weights = _data()["evidenceWeights"]
    open_choices: dict[str, list[dict[str, Any]]] = {}
    for piece in pieces:
        piece_id = piece["pieceId"]
        listed = raw.get(piece_id)
        state = states[piece_id]
        if not isinstance(listed, list) or state["state"] in _SETTLED or any(e.startswith(CANDIDATE_SOURCE + ".") for e in entries(state)):
            continue
        options: list[dict[str, Any]] = []
        seen: set[str] = set()
        for index, entry in enumerate(listed[:MAXIMUM_CANDIDATES]):
            label, url = (entry.get("label"), entry.get("url")) if isinstance(entry, Mapping) else (None, None)
            if not isinstance(label, str) or not label.strip() or not isinstance(url, str):
                continue
            name = plain_text(label, 60)
            value = accept(piece, name, plain_text(url, 200))
            if value is None or normalise(value) in seen or is_declined(state, CANDIDATE_SOURCE, value):
                continue
            seen.add(normalise(value))
            tags = _tags(entry.get("evidence"))
            source = entry.get("source")
            options.append(
                {
                    "label": name,
                    "source": plain_text(source, 24) if isinstance(source, str) else "",
                    "value": value,
                    "tags": tags,
                    "score": sum(int(weights[tag]) for tag in tags),
                    "order": index,
                }
            )
        options.sort(key=lambda option: (-option["score"], -len(option["tags"]), option["order"]))
        if len(options) >= 2:
            open_choices[piece_id] = options[: int(_data()["maximumOptions"])]
    return open_choices


def choice_target(open_choices: Mapping[str, Any], pointed: str | None) -> str | None:
    """The piece a short answer belongs to: the pointed one if it has a choice open, else the first open choice (never when another tile is pointed)."""
    if pointed:
        return pointed if pointed in open_choices else None
    return next(iter(open_choices), None)


def _names(said: set[str], labelled: set[str]) -> bool:
    """The words said are part of the option's name, or the whole name is in what was said."""
    return bool(said and labelled and (said <= labelled or labelled <= said))


def read_answer(message: str, options: Sequence[Mapping[str, Any]], bare: str | None) -> tuple[str, int | None] | None:
    """A short answer to the choice: (CHOSEN, index), (NONE, None), (UNCLEAR, None), or None when the words are not an answer at all.

    `bare` is `understanding.reply_word` of the message: a bare no means none of these, a bare yes does not say which one."""
    words = _words()
    tokens = _tokens(message)
    if not tokens or len(tokens) > words.maximum:
        return None
    rest = " ".join(tokens)
    numbers: dict[int, int] = {}
    for number, phrases in words.numbers.items():
        rest, hits = _strip(rest, phrases)
        if hits:
            numbers[number] = hits
    rest, none_hits = _strip(rest, words.none)
    if (numbers or none_hits) and all(token in words.filler for token in rest.split()):
        if none_hits and not numbers:
            return NONE, None
        if len(numbers) == 1 and not none_hits:
            number = next(iter(numbers))
            return (CHOSEN, number - 1) if number <= len(options) else (UNCLEAR, None)
        return UNCLEAR, None
    if bare == "NO":
        return NONE, None
    if bare in ("YES", "UNSURE"):
        return UNCLEAR, None
    ignored = set(words.filler) | {token for option in options for token in _tokens(option["source"])}
    said = {token for token in tokens if token not in ignored}
    names = [set(_tokens(option["label"])) - ignored for option in options]
    exact = [index for index, name in enumerate(names) if said and name == said]
    if len(exact) == 1:
        return CHOSEN, exact[0]
    matching = [index for index, name in enumerate(names) if _names(said, name)]
    if len(matching) == 1:
        return CHOSEN, matching[0]
    return (UNCLEAR, None) if matching else None


def model_pick(choice: Any, piece_id: str, options: Sequence[Mapping[str, Any]]) -> tuple[str, int | None] | None:
    """The model's reading of the answer (`readerResult.choice`: {pieceId, pick}); anything that does not fit the options is not used."""
    if not isinstance(choice, Mapping) or choice.get("pieceId") != piece_id:
        return None
    pick = choice.get("pick")
    if isinstance(pick, str) and pick.strip().lower() == "none":
        return NONE, None
    if isinstance(pick, int) and not isinstance(pick, bool) and 1 <= pick <= len(options):
        return CHOSEN, pick - 1
    return None


def unreadable_checks(raw: Any) -> list[dict[str, str | None]]:
    """The observation results that say an address the customer gave could not be found or read: pieceId (or None), the address and its key."""
    statuses = frozenset(_data()["unreadableStatuses"])
    found: list[dict[str, str | None]] = []
    for entry in raw[:MAXIMUM_CHECKS] if isinstance(raw, list) else []:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("address"), str) or not isinstance(entry.get("status"), str):
            continue
        status = re.sub(r"[^A-Z0-9]+", "_", entry["status"].upper()).strip("_")
        address = plain_text(entry["address"], 200)
        if status in statuses and normalise(address):
            piece_id = entry.get("pieceId")
            found.append({"pieceId": piece_id if isinstance(piece_id, str) else None, "address": address})
    return found


def same_address(first: str, second: str, *, strict: bool = False) -> bool:
    """The same address written two ways (with or without the scheme, `www.` or a leading `@`). Unless `strict`, a handle also matches the
    profile address it ends."""
    one, two = normalise(first), normalise(second)
    if not one or not two:
        return False
    if one == two:
        return True
    short, long = sorted((one, two), key=len)
    return not strict and len(short) >= 4 and (long.startswith(short + " ") or long.endswith(" " + short))


def address_in_message(address: str, message: str) -> bool:
    key = normalise(address)
    return bool(key) and f" {key} " in f" {normalise(message)} "


def _line(key: str, language: str, turn: int, **fields: str) -> str:
    variants = _data()["replies"][key][language]
    return variants[turn % len(variants)].format(**fields)


def _reason(option: Mapping[str, Any], language: str, limit: int) -> str:
    reasons = _data()["reasons"]
    given = [reasons[tag][language] for tag in option["tags"][:limit]]
    return _data()["reasonJoiner"][language].join(given) if given else str(reasons["NONE"][language])


def _choice_text(label: str, options: Sequence[Mapping[str, Any]], language: str, turn: int, prefix: str, maximum: int) -> str:
    """The one question: the numbered options, a reason each, and a way to say none. The list gets shorter (fewer reasons, shorter names) to fit."""
    text = ""
    for reasons, width in ((2, 40), (1, 40), (1, 24), (1, 16)):
        listing = " ".join(
            _line("option", language, turn, n=str(number), name=_clip(option["label"], width), source=option["source"], reason=_reason(option, language, reasons)).replace(" ()", "")
            for number, option in enumerate(options, 1)
        )
        text = f"{prefix}{_line('ask', language, turn, label=label, options=listing)}"
        if len(text) <= maximum:
            break
    return text


def address_reply(
    pack: Mapping[str, Any], outcome: Mapping[str, Any], language: str, turn: int, maximum: int
) -> dict[str, str] | None:
    """What the agent says about an address or a choice this turn, or None. mode ASK replaces the turn's question; PREFIX goes before it.

    In order: an address that could not be read (the customer is asked for the right one), the answer to the choice, then the next choice."""
    labels = {piece["pieceId"]: plain_text(piece["label"].get(language) or piece["label"]["en"], 40) for piece in pack["induction"]["pieces"]}
    unreadable = outcome.get("unreadable") or []
    if unreadable:
        first = unreadable[0]
        text = _line("unreadable", language, turn, address=_clip(first["address"], 60))
        return {"mode": "ASK", "pieceId": first["pieceId"], "reasonKey": "ask.address." + first["pieceId"], "text": text}
    choice = outcome.get("choice") or {}
    answered, pending = choice.get("answered"), choice.get("ask")
    if answered and answered["result"] == NONE:
        piece_id = answered["pieceId"]
        return {"mode": "ASK", "pieceId": piece_id, "reasonKey": "ask.link." + piece_id, "text": _line("none", language, turn, label=labels[piece_id])}
    lead = ""
    if answered and answered["result"] == CHOSEN:
        lead = _line("chosen", language, turn, label=labels[answered["pieceId"]], value=_clip(answered["value"], 60)) + " "
    elif answered and answered["result"] == UNCLEAR:
        lead = _line("unclear", language, turn) + " "
    if pending:
        piece_id = pending["pieceId"]
        text = _choice_text(labels[piece_id], pending["options"], language, turn, lead, maximum)
        if len(text) > maximum:
            text = _choice_text(labels[piece_id], pending["options"], language, turn, "", maximum)
        return {"mode": "ASK", "pieceId": piece_id, "reasonKey": "ask.choice." + piece_id, "text": text}
    return {"mode": "PREFIX", "pieceId": answered["pieceId"], "reasonKey": "", "text": lead.strip()} if answered and lead else None
