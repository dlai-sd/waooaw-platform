"""The closed OwnerMessage as Professional Runtime reads it. The skill image has its own copy; a test keeps the two equal."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (OwnerMessage, closed schema)
# Constitutional basis: C-049, C-062, C-063
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

CODE = re.compile(r"^[a-z][a-z0-9_.]{2,63}$")
MAX_OBSERVED = 8
MAX_UNKNOWN = 8
MAX_OPTIONS = 4
MAX_EVIDENCE_REFS = 20
MAX_PARAMS = 10
MAX_PARAM_TEXT = 200
OWNER_MESSAGE_KEYS = frozenset({"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"})
ITEM_KEYS = frozenset({"code", "params", "evidenceRefs"})


class OwnerMessageInvalidError(ValueError):
    """The structure is not the closed OwnerMessage schema."""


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
