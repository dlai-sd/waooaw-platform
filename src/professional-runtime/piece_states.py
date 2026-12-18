"""The bounded shape of the induction piece states the agent returns and receives back (WC-220)."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R061)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import json
import re
from typing import Any, Final

MAXIMUM_PIECES: Final = 64
MAXIMUM_PIECE_ID_CHARACTERS: Final = 64
MAXIMUM_STATE_WORD_CHARACTERS: Final = 16
MAXIMUM_VALUE_CHARACTERS: Final = 600
MAXIMUM_REFERENCE_CHARACTERS: Final = 64
MAXIMUM_PIECE_STATES_CHARACTERS: Final = 98304
BASES: Final = frozenset({"STATED", "INFERRED", "OBSERVED"})
STATE_KEYS: Final = frozenset({"state", "value", "basis", "evidenceRef", "sourceKey", "pending", "asked"})
PENDING_KEYS: Final = frozenset({"value", "evidenceRef", "basis"})
_PIECE_ID = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def _text(value: Any, maximum: int, *, nullable: bool) -> bool:
    if value is None:
        return nullable
    return isinstance(value, str) and 0 < len(value) <= maximum and "\x00" not in value


def _basis(value: Any) -> bool:
    return value is None or value in BASES


def _pending(value: Any) -> bool:
    return value is None or (
        isinstance(value, dict)
        and set(value) <= PENDING_KEYS
        and _text(value.get("value"), MAXIMUM_VALUE_CHARACTERS, nullable=True)
        and _text(value.get("evidenceRef"), MAXIMUM_REFERENCE_CHARACTERS, nullable=True)
        and _basis(value.get("basis"))
    )


def piece_state_is_valid(state: Any) -> bool:
    """A state word, or the full state the agent returned: its state, value, basis, evidence reference, source key, pending change and asked flag."""
    if isinstance(state, str):
        return _text(state, MAXIMUM_STATE_WORD_CHARACTERS, nullable=False)
    return (
        isinstance(state, dict)
        and set(state) <= STATE_KEYS
        and _text(state.get("state"), MAXIMUM_STATE_WORD_CHARACTERS, nullable=False)
        and _text(state.get("value"), MAXIMUM_VALUE_CHARACTERS, nullable=True)
        and _basis(state.get("basis"))
        and _text(state.get("evidenceRef"), MAXIMUM_REFERENCE_CHARACTERS, nullable=True)
        and _text(state.get("sourceKey"), MAXIMUM_REFERENCE_CHARACTERS, nullable=True)
        and _pending(state.get("pending"))
        and isinstance(state.get("asked", False), bool)
    )


def piece_states_are_valid(states: Any) -> bool:
    """A bounded map of piece id to a state word or a full state; anything else is refused, never trimmed."""
    return (
        isinstance(states, dict)
        and len(states) <= MAXIMUM_PIECES
        and all(
            isinstance(key, str) and _PIECE_ID.fullmatch(key) is not None and piece_state_is_valid(state)
            for key, state in states.items()
        )
        and len(json.dumps(states, ensure_ascii=False)) <= MAXIMUM_PIECE_STATES_CHARACTERS
    )
