"""The trial-safe tool set and the trial check of the tool loop: only declared, listed tools run in a trial, and everything unknown is denied."""

# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.1 to §6.3 (WC220-R015, WC220-R017)
# Implements: adr/ADR-072-ai-native-trial-evaluation-profile-planner-calculator-hire-order-and-budget.md decision 1 (C.7 a, b)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol

from tool_catalogue import TOOLS

TRIAL_MODE = "TRIAL_ADVISORY"
# WC236-R003: the hire's advice-only profiling envelope: the same tool restriction as the Trial, with no expiry of its own.
HIRE_ADVISORY_MODE = "HIRE_ADVISORY"
CONTINUITY_MODE = "CONTINUITY_BOUNDED"
ESSENTIAL_MODE = "ESSENTIAL_ONLY"
KNOWN_MODES = frozenset({TRIAL_MODE, HIRE_ADVISORY_MODE, "ACTIVE_BOUNDED", CONTINUITY_MODE, ESSENTIAL_MODE})
DENIED_IN_TRIAL = "ADAPTER_TOOL_DENIED_IN_TRIAL"
MODE_UNKNOWN = "ADAPTER_TRIAL_MODE_UNKNOWN"
TRIAL_EXPIRED = "ADAPTER_TRIAL_EXPIRED"


class TrialToolSetInvalid(ValueError):  # noqa: N818 - a domain condition name shared with the tool loader and its tests
    """The trial tool data breaks its own rules; no trial tool runs from it."""


class OperationModeUnknownError(RuntimeError):
    """The operation mode or the trial expiry could not be read; the tool loop fails closed."""


@dataclass(frozen=True)
class OperationMode:
    """The relationship's operation mode from the authoritative platform state, never from a model or an adapter."""

    mode: str | None
    expires_at: datetime | None = None


class OperationModeSource(Protocol):  # pragma: no cover
    def resolve(self, relationship_id: str) -> OperationMode:
        """Raises OperationModeUnknownError when the state cannot be read."""


@dataclass(frozen=True)
class TrialToolSet:
    """`trial-tools.v1.json` read as data: the effective trial-safe set is the listed tools plus any future tool that now exists."""

    safe: frozenset[str]
    denied: frozenset[str]
    future: frozenset[str]

    @classmethod
    def from_document(cls, document: Mapping[str, Any], catalogue: Sequence[str] | None = None) -> TrialToolSet:
        known = frozenset(TOOLS if catalogue is None else catalogue)
        listed = document.get("trialSafeTools")
        if document.get("mode") != TRIAL_MODE or document.get("defaultForUnlisted") != "DENY":
            raise TrialToolSetInvalid("TRIAL_TOOLS_DEFAULT_NOT_DENY")
        if not isinstance(listed, list) or not all(isinstance(tool, str) for tool in listed) or len(set(listed)) != len(listed):
            raise TrialToolSetInvalid("TRIAL_TOOLS_LIST_INVALID")
        if not set(listed) <= known:
            raise TrialToolSetInvalid("TRIAL_TOOLS_UNKNOWN_TOOL")
        denied = frozenset(str(entry["tool"]) for entry in document.get("deniedInTrial", []))
        if not denied <= known or denied & set(listed):
            raise TrialToolSetInvalid("TRIAL_TOOLS_DENIED_INVALID")
        future = frozenset(str(entry["tool"]) for entry in document.get("futureTrialSafeTools", []))
        if future & known & denied:
            raise TrialToolSetInvalid("TRIAL_TOOLS_DENIED_INVALID")
        return cls(frozenset(listed) | (future & known), denied, future)

    def allows(self, tool: str) -> bool:
        return tool in self.safe and tool not in self.denied


@dataclass(frozen=True)
class TrialDecision:
    allowed: bool
    reason: str | None = None
    tool: str | None = None
    mode: str | None = None


class TrialToolPolicy:
    """Decides, for one step of the tool loop, whether the requested tools may run for this relationship."""

    def __init__(
        self,
        tools: TrialToolSet,
        modes: OperationModeSource,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._tools = tools
        self._modes = modes
        self._now = now or (lambda: datetime.now(timezone.utc))

    def evaluate(self, relationship_id: str, declared: Mapping[str, bool], requested: Sequence[str]) -> TrialDecision:
        """Outside the trial nothing changes. In the trial only `declared` ∩ the trial-safe set may run; an unresolved mode, an unconfirmed
        expiry or an expired trial denies every tool (fail closed)."""
        try:
            state = self._modes.resolve(relationship_id)
        except Exception:  # OperationModeUnknownError or any other failure to read the authoritative state is an unknown mode
            return TrialDecision(False, MODE_UNKNOWN)
        if state.mode not in KNOWN_MODES:
            return TrialDecision(False, MODE_UNKNOWN, mode=state.mode)
        if state.mode == HIRE_ADVISORY_MODE:
            for tool in requested:
                if tool not in declared or not self._tools.allows(tool):
                    return TrialDecision(False, DENIED_IN_TRIAL, tool, state.mode)
            return TrialDecision(True, mode=state.mode)
        if state.mode != TRIAL_MODE:
            return TrialDecision(True, mode=state.mode)
        if state.expires_at is None:
            return TrialDecision(False, MODE_UNKNOWN, mode=state.mode)
        expires = state.expires_at if state.expires_at.tzinfo else state.expires_at.replace(tzinfo=timezone.utc)
        if self._now() >= expires:
            return TrialDecision(False, TRIAL_EXPIRED, mode=state.mode)
        for tool in requested:
            if tool not in declared or not self._tools.allows(tool):
                return TrialDecision(False, DENIED_IN_TRIAL, tool, state.mode)
        return TrialDecision(True, mode=state.mode)

    def allowed_tools(self, declared: Mapping[str, bool]) -> frozenset[str]:
        """The tools a trial invocation of an operation may use: what it declares and the trial-safe set allows."""
        return frozenset(tool for tool in declared if self._tools.allows(tool))


__all__ = [
    "DENIED_IN_TRIAL",
    "HIRE_ADVISORY_MODE",
    "KNOWN_MODES",
    "MODE_UNKNOWN",
    "TRIAL_EXPIRED",
    "TRIAL_MODE",
    "OperationMode",
    "OperationModeSource",
    "OperationModeUnknownError",
    "TrialDecision",
    "TrialToolPolicy",
    "TrialToolSet",
    "TrialToolSetInvalid",
]
