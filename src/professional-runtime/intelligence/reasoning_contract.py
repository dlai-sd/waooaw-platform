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
from typing import Any, cast

REQUEST_SCHEMA = "waooaw.reasoning-request/v1"
DECISION_SCHEMA_VERSION = 2
FACT_KINDS = ("CONFIRMED", "OBSERVED", "INFERRED", "SUPERSEDED", "STALE", "OWNER_SAID", "SAID", "PROPOSED", "DECIDED")
FRESHNESS = ("CURRENT", "STALE", "SUPERSEDED")
SCRIPTS = ("native", "romanised")
OWNER_SCRIPT_KEY = "owner_script"
MAXIMUM_FACT_CHARACTERS = 200
MAXIMUM_LINE_CHARACTERS = 240
MAXIMUM_SKILL_LINE_CHARACTERS = (
    600  # a skill's own description and when-to-use are never shortened below the longest the manifest carries
)
MAXIMUM_ADMITTED_SKILLS = 60
MAXIMUM_OBSERVABLE_TARGETS = 12  # what the planner offers to read this turn; an OBSERVE may name only one of these
MAXIMUM_SETTLED_QUESTIONS = 8
GOAL_OPTIONAL_KEYS = ("skill", "baseline", "target", "measure", "unit", "cadence", "deadline", "priority")
MAXIMUM_GOAL_FOCUS = 15
MAXIMUM_SETTLED_QUESTION_CHARACTERS = 160
MAXIMUM_EXPERTISE_SKILLS = 12  # a safety ceiling on the guidance one request can carry; the professional's own bound (default 3) is lower and is a resource default
MAXIMUM_EXPERTISE_CHARACTERS = (
    9000  # one skill's guidance (its own text, at most 4000) plus the packs it is consulted with (at most 6000 more in total)
)
MAXIMUM_EXPERTISE_AVAILABLE = 60
MAXIMUM_FIGURES_WANTED = 8
MAXIMUM_EXPERTISE_ABOUT_CHARACTERS = 160
MAXIMUM_EXPERTISE_CONSULT_WHEN_CHARACTERS = 240
MAXIMUM_SKILL_LINKS = 12
# Earlier conversation is its own member: the fact-size limit above is unchanged and does not apply to it.
MAXIMUM_HISTORY_ITEMS = 80  # the character budget is the real bound; this only stops a pathological store
MAXIMUM_HISTORY_TEXT_CHARACTERS = 1500
MAXIMUM_HISTORY_CHARACTERS = 9000
HISTORY_CLASSES = (
    "OWNER_SAID",
    "PROFESSIONAL_SAID",
    "RECOMMENDED",
)  # never DECIDED or OUTCOME: those come only from approvals and the ledger
HISTORY_WHY = frozenset(
    {
        "OWNER_STATEMENT",
        "REVISITED",
        "LATEST_EXCHANGE",
        "ACTIVE_WORKSTREAM",
        "ACTIVE_GOAL",
        "REFERENCED",
        "EARLIER_STATEMENT",
        "OPEN_ITEM",
        "SAME_WORDS",
        "RECOMMENDATION",
    }
)  # why the selector chose an item: for tests and telemetry, never sent to the model
DEVANAGARI = range(0x0900, 0x0980)
NATIVE_SHARE = 0.5
TRIGGER_KINDS = frozenset(
    {"OBSERVATION_RESULT", "EXECUTION_RESULT", "BUSINESS_EVENT", "LEARNED_EVIDENCE", "SCHEDULER_TICK"}
)  # an owner turn names none: it has the owner's words
_TRIGGER_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{3,63}")
REQUEST_KEYS = frozenset(
    {
        "trigger",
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
        "observableTargets",
        "admittedSkills",
        "history",
        "settledQuestions",
        "goalFocus",
        "expertise",
        "expertiseAvailable",
        "figuresWanted",
        "limits",
        "policyContext",
    }
)
_FACT_KEYS = ("kind", "key", "value", "evidenceRef", "observedAt", "freshness")
_ITEM_KEYS = {
    "goals": ("id", "line", "status", "skill", "baseline", "target", "measure", "unit", "cadence", "deadline", "priority"),
    "decisions": ("id", "line", "decidedAt"),
    "workstreams": ("id", "line", "state"),
    "lessons": ("lessonId", "line", "skill", "evidenceRef"),
    "corrections": ("key", "was", "now", "at"),
}
_WORD_KEYS = frozenset({"line", "was", "now"})
APPLIED_BEFORE_WORDS = frozenset({"IMPROVED", "WORSE", "NO_CLEAR_CHANGE", "INCONCLUSIVE", "NO_OUTCOME_YET"})
LEARNING_STAGE_WORDS = frozenset({"RETRIEVED", "APPLIED_TO_PROPOSAL", "EXECUTED", "OUTCOME_OBSERVED", "IMPROVEMENT_DEMONSTRATED"})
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
    history: Sequence[Mapping[str, Any]] = ()
    observe_targets: Sequence[
        Mapping[str, Any]
    ] = ()  # {target, capabilityId, purpose}: the sources the planner offers to read, none when it offers none
    unavailable: Sequence[str] = ()
    settled_questions: Sequence[
        str
    ] = ()  # questions the owner already answered and that are still fresh: the reasoner must not ask them again
    goal_focus: Sequence[
        Mapping[str, Any]
    ] = ()  # where each confirmed goal stands and the next meaningful step, derived from the platform's own records (goal_progress.goal_focus)
    outcomes: Sequence[
        Mapping[str, Any]
    ] = ()  # the ledger's reconciled outcomes as the platform served them: read to derive goal focus, never sent as they are
    pending_items: Sequence[
        Mapping[str, Any]
    ] = ()  # pending entries with the goal, workstream and skill they belong to, as the platform served them: read to scope approvals, never sent as they are
    expertise: Sequence[
        Mapping[str, Any]
    ] = ()  # admitted guidance consulted for this turn ({skillId, execution, guidance}): advice only, it changes no skill's `execution` and grants no authority
    expertise_available: Sequence[
        Mapping[str, Any]
    ] = ()  # the other skills whose expertise the reasoner may ask for in this turn ({skillId, about}): a catalogue, never guidance
    # The business figures the owner may state that this professional can use ({figure key: units}); sent only to a reasoner layer that describes them
    figures_wanted: Mapping[str, Sequence[str]] = field(default_factory=dict)


def _need_state(item: Mapping[str, Any]) -> str:
    """What the platform records about a prerequisite skill: a verified outcome, an approved goal, or nothing yet."""
    return item["state"] if item.get("state") in ("VERIFIED", "APPROVED") else "NOT_VERIFIED"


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
        trigger: Mapping[str, str] | None = None,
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
                self._skill(raw, tokens)
                for raw in list(inputs.skills)[:MAXIMUM_ADMITTED_SKILLS]
                if isinstance(raw, Mapping) and isinstance(raw.get("skillId"), str)
            ],
            "history": self._history(inputs.history, tokens),
            "observableTargets": [
                {
                    "target": tokens.scrub(str(item["target"]))[:MAXIMUM_LINE_CHARACTERS],
                    "capabilityId": str(item.get("capabilityId", ""))[:MAXIMUM_LINE_CHARACTERS],
                    "purpose": tokens.scrub(str(item.get("purpose", "")))[:MAXIMUM_LINE_CHARACTERS],
                }
                for item in list(inputs.observe_targets)[:MAXIMUM_OBSERVABLE_TARGETS]
                if isinstance(item, Mapping) and isinstance(item.get("target"), str) and item["target"]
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
        # what happened when a lesson was applied before: one closed word, carried only when the platform assessed it (WC229-R047)
        served_lessons = [item for item in source["lessons"] if isinstance(item, Mapping)]
        for lesson, raw in zip(cast(list[dict[str, Any]], request["lessons"]), served_lessons, strict=True):
            if raw.get("appliedBefore") in APPLIED_BEFORE_WORDS:
                lesson["appliedBefore"] = raw["appliedBefore"]
            if raw.get("learningStage") in LEARNING_STAGE_WORDS:
                lesson["learningStage"] = raw["learningStage"]
        # what the platform recorded about a goal beyond its title is carried only when it was served, so a goal without it is as it was before
        for goal in request["goals"]:  # type: ignore[attr-defined]
            for key in GOAL_OPTIONAL_KEYS:
                if goal.get(key) is None:
                    goal.pop(key, None)
        focus = [self._focus(item, tokens) for item in list(inputs.goal_focus)[:MAXIMUM_GOAL_FOCUS] if isinstance(item, Mapping)]
        if focus:
            request["goalFocus"] = focus
        # present only when there is something settled, so a turn with none is byte for byte the request it was before
        settled = [tokens.scrub(str(item))[:MAXIMUM_SETTLED_QUESTION_CHARACTERS] for item in inputs.settled_questions][
            :MAXIMUM_SETTLED_QUESTIONS
        ]
        if settled:
            request["settledQuestions"] = settled
        # present only when guidance was consulted, so a turn that consulted none is byte for byte the request it was before
        guidance = [
            {
                "skillId": str(item["skillId"])[:MAXIMUM_LINE_CHARACTERS],
                "execution": str(item["execution"]) if _REASON_WORD.fullmatch(str(item.get("execution", ""))) else "UNKNOWN",
                "guidance": tokens.scrub(str(item["guidance"]))[:MAXIMUM_EXPERTISE_CHARACTERS],
            }
            for item in list(inputs.expertise)[:MAXIMUM_EXPERTISE_SKILLS]
            if isinstance(item, Mapping) and isinstance(item.get("skillId"), str) and str(item.get("guidance", "")).strip()
        ]
        if guidance:
            request["expertise"] = guidance
        available = [
            {
                "skillId": str(item["skillId"])[:MAXIMUM_LINE_CHARACTERS],
                **(
                    {"about": tokens.scrub(str(item["about"]))[:MAXIMUM_EXPERTISE_ABOUT_CHARACTERS]}
                    if str(item.get("about", "")).strip()
                    else {}
                ),
                **(
                    {"consultWhen": tokens.scrub(str(item["consultWhen"]))[:MAXIMUM_EXPERTISE_CONSULT_WHEN_CHARACTERS]}
                    if str(item.get("consultWhen", "")).strip()
                    else {}
                ),
            }
            for item in list(inputs.expertise_available)[:MAXIMUM_EXPERTISE_AVAILABLE]
            if isinstance(item, Mapping) and isinstance(item.get("skillId"), str)
        ]
        if available:
            request["expertiseAvailable"] = available
        wanted = [
            {"figureKey": key.removeprefix("figure."), "units": list(units)[:4]}
            for key, units in list(inputs.figures_wanted.items())[:MAXIMUM_FIGURES_WANTED]
            if isinstance(key, str) and key.startswith("figure.")
        ]
        if wanted:
            request["figuresWanted"] = wanted
        if trigger is not None:
            # Reasoning may start from something other than an owner turn (a scheduled observation, an execution result, a business event, learned evidence). The trigger is a closed
            # kind and an identifier of the platform record, never free text; absent, the request is exactly what it was.
            kind, ref = str(trigger.get("kind")), str(trigger.get("ref"))
            if kind not in TRIGGER_KINDS or not _TRIGGER_REF.fullmatch(ref):
                raise ValueError("REASONING_TRIGGER_INVALID")
            request["trigger"] = {"kind": kind, "ref": ref}
        assert set(request) <= REQUEST_KEYS
        return request

    @staticmethod
    def _skill(raw: Mapping[str, Any], tokens: ContactTokens) -> dict[str, Any]:
        """One admitted skill: what it is for, what it needs first, and two readiness facts as closed words: `execution` (what can happen now) and `maturity`
        (how far the skill's own instructions and operations have been built, from the maturity derivation). `waitingFor` names the capability
        requirements not yet met. Every extension member is optional, so a caller that sends only `skillId` and `line` still builds."""
        identifier = str(raw["skillId"])[:MAXIMUM_LINE_CHARACTERS]
        view: dict[str, Any] = {
            "skillId": identifier,
            "name": identifier.replace("_", " ").title(),
            "line": tokens.scrub(str(raw.get("line", "")))[:MAXIMUM_SKILL_LINE_CHARACTERS],
        }
        if "plannable" in raw:
            view["plannable"] = bool(raw["plannable"])
        for key in ("execution", "maturity"):
            if isinstance(raw.get(key), str) and _REASON_WORD.fullmatch(str(raw[key])):
                view[key] = raw[key]
        if "state" in raw:
            # the skill's own recorded outcome for this business (the platform's reading, never the model's): the same closed words as a prerequisite's state
            view["state"] = _need_state(raw)
        waiting = [
            str(item)
            for item in list(raw.get("waitingFor") or ())[:MAXIMUM_SKILL_LINKS]
            if isinstance(item, str) and _REASON_WORD.fullmatch(item)
        ]
        if waiting:
            view["waitingFor"] = waiting
        needs = [
            {"skillId": str(item["skillId"])[:MAXIMUM_LINE_CHARACTERS], "state": _need_state(item)}
            for item in list(raw.get("needs") or ())[:MAXIMUM_SKILL_LINKS]
            if isinstance(item, Mapping) and isinstance(item.get("skillId"), str)
        ]
        if needs:
            view["needs"] = needs
        any_of = [
            [
                {"skillId": str(item["skillId"])[:MAXIMUM_LINE_CHARACTERS], "state": _need_state(item)}
                for item in group
                if isinstance(item, Mapping) and isinstance(item.get("skillId"), str)
            ]
            for group in list(raw.get("anyOf") or ())[:MAXIMUM_SKILL_LINKS]
            if isinstance(group, Sequence) and not isinstance(group, str)
        ]
        if any_of := [group for group in any_of if group]:
            view["anyOf"] = any_of
        return view

    @staticmethod
    def _history(entries: Sequence[Mapping[str, Any]], tokens: ContactTokens) -> list[dict[str, Any]]:
        """Earlier exchanges of this relationship, chosen by the caller for relevance, with their original wording (bounded, contact details tokenised).
        A class outside the three conversation classes is dropped: a conversation is never a decision or a verified outcome."""
        kept: list[dict[str, Any]] = []
        used = 0
        for raw in entries:
            if not isinstance(raw, Mapping) or raw.get("class") not in HISTORY_CLASSES or not isinstance(raw.get("text"), str):
                continue
            text = tokens.scrub(raw["text"])[:MAXIMUM_HISTORY_TEXT_CHARACTERS]
            if not text.strip() or len(kept) >= MAXIMUM_HISTORY_ITEMS or used + len(text) > MAXIMUM_HISTORY_CHARACTERS:
                continue
            item: dict[str, Any] = {
                "id": str(raw.get("id", ""))[:MAXIMUM_LINE_CHARACTERS],
                "class": raw["class"],
                "at": str(raw.get("at", ""))[:40],
                "text": text,
            }
            if isinstance(raw.get("skill"), str):
                item["skill"] = raw["skill"][:MAXIMUM_LINE_CHARACTERS]
            if isinstance(raw.get("conclusion"), Mapping):
                item["conclusion"] = {
                    key: tokens.scrub(str(value))[:MAXIMUM_LINE_CHARACTERS]
                    for key, value in raw["conclusion"].items()
                    if key in ("recommendation", "customerDecision", "nextAction", "openItems") and value
                }
            kept.append(item)
            used += len(text)
        return kept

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
        if isinstance(value, Mapping) and isinstance(value.get("value"), (int, float)) and isinstance(value.get("unit"), str):
            # An owner's typed business figure (value, unit) reaches the reasoner as one short line, "120 INR"; the stored quote and any other member stay out.
            raw = {**raw, "value": f"{value['value']:g} {value['unit']}"}
            value = raw["value"]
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

    @staticmethod
    def _focus(item: Mapping[str, Any], tokens: ContactTokens) -> dict[str, Any]:
        """One goal reading, through the same scrub as every other member: closed state words, the goal's id, the next step and at most three reasons."""
        reading: dict[str, Any] = {
            key: item[key] for key in ("goalId", "state", "skill", "reason", "missing", "verifiedSteps", "plan") if item.get(key)
        }
        # no default move is sent: the reasoner chooses among `options` (the platform keeps its own `next` for validation and ordering)
        if item.get("observedOutcome") in ("NONE", "OBSERVED"):
            reading["observedOutcome"] = item["observedOutcome"]
        for key in ("observedChange", "contribution"):
            if isinstance(item.get(key), str) and _REASON_WORD.fullmatch(item[key]):
                reading[key] = item[key]
        if isinstance(item.get("blockedBy"), list):
            reading["blockedBy"] = [
                {key: str(value)[:64] for key, value in block.items() if key in ("kind", "skill", "neededBy")}
                for block in item["blockedBy"][:3]
                if isinstance(block, Mapping)
            ]
        if item.get("line"):
            reading["line"] = tokens.scrub(str(item["line"]))[:MAXIMUM_LINE_CHARACTERS]
        for key in ("priority", "measurement", "deadlineInDays"):
            if item.get(key) is not None:
                reading[key] = str(item[key])[:24]
        if item.get("summary"):
            reading["summary"] = True
        for key, names in (
            ("blockers", ("kind", "skill", "about")),
            ("options", ("kind", "skill", "about", "why")),
            ("evidenceRejected", ("metric", "why")),
        ):
            if isinstance(item.get(key), list):
                reading[key] = [
                    {name: str(value)[:96] for name, value in entry.items() if name in names}
                    for entry in item[key][:4]
                    if isinstance(entry, Mapping)
                ]
        if "evidence" in item and isinstance(item["evidence"], Mapping):
            reading["evidence"] = {key: str(value)[:48] for key, value in item["evidence"].items() if key in ("metric", "value")}
        return reading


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
                "ownerPoints",
                "needsExpertise",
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
