# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R002
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R003
# Constitutional basis: C-001, C-059, C-101
"""The free-text reader's input and answer: what the model is given for one owner message, and the closed result the agent will accept back.

The model reads the owner's words (any length the agent reads, English, Hindi or Marathi); the agent checks every fact and asks the owner only about
exceptions. Everything here is pure and never calls a model. An answer that is not an UnderstandingResult is dropped, so a bad answer can never make the
agent wait: the agent's rules then read the words. The result carries two additions the agent consumes, `concerns` and `answeredPieceId`, inside the
UnderstandingResult beside the facts, each bounded to what the agent's own check accepts.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

FACT_STATUSES = frozenset({"STATED", "INFERRED", "OBSERVED", "UNCLEAR", "CONFLICT"})
UNROUTED_REASONS = frozenset({"NO_PIECE", "AMBIGUOUS_PIECE", "ALREADY_HAVE_VALUE", "NOT_PUBLIC_PIECE", "NOT_SKIPPABLE"})
CONCERN_KINDS = frozenset({"CONFLICT", "UNVERIFIABLE", "AMBIGUOUS"})
READER_EXTRA_KEYS = ("concerns", "answeredPieceId", "nextPieceId")
READER_ALLOWED_KEYS = frozenset(
    {"schemaVersion", "facts", "turnId", "pointedPieceId", "unrouted", "refused", "nextQuestion", "choice", *READER_EXTRA_KEYS}
)
GENERAL_DOMAIN = "general_local_business"
MAXIMUM_PIECES = 30
MAXIMUM_FACTS = 40
MAXIMUM_NOTES = 20
MAXIMUM_CONCERNS = 3
MAXIMUM_TEXT = 600
MAXIMUM_PIECE_ID = 32
MAXIMUM_REASON = 200
MAXIMUM_SUGGESTION = 120
MAXIMUM_KNOWN_VALUE = 80
# The agent reads at most this many characters of the owner's message (trial_induction.MAXIMUM_CUSTOMER_TEXT_CHARACTERS), so the model reads the same
# words and every quote it returns can be found in what the agent holds.
MAXIMUM_READER_MESSAGE_CHARACTERS = 2000
# A message of more than this many words is read by the model alone: if the model says nothing in it fits a piece, the rules do not put it on the tile
# that was just asked about. A shorter reply ("Pune") still gets the rules as a second chance.
TRUST_EMPTY_VERDICT_WORDS = 3
TRUSTED_EMPTY = "trustedEmpty"
_DOMAIN = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_MAXIMUM_EXTENDS_DEPTH = 3


def parse_json_object(text: str) -> Mapping[str, Any] | None:
    """The JSON object in a model's answer: the answer itself, or the object inside a markdown fence or after a line of words. Anything else is None."""
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = candidate.split("\n", 1)[1] if "\n" in candidate else ""
        candidate = candidate.rsplit("```", 1)[0]
    try:
        parsed = json.loads(candidate)
    except ValueError:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            parsed = json.loads(candidate[start : end + 1])
        except ValueError:
            return None
    return parsed if isinstance(parsed, Mapping) else None


def _text(value: Any, maximum: int) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned[:maximum] if cleaned and "\x00" not in cleaned else None


def clean_concerns(value: Any) -> list[dict[str, Any]]:
    """The concerns the model raised (a conflict, an ambiguity or an unverifiable detail), at most three, each closed. A malformed one is dropped."""
    concerns: list[dict[str, Any]] = []
    for entry in value if isinstance(value, list) else []:
        if not isinstance(entry, Mapping):
            continue
        piece, reason = _text(entry.get("pieceId"), MAXIMUM_PIECE_ID), _text(entry.get("reason"), MAXIMUM_REASON)
        if piece is None or reason is None or entry.get("kind") not in CONCERN_KINDS:
            continue
        concerns.append(
            {
                "pieceId": piece,
                "kind": entry["kind"],
                "reason": reason,
                "suggestion": _text(entry.get("suggestion"), MAXIMUM_SUGGESTION),
            }
        )
        if len(concerns) == MAXIMUM_CONCERNS:
            break
    return concerns


def _fact(entry: Any) -> dict[str, Any] | None:
    if not isinstance(entry, Mapping) or not isinstance(entry.get("pieceId"), str) or entry.get("status") not in FACT_STATUSES:
        return None
    fact: dict[str, Any] = {"pieceId": entry["pieceId"][:MAXIMUM_PIECE_ID], "status": entry["status"]}
    if "value" in entry:
        fact["value"] = _text(entry["value"], MAXIMUM_TEXT)
    confidence = entry.get("confidence")
    if isinstance(confidence, (int, float)) and not isinstance(confidence, bool) and 0 <= confidence <= 1:
        fact["confidence"] = float(confidence)
    evidence = entry.get("evidence")
    if isinstance(evidence, Mapping) and isinstance(evidence.get("quote"), str):
        fact["evidence"] = {"quote": evidence["quote"][:MAXIMUM_TEXT]}
    return fact


def _notes(value: Any, reasons: frozenset[str] | None) -> list[dict[str, str]]:
    notes: list[dict[str, str]] = []
    for entry in value if isinstance(value, list) else []:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("quote"), str) or not isinstance(entry.get("reason"), str):
            continue
        if reasons is not None and entry["reason"] not in reasons:
            continue
        notes.append({"quote": entry["quote"][:MAXIMUM_TEXT], "reason": entry["reason"][:64]})
    return notes[:MAXIMUM_NOTES]


def _choice(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping) or not isinstance(value.get("pieceId"), str):
        return None
    pick = value.get("pick")
    if pick == "none" or (isinstance(pick, int) and not isinstance(pick, bool) and 1 <= pick <= 3):
        return {"pieceId": value["pieceId"][:MAXIMUM_PIECE_ID], "pick": pick}
    return None


def plausible_reading(answer: Mapping[str, Any], allow_empty: bool = False) -> bool:
    """A light shape check before the agent sees the model's answer: the agent's own check is the authority, but an answer that is plainly not an
    UnderstandingResult must not turn the turn into a wait, so it is dropped here and the rules read the words. An answer that read nothing, answered
    no choice, raised no concern and answered no piece is dropped too, so the rules still get their chance at a very short reply, unless the caller
    trusts the model's "nothing here fits" (`allow_empty`, for a message of several words)."""
    facts = answer.get("facts")
    return (
        isinstance(answer.get("schemaVersion"), str)
        and set(answer) <= READER_ALLOWED_KEYS
        and isinstance(facts, list)
        and all(
            isinstance(fact, Mapping) and isinstance(fact.get("pieceId"), str) and isinstance(fact.get("status"), str)
            for fact in facts
        )
        and (
            allow_empty
            or bool(facts)
            or isinstance(answer.get("choice"), Mapping)
            or bool(clean_concerns(answer.get("concerns")))
            or _text(answer.get("answeredPieceId"), MAXIMUM_PIECE_ID) is not None
            or _text(answer.get("nextPieceId"), MAXIMUM_PIECE_ID) is not None
        )
    )


def sanitise_reading(
    answer: Mapping[str, Any],
    expected_piece: str | None = None,
    known_pieces: frozenset[str] | None = None,
    trust_empty: bool = False,
) -> dict[str, Any] | None:
    """The model's answer rebuilt as the closed result the agent accepts, with the three additions beside it, or None when it is not a reading at all.

    Only the keys the agent's contract names are kept, each bounded; an entry that does not fit is dropped, never repaired. `answeredPieceId` is kept
    only when it is the piece the owner was just asked about (`expected_piece`): the runtime knows that, so the model cannot move a bare reply onto
    another piece. `nextPieceId` (the piece the model thinks is worth asking next) is kept only when it is one of the pieces the model was given
    (`known_pieces`); the agent still decides whether that piece may be asked. The caller moves it out of the result before the agent reads it."""
    if not plausible_reading(answer, trust_empty):
        return None
    reading: dict[str, Any] = {"schemaVersion": "1.0", "facts": []}
    for entry in answer["facts"][:MAXIMUM_FACTS]:
        fact = _fact(entry)
        if fact is not None:
            reading["facts"].append(fact)
    for key, reasons in (("unrouted", UNROUTED_REASONS), ("refused", None)):
        notes = _notes(answer.get(key), reasons)
        if notes:
            reading[key] = notes
    choice = _choice(answer.get("choice"))
    if choice is not None:
        reading["choice"] = choice
    concerns = clean_concerns(answer.get("concerns"))
    if concerns:
        reading["concerns"] = concerns
    answered = _text(answer.get("answeredPieceId"), MAXIMUM_PIECE_ID)
    if answered is not None and answered == expected_piece:
        reading["answeredPieceId"] = answered
    upcoming = _text(answer.get("nextPieceId"), MAXIMUM_PIECE_ID)
    if upcoming is not None and known_pieces is not None and upcoming in known_pieces:
        reading["nextPieceId"] = upcoming
    read_something = bool(reading["facts"]) or any(key in reading for key in ("choice", "concerns", "answeredPieceId"))
    if not (read_something or "nextPieceId" in reading or trust_empty):
        return None
    if trust_empty and not read_something:
        # The model read a message of several words and said none of it fits a piece and it answers nothing just asked. That is its verdict: the caller
        # passes it on so the agent does not put the whole message on the tile it asked about. `split_reading` removes the marker.
        reading[TRUSTED_EMPTY] = True
    return reading


def split_reading(reading: Mapping[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """(the reader result the agent's closed reader may take, the model's pick of the next piece). The pick never travels inside the result. A reading
    that carries only the pick yields no result, so the agent's rules still read a very short reply; a reading that carries the model's trusted
    "nothing here fits" is passed on as it is, so the rules do not overrule the model."""
    result = dict(reading)
    preferred = result.pop("nextPieceId", None)
    trusted = bool(result.pop(TRUSTED_EMPTY, False))
    carries_reading = bool(result.get("facts")) or any(key in result for key in ("choice", "concerns", "answeredPieceId"))
    return (result if carries_reading or trusted else None), (preferred if isinstance(preferred, str) else None)


def known_values(piece_states: Mapping[str, Any] | None) -> tuple[dict[str, str], dict[str, str]]:
    """(state word, short value we already hold) for each piece, from the piece states the agent last declared. Only words and short values go to the
    model: the full states can be large and a long state would crowd the owner's message out of the prompt."""
    words: dict[str, str] = {}
    held: dict[str, str] = {}
    for piece_id, state in (piece_states or {}).items():
        word = state.get("state") if isinstance(state, Mapping) else state
        if isinstance(word, str):
            words[str(piece_id)] = word
        value = _text(state.get("value"), MAXIMUM_KNOWN_VALUE) if isinstance(state, Mapping) else None
        if value is not None:
            held[str(piece_id)] = value
    return words, held


def open_question(pointed_piece_id: str | None, words: Mapping[str, str]) -> str | None:
    """The piece the owner was just asked about, when it is known for certain: the piece they pointed at, else the one piece the agent is asking."""
    if pointed_piece_id:
        return pointed_piece_id
    asking = [piece for piece, word in words.items() if word == "ASKING"]
    return asking[0] if len(asking) == 1 else None


def reader_input(
    message: str,
    language: str,
    pointed_piece_id: str | None,
    piece_states: Mapping[str, Any] | None,
    pieces: Sequence[Mapping[str, str]],
) -> tuple[str, str | None]:
    """(the text the model is given, the piece a bare reply would answer)."""
    words, held = known_values(piece_states)
    question = open_question(pointed_piece_id, words)
    text = json.dumps(
        {
            "message": message[:MAXIMUM_READER_MESSAGE_CHARACTERS],
            "language": language,
            "pointedPieceId": pointed_piece_id,
            "openQuestion": question,
            "pieceStates": words,
            "known": held,
            "pieces": list(pieces),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return text, question


def _pack_pieces(directory: Path, domain: str, depth: int = 0) -> dict[str, tuple[str, str]]:
    """The induction pieces of a pack with the pack it extends laid under it: a piece of the overlay replaces the base piece of the same id and a new
    piece is added, as the agent merges them."""
    document = json.loads((directory / "domain-packs" / f"{domain}.induction.v1.json").read_text(encoding="utf-8"))
    pieces: dict[str, tuple[str, str]] = {}
    parent = document.get("extends")
    if isinstance(parent, str) and _DOMAIN.fullmatch(parent) and depth < _MAXIMUM_EXTENDS_DEPTH:
        pieces = _pack_pieces(directory, parent, depth + 1)
    for piece in document["induction"]["pieces"]:
        piece_id = str(piece["pieceId"])[:MAXIMUM_PIECE_ID]
        label = piece.get("label", {}).get("en") if isinstance(piece.get("label"), Mapping) else None
        pieces[piece_id] = (piece_id, str(label if label is not None else pieces.get(piece_id, ("", ""))[1])[:60])
    return pieces


@lru_cache(maxsize=16)
def _pieces_of(directory: str, domain: str) -> tuple[tuple[str, str], ...]:
    try:
        return tuple(_pack_pieces(Path(directory), domain).values())[:MAXIMUM_PIECES]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ()


def piece_catalogue(directory: Path | None, business_type: str | None) -> list[dict[str, str]]:
    """The pieces the reader may place facts on: those of the business type's own induction pack (with the general pack under it), else of the
    general pack, as `pieceId` and English `label`. Read from the agent's data (no pack, no catalogue: the reader then knows only the piece states
    it is given)."""
    if directory is None:
        return []
    slug = re.sub(r"[^a-z0-9]+", "_", (business_type or "").lower()).strip("_")
    pieces = (_pieces_of(str(directory), slug) if slug and _DOMAIN.fullmatch(slug) else ()) or _pieces_of(
        str(directory), GENERAL_DOMAIN
    )
    return [{"pieceId": piece_id, "label": label} for piece_id, label in pieces]


__all__ = [
    "CONCERN_KINDS",
    "MAXIMUM_PIECES",
    "MAXIMUM_READER_MESSAGE_CHARACTERS",
    "READER_ALLOWED_KEYS",
    "READER_EXTRA_KEYS",
    "TRUSTED_EMPTY",
    "TRUST_EMPTY_VERDICT_WORDS",
    "clean_concerns",
    "known_values",
    "open_question",
    "parse_json_object",
    "piece_catalogue",
    "plausible_reading",
    "reader_input",
    "sanitise_reading",
    "split_reading",
]
