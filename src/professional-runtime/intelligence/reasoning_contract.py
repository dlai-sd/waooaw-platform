"""The reasoning contract: the allow-listed, minimised request, the v2 decision schema helpers, script detection and contact tokens."""

# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-9, SD-11 and §5.1, §5.2
# Constitutional basis: C-059 (Implementation Traceability)
#
# The model sees what this builder allows and nothing else: the owner's words of this turn, typed facts, goals, decisions, workstreams, eligible
# capabilities, limits and the language. Contact-book entries, third-party names, phone numbers, e-mail addresses and free-form page text are
# replaced by stable tokens (CONTACT_1) or dropped. Nothing here names a professional: the declaration data and the caller's inputs carry that.

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

REQUEST_SCHEMA = "waooaw.reasoning-request/v1"
DECISION_SCHEMA_VERSION = 2
FACT_KINDS = ("CONFIRMED", "OBSERVED", "INFERRED", "SUPERSEDED", "STALE", "OWNER_SAID", "SAID", "PROPOSED", "DECIDED")
FRESHNESS = ("CURRENT", "STALE", "SUPERSEDED")
SCRIPTS = ("native", "romanised")
OWNER_SCRIPT_KEY = "owner_script"
MAXIMUM_FACT_CHARACTERS = 200
MAXIMUM_LINE_CHARACTERS = 240
MAXIMUM_SKILL_LINE_CHARACTERS = 320
MAXIMUM_ADMITTED_SKILLS = 60
DEVANAGARI = range(0x0900, 0x0980)
NATIVE_SHARE = 0.5
REQUEST_KEYS = frozenset(
    {
        "schema",
        "professional",
        "relationshipRef",
        "turnRef",
        "runId",
        "stepIndex",
        "language",
        "script",
        "ownerSaid",
        "facts",
        "goals",
        "decisions",
        "workstreams",
        "lessons",
        "corrections",
        "actions",
        "eligibleCapabilities",
        "admittedSkills",
        "limits",
        "policyContext",
    }
)
_FACT_KEYS = ("kind", "key", "value", "evidenceRef", "observedAt", "freshness")
_ITEM_KEYS = {
    "goals": ("id", "line", "status"),
    "decisions": ("id", "line", "decidedAt"),
    "workstreams": ("id", "line", "state"),
    "lessons": ("lessonId", "line", "skill", "evidenceRef"),
    "corrections": ("key", "was", "now", "at"),
}
_WORD_KEYS = frozenset({"line", "was", "now"})
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<![\w])\+?\d[\d\s\-()]{6,}\d(?![\w])")
_REASON_WORD = re.compile(r"^[A-Z][A-Z0-9_:]{1,63}$")


def detect_script(text: str, language: str = "hi-IN") -> str:
    """The script of the owner's message, deterministically: the share of Devanagari among its letters. English is written in its own script, so
    an `en-IN` owner is always `native`; a Hindi or Marathi message in Latin letters is `romanised`."""
    if language == "en-IN":
        return "native"
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return "native"
    share = sum(1 for char in letters if ord(char) in DEVANAGARI) / len(letters)
    return "native" if share >= NATIVE_SHARE else "romanised"


def reply_script(owner_script: str, requested: str | None = None) -> str:
    """Replies mirror the owner's script unless the owner asked for the other one."""
    if requested in SCRIPTS:
        return str(requested)
    return owner_script if owner_script in SCRIPTS else "native"


def owner_script_fact(script: str, turn_ref: str, observed_at: str) -> dict[str, Any]:
    """The detected script as an OWNER_SAID fact, so the choice of script is recorded with its evidence."""
    return {
        "kind": "OWNER_SAID",
        "key": OWNER_SCRIPT_KEY,
        "value": script,
        "evidenceRef": f"turn:{turn_ref}",
        "observedAt": observed_at,
        "freshness": "CURRENT",
    }


def canonical_digest(value: Any) -> str:
    return (
        "sha256:"
        + hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    )


class ContactTokens:
    """Stable tokens for the people in the owner's contact book and for any phone number or e-mail address in a text. The same person gets the same
    token for the whole turn; the mapping stays in this object and is never put in a request."""

    def __init__(self, contacts: Iterable[str] = ()) -> None:
        self._tokens: dict[str, str] = {}
        self._names: list[str] = []
        for contact in contacts:
            key = self._key(str(contact))
            if key and key not in self._tokens:
                self._tokens[key] = f"CONTACT_{len(self._tokens) + 1}"
            if key and key.startswith("name:"):
                self._names.append(str(contact).strip())
        self._names.sort(key=len, reverse=True)

    @staticmethod
    def _key(raw: str) -> str:
        digits = re.sub(r"\D", "", raw)
        if "@" in raw:
            return "mail:" + raw.strip().casefold()
        if len(digits) >= 7:
            return "tel:" + digits[-10:]
        return "name:" + raw.strip().casefold() if raw.strip() else ""

    def _token(self, raw: str) -> str:
        key = self._key(raw)
        if key not in self._tokens:
            self._tokens[key] = f"CONTACT_{len(self._tokens) + 1}"
        return self._tokens[key]

    def _replacement(self, name: str) -> Callable[[re.Match[str]], str]:
        def replace(_match: re.Match[str]) -> str:
            return self._token(name)

        return replace

    def scrub(self, text: str, *, phones: bool = True) -> str:
        """Names, e-mail addresses and (unless `phones` is off, for structured members such as dates) phone numbers become tokens."""
        for name in self._names:
            pattern = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)
            text = pattern.sub(self._replacement(name), text)
        text = _EMAIL.sub(lambda match: self._token(match.group(0)), text)
        return _PHONE.sub(lambda match: self._token(match.group(0)), text) if phones else text


@dataclass(frozen=True)
class TurnInputs:
    """What the caller knows for this turn. Every member is data the request builder filters; none is sent as it is."""

    owner_said: str = ""
    facts: Sequence[Mapping[str, Any]] = ()
    goals: Sequence[Mapping[str, Any]] = ()
    decisions: Sequence[Mapping[str, Any]] = ()
    workstreams: Sequence[Mapping[str, Any]] = ()
    lessons: Sequence[Mapping[str, Any]] = ()
    corrections: Sequence[Mapping[str, Any]] = ()
    contacts: Sequence[str] = ()
    quiet_hours: str | None = None
    requested_script: str | None = None
    capability_lines: Mapping[str, str] = field(default_factory=dict)
    skills: Sequence[Mapping[str, Any]] = ()
    unavailable: Sequence[str] = ()


class ReasoningRequestBuilder:
    """Builds `waooaw.reasoning-request/v1` from the allow-list. A member that is not on the list cannot appear, whatever the caller passed."""

    def __init__(self, professional_type: str, professional_version: str) -> None:
        self._type, self._version = professional_type, professional_version

    def build(
        self,
        *,
        inputs: TurnInputs,
        relationship_ref: str,
        turn_ref: str,
        run_id: str,
        step_index: int,
        language: str,
        script: str,
        observed_at: str,
        actions: Sequence[str],
        eligible: Sequence[str],
        steps_left: int,
        allowance_left_paise: int,
        refused: Sequence[str] = (),
    ) -> dict[str, Any]:
        tokens = ContactTokens(inputs.contacts)
        detected = detect_script(inputs.owner_said, language)
        facts = [owner_script_fact(detected, turn_ref, observed_at)]
        facts.extend(fact for fact in (self._fact(raw, tokens) for raw in inputs.facts) if fact is not None)
        limits: dict[str, Any] = {
            "stepsLeft": max(0, steps_left),
            "allowanceLeftPaise": max(0, allowance_left_paise),
            "hardStop": False,
        }
        if inputs.quiet_hours:
            limits["quietHours"] = tokens.scrub(str(inputs.quiet_hours))[:MAXIMUM_LINE_CHARACTERS]
        request = {
            "schema": REQUEST_SCHEMA,
            "professional": {"typeId": self._type, "version": self._version},
            "relationshipRef": relationship_ref,
            "turnRef": turn_ref,
            "runId": run_id,
            "stepIndex": step_index,
            "language": language,
            "script": script,
            "ownerSaid": tokens.scrub(inputs.owner_said)[: MAXIMUM_FACT_CHARACTERS * 10],
            "facts": facts,
            "actions": list(actions),
            "eligibleCapabilities": [
                {
                    "capabilityId": capability,
                    "line": tokens.scrub(str(inputs.capability_lines.get(capability, capability.lower().replace("_", " "))))[
                        :MAXIMUM_LINE_CHARACTERS
                    ],
                }
                for capability in eligible
            ],
            "admittedSkills": [
                {
                    "skillId": str(raw["skillId"])[:MAXIMUM_LINE_CHARACTERS],
                    "name": str(raw["skillId"]).replace("_", " ").title()[:MAXIMUM_LINE_CHARACTERS],
                    "line": tokens.scrub(str(raw.get("line", "")))[:MAXIMUM_SKILL_LINE_CHARACTERS],
                    "plannable": bool(raw.get("plannable")),
                }
                for raw in list(inputs.skills)[:MAXIMUM_ADMITTED_SKILLS]
                if isinstance(raw, Mapping) and isinstance(raw.get("skillId"), str)
            ],
            "limits": limits,
            "policyContext": {
                "readOnly": True,
                "notes": [
                    word
                    for word in (*refused, *(f"UNAVAILABLE:{name}".upper() for name in inputs.unavailable))
                    if _REASON_WORD.fullmatch(str(word))
                ],
            },
        }
        source = {
            "goals": inputs.goals,
            "decisions": inputs.decisions,
            "workstreams": inputs.workstreams,
            "lessons": inputs.lessons,
            "corrections": inputs.corrections,
        }
        for name, allowed in _ITEM_KEYS.items():
            request[name] = [self._item(raw, allowed, tokens) for raw in source[name] if isinstance(raw, Mapping)]
        assert set(request) == REQUEST_KEYS
        return request

    @staticmethod
    def _scalar(value: Any, tokens: ContactTokens, *, words: bool = True) -> Any:
        if isinstance(value, str):
            return tokens.scrub(value, phones=words)[:MAXIMUM_LINE_CHARACTERS]
        if isinstance(value, (bool, int, float)) or value is None:
            return value
        return None

    def _fact(self, raw: Any, tokens: ContactTokens) -> dict[str, Any] | None:
        """A typed fact with its evidence. Free-form text (a page, a long paragraph) is not a fact and is dropped, never shortened."""
        if not isinstance(raw, Mapping) or raw.get("kind") not in FACT_KINDS or not isinstance(raw.get("evidenceRef"), str):
            return None
        value = raw.get("value")
        if isinstance(value, str) and len(value) > MAXIMUM_FACT_CHARACTERS:
            return None
        if value is not None and not isinstance(value, (str, bool, int, float)):
            return None
        fact = {name: self._scalar(raw.get(name), tokens, words=name == "value") for name in _FACT_KEYS}
        if fact["freshness"] not in FRESHNESS:
            fact["freshness"] = "CURRENT"
        return fact

    def _item(self, raw: Mapping[str, Any], allowed: Sequence[str], tokens: ContactTokens) -> dict[str, Any]:
        return {name: self._scalar(raw.get(name), tokens, words=name in _WORD_KEYS) for name in allowed}


def decision_schema() -> dict[str, Any]:
    """The closed shape of `waooaw.decision-proposal/v2` as the model is told it. Authority, entitlement and permission are never fields."""
    return {
        "schemaVersion": DECISION_SCHEMA_VERSION,
        "keys": sorted(
            {
                "schemaVersion",
                "action",
                "capabilityId",
                "target",
                "purpose",
                "askId",
                "moment",
                "text",
                "reason",
                "expected",
                "uncertainty",
                "evidenceRefs",
                "candidateSkills",
                "workstreamRef",
                "escalateTo",
                "learnedFrom",
            }
        ),
        "escalateTo": ["OWNER", "GUARDIAN", "OPERATOR"],
        "reasonMaximumCharacters": MAXIMUM_LINE_CHARACTERS,
    }


__all__ = [
    "DECISION_SCHEMA_VERSION",
    "FACT_KINDS",
    "OWNER_SCRIPT_KEY",
    "REQUEST_KEYS",
    "REQUEST_SCHEMA",
    "ContactTokens",
    "ReasoningRequestBuilder",
    "TurnInputs",
    "canonical_digest",
    "decision_schema",
    "detect_script",
    "owner_script_fact",
    "reply_script",
]
