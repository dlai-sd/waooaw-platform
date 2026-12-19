"""The philosophy line and the fit check: inferred from the owner's words and what customers praise, provisional until she confirms it, and never a claim."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.9 (WC220-R021)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `understanding.never_claim_check` (the domain pack's never-claim words). The pack and the declared rules decide the words; nothing here
# names a domain. A second model may only block an output, never approve one: the code verdict is the floor.

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from .picture import planner_declaration
from .understanding import never_claim_check

PROVISIONAL = "PROVISIONAL"
CONFIRMED = "CONFIRMED"
FITS = "FITS"
MAYBE_NOT = "MAYBE_NOT"
UNKNOWN = "UNKNOWN"
_SENTENCES = re.compile(r"[^.!?\n\u0964]+[.!?\u0964]?")
_UPPER_WORD = re.compile(r"\b[A-Z]{4,}\b")
_DIGIT = re.compile(r"\d")


def _inert(text: str, maximum: int) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[<>]|\]\(", "", text)).strip()[:maximum]


def infer_philosophy(owner_words: Sequence[str], praise: Sequence[Mapping[str, str]] = ()) -> dict[str, Any] | None:
    """The line is the owner's own sentence when she said one (a belief, a promise, something that matters to her), otherwise a customer's praise
    kept as praise. It is PROVISIONAL, carries the evidence it came from, and is None when there is nothing to infer it from."""
    config = planner_declaration()["philosophy"]
    limit = int(config["maxLineCharacters"])
    markers = tuple(config["markers"])
    for index, message in enumerate(owner_words):
        for match in _SENTENCES.finditer(message):
            sentence = match.group().strip()
            if sentence and 0 < len(sentence) <= limit and any(marker in sentence.lower() for marker in markers):
                return {"line": _inert(sentence, limit), "state": PROVISIONAL, "basis": "OWNER_WORDS", "evidenceRef": f"owner:{index}"}
    for item in praise:
        text = _inert(str(item.get("text", "")), limit)
        if text and item.get("evidenceRef"):
            return {"line": text, "state": PROVISIONAL, "basis": "PRAISE", "evidenceRef": str(item["evidenceRef"])[:64]}
    return None


def confirm_philosophy(record: Mapping[str, Any], *, edited_line: str | None = None) -> dict[str, Any]:
    """Only the owner confirms (or rewrites) the line; her own rewrite is stored as her word."""
    limit = int(planner_declaration()["philosophy"]["maxLineCharacters"])
    if edited_line is not None:
        return {**record, "line": _inert(edited_line, limit), "state": CONFIRMED, "basis": "OWNER_STATED"}
    return {**record, "state": CONFIRMED}


def fit_check(
    output_text: str,
    philosophy: Mapping[str, Any] | None,
    pack: Mapping[str, Any],
    *,
    proof_refs: Sequence[str] = (),
    model_blocks: bool = False,
) -> dict[str, Any]:
    """Voice, promise and proof of an output against the line, and the domain layer's claims check, which the line can never replace.

    `claims.ok` False means the output is blocked whatever the fit says. `model_blocks` is a second reader's objection: it can turn a fit into
    MAYBE_NOT and nothing else."""
    config = planner_declaration()["philosophy"]
    claims = never_claim_check(output_text, pack["induction"].get("neverClaim", []))
    claims_view = {"ok": bool(claims["ok"]), "reason": claims.get("reason")}
    if philosophy is None or not philosophy.get("line"):
        return {"fit": UNKNOWN, "dimensions": {}, "provisional": False, "claims": claims_view, "blocked": not claims_view["ok"]}
    line = str(philosophy["line"])
    out_low, line_low = output_text.lower(), line.lower()
    exclaims = output_text.count("!") - line.count("!")
    shouting = len(_UPPER_WORD.findall(output_text)) > len(_UPPER_WORD.findall(line))
    unlicensed = [word for word in config["promiseWords"] if word in out_low and word not in line_low]
    unproven = bool(_DIGIT.search(output_text)) and not proof_refs
    dimensions = {
        "VOICE": "OK" if exclaims <= int(config["maxExtraExclamations"]) and not shouting else "OFF",
        "PROMISE": "OK" if not unlicensed else "OFF",
        "PROOF": "OK" if not unproven else "OFF",
    }
    fits = all(value == "OK" for value in dimensions.values()) and not model_blocks
    return {
        "fit": FITS if fits else MAYBE_NOT,
        "dimensions": dimensions,
        "provisional": philosophy.get("state") != CONFIRMED,
        "claims": claims_view,
        "blocked": not claims_view["ok"],
    }


__all__ = ["CONFIRMED", "FITS", "MAYBE_NOT", "PROVISIONAL", "UNKNOWN", "confirm_philosophy", "fit_check", "infer_philosophy"]
