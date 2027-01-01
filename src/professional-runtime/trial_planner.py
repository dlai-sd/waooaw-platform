"""The shared bounded turn planner: one choice per step among five actions, an admission gate written as code, one replayable record per turn."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.1 to §6.7, §6.13 (WC220-R016, R019, R020, R052, R053, R054)
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.1, §6.7 (WC220-R017, R018)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004
# Constitutional basis: C-001, C-059, C-101
#
# The model proposes in a closed schema and this code disposes. Nothing here names an agent, a domain or a skill: the declaration, the
# trial tool data and the ports carry all of that. A turn record holds identifiers, enumerations and digests, never page text, owner text,
# prompts or completions.

from __future__ import annotations

import hashlib
import logging
import re
import time
import uuid
from collections.abc import Collection, Mapping, Sequence
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Protocol

from intelligence.engagement_policy import (
    EXECUTION_REFUSAL_REASONS,
    TEXT_REASONS,
    EngagementPolicy,
    TrialEngagementPolicy,
)
from planner_declaration import ACTIONS, Capability, PlannerDeclaration
from trial_chase import ChaseDecision, ChasePolicy, ChasePrefs, MomentPolicy, MomentVerdict
from trial_measure import KIND_OBSERVE, MEASURES
from trial_ports import (
    AskCandidate,
    CapReached,
    ChasePort,
    ContextPort,
    FactsPort,
    ModelPort,
    ModelStopped,
    ObservationPort,
    ObservedFact,
    PlannerContext,
    Reservation,
    SpendPort,
    StopPort,
    StripPort,
    TimelinePort,
)
from trial_tools import TrialToolSet

logger = logging.getLogger(__name__)

EVENT_TYPE = "planner.turn"
SCHEMA_VERSION = "1.0"
# What a refused step may still give back as advice: what it would have started, or a question it asked again. Every other reason (consent, another
# relationship, the step cap, the words themselves) leaves the refusal as it was.
SALVAGEABLE_REASONS = EXECUTION_REFUSAL_REASONS | frozenset({"REPEATED_QUESTION"})
# WC236-R022: a step that cannot change the reply (it observes nothing, or observes again what this run already observed) is refused without a
# second model call and without a reserve; the planner carries on from its scorer.
NOOP_REASONS = frozenset({"OBSERVATION_NOT_POSSIBLE", "REPEATED_OBSERVATION"})
# The targets the running wake has already observed; per task, so planners shared by concurrent turns never see each other's.
_RUN_OBSERVED: ContextVar[Collection[str]] = ContextVar("planner_run_observed", default=frozenset())
FORBIDDEN_RECORD_KEYS = frozenset({"text", "message", "completion", "prompt"})
STOP_REASONS = ("EMERGENCY_STOP", "KILL_SWITCH", "PLANNER_SWITCH_OFF", "STOP_UNKNOWN")
_PROPOSAL_KEYS = frozenset({"action", "capabilityId", "target", "purpose", "askId", "moment", "text"})
PROPOSAL_V2_KEYS = _PROPOSAL_KEYS | frozenset(
    {
        "schemaVersion",
        "reason",
        "expected",
        "uncertainty",
        "evidenceRefs",
        "candidateSkills",
        "workstreamRef",
        "escalateTo",
        "learnedFrom",
    }
)
ESCALATE_TARGETS = ("OWNER", "GUARDIAN", "OPERATOR")
MAXIMUM_REASON_CHARACTERS = 240
_V2_TEXT_KEYS = ("reason", "expected", "uncertainty", "workstreamRef")
_V2_LIST_KEYS = ("evidenceRefs", "candidateSkills", "learnedFrom")
_FOREIGN_SCOPE = re.compile(r"^(?:relationship|rel):([^:/\s]+)")
COSTED_TOOLS = frozenset({"llm.complete", "observe.read"})
# A read that did not happen for one of these reasons becomes one plain line to the owner: "I could not read it". A missing Google connection is
# not among them: it is a state, the public path carries on and nothing is said.
UNREAD_REASONS = frozenset({"BLOCKED_BY_SITE", "ROBOTS", "TIMEOUT", "WORKER_DOWN", "HOST_BUSY"})
NOT_BUILT_REASON = "NOT_BUILT"
UNREAD_LINE_KEY = "read.could_not.line"
NOT_BUILT_LINE_KEY = "read.not_built.line"
# The planner state key of what the last read of a kind of source came to (`source_state:site`, `:google`, `:youtube`, `:nearby`): a state, a date
# and a closed reason, never a fact value. The Business Platform reads these to tell the owner's board which sources were read.
SOURCE_STATE_PREFIX = "source_state:"
# WC222-R004: an address the owner gave that a read showed cannot be used, by the agent's three words. Only the owner's own refs are checked, and
# only a reason that is the address's own (a site that refused the reader or answered not found, a robots rule, a site too slow) counts: a worker that
# is down or a host we paced ourselves says nothing about the address. Kept bounded; a later good read of the same address removes it.
ADDRESS_CHECKS_KEY = "address_checks"
REFS_KEY = "observation_refs"
MAXIMUM_ADDRESS_CHECKS = 6
ADDRESS_STATUS_BY_REASON = {"BLOCKED_BY_SITE": "NOT_READABLE", "ROBOTS": "NOT_READABLE", "TIMEOUT": "UNREACHABLE"}
NOT_FOUND_HTTP_STATUSES = frozenset({404, 410})
_READ_LINES = {
    UNREAD_LINE_KEY: "I could not read that one, so I have not guessed anything about it.",
    NOT_BUILT_LINE_KEY: "I can only look at Instagram through your own connection, and that is not ready yet.",
}
# What a refused step becomes: a wait turn that carries the reason as its stop, in the order the engagement policy gives.


class TrialPlannerRecordInvalid(ValueError):  # noqa: N818 - a domain condition name shared with the planner tests
    """A turn record would carry a text key; it is never written."""


def _namespace(relationship_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(relationship_id)
    except ValueError:
        return uuid.uuid5(uuid.NAMESPACE_URL, relationship_id)


def run_id_for(relationship_id: str, kind: str, ref: str) -> str:
    """One wake-up is one run; the same wake-up always gets the same run id, so a replay finds its own records."""
    return str(uuid.uuid5(_namespace(relationship_id), f"{kind}:{ref}"))


def spend_key(run_id: str, step_index: int) -> str:
    """The idempotency key of a step's spend reservation: a replay after a crash reserves once."""
    return str(uuid.uuid5(uuid.UUID(run_id), f"{step_index}:spend"))


def turn_id_for(run_id: str, step_index: int) -> str:
    return "trn_" + uuid.uuid5(uuid.UUID(run_id), f"{step_index}:turn").hex[:12]


@dataclass(frozen=True)
class Wake:
    """One wake-up of the planner: an owner turn, a scheduler tick, an observation refresh, an owner edit or the trial start."""

    kind: str
    ref: str
    relationship_id: str
    now: datetime
    mode: str | None = None
    trial_expires_at: datetime | None = None
    trial_started_at: datetime | None = None
    language: str = "en-IN"
    script: str = "native"

    @property
    def text_language(self) -> str:
        """The key the owner's words are looked up under: a romanised reply to a Hindi or Marathi owner uses the `-Latn` words."""
        return f"{self.language}-Latn" if self.script == "romanised" and self.language != "en-IN" else self.language


@dataclass(frozen=True)
class ProposedStep:
    action: str
    capability_id: str | None = None
    target: str | None = None
    purpose: str | None = None
    ask_id: str | None = None
    moment_kind: str | None = None
    moment_evidence: tuple[str, ...] = ()
    text: str | None = None
    source: str = "MODEL"
    schema_version: int = 1
    reason: str | None = None
    expected: str | None = None
    uncertainty: str | None = None
    evidence_refs: tuple[str, ...] = ()
    candidate_skills: tuple[str, ...] = ()
    workstream_ref: str | None = None
    escalate_to: str | None = None
    learned_from: tuple[str, ...] = ()


def _conversational_ask(step: ProposedStep | None, context: PlannerContext) -> tuple[ProposedStep | None, list[str]]:
    """A v2 ASK that carries the question in its own words is a conversational question even when the model also filled `askId` with an identifier the
    platform never offered (the request lists none): the id is dropped, the words go through the same text gate, linter and policy, and no ask card is
    created. An ASK with no words, or with an offered id, is untouched. The dropped id is recorded as `ASK_ID_NOT_OFFERED` so the record shows it."""
    if (
        step is None
        or step.action != "ASK"
        or step.schema_version != 2
        or step.ask_id is None
        or not (step.text and step.text.strip())
        or step.ask_id in {ask.ask_id for ask in context.asks}
    ):
        return step, []
    return replace(step, ask_id=None), ["ASK_ID_NOT_OFFERED"]


def normalise_v2(raw: Any) -> tuple[Any, list[str]]:
    """Format slips that carry no ambiguity are put right before the closed schema is applied, and each correction is recorded: the singular
    `evidenceRef` is the same field as `evidenceRefs` (a string becomes a one-item list; it is refused when both are present and differ), a `reason`
    over the length limit is cut at a word boundary (the rationale is internal, never shown, and still passes the linter), `candidateSkills` given as
    objects that name a skill outright become the list of ids, and a payload that only left out `schemaVersion` is read as version 2 when everything else
    is the v2 contract. None of this adds authority: an unknown key, a wrong type, another version number, an action outside the closed list, an object
    that is not an explicit skill id, or any evidence, safety, prerequisite or authority check is exactly as strict as before."""
    if not isinstance(raw, Mapping):
        return raw, []
    fixed, notes = dict(raw), []
    if "evidenceRef" in fixed:
        single = fixed["evidenceRef"]
        items = [single] if isinstance(single, str) else single
        if isinstance(items, (list, tuple)) and all(isinstance(item, str) for item in items):
            existing = fixed.get("evidenceRefs")
            if existing is None or list(existing) == list(items):
                fixed["evidenceRefs"] = list(items)
                del fixed["evidenceRef"]
                notes.append("EVIDENCE_REF_NORMALISED")
    reason = fixed.get("reason")
    if isinstance(reason, str) and len(reason) > MAXIMUM_REASON_CHARACTERS:
        cut = reason[:MAXIMUM_REASON_CHARACTERS]
        fixed["reason"] = (cut.rsplit(" ", 1)[0] if " " in cut[MAXIMUM_REASON_CHARACTERS // 2 :] else cut).rstrip(" ,;:-")
        notes.append("REASON_TRUNCATED")
    skills = fixed.get("candidateSkills")
    if isinstance(skills, (list, tuple)) and skills and any(isinstance(item, Mapping) for item in skills):
        ids = [_explicit_skill_id(item) for item in skills]
        if all(ids) and len(set(ids)) == len(ids):
            fixed["candidateSkills"] = ids
            notes.append("CANDIDATE_SKILLS_NORMALISED")
    if "schemaVersion" not in fixed and _is_unambiguous_v2(fixed):
        fixed["schemaVersion"] = 2
        notes.append("SCHEMA_VERSION_ASSUMED")
    return fixed, notes


_V2_MARKER_KEYS = ("reason", "expected", "uncertainty", "evidenceRefs")


def _explicit_skill_id(item: Any) -> str | None:
    """A skill given as an object is the same skill only when the object names it outright: a plain string `skillId` and nothing but the readiness `state`
    the request showed beside it. Anything else (another key, a missing or empty id, a non-text id) is not read."""
    if isinstance(item, str) and item.strip():
        return item
    if isinstance(item, Mapping) and set(item) <= {"skillId", "state"}:
        value = item.get("skillId")
        if isinstance(value, str) and value.strip() and value == value.strip():
            return value
    return None


def _is_unambiguous_v2(raw: Mapping[str, Any]) -> bool:
    """A payload that left out only `schemaVersion` is read as version 2 when everything else is the v2 contract: no key outside it, an action from the closed
    list, and every v2-only key (`reason`, `expected`, `uncertainty`, `evidenceRefs`) present. A payload that names any other version is never rewritten."""
    return not (set(raw) - PROPOSAL_V2_KEYS) and raw.get("action") in ACTIONS and all(key in raw for key in _V2_MARKER_KEYS)


def _parse_v2(raw: Mapping[str, Any], source: str) -> tuple[ProposedStep | None, list[str]]:
    """Schema v2: the v1 keys plus the plain reason and its evidence. `reason` is mandatory for every action but WAIT and at most 240 characters;
    `ESCALATE` names one of the closed targets; an action outside the closed list is refused."""
    if set(raw) - PROPOSAL_V2_KEYS or raw.get("schemaVersion") != 2 or raw["action"] not in ACTIONS:
        return None, ["PROPOSAL_SHAPE"]
    for name in _V2_TEXT_KEYS:
        if raw.get(name) is not None and not isinstance(raw[name], str):
            return None, ["PROPOSAL_SHAPE"]
    for name in _V2_LIST_KEYS:
        value = raw.get(name)
        if value is not None and (not isinstance(value, (list, tuple)) or not all(isinstance(item, str) for item in value)):
            return None, ["PROPOSAL_SHAPE"]
    reason = raw.get("reason")
    if raw["action"] != "WAIT" and not (isinstance(reason, str) and reason.strip()):
        return None, ["REASON_REQUIRED"]
    if isinstance(reason, str) and len(reason) > MAXIMUM_REASON_CHARACTERS:
        return None, ["REASON_TOO_LONG"]
    target = raw.get("escalateTo")
    if raw["action"] == "ESCALATE" and target not in ESCALATE_TARGETS:
        return None, ["ESCALATE_TARGET_INVALID"]
    if raw["action"] != "ESCALATE" and target is not None:
        return None, ["PROPOSAL_SHAPE"]
    base = {name: value for name, value in raw.items() if name in _PROPOSAL_KEYS}
    step, shape = parse_proposal(base, source)
    if step is None:
        return None, shape
    return (
        ProposedStep(
            step.action,
            step.capability_id,
            step.target,
            step.purpose,
            step.ask_id,
            step.moment_kind,
            step.moment_evidence,
            step.text,
            source,
            2,
            reason,
            raw.get("expected"),
            raw.get("uncertainty"),
            tuple(raw.get("evidenceRefs") or ()),
            tuple(raw.get("candidateSkills") or ()),
            raw.get("workstreamRef"),
            target,
            tuple(raw.get("learnedFrom") or ()),
        ),
        [],
    )


def parse_proposal(raw: Any, source: str = "MODEL", *, schema: int = 1) -> tuple[ProposedStep | None, list[str]]:
    """The closed schema of a proposal. Anything outside it is refused, so a hijacked model cannot smuggle a field through. Schema 1 is the Trial's
    and stays exactly as it was; schema 2 is the employed loop's."""
    if not isinstance(raw, Mapping) or not isinstance(raw.get("action"), str):
        return None, ["PROPOSAL_SHAPE"]
    if schema == 2:
        return _parse_v2(raw, source)
    if set(raw) - _PROPOSAL_KEYS:
        return None, ["PROPOSAL_SHAPE"]
    moment = raw.get("moment")
    if moment is not None and (not isinstance(moment, Mapping) or set(moment) - {"kind", "evidenceRefs"}):
        return None, ["PROPOSAL_SHAPE"]
    for name in ("capabilityId", "target", "purpose", "askId", "text"):
        if raw.get(name) is not None and not isinstance(raw[name], str):
            return None, ["PROPOSAL_SHAPE"]
    evidence = tuple(str(ref) for ref in (moment or {}).get("evidenceRefs", ()))
    return (
        ProposedStep(
            raw["action"],
            raw.get("capabilityId"),
            raw.get("target"),
            raw.get("purpose"),
            raw.get("askId"),
            (moment or {}).get("kind"),
            evidence,
            raw.get("text"),
            source,
        ),
        [],
    )


@dataclass(frozen=True)
class GateVerdict:
    accepted: bool
    reasons: tuple[str, ...] = ()
    estimate_paise: int = 0
    costed: bool = False
    moment: MomentVerdict | None = None

    @property
    def refused(self) -> bool:
        return not self.accepted


@dataclass
class StepResult:
    """What a capability call returned, as the planner records it. `output` is for the caller and is never written to a record."""

    status: str = "OK"
    tools_called: list[dict[str, Any]] = field(default_factory=list)
    saw: list[dict[str, Any]] = field(default_factory=list)
    concluded: list[dict[str, Any]] = field(default_factory=list)
    settled_paise: int = 0
    output: Mapping[str, Any] | None = None
    notes: list[str] = field(default_factory=list)


class CapabilityExecutor(Protocol):  # pragma: no cover
    async def execute(
        self, step: ProposedStep, wake: Wake, context: PlannerContext, facts: Sequence[ObservedFact]
    ) -> StepResult: ...


class TrajectoryStore(Protocol):  # pragma: no cover
    def get(self, run_id: str, step_index: int) -> Mapping[str, Any] | None: ...

    def append(self, record: Mapping[str, Any], *, day: str) -> bool:
        """False when a record for (runId, stepIndex) already exists: a replay inserts nothing new."""

    def large_moments_on(self, relationship_id: str, day: str) -> int: ...


class InMemoryTrajectoryStore:
    def __init__(self) -> None:
        self.records: dict[tuple[str, int], Mapping[str, Any]] = {}
        self._large: dict[tuple[str, str], int] = {}

    def get(self, run_id: str, step_index: int) -> Mapping[str, Any] | None:
        return self.records.get((run_id, step_index))

    def append(self, record: Mapping[str, Any], *, day: str) -> bool:
        key = (str(record["runId"]), int(record["stepIndex"]))
        if key in self.records:
            return False
        self.records[key] = record
        moment = record.get("delightMoment")
        if isinstance(moment, Mapping) and moment.get("size") == "LARGE":
            counter = (str(record["relationshipId"]), day)
            self._large[counter] = self._large.get(counter, 0) + 1
        return True

    def large_moments_on(self, relationship_id: str, day: str) -> int:
        return self._large.get((relationship_id, day), 0)


class StopChecks:
    """Emergency Stop, the kill switch of every skill the declaration uses, and the planner switch. Any signal that cannot be read stops."""

    def __init__(self, stop: StopPort, skills: Collection[str]) -> None:
        self._stop = stop
        self._skills = tuple(sorted(set(skills)))

    def reason(self, relationship_id: str) -> str | None:
        try:
            if self._stop.emergency_stop(relationship_id):
                return "EMERGENCY_STOP"
            if not self._stop.planner_enabled():
                return "PLANNER_SWITCH_OFF"
            if any(self._stop.skill_held(skill, relationship_id) for skill in self._skills):
                return "KILL_SWITCH"
        except Exception:
            return "STOP_UNKNOWN"
        return None


def score_default(
    context: PlannerContext,
    capabilities: Mapping[str, Capability],
    *,
    notice: bool,
    declined: Collection[str],
    observed: Collection[str],
    last_step: bool,
    moment_admissible: bool,
) -> ProposedStep:
    """The code's own choice (VALUE_PER_OWNER_EFFORT), used when there is no model, a model proposal is refused twice, or no model is affordable.

    First a moment that is already admissible, then what can be read (only after the notice, and never on the last step, which is for the
    owner), then the mandatory items still open, then the goal range when its conditions are met, then optional items that narrow it most per
    unit of effort, otherwise wait. An item that can be observed is never asked."""
    if moment_admissible and context.moment is not None:
        return ProposedStep(
            "CELEBRATE", moment_kind=context.moment.kind, moment_evidence=context.moment.evidence_refs, source="SCORER"
        )
    if notice and not last_step:
        targets = [
            (index, target)
            for index, target in enumerate(context.observe_targets)
            if target.target_ref not in observed
            and (not target.competitor or target.target_ref in context.competitor_targets_confirmed)
        ]
        if targets:
            _, best = min(targets, key=lambda pair: (-pair[1].value, pair[0]))
            return ProposedStep("OBSERVE", best.capability_id, best.target_ref, best.purpose, source="SCORER")
    open_asks = [ask for ask in context.asks if ask.ask_id not in declined and not ask.observable]
    mandatory = sorted((ask for ask in open_asks if ask.mandatory), key=_ask_order)
    if mandatory:
        return ProposedStep("ASK", ask_id=mandatory[0].ask_id, source="SCORER")
    goal = next(
        (
            capability
            for capability in capabilities.values()
            if "PROPOSE" in capability.actions and {"PICTURE_READY", "FINDINGS_CONFIRMED"} <= set(capability.requires)
        ),
        None,
    )
    if goal is not None and "GOAL_PROPOSED" not in context.satisfied and set(goal.requires) <= context.satisfied:
        return ProposedStep("PROPOSE", goal.capability_id, source="SCORER")
    optional = sorted((ask for ask in open_asks if ask.narrowing > 0), key=_ask_order)
    if optional:
        return ProposedStep("ASK", ask_id=optional[0].ask_id, source="SCORER")
    return ProposedStep("WAIT", source="SCORER")


def _ask_order(ask: AskCandidate) -> tuple[float, str]:
    return (-(ask.narrowing / max(ask.effort, 1)), ask.ask_id)


class AdmissionGate:
    """Deterministic code that accepts or refuses a proposed step before any capability runs (pack 3 section 6.4)."""

    def __init__(
        self,
        declaration: PlannerDeclaration,
        policy: EngagementPolicy,
        facts: FactsPort,
        spend: SpendPort,
        moments: MomentPolicy,
        chase: ChasePolicy,
        store: TrajectoryStore,
        linter: Any | None = None,
    ) -> None:
        self._declaration = declaration
        self._policy = policy
        self._text_cache: dict[tuple[ProposedStep, str, str], list[str]] = {}
        self._facts = facts
        self._spend = spend
        self._moments = moments
        self._chase = chase
        self._store = store
        self._linter = linter
        self._facts_keys = declaration.section("facts")
        # WC236-R022: off by default; the profiling journey turns it on where no capability executor exists to run an observation without a target.
        self.suppress_noop = False

    def check(
        self,
        step: ProposedStep,
        *,
        step_index: int,
        cap: int,
        wake: Wake,
        context: PlannerContext,
        stop_reason: str | None = None,
        known_evidence: Collection[str] = (),
    ) -> GateVerdict:
        relationship = wake.relationship_id
        if stop_reason is not None:
            return GateVerdict(False, (f"STOPPED:{stop_reason}",))
        mode = self._policy.mode_reason(wake)
        if step.action == "WAIT":
            said = self._text_reasons(step, wake)
            return GateVerdict(False, tuple(said)) if said else GateVerdict(True)
        if mode is not None:
            return GateVerdict(False, (mode,))
        reasons: list[str] = []
        if step_index >= cap or (step.action == "OBSERVE" and step_index >= cap - 1):
            reasons.append("STEP_CAP")
        if step.action not in ACTIONS or step.action not in self._declaration.actions:
            return GateVerdict(False, ("ACTION_NOT_DECLARED", *reasons))
        capability = self._capability(step, reasons)
        if capability is not None and not set(capability.requires) <= context.satisfied:
            reasons.append("REQUIRES_UNMET")
        if step.action in ("OBSERVE", "PROPOSE") and step.capability_id is None:
            reasons.append("CAPABILITY_NOT_DECLARED")
        if step.action == "OBSERVE" and step.target is not None:
            self._observe_reasons(step, capability, context, relationship, reasons)
        noop = False
        if self.suppress_noop and step.action == "OBSERVE":
            if step.target is None:
                reasons.append("OBSERVATION_NOT_POSSIBLE")
                noop = True
            elif str(step.target) in _RUN_OBSERVED.get():
                reasons.append("REPEATED_OBSERVATION")
                noop = True
        if step.action == "ASK":
            if step.schema_version == 2 and step.ask_id is None and step.text and step.text.strip():
                # A conversational question: its words go through the same text gate, linter and policy as any owner-facing text, and it creates no ask card.
                pass
            else:
                self._ask_reasons(step, context, relationship, reasons)
        moment: MomentVerdict | None = None
        if step.action == "CELEBRATE":
            moment = self._moment(step, context, relationship, wake, known_evidence)
            if not moment.accepted:
                reasons.append(str(moment.reason))
        if (
            step.text is not None
            and self._linter is not None
            and not self._linter.lint(step.text, language=wake.language, domain=context.domain).ok
        ):
            reasons.append("TEXT_LINTER")
        if (
            step.reason is not None
            and self._linter is not None
            and not self._linter.lint(step.reason, language=wake.language, domain=context.domain).ok
        ):
            reasons.append("TEXT_LINTER")
        reasons.extend(self._text_reasons(step, wake))
        bounded = getattr(self._policy, "bounded_reasons", None)
        if bounded is not None:
            reasons.extend(bounded(wake, capability))
        estimate, costed = 0, (False if noop else self._is_costed(step, capability))
        if costed:
            estimate = self._budget(step, relationship, reasons)
        if reasons:
            return GateVerdict(False, tuple(dict.fromkeys(reasons)), estimate, costed, moment)
        return GateVerdict(True, (), estimate, costed, moment)

    def _text_reasons(self, step: ProposedStep, wake: Wake) -> list[str]:
        """The policy's verdict on the owner-facing words, asked once per step and language so a second gate pass does not call a classifier again."""
        if step.text is None and step.reason is None:
            return []
        key = (step, wake.language, wake.script)
        if key not in self._text_cache:
            try:
                self._text_cache[key] = list(self._policy.text_reasons(step, wake.language, wake.script))
            except Exception:
                logger.warning("Text policy raised: the text is refused", exc_info=True)
                self._text_cache[key] = ["TEXT_GATE_UNAVAILABLE"]
        return self._text_cache[key]

    def reset_text_cache(self) -> None:
        self._text_cache.clear()

    def _capability(self, step: ProposedStep, reasons: list[str]) -> Capability | None:
        if step.capability_id is None:
            return None
        capability = self._declaration.capabilities.get(step.capability_id)
        if capability is None or step.action not in capability.actions:
            reasons.append("CAPABILITY_NOT_DECLARED")
            return None
        reasons.extend(self._policy.capability_reasons(capability))
        return capability

    def _observe_reasons(
        self, step: ProposedStep, capability: Capability | None, context: PlannerContext, relationship: str, reasons: list[str]
    ) -> None:
        target = str(step.target)
        foreign = _FOREIGN_SCOPE.match(target)
        if foreign is not None and foreign.group(1) != relationship:
            reasons.append("CROSS_RELATIONSHIP")
            return
        if not self._facts.get(relationship, str(self._facts_keys.get("notice", "public_observation_notice"))):
            reasons.append("NO_NOTICE")
        offered = {offer.target_ref: offer for offer in context.observe_targets}
        if target not in offered:
            reasons.append("TARGET_NOT_ALLOWED")
            return
        if (
            offered[target].competitor or (capability is not None and capability.competitor_read)
        ) and target not in context.competitor_targets_confirmed:
            reasons.append("COMPETITOR_UNCONFIRMED")

    def _ask_reasons(self, step: ProposedStep, context: PlannerContext, relationship: str, reasons: list[str]) -> None:
        if step.ask_id is None or step.ask_id not in {ask.ask_id for ask in context.asks}:
            reasons.append("ASK_UNKNOWN")
            return
        prefix = str(self._facts_keys.get("askDeclinedPrefix", "ask_declined:"))
        if self._facts.get(relationship, prefix + step.ask_id):
            reasons.append("ASK_DECLINED")

    def _moment(
        self, step: ProposedStep, context: PlannerContext, relationship: str, wake: Wake, known: Collection[str]
    ) -> MomentVerdict:
        level = self._moments.level_for(self._facts.get(relationship, str(self._facts_keys.get("momentsLevel", "moments_level"))))
        day = self._chase.local(wake.now).date().isoformat()
        return self._moments.admit(
            str(step.moment_kind),
            step.moment_evidence,
            known_evidence=set(known) | set(context.known_evidence),
            level=level,
            large_today=self._store.large_moments_on(relationship, day),
            last_owner_sentiment=context.last_owner_sentiment,
            open_floor_alert=context.open_floor_alert,
            domain_flavours=context.domain_flavours,
        )

    @staticmethod
    def _is_costed(step: ProposedStep, capability: Capability | None) -> bool:
        if step.action == "OBSERVE" and step.target is not None:
            return True
        return capability is not None and bool(COSTED_TOOLS & set(capability.tools))

    def _budget(self, step: ProposedStep, relationship: str, reasons: list[str]) -> int:
        """Fail closed: no estimate means no costed step; a closed tranche or an estimate above what remains means the trial has spent it."""
        try:
            estimate = int(self._spend.estimate(step))
            if not self._spend.tranche_open(relationship) or estimate > int(self._spend.remaining(relationship)):
                reasons.append("BUDGET_SPENT")
            return estimate
        except Exception:
            reasons.append("ESTIMATE_UNAVAILABLE")
            return 0


@dataclass
class RunResult:
    run_id: str
    records: list[Mapping[str, Any]] = field(default_factory=list)
    facts: tuple[ObservedFact, ...] = ()
    owner_lines: list[dict[str, str]] = field(default_factory=list)
    ask_card: dict[str, Any] | None = None
    strip_states: list[str] = field(default_factory=list)
    stop_reason: str | None = None
    cancelled_chases: int = 0
    started_by: str = "AGENT"
    escalations: list[dict[str, Any]] = field(default_factory=list)
    proposals: list[dict[str, Any]] = field(default_factory=list)

    @property
    def actions(self) -> list[str]:
        return [str(record["action"]) for record in self.records]

    @property
    def refused_reasons(self) -> list[str]:
        return [reason for record in self.records for reason in record["gate"]["refusals"]]


class TurnPlanner:
    def __init__(
        self,
        declaration: PlannerDeclaration,
        trial_tools: TrialToolSet,
        *,
        policy: EngagementPolicy | None = None,
        observation: ObservationPort,
        spend: SpendPort,
        timeline: TimelinePort,
        facts: FactsPort,
        stop: StopPort,
        chase: ChasePort,
        contexts: ContextPort,
        store: TrajectoryStore | None = None,
        executor: CapabilityExecutor | None = None,
        model: ModelPort | None = None,
        strip: StripPort | None = None,
        linter: Any | None = None,
        suppress_noop: bool = False,
    ) -> None:
        self._declaration = declaration
        self._observation = observation
        self._spend = spend
        self._timeline = timeline
        self._facts = facts
        self._chase_port = chase
        self._contexts = contexts
        self._store = store or InMemoryTrajectoryStore()
        self._executor = executor
        self._model = model
        self._strip = strip
        self._moments = MomentPolicy(declaration)
        self._chase = ChasePolicy(declaration)
        self._stop = StopChecks(stop, {capability.skill_id for capability in declaration.capabilities.values()})
        self._policy: EngagementPolicy = policy if policy is not None else TrialEngagementPolicy(trial_tools)
        self._gate = AdmissionGate(declaration, self._policy, facts, spend, self._moments, self._chase, self._store, linter)
        self._gate.suppress_noop = suppress_noop and executor is None
        self._keys = declaration.section("facts")

    @property
    def gate(self) -> AdmissionGate:
        return self._gate

    @property
    def store(self) -> TrajectoryStore:
        return self._store

    def strip_state(self, action: str) -> str:
        return str(self._declaration.section("liveStrip").get(action, "waiting"))

    async def run(self, wake: Wake, max_steps: int | None = None) -> RunResult:
        """One run of at most `max_steps` steps: the declared default when none is given, never above the declared hard limit."""
        cap = max(1, min(max_steps if max_steps is not None else self._declaration.default_steps, self._declaration.hard_steps))
        run_id = run_id_for(wake.relationship_id, wake.kind, wake.ref)
        result = RunResult(run_id, started_by="OWNER" if wake.kind == "OWNER_TURN" else "AGENT")
        run_facts: dict[str, ObservedFact] = {}
        observed: set[str] = set()
        _RUN_OBSERVED.set(observed)
        self._gate.reset_text_cache()
        for index in range(cap):
            existing = self._store.get(run_id, index)
            if existing is not None:
                result.records.append(existing)
                if self._is_final(existing):
                    break
                continue
            record, final = await self._step(wake, run_id, index, cap, run_facts, observed, result)
            result.records.append(record)
            if final:
                break
        result.facts = tuple(run_facts.values())
        return result

    @staticmethod
    def _is_final(record: Mapping[str, Any]) -> bool:
        return record["action"] != "OBSERVE" or record.get("stop") is not None

    async def _step(
        self,
        wake: Wake,
        run_id: str,
        index: int,
        cap: int,
        run_facts: dict[str, ObservedFact],
        observed: set[str],
        result: RunResult,
    ) -> tuple[Mapping[str, Any], bool]:
        relationship = wake.relationship_id
        stop = self._stop.reason(relationship)
        if stop is not None:
            return self._stopped(wake, run_id, index, stop, result), True
        try:
            context = self._contexts.snapshot(relationship, wake.now)
        except Exception:
            return self._wait(wake, run_id, index, "TOOL_FAILED", PlannerContext(), result, "wait.line"), True
        notice = bool(self._facts.get(relationship, str(self._keys.get("notice", "public_observation_notice"))))
        prefix = str(self._keys.get("askDeclinedPrefix", "ask_declined:"))
        declined = {ask.ask_id for ask in context.asks if self._facts.get(relationship, prefix + ask.ask_id)}
        known = set(context.known_evidence) | {fact.evidence_ref for fact in run_facts.values()}
        refusals: list[str] = []
        repairs = 0
        step: ProposedStep | None = None
        first_step: ProposedStep | None = None
        first_reasons: list[str] = []
        final_reasons: list[str] = []
        try:
            raw = (
                self._model.propose(self._model_context(wake, run_id, index, context, declined, cap, result))
                if self._model is not None
                else None
            )
            if raw is not None and self._model is not None:
                noted: list[str] = []
                if self._schema == 2:
                    raw, noted = normalise_v2(raw)
                proposed, shape = parse_proposal(raw, schema=self._schema)
                proposed, dropped = _conversational_ask(proposed, context)
                refusals += [*noted, *dropped]
                verdict = self._check(proposed, shape, wake, index, cap, context, known)
                if verdict.accepted:
                    step = proposed
                elif verdict.reasons and set(verdict.reasons) <= NOOP_REASONS:
                    # A step that could change nothing is not worth a repair call: the scorer chooses the step (WC236-R022).
                    refusals += verdict.reasons
                else:
                    refusals += verdict.reasons
                    first_step, first_reasons = proposed, list(verdict.reasons)
                    final_reasons = list(verdict.reasons)
                    repairs = 1
                    detail = getattr(self._policy, "repair_detail", None)
                    told = [*verdict.reasons, *(detail(proposed) if detail is not None and proposed is not None else ())]
                    again = self._model.repair(self._model_context(wake, run_id, index, context, declined, cap, result), told)
                    noted = []
                    if self._schema == 2:
                        again, noted = normalise_v2(again)
                    repaired, shape = parse_proposal(again, schema=self._schema)
                    repaired, dropped = _conversational_ask(repaired, context)
                    refusals += [*noted, *dropped]
                    verdict = self._check(repaired, shape, wake, index, cap, context, known)
                    if verdict.accepted:
                        step = repaired
                    else:
                        refusals += verdict.reasons
                        final_reasons = list(verdict.reasons)
                        step, extra = self._salvage(repaired or proposed, verdict.reasons, wake, index, cap, context, known)
                        if step is None and first_step is not None and first_reasons:
                            # the repair failed for a reason that cannot be salvaged: the first attempt's advice may still stand without what it was refused for
                            step, again_extra = self._salvage(first_step, first_reasons, wake, index, cap, context, known)
                            extra = extra or again_extra
                        refusals += extra
                        final_reasons += [reason for reason in extra if reason in TEXT_REASONS]
        except TimeoutError:
            return self._wait(wake, run_id, index, "TIMEOUT", context, result, "wait.line"), True
        except ModelStopped as stopped:
            return (
                self._wait(
                    wake,
                    run_id,
                    index,
                    stopped.reason,
                    context,
                    result,
                    "cap.line" if stopped.reason == "BUDGET_SPENT" else "wait.line",
                    refusals=refusals,
                    repairs=repairs,
                ),
                True,
            )
        if self._schema == 2 and self._model is not None:
            # The model step is inside the stop fence: a stop that landed while the model was thinking ends the turn before anything runs.
            late = self._stop.reason(relationship)
            if late is not None:
                return self._stopped(wake, run_id, index, late, result), True
        # The owner is told about the LAST attempt: what the repair still broke, not what the first attempt did and the repair mended.
        said = [reason for reason in dict.fromkeys(final_reasons if repairs else refusals) if reason in TEXT_REASONS]
        if step is None and said:
            return self._refuse_text(wake, run_id, index, said, context, result, refusals, repairs), True
        if step is None:
            moment_ok = False
            if context.moment is not None:
                probe = ProposedStep("CELEBRATE", moment_kind=context.moment.kind, moment_evidence=context.moment.evidence_refs)
                moment_ok = self._gate.check(
                    probe, step_index=index, cap=cap, wake=wake, context=context, known_evidence=known
                ).accepted
            step = score_default(
                context,
                self._declaration.capabilities,
                notice=notice,
                declined=declined,
                observed=observed,
                last_step=index >= cap - 1,
                moment_admissible=moment_ok,
            )
        verdict = self._gate.check(step, step_index=index, cap=cap, wake=wake, context=context, known_evidence=known)
        if verdict.refused:
            refusals += verdict.reasons
            reason = next((name for name in self._policy.stop_priority() if name in verdict.reasons), None)
            if reason is not None:
                return (
                    self._wait(
                        wake,
                        run_id,
                        index,
                        reason,
                        context,
                        result,
                        "cap.line" if reason == "BUDGET_SPENT" else "wait.line",
                        refusals=refusals,
                        repairs=repairs,
                    ),
                    True,
                )
            step, verdict = ProposedStep("WAIT", source="SCORER"), GateVerdict(True)
        return await self._execute(wake, run_id, index, step, verdict, context, run_facts, observed, refusals, repairs, result)

    def _salvage(
        self,
        refused: ProposedStep | None,
        reasons: Sequence[str],
        wake: Wake,
        index: int,
        cap: int,
        context: PlannerContext,
        known: Collection[str],
    ) -> tuple[ProposedStep | None, list[str]]:
        """A step refused ONLY for the structure of its plan (an invalid skill sequence) still held advice. The policy may give back that advice as a plain
        advice step with what the refusal was about removed; it then passes the same gate as any step (text gate, linter, policy), so nothing the plan could
        start is started and no unsafe wording is shown. Any other refusal, or a policy with no way to salvage, leaves the step refused as before.
        Returns the step (or None) and the reasons to add to the record: the downgrade, or the text reasons that stopped it."""
        hook = getattr(self._policy, "salvage", None)
        if hook is None or refused is None or not reasons or not set(reasons) <= SALVAGEABLE_REASONS:
            return None, []
        try:
            advice = hook(refused, reasons)
        except Exception:
            logger.warning("Plan salvage raised: the refusal stands", exc_info=True)
            return None, []
        if advice is None:
            return None, []
        verdict = self._check(advice, [], wake, index, cap, context, known)
        if verdict.accepted:
            return advice, ["QUESTION_REMOVED_AS_REPEAT" if "REPEATED_QUESTION" in reasons else "PLAN_DOWNGRADED_TO_ADVICE"]
        return None, [reason for reason in verdict.reasons if reason in TEXT_REASONS]

    def _check(
        self,
        step: ProposedStep | None,
        shape: list[str],
        wake: Wake,
        index: int,
        cap: int,
        context: PlannerContext,
        known: Collection[str],
    ) -> GateVerdict:
        if step is None:
            return GateVerdict(False, tuple(shape) or ("PROPOSAL_SHAPE",))
        return self._gate.check(step, step_index=index, cap=cap, wake=wake, context=context, known_evidence=known)

    @property
    def _schema(self) -> int:
        return int(getattr(self._policy, "proposal_schema", 1))

    def _refuse_text(
        self,
        wake: Wake,
        run_id: str,
        index: int,
        reasons: list[str],
        context: PlannerContext,
        result: RunResult,
        refusals: Sequence[str],
        repairs: int,
    ) -> Mapping[str, Any]:
        """A draft the text gate refused is never shown and never a silent wait: the owner gets one plain line with a compliant alternative, and a
        scope or an unavailable gate ends in ESCALATE to the owner."""
        try:
            line = self._policy.refusal_line(reasons, wake.language, wake.script)
        except Exception:
            line = None
        escalate = bool(getattr(self._policy, "escalates", lambda _reasons: False)(reasons))
        result.owner_lines.append({"kind": "REFUSAL", "text": line or self._declaration.text("wait.line", wake.text_language)})
        step = ProposedStep(
            "ESCALATE" if escalate else "WAIT", source="GATE", schema_version=2, escalate_to="OWNER" if escalate else None
        )
        if escalate:
            result.escalations.append({"to": "OWNER", "reasons": list(reasons)})
        self._set_strip(wake.relationship_id, step.action, result)
        record = self._record(
            wake,
            run_id,
            index,
            step,
            context,
            saw=[],
            concluded=[],
            tools=[],
            asked=None,
            if_answered=None,
            delight=None,
            spend={"estimatePaise": 0, "reservedPaise": 0, "settledPaise": 0},
            refusals=refusals,
            repairs=repairs,
            stop={"reason": "TEXT_REFUSED"},
            notes=[],
        )
        self._commit(record, wake)
        return record

    def _model_context(
        self,
        wake: Wake,
        run_id: str,
        index: int,
        context: PlannerContext,
        declined: Collection[str],
        cap: int | None = None,
        result: RunResult | None = None,
    ) -> dict[str, Any]:
        """Facts and identifiers only: no raw page text and no owner text ever reaches the model through this.

        WC236-R022: on the outcome-aware journey, what the previous step did reaches the next decision as ids and counts (its action, what it saw, why
        it was refused), and a target this run already observed is no longer offered, so the next step is chosen on what happened and not on the
        same input again."""
        extra: dict[str, Any] = {}
        targets = sorted(target.target_ref for target in context.observe_targets)
        gate = getattr(self, "_gate", None)
        if gate is not None and gate.suppress_noop and result is not None:
            seen = _RUN_OBSERVED.get()
            targets = [target for target in targets if target not in seen]
            if index > 0 and result.records:
                last = result.records[-1]
                gate = last.get("gate") or {}
                extra["previous"] = {
                    "action": last.get("action"),
                    "capability": last.get("capability"),
                    "sawFacts": [str(item.get("factRef")) for item in (last.get("saw") or [])][:8],
                    "seenNothing": last.get("action") == "OBSERVE" and not (last.get("saw") or []),
                    "refused": list(gate.get("refusals") or [])[:6],
                    "repairs": int(gate.get("repairs") or 0),
                }
                extra["observed"] = sorted(seen)
        if self._schema == 2:
            # What the employed request builder needs from the turn; still ids and words of the declaration, never owner text.
            extra = {
                **extra,
                "language": wake.language,
                "script": wake.script,
                "mode": wake.mode,
                "stepsLeft": max(0, (cap if cap is not None else self._declaration.default_steps) - index),
            }
            if wake.kind != "OWNER_TURN":
                # Reasoning that something other than an owner turn started: the kind and the record it names, as ids (WC229).
                extra["trigger"] = {"kind": wake.kind, "ref": wake.ref}
        return {
            **extra,
            "relationshipId": wake.relationship_id,
            "runId": run_id,
            "stepIndex": index,
            "actions": list(self._declaration.actions),
            "capabilities": sorted(self._declaration.capabilities),
            "asks": sorted(ask.ask_id for ask in context.asks if ask.ask_id not in declined),
            "targets": targets,
            "satisfied": sorted(context.satisfied),
        }

    async def _execute(
        self,
        wake: Wake,
        run_id: str,
        index: int,
        step: ProposedStep,
        verdict: GateVerdict,
        context: PlannerContext,
        run_facts: dict[str, ObservedFact],
        observed: set[str],
        refusals: list[str],
        repairs: int,
        result: RunResult,
    ) -> tuple[Mapping[str, Any], bool]:
        relationship = wake.relationship_id
        turn_id = turn_id_for(run_id, index)
        self._set_strip(relationship, step.action, result)
        reservation: Reservation | None = None
        if verdict.costed:
            outcome = self._spend.reserve(relationship, spend_key(run_id, index), verdict.estimate_paise)
            if isinstance(outcome, CapReached) or not hasattr(outcome, "reservation_id"):
                refusals.append("BUDGET_SPENT")
                return self._wait(
                    wake, run_id, index, "BUDGET_SPENT", context, result, "cap.line", refusals=refusals, repairs=repairs
                ), True
            reservation = outcome
        saw: list[dict[str, Any]] = []
        concluded: list[dict[str, Any]] = []
        tools: list[dict[str, Any]] = []
        notes: list[str] = []
        settled = 0
        try:
            if step.action == "OBSERVE" and step.target is not None:
                reads, latency, cached, read_outcome = self._read(
                    step, wake, turn_id, run_facts, observed, saw, concluded, tools, notes, result
                )
                # Settled on what was measured: a read that never reached its source (cached, refused, blocked before the call) cost nothing.
                settled = verdict.estimate_paise if reads > 0 else 0
                MEASURES.record(
                    KIND_OBSERVE,
                    relationship,
                    _source_label(str(step.target)),
                    paise=settled,
                    reserved_paise=verdict.estimate_paise,
                    latency_ms=latency,
                    reads=reads,
                    from_cache=cached,
                    outcome=read_outcome,
                    reservation_id=reservation.reservation_id if reservation is not None else "",
                )
            elif step.action in ("OBSERVE", "PROPOSE") and self._executor is not None:
                if callable(use_work := getattr(self._executor, "use_work_ref", None)):
                    # the work this step's proposals belong to: the same run and step the turn record (and so every lesson application) is stored under
                    use_work(f"{run_id}:{index}")
                outcome_step = await self._executor.execute(step, wake, context, tuple(run_facts.values()))
                if outcome_step.status != "OK":
                    raise TimeoutError if outcome_step.status == "TIMEOUT" else RuntimeError(outcome_step.status)
                saw, concluded, tools, notes = (
                    outcome_step.saw,
                    outcome_step.concluded,
                    outcome_step.tools_called,
                    outcome_step.notes,
                )
                settled = max(0, min(outcome_step.settled_paise, verdict.estimate_paise or outcome_step.settled_paise))
        except TimeoutError:
            self._settle(reservation, 0)
            return self._wait(
                wake, run_id, index, "TIMEOUT", context, result, "wait.line", refusals=refusals, repairs=repairs
            ), True
        except Exception:
            self._settle(reservation, 0)
            return self._wait(
                wake, run_id, index, "TOOL_FAILED", context, result, "wait.line", refusals=refusals, repairs=repairs
            ), True
        self._settle(reservation, settled)
        asked: dict[str, Any] | None = None
        if_answered: dict[str, Any] | None = None
        delight: dict[str, Any] | None = None
        self._say_decision(step, result)
        if step.action == "ASK" and step.ask_id is not None:
            asked, if_answered = self._ask(step, wake, context, result)
        if step.action == "CELEBRATE" and verdict.moment is not None:
            delight = {
                "kind": verdict.moment.kind,
                "size": verdict.moment.size,
                "flavourKey": verdict.moment.flavour_key,
                "evidenceRefs": list(verdict.moment.evidence_refs),
            }
        stop = None
        if step.action == "PROPOSE" and {"PICTURE_READY", "FINDINGS_CONFIRMED"} <= set(context.satisfied):
            stop = {"reason": "GATE_MET"}
        record = self._record(
            wake,
            run_id,
            index,
            step,
            context,
            saw=saw,
            concluded=concluded,
            tools=tools,
            asked=asked,
            if_answered=if_answered,
            delight=delight,
            spend={
                "estimatePaise": verdict.estimate_paise,
                "reservedPaise": verdict.estimate_paise if reservation else 0,
                "settledPaise": settled,
            },
            refusals=refusals,
            repairs=repairs,
            stop=stop,
            notes=notes,
        )
        self._commit(record, wake)
        return record, step.action != "OBSERVE"

    @staticmethod
    def _say_decision(step: ProposedStep, result: RunResult) -> None:
        """What the owner reads from a v2 decision is the `text` the model wrote for the owner, already through the text gate, the domain linter and the
        policy check at admission. The `reason` is the model's rationale for the platform and the turn record; it is never shown to the owner (WC-227
        D-020: before this, the owner read the rationale and never the advice). A decision with no text says nothing to the owner here; ESCALATE and PLAN
        only propose: nothing here writes state."""
        if step.schema_version != 2:
            return
        if step.text and step.text.strip():
            result.owner_lines.append({"kind": "TEXT", "text": step.text.strip()})
        if step.action == "ESCALATE":
            result.escalations.append({"to": step.escalate_to, "reasons": []})
        if step.action == "PLAN":
            result.proposals.append(
                {
                    "kind": "PLAN_NODE",
                    "workstreamRef": step.workstream_ref,
                    "capabilityId": step.capability_id,
                    "purpose": step.purpose,
                    "candidateSkills": list(step.candidate_skills),
                    "evidenceRefs": list(step.evidence_refs),
                }
            )

    def _read(
        self,
        step: ProposedStep,
        wake: Wake,
        turn_id: str,
        run_facts: dict[str, ObservedFact],
        observed: set[str],
        saw: list[dict[str, Any]],
        concluded: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        notes: list[str],
        result: RunResult | None = None,
    ) -> tuple[int, int, bool, str]:
        """One read of one source. Returns (live reads really made, latency in ms, served from cache, outcome): the step is settled on what was
        measured, and a measurement is recorded for it."""
        relationship = wake.relationship_id
        purpose = step.purpose or "customer_profiling"
        started = time.monotonic()
        reading = self._observation.observe(str(step.target), purpose, relationship_id=relationship, turn_id=turn_id)
        latency = reading.latency_ms or int((time.monotonic() - started) * 1000)
        reads = max(0, int(getattr(reading, "reads", 1)))
        observed.add(str(step.target))
        measure = (
            reads,
            latency,
            bool(getattr(reading, "from_cache", False)),
            "REFUSED" if reading.refused is not None else "OK",
        )
        self._note_source(relationship, step, wake, reading)
        if reading.refused is not None:
            entry = {"tool": "observe.read", "source": purpose, "outcome": f"REFUSED_{reading.refused}"}
            if getattr(reading, "reason", None):
                entry["reason"] = str(reading.reason)
            tools.append(entry)
            if reading.refused == "HOSTILE":
                notes.append("HOSTILE_SOURCE_DROPPED")
            self._say_unread(getattr(reading, "reason", None), wake, result)
            return measure
        hostile_sources = {
            fact.source
            for fact in reading.facts
            if isinstance(fact.value, str) and self._declaration.screen_hostile(fact.value) is not None
        }
        if hostile_sources:
            notes.append("HOSTILE_SOURCE_DROPPED")
        for source in sorted({fact.source for fact in reading.facts}):
            tools.append(
                {"tool": "observe.read", "source": source, "outcome": "HOSTILE_DROPPED" if source in hostile_sources else "OK"}
            )
        for fact in reading.facts:
            if fact.source in hostile_sources:
                continue
            run_facts[fact.key] = fact
            saw.append(
                {
                    "factRef": f"fct_{fact.key}",
                    "evidenceRef": fact.evidence_ref,
                    "source": fact.source,
                    "observedAt": fact.observed_at,
                }
            )
            concluded.append(
                {"conclusionKey": f"observed.{fact.key}", "evidenceRefs": [fact.evidence_ref], "strength": "OBSERVED"}
            )
            self._keep(relationship, fact)
        return measure

    def _note_source(self, relationship: str, step: ProposedStep, wake: Wake, reading: Any) -> None:
        """What the last read of a kind of source came to, kept so the owner's board can say it (READ with its date, or BLOCKED with the closed
        reason). No fact value is kept here. A missing notice, a missing connection or a hostile page leaves the source as not read."""
        capability = self._declaration.capabilities.get(step.capability_id) if step.capability_id else None
        label = _state_label(str(step.target), competitor=bool(capability is not None and capability.competitor_read))
        if label is None:
            return
        reason = getattr(reading, "reason", None)
        self._note_address(wake.relationship_id, step, reading)
        if reading.refused is None:
            dates = [fact.observed_at for fact in reading.facts if fact.observed_at]
            record: dict[str, Any] = {"state": "READ", "asOf": max(dates) if dates else wake.now.isoformat(), "reason": None}
        elif reason in UNREAD_REASONS:
            record = {"state": "BLOCKED", "asOf": wake.now.isoformat(), "reason": str(reason)}
        else:
            return
        self._facts.put(wake.relationship_id, SOURCE_STATE_PREFIX + label, record)

    def _note_address(self, relationship: str, step: ProposedStep, reading: Any) -> None:
        """Keep the address check of one read of an address the owner gave (the pieces' refs), in the agent's words NOT_FOUND, UNREACHABLE or
        NOT_READABLE; a read that went well clears an earlier check of the same address. It never raises: the board line above is the delivered path."""
        target = str(step.target)
        try:
            refs = self._facts.get(relationship, REFS_KEY)
            piece = next((name for name, ref in refs.items() if ref == target), None) if isinstance(refs, dict) else None
            if piece is None or not target.startswith("https://"):
                return
            status: str | None
            if reading.refused is None:
                code = next((fact.value for fact in reading.facts if fact.key == "http_status"), None)
                status = (
                    "NOT_FOUND"
                    if isinstance(code, int) and not isinstance(code, bool) and code in NOT_FOUND_HTTP_STATUSES
                    else None
                )
                if status is None and not any(fact.key == "http_status" for fact in reading.facts):
                    return
            else:
                status = ADDRESS_STATUS_BY_REASON.get(str(getattr(reading, "reason", None)))
                if status is None:
                    return
            known = self._facts.get(relationship, ADDRESS_CHECKS_KEY)
            kept = [
                entry
                for entry in (known if isinstance(known, list) else [])
                if isinstance(entry, dict) and not (entry.get("pieceId") == piece and entry.get("address") == target)
            ]
            if status is not None:
                kept.append({"pieceId": str(piece), "address": target[:200], "status": status})
            kept = kept[-MAXIMUM_ADDRESS_CHECKS:]
            if kept != (known if isinstance(known, list) else []):
                self._facts.put(relationship, ADDRESS_CHECKS_KEY, kept)
        except Exception:
            logger.warning("Address check not kept: the read itself stands", exc_info=True)

    def _say_unread(self, reason: str | None, wake: Wake, result: RunResult | None) -> None:
        """One plain line to the owner when a source could not be read; nothing is guessed in its place. A missing connection says nothing."""
        key = UNREAD_LINE_KEY if reason in UNREAD_REASONS else NOT_BUILT_LINE_KEY if reason == NOT_BUILT_REASON else None
        if (
            key is None
            or result is None
            or any(line.get("kind") == "UNREAD" and line.get("key") == key for line in result.owner_lines)
        ):
            return
        try:
            text = self._declaration.text(key, getattr(wake, "text_language", wake.language))
        except Exception:
            text = _READ_LINES[key]
        result.owner_lines.append({"kind": "UNREAD", "key": key, "text": text})

    def _keep(self, relationship: str, fact: ObservedFact) -> None:
        """WC220-R053: a stored fact keeps its value; a derive-only fact keeps only its source and date; a live-only fact is never kept."""
        if fact.source_rule == "STORE":
            self._facts.put(
                relationship,
                f"observed:{fact.key}",
                {"value": fact.value, "source": fact.source, "observedAt": fact.observed_at, "evidenceRef": fact.evidence_ref},
            )
        elif fact.source_rule == "DERIVE_ONLY":
            self._facts.put(
                relationship,
                f"derived:{fact.key}",
                {"source": fact.source, "observedAt": fact.observed_at, "evidenceRef": fact.evidence_ref},
            )

    def _settle(self, reservation: Reservation | None, actual: int) -> None:
        if reservation is not None:
            self._spend.release(reservation, actual)

    def _ask(
        self, step: ProposedStep, wake: Wake, context: PlannerContext, result: RunResult
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        ask = next(candidate for candidate in context.asks if candidate.ask_id == step.ask_id)
        words = {
            "reason": self._declaration.text(ask.reason_key, wake.text_language, label=ask.label),
            "unlocks": self._declaration.text(ask.unlocks_key, wake.text_language),
            "effort": self._declaration.text(ask.effort_key, wake.text_language),
            "skip": self._declaration.text(str(self._declaration.section("ask").get("skipKey", "ask.skip")), wake.text_language),
        }
        result.ask_card = {"askId": ask.ask_id, "skippable": True, **words}
        digest = "sha256:" + hashlib.sha256("\n".join(words.values()).encode("utf-8")).hexdigest()
        asked = {
            "askId": ask.ask_id,
            "requirementRef": ask.requirement_ref,
            "reasonKey": ask.reason_key,
            "unlocksKey": ask.unlocks_key,
            "effortKey": ask.effort_key,
            "skippable": True,
            "textDigest": digest,
        }
        return asked, {"key": ask.if_answered_key, "metric": ask.if_answered_metric}

    def _wait(
        self,
        wake: Wake,
        run_id: str,
        index: int,
        reason: str,
        context: PlannerContext,
        result: RunResult,
        line_key: str,
        *,
        refusals: Sequence[str] = (),
        repairs: int = 0,
    ) -> Mapping[str, Any]:
        """A timeout, a failure or the cap records a wait turn and never a guess; the owner sees one plain line."""
        self._set_strip(wake.relationship_id, "WAIT", result)
        result.owner_lines.append(
            {"kind": "CAP" if reason == "BUDGET_SPENT" else "WAIT", "text": self._declaration.text(line_key, wake.text_language)}
        )
        record = self._record(
            wake,
            run_id,
            index,
            ProposedStep("WAIT", source="SCORER"),
            context,
            saw=[],
            concluded=[],
            tools=[],
            asked=None,
            if_answered=None,
            delight=None,
            spend={"estimatePaise": 0, "reservedPaise": 0, "settledPaise": 0},
            refusals=refusals,
            repairs=repairs,
            stop={"reason": reason},
            notes=[],
        )
        self._commit(record, wake)
        return record

    def _stopped(self, wake: Wake, run_id: str, index: int, reason: str, result: RunResult) -> Mapping[str, Any]:
        """R054: no new step starts, queued chases are cancelled and the owner sees one plain line."""
        result.stop_reason = reason
        try:
            result.cancelled_chases = int(self._chase_port.cancel_queued(wake.relationship_id))
        except Exception:
            result.cancelled_chases = 0
        return self._wait(wake, run_id, index, reason, PlannerContext(), result, "stop.line")

    def _set_strip(self, relationship: str, action: str, result: RunResult) -> None:
        state = self.strip_state(action)
        result.strip_states.append(state)
        if self._strip is not None:
            self._strip.set(relationship, state)

    def _record(
        self,
        wake: Wake,
        run_id: str,
        index: int,
        step: ProposedStep,
        context: PlannerContext,
        *,
        saw: list[dict[str, Any]],
        concluded: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        asked: dict[str, Any] | None,
        if_answered: dict[str, Any] | None,
        delight: dict[str, Any] | None,
        spend: dict[str, int],
        refusals: Sequence[str],
        repairs: int,
        stop: dict[str, Any] | None,
        notes: list[str],
    ) -> dict[str, Any]:
        capability = self._declaration.capabilities.get(step.capability_id or "")
        return {
            "schemaVersion": SCHEMA_VERSION,
            "eventType": EVENT_TYPE,
            "turnId": turn_id_for(run_id, index),
            "runId": run_id,
            "stepIndex": index,
            "relationshipId": wake.relationship_id,
            "occurredAt": wake.now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "startedBy": "OWNER" if wake.kind == "OWNER_TURN" else "AGENT",
            "trigger": {"kind": wake.kind, "ref": wake.ref},
            "action": step.action,
            "capability": None
            if capability is None
            else {
                "capabilityId": capability.capability_id,
                "skillId": capability.skill_id,
                "skillVersion": capability.skill_version,
                "operation": capability.operation,
            },
            "toolsCalled": tools,
            "saw": saw,
            "concluded": concluded,
            "asked": asked,
            "ifAnswered": if_answered,
            "delightMoment": delight,
            "pathTags": list(context.path_tags),
            "spend": spend,
            "gate": {"verdict": "ACCEPTED", "repairs": repairs, "refusals": list(dict.fromkeys(refusals)), "source": step.source},
            "notes": notes,
            "stop": stop,
            "outputFallback": False,
            "linterFallback": "TEXT_LINTER" in refusals,
            **self._decision(step),
        }

    @staticmethod
    def _decision(step: ProposedStep) -> dict[str, Any]:
        """The v2 decision as identifiers and digests only: the reason and the words are never kept in a record."""
        if step.schema_version != 2:
            return {}
        words = "\n".join(part for part in (step.reason, step.expected, step.uncertainty) if part)
        return {
            "decision": {
                "schemaVersion": 2,
                "reasonDigest": "sha256:" + hashlib.sha256(words.encode("utf-8")).hexdigest() if words else None,
                "escalateTo": step.escalate_to,
                "evidenceRefs": list(step.evidence_refs),
                "candidateSkills": list(step.candidate_skills),
                "workstreamRef": step.workstream_ref,
                "learnedFrom": list(step.learned_from),
            }
        }

    def _commit(self, record: Mapping[str, Any], wake: Wake) -> None:
        assert_no_text_keys(record)
        day = self._chase.local(wake.now).date().isoformat()
        if self._store.append(record, day=day):
            self._timeline.record(wake.relationship_id, EVENT_TYPE, record)

    def chase_if_due(
        self,
        wake: Wake,
        asks: Sequence[str],
        *,
        declined: Collection[str] = (),
        prefs: ChasePrefs = ChasePrefs(),
    ) -> ChaseDecision:
        """One ask digest through the platform alert policy, only inside the chase limits; a stopped relationship gets none and loses its queue."""
        relationship = wake.relationship_id
        stop = self._stop.reason(relationship)
        if stop is not None:
            self._chase_port.cancel_queued(relationship)
            return ChaseDecision(False, stop)
        key = "chase_declared_periods"
        declared = list(self._facts.get(relationship, key) or [])
        started = wake.trial_started_at or wake.now
        decision = self._chase.decide(
            trial_started_at=started, now=wake.now, asks=asks, declined=declined, declared_periods=declared, prefs=prefs
        )
        if decision.declare and decision.period is not None:
            if self._chase_port.declare_ask_digest(relationship, decision.period, decision.ask_ids):
                self._facts.put(relationship, key, [*declared, decision.period])
        return decision


def _state_label(target: str, *, competitor: bool) -> str | None:
    """Which of the board's sources a read belongs to: the owner's own site, Google page (connected or a public place) or video channel, or the
    nearby businesses the owner confirmed. Any other target (a search, an Instagram connection) has no board line."""
    if competitor:
        return "nearby"
    kind = "site" if target.startswith("https://") else target.partition(":")[0]
    return {"site": "site", "google": "google", "place": "google", "youtube": "youtube"}.get(kind)


def _source_label(target: str) -> str:
    """The kind of source a target reference names, for the measurement line: never the address itself."""
    return "site" if target.startswith("https://") else target.partition(":")[0] or "unknown"


def assert_no_text_keys(value: Any) -> None:
    if isinstance(value, Mapping):
        if FORBIDDEN_RECORD_KEYS & set(value):
            raise TrialPlannerRecordInvalid("PLANNER_RECORD_TEXT_KEY")
        for child in value.values():
            assert_no_text_keys(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            assert_no_text_keys(child)


__all__ = [
    "ESCALATE_TARGETS",
    "STOP_REASONS",
    "AdmissionGate",
    "CapabilityExecutor",
    "GateVerdict",
    "InMemoryTrajectoryStore",
    "ProposedStep",
    "RunResult",
    "StepResult",
    "StopChecks",
    "TrajectoryStore",
    "TrialPlannerRecordInvalid",
    "TurnPlanner",
    "Wake",
    "assert_no_text_keys",
    "parse_proposal",
    "run_id_for",
    "score_default",
    "spend_key",
    "turn_id_for",
]
