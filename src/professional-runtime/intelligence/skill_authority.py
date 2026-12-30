"""Per-skill authority of the pinned relationship, as the Business Platform already derives it, read from the dispatch envelope."""

# Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005, EA-1 gate G1)
# Constitutional basis: C-059 (Implementation Traceability)
#
# Nothing here mints a decision or a mandate. The mandate still pins one skill (the anchor) and its constitutional decision; for any OTHER admitted skill
# the planner may select, the platform states in `skillAuthority` the facts it already holds for that skill (accepted configuration, authority state,
# the skill's own constitutional actions, the exclusions the mandate always carries). A capability of another skill runs only when those facts say it
# is granted; a skill the platform did not state is not granted (fail closed). The anchor skill is judged by the mandate itself, as before.

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

GRANTED_STATES = frozenset({"GRANTED", "CONSTRAINED"})
NOT_AUTHORIZED = "NOT_AUTHORIZED"


@dataclass(frozen=True)
class SkillGrant:
    state: str
    permitted_actions: frozenset[str]
    exclusions: frozenset[str]


def _words(raw: Any) -> frozenset[str]:
    return frozenset(str(item) for item in raw if isinstance(item, str) and item) if isinstance(raw, list) else frozenset()


class SkillAuthority:
    """What the envelope says about each admitted skill. An absent or malformed statement leaves no grants."""

    def __init__(self, raw: Any, anchor_skill: Any, anchor_exclusions: Any = ()) -> None:
        self._anchor = None if anchor_skill is None else str(anchor_skill)
        self._anchor_exclusions = frozenset(str(item) for item in (anchor_exclusions or ()))
        self._grants: dict[tuple[str, str], SkillGrant] = {}
        for item in raw if isinstance(raw, list) else []:
            if not isinstance(item, Mapping):
                continue
            skill, version, state = item.get("skillId"), item.get("skillVersion"), item.get("authorityState")
            if isinstance(skill, str) and skill and isinstance(version, str) and version and isinstance(state, str):
                self._grants[(skill, version)] = SkillGrant(
                    state, _words(item.get("permittedActions")), _words(item.get("exclusions"))
                )

    def permits(self, capability: Any) -> bool:
        """True for the anchor skill (its authority is the mandate) and for a skill granted for this relationship whose exclusions do not name the
        capability's operation or planner action. Every other skill is refused."""
        if str(capability.skill_id) == self._anchor:
            return True
        grant = self._grants.get((str(capability.skill_id), str(capability.skill_version)))
        if grant is None or grant.state not in GRANTED_STATES or not grant.permitted_actions:
            return False
        named = {str(capability.operation), *(str(action) for action in capability.actions)}
        return not named & (grant.exclusions | self._anchor_exclusions)


__all__ = ["GRANTED_STATES", "NOT_AUTHORIZED", "SkillAuthority", "SkillGrant"]
