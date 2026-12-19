"""The induction puzzle as a PUZZLE OutputDeclaration: the agent's domain pack in, a closed declaration out."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.4 (WC220-R061)
# Implements: architecture/reference/components/ai-native-trial-workspace-and-output-renderer-build-pack.md §6.2 (OutputDeclaration)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from functools import lru_cache
from typing import Any

from .employment import _load_json

GENERAL_DOMAIN = "general_local_business"
DEFAULT_DOMAIN = GENERAL_DOMAIN
PHASES = ("COVER", "OPEN", "DONE")
PIECE_STATES = ("WAIT", "TOLD", "SEEN", "CHECK", "ASKING", "MISSING", "CONFIRMED")
BASES = ("STATED", "INFERRED", "OBSERVED")
OUTPUT_STATES = ("PREVIEW", "DRAFT", "WAITING_ON_YOU")
SCHEMA_VERSION = "1.0"
COMPONENT_ID = "OUR_BUSINESS_PUZZLE"
COMPONENT_KIND = "PUZZLE"
KIND_VERSION = 1
# The output kinds added after the puzzle (pack 9 section 6.7); each has its own closed shape in `goal_outputs`.
ADDITIVE_KINDS = frozenset({"GOALS", "PROFILE", "PLAN", "PREVIEW"})
MAXIMUM_OUTPUTS = 6
SHORT_TEXT = 240
COVER_TEXT = 600
SHAPES = frozenset({"url", "handle", "phone", "money", "place"})
COVER_KEYS = ("title", "intro", "example", "why", "howItWorks", "useExample", "begin")

_DOMAIN = re.compile(r"^[a-z][a-z_]{2,39}$")
_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_CATEGORY_ID = re.compile(r"^[A-Z][A-Z0-9_]{1,31}$")
_CODE = re.compile(r"^[a-z][a-z0-9_.]{2,63}$")
_OUTPUT_ID = re.compile(r"^[A-Za-z0-9_.-]{3,64}$")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_ACTIVE_SCHEME = re.compile(r"(?i)\b(javascript|data|vbscript):")
_LINKISH = re.compile(r"(?i)\]\(|\b(?:javascript|data|vbscript):")


class PuzzleDeclarationInvalid(ValueError):
    """The pack or the declaration is not the closed shape; nothing is stored or drawn from it."""


# What a piece that names `connectsVia` may show once the owner's connection has been read: the planner's source for each way, and the only
# facts used (counts and whether a field is filled in; never review text, a rating or any other content Google returns, which is live only).
CONNECTED_SOURCES = {"google.connected": "google"}
CONNECTED_VALUE_KEYS = ("location_count", "hours_present", "services_present")
CONNECTED_SOURCE_KEY = "CONNECTED"
_VIA = re.compile(r"^[a-z][a-z0-9_]{0,31}$")


def connected_values(planner: Any) -> dict[str, tuple[str, str]]:
    """Way of connecting to (value text, evidence reference), from the facts the planner read through the owner's own connection this turn.
    Nothing is invented: a way with none of the allowed facts is not returned."""
    facts = planner.get("observedFacts") if isinstance(planner, Mapping) else None
    found: dict[str, list[tuple[str, str]]] = {}
    for fact in facts[:40] if isinstance(facts, list) else []:
        via = CONNECTED_SOURCES.get(fact.get("source")) if isinstance(fact, Mapping) else None
        value = fact.get("value") if via else None
        if via is None or fact.get("key") not in CONNECTED_VALUE_KEYS or not isinstance(value, (bool, int)) or not isinstance(fact.get("evidenceRef"), str):
            continue
        found.setdefault(via, []).append((f"{fact['key']}: {str(value).lower() if isinstance(value, bool) else value}", fact["evidenceRef"]))
    return {via: ("; ".join(text for text, _ in items), items[0][1]) for via, items in found.items()}


def localized(value: Any, language: str = "en") -> str:
    """The text for a language, falling back to English while a translation is still unreviewed."""
    if isinstance(value, Mapping):
        text = value.get(language) or value.get("en")
        if isinstance(text, str):
            return text
    raise PuzzleDeclarationInvalid("PUZZLE_PACK_TEXT_MISSING")


def plain_text(value: Any, maximum: int = SHORT_TEXT) -> str:
    """Inert plain text: no markup, no control characters, no link syntax, clamped; the web draws it escaped."""
    text = _CONTROL.sub("", str(value)).replace("<", "").replace(">", "")
    text = _ACTIVE_SCHEME.sub(lambda match: f"{match.group(1)} :", text.replace("](", "] ("))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= maximum else text[: maximum - 1].rstrip() + "…"


_ID_KEYS = ("pieceId", "categoryId")
_MAXIMUM_EXTENDS_DEPTH = 2
PACK_KINDS = ("induction", "goals", "benchmarks")
COMPLETE_PACK_KINDS = ("induction", "goals")
_PROFILE_DOMAIN_KEYS = (("profile", "businessDomain"), ("businessProfile", "domain"), ("relationship", "domain"))


def _list_key(*lists: Sequence[Any]) -> str | None:
    """The id key a list of objects merges by, when every object in both lists has one and no id repeats."""
    for key in _ID_KEYS:
        if all(isinstance(item, Mapping) and isinstance(item.get(key), str) for items in lists for item in items) and all(
            len({item[key] for item in items}) == len(items) for items in lists
        ):
            return key
    return None


def merge_overlay(base: Any, overlay: Any) -> Any:
    """A pack that extends another is the base with its own words laid over it: objects merge key by key, lists of pieces or categories
    merge by id (a new id is added), and anything else is replaced. The base and the overlay are never changed."""
    if isinstance(base, Mapping) and isinstance(overlay, Mapping):
        merged = {key: json.loads(json.dumps(value)) for key, value in base.items()}
        for key, value in overlay.items():
            merged[key] = merge_overlay(base[key], value) if key in base else json.loads(json.dumps(value))
        return merged
    if isinstance(base, list) and isinstance(overlay, list) and base and overlay:
        key = _list_key(base, overlay)
        if key:
            by_id = {item[key]: item for item in overlay}
            known = {item[key] for item in base}
            return [merge_overlay(item, by_id[item[key]]) if item[key] in by_id else json.loads(json.dumps(item)) for item in base] + [
                json.loads(json.dumps(item)) for item in overlay if item[key] not in known
            ]
    return json.loads(json.dumps(overlay))


@lru_cache(maxsize=32)
def _pack_text(kind: str, domain: str, depth: int = 0) -> str:
    document = _load_json(f"domain-packs/{domain}.{kind}.v1.json")
    parent = document.get("extends") if kind != "benchmarks" else None  # benchmark layers are read layer by layer, never merged here
    if parent is not None:
        if depth >= _MAXIMUM_EXTENDS_DEPTH or not isinstance(parent, str) or not _DOMAIN.fullmatch(parent):
            raise PuzzleDeclarationInvalid("PUZZLE_PACK_EXTENDS_INVALID")
        document = merge_overlay(json.loads(_pack_text(kind, parent, depth + 1)), {key: value for key, value in document.items() if key != "extends"})
        document["extends"] = parent
    return json.dumps(document)


def load_pack_file(kind: str, domain: str) -> dict[str, Any]:
    """One section file of a domain pack (induction, goals or one benchmark layer), with the pack it extends laid under it (not for a
    benchmark layer, which is read as its own layer); a fresh copy each call."""
    if kind not in PACK_KINDS or not isinstance(domain, str) or not _DOMAIN.fullmatch(domain):
        raise PuzzleDeclarationInvalid("PUZZLE_PACK_DOMAIN_INVALID")
    try:
        return json.loads(_pack_text(kind, domain))
    except FileNotFoundError as error:
        raise PuzzleDeclarationInvalid("PUZZLE_PACK_UNKNOWN") from error


def _domain_key(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    key = re.sub(r"[\s\-]+", "_", value.strip().lower())
    return key if _DOMAIN.fullmatch(key) else None


def resolve_domain(payload: Mapping[str, Any] | None) -> dict[str, str]:
    """Which pack a turn runs on: the payload's `domain`, then the kind of business the customer typed at registration, then the business
    profile's domain when the payload carries one, then the general pack. A domain with no complete pack falls to the general pack and is never
    mapped to another business (R010: the general look is said)."""
    payload = payload if isinstance(payload, Mapping) else {}
    registered = payload.get("registeredBusiness")
    candidates: list[tuple[str, Any]] = [
        ("PAYLOAD", payload.get("domain")),
        ("REGISTRATION", registered.get("type") if isinstance(registered, Mapping) else None),
    ]
    for outer, inner in _PROFILE_DOMAIN_KEYS:
        section = payload.get(outer)
        candidates.append(("PROFILE", section.get(inner) if isinstance(section, Mapping) else None))
    for source, candidate in candidates:
        key = _domain_key(candidate)
        if key is None:
            continue
        try:
            for kind in COMPLETE_PACK_KINDS:
                _pack_text(kind, key)
        except (FileNotFoundError, PuzzleDeclarationInvalid):
            continue
        return {"domain": key, "source": source}
    return {"domain": GENERAL_DOMAIN, "source": "GENERAL_FALLBACK"}


def load_induction_pack(domain: str = DEFAULT_DOMAIN) -> dict[str, Any]:
    """The induction pack of one domain, checked once (a fresh copy each call)."""
    return validate_pack(load_pack_file("induction", domain))


def validate_pack(pack: Mapping[str, Any]) -> dict[str, Any]:
    """Every piece sits in a declared category, has one source of truth, and the layout has no collision."""
    induction = pack.get("induction") if isinstance(pack, Mapping) else None
    if not isinstance(induction, Mapping):
        raise PuzzleDeclarationInvalid("PUZZLE_PACK_INVALID")
    categories = induction.get("categories")
    pieces = induction.get("pieces")
    if not isinstance(categories, list) or not isinstance(pieces, list) or not categories or not pieces:
        raise PuzzleDeclarationInvalid("PUZZLE_PACK_INVALID")
    category_ids = [category.get("categoryId") for category in categories]
    if len(set(category_ids)) != len(category_ids) or not all(isinstance(c, str) and _CATEGORY_ID.fullmatch(c) for c in category_ids):
        raise PuzzleDeclarationInvalid("PUZZLE_PACK_CATEGORY_INVALID")
    piece_ids = [piece.get("pieceId") for piece in pieces]
    if len(set(piece_ids)) != len(piece_ids) or not all(isinstance(p, str) and _ID.fullmatch(p) for p in piece_ids):
        raise PuzzleDeclarationInvalid("PUZZLE_PACK_PIECE_INVALID")
    cells: set[tuple[int, int]] = set()
    for piece in pieces:
        if piece.get("categoryId") not in category_ids:
            raise PuzzleDeclarationInvalid("PUZZLE_PACK_PIECE_CATEGORY_UNKNOWN")
        if bool(piece.get("ownerOnly")) == bool(piece.get("publiclyCheckable")):
            raise PuzzleDeclarationInvalid("PUZZLE_PACK_PIECE_SOURCE_OF_TRUTH_AMBIGUOUS")
        if piece.get("shape") is not None and piece["shape"] not in SHAPES:
            raise PuzzleDeclarationInvalid("PUZZLE_PACK_PIECE_SHAPE_UNKNOWN")
        layout = piece.get("layout")
        if layout is not None:
            for column in range(layout["col"], layout["col"] + layout["w"]):
                for row in range(layout["row"], layout["row"] + layout["h"]):
                    if (column, row) in cells:
                        raise PuzzleDeclarationInvalid("PUZZLE_PACK_LAYOUT_COLLISION")
                    cells.add((column, row))
    for link in induction.get("links", []):
        if link.get("from") not in piece_ids or link.get("to") not in piece_ids:
            raise PuzzleDeclarationInvalid("PUZZLE_PACK_LINK_UNKNOWN_PIECE")
    for route in induction.get("routing", []):
        if route.get("pieceId") not in piece_ids:
            raise PuzzleDeclarationInvalid("PUZZLE_PACK_ROUTING_UNKNOWN_PIECE")
    for rule in induction.get("extraction", []):
        if rule.get("pieceId") not in piece_ids:
            raise PuzzleDeclarationInvalid("PUZZLE_PACK_EXTRACTION_UNKNOWN_PIECE")
    return dict(pack)


def empty_state() -> dict[str, Any]:
    return {"state": "WAIT", "value": None, "basis": None, "evidenceRef": None, "sourceKey": None, "pending": None, "asked": False}


def initial_piece_states(pack: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Every piece waits; nothing has been read yet."""
    return {piece["pieceId"]: empty_state() for piece in pack["induction"]["pieces"]}


def normalised_states(pack: Mapping[str, Any], piece_states: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    """A complete, checked copy of the stored piece states; an unknown piece or state is refused, not guessed."""
    states = initial_piece_states(pack)
    for piece_id, stored in (piece_states or {}).items():
        if isinstance(stored, str):
            # The Professional Runtime keeps only the state word of each piece (what the agent last declared).
            stored = {"state": stored}
        if piece_id not in states or not isinstance(stored, Mapping):
            raise PuzzleDeclarationInvalid("PUZZLE_STATE_UNKNOWN_PIECE")
        merged = {**empty_state(), **{key: stored[key] for key in empty_state() if key in stored}}
        if merged["state"] not in PIECE_STATES or merged["basis"] not in (None, *BASES):
            raise PuzzleDeclarationInvalid("PUZZLE_STATE_INVALID")
        states[piece_id] = merged
    return states


def display_state(state: Mapping[str, Any], phase: str) -> str:
    """When the owner has approved the induction, what was told or seen is in place (as in the wireframe)."""
    return "CONFIRMED" if phase == "DONE" and state["state"] in ("TOLD", "SEEN") else str(state["state"])


def puzzle_phase(states: Mapping[str, Mapping[str, Any]], *, approved: bool = False) -> str:
    if approved:
        return "DONE"
    return "COVER" if all(state["state"] == "WAIT" for state in states.values()) else "OPEN"


def completed_categories(pack: Mapping[str, Any], states: Mapping[str, Mapping[str, Any]]) -> set[str]:
    """A category is complete when every piece that is not optional-and-unshared is in place, and at least one piece is."""
    complete: set[str] = set()
    for category in pack["induction"]["categories"]:
        members = [p for p in pack["induction"]["pieces"] if p["categoryId"] == category["categoryId"]]
        shared = [p for p in members if states[p["pieceId"]]["state"] != "MISSING"]
        if shared and all(states[p["pieceId"]]["state"] == "CONFIRMED" for p in shared):
            complete.add(category["categoryId"])
    return complete


def build_puzzle_declaration(
    pack: Mapping[str, Any],
    piece_states: Mapping[str, Any] | None,
    recent: Mapping[str, Sequence[str]] | None,
    phase: str,
    *,
    output_id: str | None = None,
    language: str = "en",
    connected: Mapping[str, tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """The PUZZLE OutputDeclaration of section 6.4: categories, pieces, links, progress, recent and fallback blocks, as data.

    A piece that names `connectsVia` is shown SEEN, with the connected facts as its value and the source line "connected", when that way of
    connecting was read this turn and the piece has not been told or confirmed; it is never CONFIRMED by this alone."""
    if phase not in PHASES:
        raise PuzzleDeclarationInvalid("PUZZLE_PHASE_INVALID")
    induction = pack["induction"]
    states = normalised_states(pack, piece_states)
    connected = {via: pair for via, pair in (connected or {}).items() if _VIA.fullmatch(via)}
    piece_ids = [piece["pieceId"] for piece in induction["pieces"]]
    category_ids = [category["categoryId"] for category in induction["categories"]]
    source_lines = induction.get("sourceLines", {})
    pieces: list[dict[str, Any]] = []
    for piece in induction["pieces"]:
        state = states[piece["pieceId"]]
        via = piece.get("connectsVia") if isinstance(piece.get("connectsVia"), str) and _VIA.fullmatch(piece["connectsVia"]) else None
        if via in connected and state["state"] in ("WAIT", "ASKING", "MISSING") and not state["value"]:
            text, ref = connected[via]
            state = {**state, "state": "SEEN", "value": text, "basis": "OBSERVED", "evidenceRef": ref, "sourceKey": CONNECTED_SOURCE_KEY}
        source_key = state["sourceKey"] or state["basis"]
        declared: dict[str, Any] = {
            "pieceId": piece["pieceId"],
            "categoryId": piece["categoryId"],
            "label": plain_text(localized(piece["label"], language)),
            "needed": bool(piece["needed"]),
            "weight": int(piece["weight"]),
            "state": display_state(state, phase),
            "value": plain_text(state["value"]) if state["value"] else None,
            "basis": state["basis"] if state["value"] else None,
            "evidenceRef": plain_text(state["evidenceRef"], 64) if state["evidenceRef"] and state["value"] else None,
            "sourceLine": plain_text(localized(source_lines[source_key], language)) if state["value"] and source_key in source_lines else None,
        }
        if piece.get("layout"):
            declared["layout"] = {key: int(piece["layout"][key]) for key in ("col", "row", "w", "h")}
        if via is not None:
            declared["connectsVia"] = via
        pieces.append(declared)
    in_place = sum(1 for piece in pieces if piece["state"] == "CONFIRMED")
    needed = [piece for piece in pieces if piece["needed"]]
    progress = {
        "inPlace": in_place,
        "total": len(pieces),
        "neededDone": sum(1 for piece in needed if piece["state"] == "CONFIRMED"),
        "neededOf": len(needed),
    }
    recent = recent or {}
    recent_ids = {
        "landed": [i for i in dict.fromkeys(recent.get("landed", ())) if i in piece_ids],
        "found": [i for i in dict.fromkeys(recent.get("found", ())) if i in piece_ids],
        "completed": [i for i in dict.fromkeys(recent.get("completed", ())) if i in category_ids],
    }
    data: dict[str, Any] = {
        "phase": phase,
        "categories": [
            {
                "categoryId": category["categoryId"],
                "labelKey": category["labelKey"],
                "label": plain_text(localized(category["label"], language)),
                "optional": bool(category["optional"]),
                "hueIndex": int(category["hueIndex"]),
            }
            for category in induction["categories"]
        ],
        "pieces": pieces,
        "links": [
            {"from": link["from"], "to": link["to"], "reason": plain_text(localized(link["reason"], language))}
            for link in induction.get("links", [])
        ],
        "progress": progress,
        "recent": recent_ids,
        "pack": {
            "packId": str(pack.get("domain", GENERAL_DOMAIN)),
            "isGeneral": pack.get("domain", GENERAL_DOMAIN) == GENERAL_DOMAIN,
            "text": plain_text(localized(induction["generalLook"], language))
            if pack.get("domain", GENERAL_DOMAIN) == GENERAL_DOMAIN and induction.get("generalLook")
            else None,
        },
    }
    if phase == "COVER":
        cover = induction["cover"]
        data["cover"] = {
            "title": plain_text(localized(induction["title"], language), COVER_TEXT),
            **{key: plain_text(localized(cover[key], language), COVER_TEXT) for key in COVER_KEYS if key != "title"},
        }
    fallback_key = {"COVER": "fallback.cover", "OPEN": "fallback.open", "DONE": "fallback.done"}[phase]
    fallback_text = localized(induction["texts"][fallback_key], language).replace("{inPlace}", str(in_place)).replace("{total}", str(len(pieces)))
    digest_parts: list[Any] = [states, phase, recent_ids, language]
    if connected:
        digest_parts.append(connected)
    digest = hashlib.sha256(json.dumps(digest_parts, sort_keys=True).encode("utf-8")).hexdigest()
    return {
        "schemaVersion": SCHEMA_VERSION,
        "outputId": output_id or f"out_puzzle_{digest[:12]}",
        "componentId": COMPONENT_ID,
        "componentKind": COMPONENT_KIND,
        "kindVersion": KIND_VERSION,
        "state": "DRAFT",
        "title": {"key": induction["title"]["key"], "text": plain_text(localized(induction["title"], language))},
        "data": data,
        "pointTargets": [{"targetId": piece["pieceId"], "label": piece["label"]} for piece in pieces],
        "fallback": [{"type": "TEXT", "data": {"text": plain_text(fallback_text)}}],
    }


def _shape(value: Any, where: str, required: Sequence[str], optional: Sequence[str] = ()) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise PuzzleDeclarationInvalid(f"PUZZLE_DECLARATION_{where}_NOT_AN_OBJECT")
    keys = set(value)
    if not set(required) <= keys or not keys <= {*required, *optional}:
        raise PuzzleDeclarationInvalid(f"PUZZLE_DECLARATION_{where}_NOT_CLOSED")
    return value


def _text(value: Any, where: str, maximum: int = SHORT_TEXT, *, nullable: bool = False) -> None:
    if value is None and nullable:
        return
    if not isinstance(value, str) or not value or len(value) > maximum or "<" in value or ">" in value:
        raise PuzzleDeclarationInvalid(f"PUZZLE_DECLARATION_{where}_TEXT_INVALID")
    if _CONTROL.search(value) or _LINKISH.search(value):
        raise PuzzleDeclarationInvalid(f"PUZZLE_DECLARATION_{where}_TEXT_NOT_PLAIN")


def _integer(value: Any, where: str, low: int, high: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
        raise PuzzleDeclarationInvalid(f"PUZZLE_DECLARATION_{where}_NUMBER_INVALID")


def _list(value: Any, where: str, low: int, high: int) -> list[Any]:
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise PuzzleDeclarationInvalid(f"PUZZLE_DECLARATION_{where}_LIST_INVALID")
    return value


@lru_cache(maxsize=1)
def _catalogue_entries() -> tuple[tuple[str, str, int], ...]:
    document = _load_json("output-catalogue.v1.json")
    return tuple((e["componentId"], e["componentKind"], e["kindVersion"]) for e in document["outputCatalogue"])


def validate_puzzle_output(output: Any) -> dict[str, Any]:
    """The puzzle-bearing keys of an induction turn output: `outputs` (closed PUZZLE declarations) and, for the caller to store,
    the full `pieceStates`. Anything else in a declaration is refused."""
    outputs = output.get("outputs") if isinstance(output, Mapping) else None
    if outputs is not None:
        for declaration in _list(outputs, "OUTPUTS", 0, MAXIMUM_OUTPUTS):
            if isinstance(declaration, Mapping) and declaration.get("componentKind") in ADDITIVE_KINDS:
                from .goal_outputs import validate_goal_declaration  # the four additive kinds are validated by their own closed shapes

                validate_goal_declaration(declaration)
            else:
                validate_puzzle_declaration(declaration)
    states = output.get("pieceStates") if isinstance(output, Mapping) else None
    if states is not None:
        if not isinstance(states, Mapping) or len(states) > 64:
            raise PuzzleDeclarationInvalid("PUZZLE_OUTPUT_STATES_INVALID")
        for stored in states.values():
            if not isinstance(stored, Mapping) or set(stored) != set(empty_state()) or stored["state"] not in PIECE_STATES:
                raise PuzzleDeclarationInvalid("PUZZLE_OUTPUT_STATES_INVALID")
            _text(stored["value"], "PUZZLE_OUTPUT_STATE", 600, nullable=True)
    return dict(output)


def validate_puzzle_declaration(declaration: Any) -> dict[str, Any]:
    """Refuse anything but the closed PUZZLE shape: another kind, an undeclared component, an extra key (an action, a script), markup."""
    top = _shape(
        declaration,
        "OUTPUT",
        ("schemaVersion", "outputId", "componentId", "componentKind", "kindVersion", "state", "title", "data", "pointTargets", "fallback"),
    )
    if top["schemaVersion"] != SCHEMA_VERSION or top["componentKind"] != COMPONENT_KIND or top["kindVersion"] != KIND_VERSION:
        raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_KIND_NOT_DECLARED")
    if (top["componentId"], top["componentKind"], top["kindVersion"]) not in _catalogue_entries():
        raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_COMPONENT_NOT_IN_CATALOGUE")
    if not isinstance(top["outputId"], str) or not _OUTPUT_ID.fullmatch(top["outputId"]) or top["state"] not in OUTPUT_STATES:
        raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_OUTPUT_INVALID")
    title = _shape(top["title"], "TITLE", ("key", "text"))
    if not isinstance(title["key"], str) or not _CODE.fullmatch(title["key"]):
        raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_TITLE_KEY_INVALID")
    _text(title["text"], "TITLE")
    data = _shape(top["data"], "DATA", ("phase", "categories", "pieces", "links", "progress", "recent"), ("cover", "pack"))
    if "pack" in data:
        label = _shape(data["pack"], "PACK", ("packId", "isGeneral", "text"))
        if not isinstance(label["packId"], str) or not _DOMAIN.fullmatch(label["packId"]) or not isinstance(label["isGeneral"], bool):
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_PACK_INVALID")
        _text(label["text"], "PACK", nullable=True)
    if data["phase"] not in PHASES or ("cover" in data and data["phase"] != "COVER"):
        raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_PHASE_INVALID")
    if "cover" in data:
        cover = _shape(data["cover"], "COVER", COVER_KEYS)
        for key in COVER_KEYS:
            _text(cover[key], "COVER", COVER_TEXT)
    category_ids: list[str] = []
    for category in _list(data["categories"], "CATEGORIES", 1, 12):
        category = _shape(category, "CATEGORY", ("categoryId", "labelKey", "label", "optional", "hueIndex"))
        if not isinstance(category["categoryId"], str) or not _CATEGORY_ID.fullmatch(category["categoryId"]):
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_CATEGORY_ID_INVALID")
        if not isinstance(category["labelKey"], str) or not _CODE.fullmatch(category["labelKey"]) or not isinstance(category["optional"], bool):
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_CATEGORY_INVALID")
        _text(category["label"], "CATEGORY")
        _integer(category["hueIndex"], "CATEGORY", 1, 7)
        category_ids.append(category["categoryId"])
    piece_ids: list[str] = []
    for piece in _list(data["pieces"], "PIECES", 1, 64):
        piece = _shape(
            piece,
            "PIECE",
            ("pieceId", "categoryId", "label", "needed", "weight", "state", "value", "basis", "evidenceRef", "sourceLine"),
            ("layout", "connectsVia"),
        )
        if not isinstance(piece["pieceId"], str) or not _ID.fullmatch(piece["pieceId"]) or piece["categoryId"] not in category_ids:
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_PIECE_INVALID")
        if piece["state"] not in PIECE_STATES or piece["basis"] not in (None, *BASES) or not isinstance(piece["needed"], bool):
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_PIECE_STATE_INVALID")
        _text(piece["label"], "PIECE")
        _integer(piece["weight"], "PIECE", 1, 9)
        _text(piece["value"], "PIECE", nullable=True)
        _text(piece["evidenceRef"], "PIECE", 64, nullable=True)
        _text(piece["sourceLine"], "PIECE", nullable=True)
        if "connectsVia" in piece and (not isinstance(piece["connectsVia"], str) or not _VIA.fullmatch(piece["connectsVia"])):
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_PIECE_CONNECTS_VIA_INVALID")
        if "layout" in piece:
            layout = _shape(piece["layout"], "LAYOUT", ("col", "row", "w", "h"))
            _integer(layout["col"], "LAYOUT", 0, 11)
            _integer(layout["row"], "LAYOUT", 0, 11)
            _integer(layout["w"], "LAYOUT", 1, 6)
            _integer(layout["h"], "LAYOUT", 1, 6)
        piece_ids.append(piece["pieceId"])
    if len(set(piece_ids)) != len(piece_ids) or len(set(category_ids)) != len(category_ids):
        raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_IDS_NOT_UNIQUE")
    for link in _list(data["links"], "LINKS", 0, 64):
        link = _shape(link, "LINK", ("from", "to", "reason"))
        if link["from"] not in piece_ids or link["to"] not in piece_ids:
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_LINK_UNKNOWN_PIECE")
        _text(link["reason"], "LINK")
    progress = _shape(data["progress"], "PROGRESS", ("inPlace", "total", "neededDone", "neededOf"))
    for key in progress:
        _integer(progress[key], "PROGRESS", 0, 64)
    if progress["inPlace"] > progress["total"] or progress["neededDone"] > progress["neededOf"]:
        raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_PROGRESS_INVALID")
    recent = _shape(data["recent"], "RECENT", ("landed", "found", "completed"))
    for key, known in (("landed", piece_ids), ("found", piece_ids), ("completed", category_ids)):
        if not all(identifier in known for identifier in _list(recent[key], "RECENT", 0, 64)):
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_RECENT_UNKNOWN_ID")
    for target in _list(top["pointTargets"], "POINT_TARGETS", 0, 64):
        target = _shape(target, "POINT_TARGET", ("targetId", "label"))
        if target["targetId"] not in piece_ids:
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_POINT_TARGET_UNKNOWN_PIECE")
        _text(target["label"], "POINT_TARGET")
    for block in _list(top["fallback"], "FALLBACK", 1, 3):
        block = _shape(block, "FALLBACK_BLOCK", ("type", "data"))
        if block["type"] != "TEXT":
            raise PuzzleDeclarationInvalid("PUZZLE_DECLARATION_FALLBACK_TYPE_INVALID")
        _text(_shape(block["data"], "FALLBACK_DATA", ("text",))["text"], "FALLBACK")
    return dict(top)
