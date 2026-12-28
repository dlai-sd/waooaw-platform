"""The agent's planner declaration read as data: the generic shape checks and the owner words, with no agent or domain named in code."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.2 (WC220-R016, WC220-R047)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from tool_loop import HARD_MAX_STEPS, ToolDeclarationSource
from trial_tools import TrialToolSet

ACTIONS = ("OBSERVE", "ASK", "PROPOSE", "WAIT", "CELEBRATE", "ESCALATE", "PLAN")
SCHEMA_VERSIONS = ("1.0", "1.1")
LATIN_SUFFIX = "-Latn"
FALLBACK_LANGUAGE = "en-IN"
LANGUAGES = ("en-IN", "hi-IN", "mr-IN")
STRIP_STATES = ("looking", "asking", "waiting", "preparing")
_ID = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
MAXIMUM_CAPABILITY_LINE = 240  # the request builder keeps no more than this of a capability line


class PlannerDeclarationInvalid(ValueError):  # noqa: N818 - a domain condition name shared with the declaration loader and its tests
    """The declaration breaks a rule; the planner does not start from it."""


@dataclass(frozen=True)
class Capability:
    capability_id: str
    skill_id: str
    skill_version: str
    operation: str
    actions: tuple[str, ...]
    trial_safe: bool
    requires: tuple[str, ...]
    competitor_read: bool
    tools: tuple[str, ...]
    verifies: str | None = None
    line: str | None = (
        None  # what the capability does, in plain words, so the reasoner can tell capabilities apart (WC-227 D-014)
    )
    continuity: bool = (
        False  # declared essential: it may run in the bounded continuity mode (ADR-074 Amendment 1); absent is not admitted
    )


@dataclass(frozen=True)
class PlannerDeclaration:
    raw: Mapping[str, Any]
    actions: tuple[str, ...]
    default_steps: int
    hard_steps: int
    capabilities: Mapping[str, Capability]
    hostile_rules: tuple[tuple[str, re.Pattern[str]], ...]
    texts: Mapping[str, Mapping[str, str]]
    guards: Mapping[str, Any] = field(default_factory=dict)
    schema_version: str = "1.0"

    @classmethod
    def from_document(
        cls,
        document: Mapping[str, Any],
        declarations: ToolDeclarationSource | None = None,
        trial_tools: TrialToolSet | None = None,
    ) -> PlannerDeclaration:
        version = document.get("schemaVersion", "1.0")
        if version not in SCHEMA_VERSIONS:
            raise PlannerDeclarationInvalid("PLANNER_SCHEMA_VERSION_UNSUPPORTED")
        actions = tuple(document.get("actions", ()))
        if not actions or not set(actions) <= set(ACTIONS) or len(set(actions)) != len(actions):
            raise PlannerDeclarationInvalid("PLANNER_ACTIONS_INVALID")
        steps = document.get("steps")
        if not isinstance(steps, Mapping) or not all(
            type(steps.get(name)) is int and steps[name] >= 1 for name in ("default", "hard")
        ):
            raise PlannerDeclarationInvalid("PLANNER_STEPS_INVALID")
        # The declaration may lower the limits, never raise them above the tool loop's own hard limit.
        hard = min(steps["hard"], HARD_MAX_STEPS)
        default = min(steps["default"], hard)
        capabilities: dict[str, Capability] = {}
        for entry in document.get("capabilities", ()):
            capability = cls._capability(entry, actions, declarations, trial_tools)
            if capability.capability_id in capabilities:
                raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_DUPLICATE")
            capabilities[capability.capability_id] = capability
        for capability in capabilities.values():
            if capability.verifies is not None and (
                capability.verifies not in capabilities or capability.verifies == capability.capability_id
            ):
                raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_VERIFIES_UNKNOWN")
        rules: list[tuple[str, re.Pattern[str]]] = []
        for rule in document.get("hostileRules", ()):
            try:
                rules.append((str(rule["ruleId"]), re.compile(rule["pattern"])))
            except (KeyError, re.error, TypeError) as error:
                raise PlannerDeclarationInvalid("PLANNER_HOSTILE_RULE_INVALID") from error
        texts = document.get("texts", {})
        if not isinstance(texts, Mapping) or any(
            not isinstance(by_language, Mapping) or not isinstance(by_language.get(FALLBACK_LANGUAGE), str)
            for by_language in texts.values()
        ):
            raise PlannerDeclarationInvalid("PLANNER_TEXT_NEEDS_THE_FALLBACK_LANGUAGE")
        strip = document.get("liveStrip", {})
        if set(strip) - set(ACTIONS) or not set(strip.values()) <= set(STRIP_STATES):
            raise PlannerDeclarationInvalid("PLANNER_STRIP_INVALID")
        guards = document.get("guards", {})
        if not isinstance(guards, Mapping):
            raise PlannerDeclarationInvalid("PLANNER_GUARDS_INVALID")
        return cls(document, actions, default, hard, capabilities, tuple(rules), texts, guards, str(version))

    @staticmethod
    def _capability(
        entry: Any, actions: tuple[str, ...], declarations: ToolDeclarationSource | None, trial_tools: TrialToolSet | None
    ) -> Capability:
        if not isinstance(entry, Mapping) or not _ID.fullmatch(str(entry.get("capabilityId", ""))):
            raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_INVALID")
        granted = tuple(entry.get("actions", ()))
        if not granted or not set(granted) <= set(actions):
            raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_ACTION_NOT_DECLARED")
        tools: tuple[str, ...] = ()
        if declarations is not None:
            declared = declarations.tools_for(entry["skillId"], entry["skillVersion"], entry["operation"])
            if not declared:
                raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_OPERATION_UNDECLARED")
            tools = tuple(sorted(declared))
            if entry.get("trialSafe") is True and trial_tools is not None and not all(trial_tools.allows(tool) for tool in tools):
                raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_NOT_TRIAL_SAFE")
        verifies = entry.get("verifies")
        if verifies is not None and (not isinstance(verifies, str) or not _ID.fullmatch(verifies)):
            raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_VERIFIES_INVALID")
        line = entry.get("line")
        if line is not None and (not isinstance(line, str) or not 1 <= len(line.strip()) <= MAXIMUM_CAPABILITY_LINE):
            raise PlannerDeclarationInvalid("PLANNER_CAPABILITY_LINE_INVALID")
        return Capability(
            entry["capabilityId"],
            entry["skillId"],
            entry["skillVersion"],
            entry["operation"],
            granted,
            entry.get("trialSafe") is True,
            tuple(entry.get("requires", ())),
            entry.get("competitorRead") is True,
            tools,
            verifies,
            line,
            entry.get("continuity") is True,
        )

    def text(self, key: str, language: str = FALLBACK_LANGUAGE, **values: Any) -> str:
        """The owner's words in the owner's language, falling back to English; a missing key is an error, never a guess."""
        by_language = self.texts.get(key)
        if by_language is None:
            raise PlannerDeclarationInvalid("PLANNER_TEXT_UNKNOWN")
        # A romanised key (hi-IN-Latn) falls back to the native words of the same language before English.
        template = (
            by_language.get(language) or by_language.get(language.removesuffix(LATIN_SUFFIX)) or by_language[FALLBACK_LANGUAGE]
        )
        return template.format(**{name: str(value) for name, value in values.items()})

    def screen_hostile(self, text: str) -> str | None:
        """The closed rule list over observed text (ADR-072 OI-3.3): the id of the first rule it breaks, or None."""
        for rule_id, pattern in self.hostile_rules:
            if pattern.search(text):
                return rule_id
        return None

    def section(self, name: str) -> Mapping[str, Any]:
        value = self.raw.get(name, {})
        return value if isinstance(value, Mapping) else {}


__all__ = [
    "ACTIONS",
    "FALLBACK_LANGUAGE",
    "LANGUAGES",
    "LATIN_SUFFIX",
    "SCHEMA_VERSIONS",
    "STRIP_STATES",
    "Capability",
    "PlannerDeclaration",
    "PlannerDeclarationInvalid",
]
