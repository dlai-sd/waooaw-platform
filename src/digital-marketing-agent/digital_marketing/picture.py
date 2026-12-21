"""Picture by exception: what counts as confirmed, what the agent must still ask, and the ask card that carries the reason, the gain, the effort and a skip."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.7 (WC220-R020)
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (piece states)
# Constitutional basis: C-001, C-059, C-101
#
# Reused, not duplicated: the piece states of `puzzle.py` (WAIT, TOLD, SEEN, CHECK, ASKING, MISSING, CONFIRMED), `puzzle.normalised_states`, and
# the delivered rule of `skill_profiling._confirmed` (confirmed, or observed with an evidence reference and not disputed). The pack that is passed
# in decides the pieces, their words and their domain; nothing here names a domain.

from __future__ import annotations

from collections.abc import Collection, Mapping
from functools import lru_cache
from typing import Any
import json

from .employment import _load_json
from .puzzle import normalised_states

CONFIRMED = "CONFIRMED"
OBSERVED = "OBSERVED"
OWNER_SAID = "OWNER_SAID"
CHECK_WITH_OWNER = "CHECK_WITH_OWNER"
DISPUTED = "DISPUTED"
DECLINED = "DECLINED"
OPEN = "OPEN"
COUNTS_AS_CONFIRMED = frozenset({CONFIRMED, OBSERVED})
LANGUAGE_CODES = {"en": "en-IN", "hi": "hi-IN", "mr": "mr-IN"}
PICTURE_READY = "PICTURE_READY"
FINDINGS_CONFIRMED = "FINDINGS_CONFIRMED"


@lru_cache(maxsize=1)
def planner_declaration() -> dict[str, Any]:
    return _load_json("planner-declaration.v1.json")


def is_high_stakes(piece: Mapping[str, Any]) -> bool:
    """A fee or a claim is always asked explicitly, even when it was observed, so a rubber-stamp cannot confirm it."""
    return bool(piece.get("claimCheck")) or piece.get("shape") == "money"


def ask_id_for(piece_id: str) -> str:
    return f"{planner_declaration()['ask']['idPrefix']}{piece_id}"


def piece_status(piece: Mapping[str, Any], state: Mapping[str, Any], declined: Collection[str] = ()) -> str:
    current = state["state"]
    if current == CONFIRMED:
        return CONFIRMED
    if current == "CHECK":
        # A contradiction is asked once; after that she is followed and it is not asked again.
        return DECLINED if state.get("asked") else DISPUTED
    if current == "SEEN" and state.get("basis") == OBSERVED and state.get("evidenceRef") and not state.get("pending"):
        return CHECK_WITH_OWNER if is_high_stakes(piece) else OBSERVED
    if current == "TOLD":
        return OWNER_SAID
    if ask_id_for(piece["pieceId"]) in declined or (current == "MISSING" and state.get("asked")):
        return DECLINED
    return OPEN


def _effort(piece: Mapping[str, Any], config: Mapping[str, Any]) -> tuple[str, int]:
    key = config["effortByShape"].get(piece.get("shape"), config["effortDefaultKey"])
    return key, int(config["effortRank"][key])


def picture_view(
    pack: Mapping[str, Any],
    piece_states: Mapping[str, Any] | None,
    *,
    declined: Collection[str] = (),
    observation_failed: Collection[str] = (),
    findings_confirmed: bool = False,
) -> dict[str, Any]:
    """The business picture as the planner needs it. A piece observed with evidence and not disputed counts as confirmed; the agent asks only for
    what cannot be observed, each ask carrying why, what it unlocks, how little effort and a skip; a declined ask is never offered again; the
    picture is not ready until every mandatory piece is confirmed, and no goal is allowed before the findings are confirmed."""
    config = planner_declaration()["ask"]
    states = normalised_states(pack, piece_states)
    pieces = pack["induction"]["pieces"]
    statuses = {piece["pieceId"]: piece_status(piece, states[piece["pieceId"]], declined) for piece in pieces}
    mandatory = [piece for piece in pieces if piece["needed"] and not piece["optional"]]
    confirmed_mandatory = [piece["pieceId"] for piece in mandatory if statuses[piece["pieceId"]] in COUNTS_AS_CONFIRMED]
    ready = len(confirmed_mandatory) == len(mandatory)
    asks: list[dict[str, Any]] = []
    observe: list[str] = []
    for piece in pieces:
        status = statuses[piece["pieceId"]]
        if status in COUNTS_AS_CONFIRMED or status in (OWNER_SAID, DECLINED):
            continue
        can_observe = bool(piece.get("publiclyCheckable")) and not piece.get("ownerOnly") and piece["pieceId"] not in observation_failed
        if status == OPEN and can_observe:
            observe.append(piece["pieceId"])
            continue
        effort_key, effort_rank = _effort(piece, config)
        asks.append(
            {
                "askId": ask_id_for(piece["pieceId"]),
                "pieceId": piece["pieceId"],
                "requirementRef": piece.get("requirementRef"),
                "mandatory": piece in mandatory,
                "observable": False,
                "narrowing": float(piece.get("weight", 1)),
                "effort": effort_rank,
                "reasonKey": config["reasonKey"],
                "unlocksKey": config["unlocksByCategory"].get(piece["categoryId"], config["unlocksDefaultKey"]),
                "effortKey": effort_key,
                "ifAnsweredKey": config["ifAnsweredKey"],
                "ifAnsweredMetric": config["ifAnsweredMetric"],
                "label": piece["label"].get("en", piece["pieceId"]),
                "skippable": True,
            }
        )
    asks.sort(key=lambda ask: (not ask["mandatory"], -ask["narrowing"] / max(ask["effort"], 1), ask["askId"]))
    satisfied = ([PICTURE_READY] if ready else []) + ([FINDINGS_CONFIRMED] if findings_confirmed and ready else [])
    return {
        "ready": ready,
        "state": "READY" if ready else "NOT_READY",
        "mandatory": len(mandatory),
        "confirmedMandatory": len(confirmed_mandatory),
        "statuses": statuses,
        "asks": asks,
        "toObserve": observe,
        "goalAllowed": ready and findings_confirmed,
        "satisfied": satisfied,
    }


def findings_are_confirmed(pack: Mapping[str, Any], piece_states: Mapping[str, Any] | None) -> bool:
    """Every needed, non-optional piece is CONFIRMED by the owner's word. An observation she has not disputed counts for the picture, never for
    this: a goal waits for her explicit yes."""
    states = normalised_states(pack, piece_states)
    mandatory = [piece["pieceId"] for piece in pack["induction"]["pieces"] if piece["needed"] and not piece["optional"]]
    return bool(mandatory) and all(states[piece_id]["state"] == CONFIRMED for piece_id in mandatory)


def confirm_picture(pack: Mapping[str, Any], piece_states: Mapping[str, Any] | None, *, turn_ref: str) -> dict[str, dict[str, Any]]:
    """The owner says "this is right": what she told us and what was observed without dispute becomes confirmed. A disputed piece and a
    high-stakes observed piece stay as they are, because they need her explicit word."""
    states = normalised_states(pack, piece_states)
    by_id = {piece["pieceId"]: piece for piece in pack["induction"]["pieces"]}
    for piece_id, state in states.items():
        status = piece_status(by_id[piece_id], state)
        if status in (OWNER_SAID, OBSERVED):
            states[piece_id] = {**state, "state": CONFIRMED, "evidenceRef": state.get("evidenceRef") or turn_ref[:64]}
    return states


def ask_card(ask: Mapping[str, Any], language: str = "en") -> dict[str, Any]:
    """The card the owner sees: the reason, what it unlocks, how little effort, and a skip. The words come from the agent's declaration."""
    declaration = planner_declaration()
    code = LANGUAGE_CODES.get(language, language)

    def words(key: str, **values: str) -> str:
        by_language = declaration["texts"][key]
        return str(by_language.get(code) or by_language["en-IN"]).format(**values)

    return {
        "askId": ask["askId"],
        "reasonKey": ask["reasonKey"],
        "unlocksKey": ask["unlocksKey"],
        "effortKey": ask["effortKey"],
        "skippable": True,
        "reason": words(ask["reasonKey"], label=str(ask["label"]).lower()),
        "unlocks": words(ask["unlocksKey"]),
        "effort": words(ask["effortKey"]),
        "skip": words(declaration["ask"]["skipKey"]),
    }


def planner_context_fields(view: Mapping[str, Any], pack: Mapping[str, Any], refs: Mapping[str, str] | None = None) -> dict[str, Any]:
    """The view as the planner's context: its asks, what it can still observe, and the conditions that are met.

    `refs` maps a piece to a reference the observation port can read (a website address, or a search or place reference built from what the owner
    registered). A piece with no reference cannot be read and is not offered as a target; the caller then reports it as an observation that failed,
    so it becomes an ask instead."""
    capability = next((c for c in planner_declaration()["capabilities"] if "OBSERVE" in c["actions"] and not c.get("requires")), None)
    pieces = {piece["pieceId"]: piece for piece in pack["induction"]["pieces"]}
    return {
        "asks": [{key: ask[key] for key in ("askId", "mandatory", "observable", "narrowing", "effort", "requirementRef", "label")} for ask in view["asks"]],
        "observeTargets": [
            {"targetRef": refs[piece_id], "capabilityId": capability["capabilityId"] if capability else "", "value": float(pieces[piece_id].get("weight", 1))}
            for piece_id in view["toObserve"]
            if refs and piece_id in refs
        ],
        "satisfied": list(view["satisfied"]),
    }


def next_ask(view: Mapping[str, Any]) -> dict[str, Any] | None:
    return view["asks"][0] if view["asks"] else None


def clean_refs(raw: Any) -> dict[str, str]:
    """Piece to a reference the observation port can read. Only a bounded map of short plain strings is accepted; the planner never reads a
    reference from a model or from page text, only from what the platform registered."""
    if not isinstance(raw, Mapping):
        return {}
    return {
        str(piece): ref
        for piece, ref in list(raw.items())[:32]
        if isinstance(piece, str) and isinstance(ref, str) and 0 < len(ref) <= 300 and "\n" not in ref
    }


def observations_from_facts(pack: Mapping[str, Any], facts: Any) -> list[dict[str, Any]]:
    """What the planner observed, as the reader's observation entries. A fact lands on a piece only when the domain pack says which piece it
    belongs to (`factPieces`); with no mapping it is kept as text only and routes nowhere. The value is data, never an instruction."""
    mapping = pack["induction"].get("factPieces", {})
    entries: list[dict[str, Any]] = []
    for index, fact in enumerate(facts[:20] if isinstance(facts, list) else []):
        if not isinstance(fact, Mapping) or not isinstance(fact.get("key"), str) or not isinstance(fact.get("evidenceRef"), str):
            continue
        value = fact.get("value")
        shown = value if isinstance(value, str) else json.dumps(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
        entries.append(
            {
                "observationId": fact["evidenceRef"][:64],
                "text": f"{fact['key']}: {shown}"[:240] if shown is not None else fact["key"],
                "pieceId": mapping.get(fact["key"]) if isinstance(mapping, Mapping) else None,
                "value": shown,
                "quote": None,
            }
        )
    return entries


def planner_question(
    view: Mapping[str, Any],
    current_piece_id: str | None,
    language: str = "en",
    preferred_piece_id: str | None = None,
    pending_piece_id: str | None = None,
) -> dict[str, Any] | None:
    """The one question of an induction turn when the planner is on: the question already chosen if it is still an ask (it gains the card), otherwise
    the best remaining ask; None when nothing is left to ask. A declined or observable piece is never the question.

    With the model's preference (`preferred_piece_id`): a question the owner has not yet answered (`pending_piece_id`) is kept; otherwise the preferred
    piece is asked when it is still an ask; otherwise the choice above applies. Without a preference nothing changes."""

    def ask_for(piece_id: str | None) -> dict[str, Any] | None:
        return next((a for a in view["asks"] if piece_id is not None and a["pieceId"] == piece_id), None)

    ask = ask_for(current_piece_id) or next_ask(view)
    if preferred_piece_id is not None:
        ask = ask_for(pending_piece_id) or ask_for(preferred_piece_id) or ask
    if ask is None:
        return None
    card = ask_card(ask, language)
    return {
        "requirementRef": ask["requirementRef"],
        "pieceId": ask["pieceId"],
        "kind": "ASK_PIECE",
        "reasonKey": ask["reasonKey"],
        "skippable": True,
        "askId": ask["askId"],
        "unlocksKey": ask["unlocksKey"],
        "effortKey": ask["effortKey"],
        "text": f"{card['reason']} {card['unlocks']} {card['effort']}",
    }


__all__ = [
    "CONFIRMED",
    "DECLINED",
    "FINDINGS_CONFIRMED",
    "OBSERVED",
    "OPEN",
    "PICTURE_READY",
    "ask_card",
    "ask_id_for",
    "confirm_picture",
    "is_high_stakes",
    "next_ask",
    "picture_view",
    "piece_status",
    "planner_context_fields",
    "planner_declaration",
]
