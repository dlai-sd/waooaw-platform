"""The OwnerMessage a skill returns for the owner, and the check that no other owner prose leaves a skill."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.7 (OwnerMessage)
# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (OwnerMessage, closed schema)
# Constitutional basis: C-049, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

CODE = re.compile(r"^[a-z][a-z0-9_.]{2,63}$")
# Per-field limits recorded in the schema file at plan time (pack O open decision 4).
MAX_OBSERVED = 8
MAX_UNKNOWN = 8
MAX_OPTIONS = 4
MAX_EVIDENCE_REFS = 20
MAX_PARAMS = 10
MAX_PARAM_TEXT = 200
OWNER_MESSAGE_KEYS = frozenset({"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"})
ITEM_KEYS = frozenset({"code", "params", "evidenceRefs"})
# Output keys whose content is not a conversation with the owner: proposals are items the owner approves as artifacts, the owner
# message is the closed structure itself, and `outputs`, `understanding` and `pieceStates` carry PUZZLE OutputDeclarations, the
# UnderstandingResult and the stored piece states (WC220-R061, R062): pack-authored labels and the customer's own quoted words,
# validated against their closed shapes by OutputGuard before they leave the adapter. `goalState` and `calibration` carry the goal state
# (the customer's goals with their quotes, lessons in plain words) and the calibration report (WC220-R029, R039, R049), validated the same way.
STRUCTURED_KEYS = frozenset({"ownerMessage", "proposals", "outputs", "understanding", "pieceStates", "goalState", "calibration", "learning", "plannerContext", "goalFlow", "offerConnection"})
PROSE_MINIMUM_WORDS = 4
_WORD = re.compile(r"[^\W\d_]+")


class OwnerMessageInvalidError(ValueError):
    """The structure is not the closed OwnerMessage schema."""


def item(code: str, params: Mapping[str, Any] | None = None, evidence_refs: Sequence[str] = ()) -> dict[str, Any]:
    """One structured statement: a code and values, never a sentence."""
    result: dict[str, Any] = {"code": code}
    if params:
        result["params"] = dict(params)
    if evidence_refs:
        result["evidenceRefs"] = list(dict.fromkeys(evidence_refs))
    return result


def _check_item(value: Any, where: str) -> None:
    if not isinstance(value, Mapping) or not set(value) <= ITEM_KEYS or "code" not in value:
        raise OwnerMessageInvalidError(f"{where} is not an owner message item")
    if not isinstance(value["code"], str) or not CODE.fullmatch(value["code"]):
        raise OwnerMessageInvalidError(f"{where}.code")
    params = value.get("params", {})
    if not isinstance(params, Mapping) or len(params) > MAX_PARAMS:
        raise OwnerMessageInvalidError(f"{where}.params")
    for key, param in params.items():
        scalar = (
            param is None or isinstance(param, (bool, int, float)) or (isinstance(param, str) and len(param) <= MAX_PARAM_TEXT)
        )
        if not isinstance(key, str) or not scalar:
            raise OwnerMessageInvalidError(f"{where}.params.{key}")
    refs = value.get("evidenceRefs", [])
    if not isinstance(refs, list) or not all(isinstance(ref, str) and 1 <= len(ref) <= 256 for ref in refs):
        raise OwnerMessageInvalidError(f"{where}.evidenceRefs")


def validate_owner_message(value: Any) -> dict[str, Any]:
    """Refuse a missing field, an unknown field, a second question or an over-long list."""
    if not isinstance(value, Mapping) or set(value) != OWNER_MESSAGE_KEYS:
        raise OwnerMessageInvalidError("ownerMessage must have exactly " + ", ".join(sorted(OWNER_MESSAGE_KEYS)))
    for name, limit in (("observed", MAX_OBSERVED), ("unknown", MAX_UNKNOWN), ("options", MAX_OPTIONS)):
        entries = value[name]
        if not isinstance(entries, list) or len(entries) > limit:
            raise OwnerMessageInvalidError(f"{name} must be a list of at most {limit}")
        for index, entry in enumerate(entries):
            _check_item(entry, f"{name}[{index}]")
    for name in ("ask", "nextStep"):
        if value[name] is not None:
            _check_item(value[name], name)
    refs = value["evidenceRefs"]
    if not isinstance(refs, list) or len(refs) > MAX_EVIDENCE_REFS or len(set(refs)) != len(refs):
        raise OwnerMessageInvalidError("evidenceRefs")
    if not all(isinstance(ref, str) and 1 <= len(ref) <= 256 for ref in refs):
        raise OwnerMessageInvalidError("evidenceRefs")
    return dict(value)


def owner_message(
    *,
    observed: Sequence[dict[str, Any]] = (),
    unknown: Sequence[dict[str, Any]] = (),
    ask: dict[str, Any] | None = None,
    next_step: dict[str, Any] | None = None,
    options: Sequence[dict[str, Any]] = (),
    evidence_refs: Sequence[str] = (),
) -> dict[str, Any]:
    return validate_owner_message(
        {
            "observed": list(observed)[:MAX_OBSERVED],
            "unknown": list(unknown)[:MAX_UNKNOWN],
            "ask": ask,
            "nextStep": next_step,
            "options": list(options)[:MAX_OPTIONS],
            "evidenceRefs": list(dict.fromkeys(evidence_refs))[:MAX_EVIDENCE_REFS],
        }
    )


def _is_prose(text: str) -> bool:
    return len(_WORD.findall(text)) >= PROSE_MINIMUM_WORDS


def find_owner_prose(output: Mapping[str, Any]) -> list[str]:
    """Paths of free owner prose in a terminal output: a sentence-like string anywhere but in proposals or the owner message."""
    found: list[str] = []

    def walk(value: Any, path: str) -> None:
        if isinstance(value, str):
            if _is_prose(value):
                found.append(path)
        elif isinstance(value, Mapping):
            for key, child in value.items():
                walk(child, f"{path}.{key}" if path else str(key))
        elif isinstance(value, (list, tuple)):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    for key, child in output.items():
        if key not in STRUCTURED_KEYS:
            walk(child, str(key))
    return found
