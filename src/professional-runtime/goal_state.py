"""The bounded shapes of the goal state and the other goal-turn inputs that travel between the Business Platform, this service and the agent (WC-220 story 4)."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R029, WC220-R049)
# Constitutional basis: C-001, C-059, C-101
#
# The closed shapes of the goal state itself stay with the agent (`normalised_goal_state`); this is only the boundary that keeps an oversized or
# malformed value off the wire, in the same style as `piece_states`. A value that breaks a bound is refused whole, never trimmed.

from __future__ import annotations

import json
import re
from typing import Any, Final

ACTIVE_TABS: Final = ("INDUCT", "GOALS", "OPERATIONS")
MAXIMUM_GOAL_STATE_CHARACTERS: Final = 131072
MAXIMUM_PACKAGES: Final = 12
MAXIMUM_PACKAGE_UNITS: Final = 24
MAXIMUM_SIGNALS: Final = 40
MAXIMUM_OBSERVED_INPUTS: Final = 20
MAXIMUM_EDIT_CHARACTERS: Final = 600
GOAL_STATE_KEYS: Final = frozenset(
    {
        "schemaVersion",
        "goals",
        "baselines",
        "awaiting",
        "profile",
        "reframed",
        "saidOnce",
        "learned",
        "calibrationLog",
        "previewDrafts",
        "corrections",
    }
)
MAXIMUM_CORRECTIONS: Final = 12
CORRECTION_KEYS: Final = frozenset({"correctionId", "goalId", "assumptionId", "pieceId", "text", "evidenceRef"})
AWAITING: Final = frozenset({"NONE", "CONFIRMATION", "CHANGE", "PROFILE_AGREEMENT"})
PROFILE_STATES: Final = frozenset({"NOT_OFFERED", "OFFERED", "RUN"})
_PACKAGE_CODE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
_COMPONENT_ID = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_SIGNAL_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_INPUT_ID = re.compile(r"^[a-z][a-z0-9_]{1,40}$")
_ITEM_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def _text(value: Any, maximum: int, *, nullable: bool = False) -> bool:
    if value is None:
        return nullable
    return isinstance(value, str) and 0 < len(value) <= maximum and "\x00" not in value


def _integer(value: Any, low: int, high: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value < 10**12


def _within(state: dict[str, Any], name: str, kind: type, maximum: int) -> bool:
    return name not in state or (isinstance(state[name], kind) and len(state[name]) <= maximum)


def _correction_is_valid(correction: Any) -> bool:
    """One owner correction as the agent writes it: the owner's own words with the assumption they correct and their evidence reference."""
    return (
        isinstance(correction, dict)
        and set(correction) <= CORRECTION_KEYS
        and {"correctionId", "goalId", "assumptionId", "text", "evidenceRef"} <= set(correction)
        and _text(correction["correctionId"], 32)
        and _text(correction["goalId"], 32)
        and _text(correction["assumptionId"], 32)
        and _text(correction.get("pieceId"), 32, nullable=True)
        and _text(correction["text"], 200)
        and _text(correction["evidenceRef"], 64)
    )


def goal_state_is_valid(state: Any) -> bool:
    """The agent's goal state: a closed set of keys, each collection bounded, the whole bounded in size."""
    return (
        isinstance(state, dict)
        and set(state) <= GOAL_STATE_KEYS
        and len(json.dumps(state, ensure_ascii=False, default=str)) <= MAXIMUM_GOAL_STATE_CHARACTERS
        and _within(state, "goals", dict, 8)
        and _within(state, "baselines", dict, 8)
        and _within(state, "previewDrafts", dict, 3)
        and _within(state, "reframed", list, 8)
        and _within(state, "saidOnce", list, 24)
        and _within(state, "learned", list, 12)
        and _within(state, "calibrationLog", list, 100)
        and _within(state, "corrections", list, MAXIMUM_CORRECTIONS)
        and all(_correction_is_valid(correction) for correction in state.get("corrections", ()))
        and state.get("awaiting", "NONE") in AWAITING
        and state.get("profile", "NOT_OFFERED") in PROFILE_STATES
    )


def packages_are_valid(packages: Any) -> bool:
    """The published packages as counted units only: a code, a name and components of an id, a quantity and a cadence. No price field exists."""
    if not isinstance(packages, list) or len(packages) > MAXIMUM_PACKAGES:
        return False
    for package in packages:
        if (
            not isinstance(package, dict)
            or set(package) != {"packageCode", "name", "components"}
            or not isinstance(package["packageCode"], str)
            or not _PACKAGE_CODE.fullmatch(package["packageCode"])
            or not _text(package["name"], 40)
            or not isinstance(package["components"], list)
            or len(package["components"]) > MAXIMUM_PACKAGE_UNITS
        ):
            return False
        for component in package["components"]:
            if (
                not isinstance(component, dict)
                or set(component) != {"componentId", "quantity", "cadence"}
                or not isinstance(component["componentId"], str)
                or not _COMPONENT_ID.fullmatch(component["componentId"])
                or not _integer(component["quantity"], 0, 100000)
                or not _text(component["cadence"], 32)
            ):
                return False
    return True


def profile_signals_are_valid(signals: Any) -> bool:
    """Profile signal readings (a rating on the 0 to 5 scale with its evidence text), bounded."""
    if not isinstance(signals, list) or len(signals) > MAXIMUM_SIGNALS:
        return False
    return all(
        isinstance(signal, dict)
        and set(signal) <= {"signalId", "rating", "evidence", "source", "asOf", "evidenceRef"}
        and isinstance(signal.get("signalId"), str)
        and bool(_SIGNAL_ID.fullmatch(signal["signalId"]))
        and _integer(signal.get("rating"), 0, 5)
        and _text(signal.get("evidence"), 240, nullable=True)
        and _text(signal.get("source"), 80, nullable=True)
        and _text(signal.get("asOf"), 32, nullable=True)
        and _text(signal.get("evidenceRef"), 64, nullable=True)
        for signal in signals
    )


def observed_inputs_are_valid(inputs: Any) -> bool:
    """Funnel inputs read from public pages: an input id, a range, an evidence reference and the source that decides how it may be kept."""
    if not isinstance(inputs, list) or len(inputs) > MAXIMUM_OBSERVED_INPUTS:
        return False
    return all(
        isinstance(entry, dict)
        and set(entry) <= {"inputId", "low", "high", "evidenceRef", "asOf", "sourceId"}
        and isinstance(entry.get("inputId"), str)
        and bool(_INPUT_ID.fullmatch(entry["inputId"]))
        and _number(entry.get("low"))
        and ("high" not in entry or _number(entry["high"]))
        and _text(entry.get("evidenceRef"), 64)
        and _text(entry.get("asOf"), 32, nullable=True)
        and _text(entry.get("sourceId"), 40, nullable=True)
        for entry in inputs
    )


def preview_edit_is_valid(edit: Any) -> bool:
    """The owner's edit of one preview draft: which draft and the words they wrote."""
    return (
        isinstance(edit, dict)
        and set(edit) == {"itemId", "editedText"}
        and isinstance(edit["itemId"], str)
        and bool(_ITEM_ID.fullmatch(edit["itemId"]))
        and _text(edit["editedText"], MAXIMUM_EDIT_CHARACTERS)
    )


def as_of_is_valid(value: Any) -> bool:
    return isinstance(value, str) and bool(_DATE.fullmatch(value))
