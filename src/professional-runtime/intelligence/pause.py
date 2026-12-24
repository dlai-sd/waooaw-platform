# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §5 (R063)
# Constitutional basis: C-059 (Implementation Traceability)
"""Pausing one professional type through its own loop switch, with no effect on any other professional.

The state is a plain value: the set of professional types that are paused. Pausing or resuming returns a new value and never touches a
neighbour. Every read fails closed: a type that cannot be identified, a state that cannot be read or is not a state counts as paused. The
switch reaches the loop through `PausableStop`, which wraps the StopPort a turn already has, so the loop reads it first in every step as it
reads the planner switch (the stop reason is PLANNER_SWITCH_OFF). Nothing here names a professional; the type id is data.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from trial_ports import StopPort


@dataclass(frozen=True)
class PauseState:
    paused: frozenset[str] = frozenset()


def _identified(type_id: Any) -> bool:
    return isinstance(type_id, str) and bool(type_id.strip())


def pause(state: PauseState, type_id: str) -> PauseState:
    """The state with one professional type paused. An unidentifiable type is refused, never paused as a wildcard."""
    if not _identified(type_id):
        raise ValueError("PAUSE_TYPE_REQUIRED")
    return PauseState(state.paused | {type_id})


def resume(state: PauseState, type_id: str) -> PauseState:
    """The state with only that type resumed; every other pause stays as it was."""
    if not _identified(type_id):
        raise ValueError("PAUSE_TYPE_REQUIRED")
    return PauseState(state.paused - {type_id})


def is_paused(state: Any, type_id: Any) -> bool:
    """Fail closed: a state that is not a PauseState, or a type that is not identified, is paused."""
    if not isinstance(state, PauseState) or not _identified(type_id):
        return True
    return type_id in state.paused


def loop_on(state: Any, type_id: Any, *, switch_on: bool) -> bool:
    """The loop runs for a type only when its own switch is on and it is not paused."""
    return switch_on is True and not is_paused(state, type_id)


class PausableStop:
    """A StopPort that adds one professional's pause to the stop state the turn already reads. Emergency Stop and the kill switch pass through
    unchanged; only the planner switch of this professional's turns is closed by a pause, and a pause state that cannot be read closes it too."""

    def __init__(self, inner: StopPort, type_id: str, read: Callable[[], PauseState]) -> None:
        self._inner, self._type_id, self._read = inner, type_id, read

    def emergency_stop(self, relationship_id: str) -> bool:
        return self._inner.emergency_stop(relationship_id)

    def skill_held(self, skill_id: str, relationship_id: str) -> bool:
        return self._inner.skill_held(skill_id, relationship_id)

    def planner_enabled(self) -> bool:
        try:
            state = self._read()
        except Exception:
            return False
        return bool(self._inner.planner_enabled()) and not is_paused(state, self._type_id)


__all__ = ["PausableStop", "PauseState", "is_paused", "loop_on", "pause", "resume"]
