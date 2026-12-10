"""The PR side of the Founder's kill switch: reads Business Platform's state and fails closed when it cannot."""

# Implements: adr/ADR-063-skill-tool-surface-and-fetch-worker.md section 5 (kill switch per skill and per relationship, fail closed)
# Constitutional basis: C-023, C-041, C-063
from __future__ import annotations

from collections.abc import Callable

from tool_loop import KillSwitchUnknownError


class BusinessPlatformKillSwitch:
    """`read(skill_id, relationship_id)` is Business Platform's signed internal read (business.skill_is_held). Any failure, and any
    answer that is not exactly true or false, is an unknown switch: the loop stops and the conversation layer will not route to the skill."""

    def __init__(self, read: Callable[[str, str], bool]) -> None:
        self._read = read

    def held(self, skill_id: str, relationship_id: str) -> bool:
        try:
            answer = self._read(skill_id, relationship_id)
        except Exception as error:
            raise KillSwitchUnknownError from error
        if not isinstance(answer, bool):
            raise KillSwitchUnknownError
        return answer
