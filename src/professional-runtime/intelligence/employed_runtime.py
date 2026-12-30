# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-7, SD-8, SD-10 and SD-29, §5.4
# Constitutional basis: C-059 (Implementation Traceability)
"""One employed turn, assembled: the delivered planner with the employed policy, the layered text gate over the existing policy mechanism and the
employed model port, all inside the turn reservation the dispatch carried.

Nothing here names a professional. Anything that stops the loop before it has said a word (the switch, a missing reservation, an unpublished prompt
layer, no owner words to give) is `LoopOff`, and the caller runs the delivered journey planner exactly as before.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast
from uuid import UUID

from intelligence.ask_ledger import from_snapshot as ask_from_snapshot
from intelligence.ask_ledger import repeated_questions, settled_questions
from intelligence.composition import cumulative_skill_versions, replan_check
from intelligence.goal_progress import availability_of, goal_focus
from intelligence.skill_planning import invalid_skills, skill_plan_check, without_sentences_naming
from intelligence.continuity import read_continuity
from intelligence.discovery import discover, discovery_record, eligible_ids
from intelligence.employed_model_port import (
    LAYER,
    EmployedModelPort,
    LocalSettler,
    LoopOff,
    ReasoningReservation,
)
from intelligence.employed_spend import TurnAllowanceSpend
from intelligence.engagement_policy import EmployedEngagementPolicy
from intelligence.history import history_from_snapshot, select_history
from intelligence.skill_readiness import SkillInfo, skill_views
from intelligence.skill_authority import SkillAuthority
from intelligence.lesson_assessment import served_learning
from intelligence.learning import applicable_to_goals, citable_ids, learned_from_check, lessons_with_standing, verified_citations
from intelligence.loop import (
    DigestingModel,
    build_employed_planner,
    eligible_capabilities,
    employed_event_wake,
    employed_wake,
    run_employed_turn,
)
from intelligence.policy_check_adapter import PolicyToolCheck
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs
from intelligence.semantic_classifier import GUARD_LAYER, ModelSemanticClassifier
from intelligence.text_gate import TextGate
from intelligence.pause import PausableStop, PauseState
from intelligence.telemetry import STOPPED_REASONS, ProfessionalMetrics, log_turn
from intelligence.turn_record import build_binding, build_turn_record
from intelligence.verification_loop import StepVerification, Verify, verify_executions
from intelligence.expertise_applicability import RelationshipContext
from intelligence.skill_expertise import Consulted, ExpertiseIndex, Signals
from intelligence.turn_knowledge import TurnKnowledge, acquire_for_turn
from intelligence.wiring import (
    EMPLOYED_OPERATION,
    SnapshotContextPort,
    active_goal_served,
    binding_from_envelope,
    context_reader,
    is_fresh,
    ledger_from_snapshot,
    observation_record_from_snapshot,
    pending_from_snapshot,
    scoped_verified_from_snapshot,
    skill_readiness_from_snapshot,
)
from owner_notifications import BusinessPlatformCallError
from planner_declaration import PlannerDeclaration
from tool_handlers import ToolContext
from tool_handlers.policy import PolicyPort, PolicyToolHandler
from trial_model_pass import use_grant
from trial_planner import RunResult
from trial_ports import CapReached

logger = logging.getLogger(__name__)
METRICS = ProfessionalMetrics()

LAYER_UNKNOWN = "TRIAL_PASS_LAYER_UNKNOWN"
EMPLOYED_LIFECYCLE = "ACTIVE"
LANGUAGES = {"en": "en-IN", "hi": "hi-IN", "mr": "mr-IN"}


def owner_language(raw: str | None) -> str:
    """The loop's language key (`en-IN`, `hi-IN`, `mr-IN`) of the language the conversation message carries."""
    return LANGUAGES.get((raw or "en").split("-")[0].lower(), "en-IN")


_PIN = re.compile(r"^[a-z][a-z_]{2,40}@[1-9][0-9]{0,3}$")
MAXIMUM_KNOWLEDGE_CALLS = 12
KNOWLEDGE_STEP = 90
MINIMUM_SALVAGED_CHARACTERS = 40  # advice shorter than this is not a response worth giving back


@dataclass(frozen=True)
class LayerPins:
    """The prompt layers an employed turn names, as published pins. The defaults are the delivered pins, so a runtime with no setting behaves as before. The
    reasoner text that carries the owner points is named only when Business Platform says in the context it served that it records what the owner states
    (`ownerMemory`); its own pass check refuses that pin otherwise, so the two can never disagree. A rollback is a setting change back to the earlier pins."""

    reasoner: str = LAYER
    reasoner_owner_points: str | None = None
    guard: str = GUARD_LAYER
    knowledge: str | None = None
    # The goal-driven pair (WC-228): selected together, only while the served context holds an active confirmed goal, and only when BOTH are named.
    reasoner_goal_driven: str | None = None
    guard_goal_driven: str | None = None
    # The reasoner pins whose text describes `figuresWanted` and the FIGURE owner point. Empty until a layer that does is published and has passed its own
    # evaluation; the request carries no figure list to any other pin, so a turn on the existing pins is exactly as it was.
    figure_aware: tuple[str, ...] = ()

    def reasoner_for(self, served: Mapping[str, Any] | None) -> str:
        if self.reasoner_owner_points and isinstance(served, Mapping) and served.get("ownerMemory") is True:
            return self.reasoner_owner_points
        return self.reasoner

    def pair_for(self, served: Mapping[str, Any] | None, relationship_id: str, now: Any) -> tuple[str, str, bool]:
        """(reasoner pin, guard pin, goal-driven) for one turn. The reasoner and the guard are chosen as a pair: either both goal-driven pins (an active
        confirmed goal is served and both are configured) or the existing pair. With either goal-driven pin unset the turn is exactly as it was before.
        The goal-driven pair takes precedence over the owner-points text, which the goal-driven layer does not carry."""
        if self.reasoner_goal_driven and self.guard_goal_driven and active_goal_served(served, now, relationship_id):
            return self.reasoner_goal_driven, self.guard_goal_driven, True
        return self.reasoner_for(served), self.guard, False

    @classmethod
    def from_environment(cls, environ: Mapping[str, str]) -> LayerPins:
        """The pins named by EMPLOYED_REASONER_PIN, EMPLOYED_REASONER_OWNER_POINTS_PIN, EMPLOYED_GUARD_PIN and the goal-driven pair
        EMPLOYED_REASONER_GOALS_PIN and EMPLOYED_GUARD_GOALS_PIN; a value that is not a pin is ignored."""

        def pin(name: str, default: str | None) -> str | None:
            value = environ.get(name, "")
            return value if _PIN.fullmatch(value) else default

        return cls(
            reasoner=pin("EMPLOYED_REASONER_PIN", LAYER) or LAYER,
            reasoner_owner_points=pin("EMPLOYED_REASONER_OWNER_POINTS_PIN", None),
            guard=pin("EMPLOYED_GUARD_PIN", GUARD_LAYER) or GUARD_LAYER,
            knowledge=pin("EMPLOYED_KNOWLEDGE_PIN", None),
            reasoner_goal_driven=pin("EMPLOYED_REASONER_GOALS_PIN", None),
            guard_goal_driven=pin("EMPLOYED_GUARD_GOALS_PIN", None),
            figure_aware=tuple(
                item
                for item in (part.strip() for part in environ.get("EMPLOYED_REASONER_FIGURES_PINS", "").split(","))
                if _PIN.fullmatch(item)
            ),
        )


class NoCostedSteps:
    """The planner's SpendPort for an employed turn. The turn's one allowance is the reservation the model port spends inside; a costed tool step
    has no estimate here, so the planner refuses it (ESTIMATE_UNAVAILABLE) rather than reach for a Trial wallet that is not this account."""

    def estimate(self, step: Any) -> int:
        raise RuntimeError("no costed tool step in an employed turn")

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> CapReached:
        return CapReached(0)

    def release(self, reservation: Any, actual_paise: int) -> None:
        return None

    def remaining(self, relationship_id: str) -> int:
        return 0

    def tranche_open(self, relationship_id: str) -> bool:
        return False


class HeldSkills:
    """The skills Business Platform reports held in the dispatch envelope (`heldSkills`). `available` is False when the list is absent, BP said it
    could not read its kill-switch store (`heldSkillsUnavailable`) or the list is older than `max_age` by the `clock`: then nothing may be assumed
    not held. It is read at every step, so a list that goes stale during a turn stops being trusted."""

    def __init__(
        self,
        raw: Any,
        unavailable: Any,
        at: Any = None,
        max_age: Any = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._listed = isinstance(raw, list) and unavailable is not True
        self._at, self._max_age, self._clock = at, max_age, clock
        self.skill_ids = frozenset(
            str(item["skillId"])
            for item in (raw if isinstance(raw, list) else [])
            if isinstance(item, Mapping) and item.get("skillId")
        )

    @property
    def available(self) -> bool:
        if not self._listed:
            return False
        if self._at is None:
            # Business Platform always stamps the list; an unstamped one cannot be measured, so nothing may be assumed.
            return False
        if self._clock is None:
            return True
        try:
            return is_fresh(self._at, self._max_age, self._clock())
        except Exception:
            return False


class EmployedStopPort:
    """StopPort of an employed relationship: the mandate's stop flag, the adapter barrier, the Professional Runtime's own kill switch and the loop's
    own switch. With a `kill_switch` (the runtime's own state, `kill_switch.py`) no Trial route is read; one that cannot answer, or none at all with
    no legacy client, raises, and the loop stops (fail closed)."""

    def __init__(
        self,
        client: Any,
        scope: Any,
        enabled: Callable[[], bool],
        gateway: Any | None = None,
        *,
        kill_switch: Any | None = None,
        held_skills: HeldSkills | None = None,
    ) -> None:
        self._client, self._scope, self._enabled, self._gateway = client, scope, enabled, gateway
        self._kill_switch = kill_switch
        self._held_skills = held_skills

    def emergency_stop(self, relationship_id: str) -> bool:
        turn = self._scope.turn(relationship_id)
        if turn.stopped or turn.lifecycle != EMPLOYED_LIFECYCLE:
            return True
        return bool(self._gateway is not None and self._gateway.is_relationship_stopped(turn.tenant_id, relationship_id))

    def skill_held(self, skill_id: str, relationship_id: str) -> bool:
        if self._held_skills is not None:
            # Employed path: the held list of the envelope plus the runtime's own state. No Trial route, ever; an unknown list holds every skill.
            if not self._held_skills.available:
                raise RuntimeError("KILL_SWITCH_UNKNOWN")
            if skill_id in self._held_skills.skill_ids:
                return True
            if self._kill_switch is None:
                raise RuntimeError("KILL_SWITCH_UNKNOWN")
            try:
                return bool(self._kill_switch.held(skill_id, relationship_id))
            except Exception as error:
                raise RuntimeError("KILL_SWITCH_UNKNOWN") from error
        if self._kill_switch is not None:
            try:
                held = self._kill_switch.held(skill_id, relationship_id)
            except Exception as error:
                raise RuntimeError("KILL_SWITCH_UNKNOWN") from error
        elif self._client is not None:
            held = self._client.state("SKILL_HELD", relationship_id, skills=[skill_id]).get("held")
        else:
            raise RuntimeError("KILL_SWITCH_UNKNOWN")
        if not isinstance(held, bool):
            raise RuntimeError("KILL_SWITCH_UNKNOWN")
        return held

    def planner_enabled(self) -> bool:
        return self._enabled()


class BpPolicyPort:
    """PolicyPort of the delivered policy.check handler over the signed policy route. `call` is (relationship id, body) -> the closed answer."""

    def __init__(self, call: Callable[[str, dict[str, Any]], Mapping[str, Any]]) -> None:
        self._call = call

    def check(self, context: ToolContext, body: dict[str, Any]) -> dict[str, Any]:
        payload = {key: value for key, value in body.items() if key != "tenantId"}
        return dict(self._call(context.relationship_id, payload))


class ScopeGeneration:
    """ReasoningGeneration over the same AIR generation adapter the Trial uses (`TrialPassGeneration`): the grant is put in force for the call."""

    def __init__(self, generation: Any, scope: Any, environment: str) -> None:
        self._generation, self._scope, self._environment = generation, scope, environment

    def generate(self, grant: Any, text: str, language: str) -> Mapping[str, Any]:
        context = self._scope.tool_context(grant.relationship_id, self._environment)
        with use_grant(grant):
            answer = self._generation.generate(context, {"input": {"text": text, "language": language.split("-")[0].lower()}})
        return answer if isinstance(answer, Mapping) else {"state": "UNRESOLVED"}


def layer_aware_mint(
    call: Callable[[str, dict[str, Any]], Mapping[str, Any]],
) -> Callable[[str, dict[str, Any]], Mapping[str, Any]]:
    """The mint route, with `TRIAL_PASS_LAYER_UNKNOWN` (the employed layers are not published) read as: the loop is off for this turn."""

    def mint(relationship_id: str, body: dict[str, Any]) -> Mapping[str, Any]:
        try:
            return call(relationship_id, body)
        except BusinessPlatformCallError as error:
            if error.code == LAYER_UNKNOWN:
                raise LoopOff(LAYER_UNKNOWN) from error
            raise

    return mint


@dataclass
class EmployedOutcome:
    lines: tuple[str, ...]
    result: RunResult
    spent_paise: int
    settled_paise: int
    turn_records: list[dict[str, Any]] = field(default_factory=list)
    verifications: dict[int, StepVerification] = field(default_factory=dict)
    # The additive `reasoningSpend` of the terminal event: Business Platform settles min(units, held) and releases the rest.
    reasoning_spend: dict[str, Any] | None = None
    # What the owner said that the reasoner proposed to remember and the runtime validated against the owner's own words (Founder decision D1).
    owner_points: list[dict[str, Any]] = field(default_factory=list)
    # The admitted expertise consulted for this turn, by skill, layer, digest, review status and why (never the text): the record of what informed the advice.
    expertise_consulted: list[dict[str, Any]] = field(default_factory=list)
    # The figures the numeric guard found unsupported but did not refuse in `advisory` mode, one list per text it read (what `enforce` would have refused): kept so
    # an evaluation can measure enforce without running it. Figures only; never the owner's words.
    numeric_advisories: list[list[str]] = field(default_factory=list)


class EmployedLoopRuntime:
    """Builds and runs one employed turn per call. Holds only the shared ports; nothing about a turn is kept between calls."""

    def __init__(
        self,
        *,
        declaration: PlannerDeclaration,
        scope: Any,
        client: Any,
        facts: Any,
        timeline: Any,
        store: Any,
        chase: Any,
        observation: Any,
        contexts: Any,
        mint: Callable[[str, dict[str, Any]], Mapping[str, Any]],
        generation: Any,
        policy_port: Any | None,
        estimator: Callable[[str], int],
        enabled: Callable[[], bool],
        environment: str,
        domain: str | None = None,
        gateway: Any | None = None,
        counter: Callable[[str, str, str, str], None] | None = None,
        guards_directory: Path | None = None,
        admitted: Callable[[Any], Mapping[str, str]] | None = None,
        context_entries: Callable[[str, Any], Mapping[str, Sequence[Mapping[str, Any]]]] | None = None,
        ledger_answer: Callable[[str, str], Mapping[str, Any]] | None = None,
        verify: Verify | None = None,
        executor: Any | None = None,
        kill_switch: Any | None = None,
        verify_for: Callable[[Any, UUID], Verify | None] | None = None,
        executor_for: Callable[[Any, UUID], Any | None] | None = None,
        step_rates: Mapping[str, int] | None = None,
        step_components: Callable[[Any], Sequence[tuple[str, int]]] | None = None,
        credit_guard: Callable[[str, Sequence[tuple[str, int]]], Mapping[str, Any]] | None = None,
        employed_hold: bool = False,
        clock: Callable[[], datetime] | None = None,
        skill_catalogue: Mapping[str, SkillInfo] | None = None,
        layer_pins: LayerPins | None = None,
        turn_knowledge: TurnKnowledge | None = None,
        expertise: ExpertiseIndex | None = None,
        work_checks: Any = None,
    ) -> None:
        self._work_checks = work_checks
        self._expertise = expertise
        self._turn_knowledge = turn_knowledge
        self._layer_pins = layer_pins or LayerPins()
        self._skill_catalogue = dict(skill_catalogue or {})
        self._employed_hold = employed_hold
        self._clock = clock
        self._admitted, self._context_entries, self._ledger_answer = admitted, context_entries, ledger_answer
        self._verify, self._executor = verify, executor
        self._kill_switch, self._verify_for, self._executor_for = kill_switch, verify_for, executor_for
        self._step_rates, self._step_components, self._credit_guard = step_rates, step_components, credit_guard
        self._guards_directory = guards_directory
        self._declared_actions = declaration.actions
        self._declaration, self._scope, self._client = self._offering_plan(declaration), scope, client
        self._facts, self._timeline, self._store, self._chase = facts, timeline, store, chase
        self._observation, self._contexts = observation, contexts
        self._mint, self._generation = layer_aware_mint(mint), ScopeGeneration(generation, scope, environment)
        self._policy_port, self._estimator, self._enabled = policy_port, estimator, enabled
        self._environment, self._domain, self._gateway, self._counter = environment, domain, gateway, counter

    def _offering_plan(self, declaration: PlannerDeclaration) -> PlannerDeclaration:
        """Skill planning (WC-228 C7 F2): when the professional declares `intelligence.skillPlanning` on and the runtime holds its skill catalogue, the
        employed turn is offered the `PLAN` action, so a sequence of skills is a proposal the skill-plan check validates (known, available, prerequisites
        earlier or verified) instead of a field no check reads. The trial planner reads its own declaration and keeps its five actions; with the switch
        off, or no catalogue, the actions are exactly as declared."""
        switched = declaration.raw.get("intelligence", {}).get("skillPlanning") == "on"
        if not switched or not self._skill_catalogue or "PLAN" in declaration.actions:
            return declaration
        return replace(declaration, actions=(*declaration.actions, "PLAN"))

    def enabled(self) -> bool:
        return bool(self._enabled())

    def _guards_for(self, domain: str | None) -> Mapping[str, Any]:
        """The declaration's generic guards merged with the trade's own guard document, when the text gate offers the helpers and the folder exists."""
        if self._guards_directory is None:
            return self._declaration.guards
        try:
            from intelligence.text_gate import load_domain_guards, merge_guards
        except ImportError:
            return self._declaration.guards
        return cast(Mapping[str, Any], merge_guards(self._declaration.guards, load_domain_guards(self._guards_directory, domain)))

    def _remembered(self, relationship_id: str, now: Any, owner_said: str, served: Mapping[str, Any] | None = None) -> TurnInputs:
        """What the relationship remembers (SD-21, SD-31), when the two readers are wired; with neither, the turn has only the owner's words. A
        reader that fails leaves its part out and says so; nothing is guessed. The context the dispatch envelope carries (`served`) is the
        production reader: absent, the readers wired at build time answer, and a runtime with none of them says nothing is available."""
        inputs = TurnInputs(owner_said=owner_said)
        context_entries = self._context_entries
        ledger_answer = self._ledger_answer
        if served is not None and not is_fresh(served.get("generatedAt"), served.get("maxAgeSeconds"), now):
            served = {}  # a stale snapshot is not trusted: the kinds read as not available
        if served is not None:
            context_entries = context_reader(
                SnapshotContextPort(served),
                lambda rid: replace(self._scope.tool_context(rid, self._environment), operation=EMPLOYED_OPERATION, mode="LIVE"),
                enabled=True,
            )
        if self._employed_hold:
            # Employed path: the lessons come from the envelope's own ledger section (INDEPENDENT only), never from a route.
            ledger_answer = ledger_from_snapshot(served, now)
        if context_entries is None and ledger_answer is None:
            return inputs
        lessons: list[dict[str, Any]] = []
        outcomes: list[Mapping[str, Any]] = []
        unavailable: list[str] = []
        withheld_by_standing = 0
        if ledger_answer is not None:
            for skill in sorted({item.skill_id for item in self._declaration.capabilities.values()}):
                try:
                    answer = ledger_answer(relationship_id, skill)
                except Exception:
                    answer = {}
                if not answer:
                    if "LEDGER" not in unavailable:
                        unavailable.append("LEDGER")
                    continue
                standing_kept, held_back = lessons_with_standing(answer, relationship_id, skill, now)
                lessons.extend(standing_kept)
                withheld_by_standing += len(held_back)
                outcomes.extend(row for row in answer.get("reconciled", ()) if isinstance(row, Mapping))
        if context_entries is not None:
            try:
                snapshot = context_entries(relationship_id, now)
            except Exception:
                snapshot = {}
            inputs = read_continuity(snapshot, now=now, outcomes=outcomes, relationship_id=relationship_id).apply(inputs)
        # Only a lesson learned under an active goal may change the next work; none is applied by assumption (WC229-R022).
        if withheld_by_standing:
            unavailable.append("LESSONS_WITHHELD")
        lessons, not_applicable = applicable_to_goals(lessons, inputs.goals)
        if not_applicable:
            unavailable.append("LESSONS_NOT_APPLICABLE")
        # What happened when a lesson was applied before reaches the reasoner as one closed word; the raw application facts do not.
        lessons = [_with_learning(lesson) for lesson in lessons]
        return replace(inputs, lessons=tuple(lessons), unavailable=(*inputs.unavailable, *unavailable))

    def _discover(
        self, mandate: Any, stop: EmployedStopPort, relationship_id: str, satisfied: Any, authorized: Any = None
    ) -> list[Any]:
        """Discovery over what the admission pinned. A resolution that cannot answer admits nothing: every capability reads NOT_ADMITTED."""
        assert self._admitted is not None
        try:
            admitted = dict(self._admitted(mandate))
        except Exception:
            admitted = {}
        return discover(
            self._declaration,
            admitted=admitted,
            skill_held=lambda skill: stop.skill_held(skill, relationship_id),
            satisfied=satisfied,
            authorized=authorized,
        )

    def _admitted_skills(
        self,
        mandate: Any,
        found: Sequence[Any] | None,
        verified: Collection[str],
        satisfied: Collection[str] = (),
        approved: Collection[str] = (),
    ) -> list[dict[str, Any]]:
        """The skills the admission pinned, each with its purpose, prerequisites, maturity and what can happen now, so the reasoner can name,
        recommend and order a skill it cannot yet run. Only a capability eligible this turn may be proposed; naming a skill gives no authority."""
        if self._admitted is None or not self._skill_catalogue:
            return []
        try:
            admitted = set(dict(self._admitted(mandate)))
        except Exception:
            return []
        return skill_views(self._skill_catalogue, admitted, self._declaration.capabilities, found, verified, satisfied, approved)

    def _plan_salvage(
        self,
        inputs: TurnInputs,
        verified: Collection[str],
        asked: Sequence[Any] = (),
        commitments: Sequence[str] = (),
    ) -> Callable[[Any, Sequence[str]], Any] | None:
        """The advice inside a step the platform declined, for the planner to check and show (WC-228): a rejected PLAN, an action, capability, question or target
        it would not start, or a question it asked again. The sentences that name what was declined, that promise to do the declined work (the professional's
        declared commitment words), or that repeat the question, are removed; the structure is dropped (no plan node, no skills, no capability) unless only a
        repeated question was wrong, and what is left is plain advice, checked on its own words like any other step. A claim, a commitment or work the platform
        refused is never given back. Nothing coherent left, nothing to give back."""

        def salvage(step: Any, reasons: Sequence[str]) -> Any:
            text = str(getattr(step, "text", "") or "").strip()
            action = getattr(step, "action", None)
            repeated = "REPEATED_QUESTION" in reasons
            others = set(reasons) - {"REPEATED_QUESTION"}
            if not text or action in ("ESCALATE", "CELEBRATE") or (action == "WAIT" and not repeated):
                return None
            removed: set[str] = set()
            if others:
                if not self._skill_catalogue:
                    return None
                status = {str(view["skillId"]): str(view.get("execution", "")) for view in inputs.skills}
                named = [str(skill) for skill in (getattr(step, "candidate_skills", ()) or ())]
                if action == "PLAN":
                    removed = invalid_skills(self._skill_catalogue, named, done=set(verified), availability=status)
                else:
                    # An action the platform declined: the advice stands without the sentences about starting it (the capability's own skill and any skill named).
                    capability = self._declaration.capabilities.get(str(getattr(step, "capability_id", "") or ""))
                    removed = set(named) | ({capability.skill_id} if capability is not None and capability.skill_id else set())
            kept = (
                without_sentences_naming(text, removed, commitments if others else ())
                if (removed or (others and commitments))
                else text
            )
            if repeated:
                kept = without_sentences_naming(kept, repeated_questions(text, asked, inputs.owner_said))
            if len(kept) < MINIMUM_SALVAGED_CHARACTERS:
                return None
            if not others and action not in ("ASK", "WAIT"):
                return replace(
                    step, text=kept, ask_id=None, source="SALVAGE"
                )  # only a question was wrong: the proposal itself stands
            return replace(
                step,
                action="WAIT",
                text=kept,
                candidate_skills=(),
                workstream_ref=None,
                capability_id=None,
                target=None,
                purpose=None,
                ask_id=None,
                source="SALVAGE",
            )

        return salvage

    def _holding(self, result: Any, wake: Any) -> tuple[str, ...]:
        """A turn whose decision was refused and left no words must not end in silence. The customer gets one honest line that says an answer could not
        be put together and that nothing was started, and asks for the message again; the record carries `HOLDING_RESPONSE`. A turn with no refused
        decision (no record to explain the silence) is not given a line: the delivered journey planner runs as before."""
        notes = {"EVIDENCE_REF_NORMALISED", "REASON_TRUNCATED", "ASK_ID_NOT_OFFERED"}
        refused = [record for record in result.records if set((record.get("gate") or {}).get("refusals") or ()) - notes]
        if not refused:
            return ()
        try:
            line = self._declaration.text("undecided.line", wake.text_language)
        except Exception:
            return ()
        if not line:
            return ()
        result.owner_lines.append({"kind": "HOLDING", "text": line})
        gate = refused[-1]["gate"]
        if isinstance(gate.get("refusals"), list) and "HOLDING_RESPONSE" not in gate["refusals"]:
            gate["refusals"].append("HOLDING_RESPONSE")
        return (line,)

    def _skill_checks(self, inputs: TurnInputs, verified: Collection[str]) -> tuple[Callable[[Any], list[str]], ...]:
        """The skill-plan governance of WC-228 (C): the model's candidate skills are checked against the professional's catalogue and what the platform
        reports as available and done. With no catalogue (a runtime without the manifest) there is nothing to check against and no check is added."""
        if not self._skill_catalogue:
            return ()
        return (
            skill_plan_check(
                self._skill_catalogue,
                lambda: {str(view["skillId"]): str(view.get("execution", "")) for view in inputs.skills},
                lambda: set(verified),
            ),
        )

    def _history(
        self, served: Mapping[str, Any] | None, now: Any, relationship_id: str, inputs: TurnInputs
    ) -> list[dict[str, Any]]:
        """The earlier exchanges of this relationship the dispatch carried, chosen for relevance to this turn; none when the section is absent or stale."""
        entries, _fresh = history_from_snapshot(served, now, relationship_id)
        return select_history(
            entries, owner_said=inputs.owner_said, goals=inputs.goals, workstreams=inputs.workstreams, decisions=inputs.decisions
        )

    def _with_goal_focus(
        self,
        inputs: TurnInputs,
        served: Mapping[str, Any] | None,
        verified: Collection[str],
        now: Any,
        selected: bool = True,
    ) -> TurnInputs:
        """The inputs with the goal reading added when the professional's declaration switches it on, it has a skill catalogue and the goal-driven layers
        are the ones selected for the turn; otherwise unchanged. Completed skills and waiting approvals count for a goal only through the goal, workstream
        and skill links Business Platform served."""
        if not selected or self._declaration.raw.get("intelligence", {}).get("goalFocus") != "on" or not self._skill_catalogue:
            return inputs
        return replace(
            inputs,
            goal_focus=tuple(
                goal_focus(
                    inputs.goals,
                    self._skill_catalogue,
                    availability_of(inputs.skills),
                    [*verified, *scoped_verified_from_snapshot(served, now)],
                    inputs.outcomes,
                    pending=[*inputs.pending_items, *pending_from_snapshot(served, now)],
                    now=now,
                )
            ),
        )

    def _expertise_unclear(self, inputs: TurnInputs, domain: str | None) -> list[str]:
        """The kinds of business, carrying regulated guidance, that the owner's words could mean when they fit several (see ExpertiseIndex)."""
        if self._expertise is None or self._declaration.raw.get("intelligence", {}).get("expertise") != "on":
            return []
        today = (self._clock() if self._clock is not None else datetime.now(timezone.utc)).date()
        return list(self._expertise.for_relationship(_relationship_context(inputs.facts, domain), today).unclear_regulated)

    def _expertise_refusals(self, inputs: TurnInputs, domain: str | None) -> list[str]:
        """The claims the expertise packs that apply to this relationship refuse (see ExpertiseIndex.refusals); none unless expertise is declared on."""
        if self._expertise is None or self._declaration.raw.get("intelligence", {}).get("expertise") != "on":
            return []
        today = (self._clock() if self._clock is not None else datetime.now(timezone.utc)).date()
        return self._expertise.for_relationship(_relationship_context(inputs.facts, domain), today).refusals()

    def _with_expertise(
        self, port: EmployedModelPort, inputs: TurnInputs, domain: str | None = None
    ) -> tuple[TurnInputs, list[Consulted]]:
        """Admitted skill expertise for this turn (WC-228): on only when the professional declares `intelligence.expertise` on, holds an index of admitted
        assets and names the review statuses it allows (`intelligence.expertiseStatuses`; none by default, so a draft is never consulted unless the
        professional's declaration says so). Two routes, neither exclusive (see skill_expertise): a shortlist the platform pre-loads from the turn's own
        signals (goals, the goal reading, the owner's words now and earlier, what the platform knows of the business, unverified prerequisites), and the
        reasoner's own request, answered in the same turn through the port. Which skills are admitted and how ready they are is read, never changed: consulting
        a skill never lets it run. The returned list is what was consulted, and keeps growing if the reasoner asks."""
        intelligence = self._declaration.raw.get("intelligence", {})
        statuses = intelligence.get("expertiseStatuses")
        consulted: list[Consulted] = []
        if (
            self._expertise is None
            or intelligence.get("expertise") != "on"
            or not isinstance(statuses, list)
            or not statuses
            or not inputs.skills
        ):
            return inputs, consulted
        allowed = [str(item) for item in statuses]
        today = (self._clock() if self._clock is not None else datetime.now(timezone.utc)).date()
        index, skills = self._expertise.for_relationship(_relationship_context(inputs.facts, domain), today), inputs.skills
        signals = Signals(
            latest=inputs.owner_said,
            earlier=[
                str(item.get("text", ""))
                for item in inputs.history
                if isinstance(item, Mapping) and item.get("class") == "OWNER_SAID"
            ],
            goals=inputs.goals,
            focus=inputs.goal_focus,
            business=[
                str(item.get("value", ""))
                for item in inputs.facts
                if isinstance(item, Mapping)
                and isinstance(item.get("value"), str)
                and item.get("kind") in ("SAID", "OBSERVED", "CONFIRMED", "OWNER_SAID")
            ],
        )
        try:
            consulted.extend(index.shortlist(signals, skills, allowed))
            available = index.available(skills, allowed, [item.skill_id for item in consulted])
        except Exception:
            logger.warning("Expertise selection failed: the turn goes on without it", exc_info=True)
            return inputs, []

        def loader(requested: Sequence[str]) -> list[dict[str, Any]]:
            """The reasoner's own request: the guidance of the skills it named that are consultable and not yet loaded."""
            fetched = index.fetch(
                requested,
                skills,
                allowed,
                [item.skill_id for item in consulted],
                [pack[0] for item in consulted for pack in item.packs],
            )
            consulted.extend(fetched)
            return [item.for_request() for item in fetched]

        port.use_expertise(loader)
        if not consulted and not available:
            return inputs, consulted
        inputs = replace(inputs, expertise=tuple(item.for_request() for item in consulted), expertise_available=tuple(available))
        port.use_inputs(inputs)
        return inputs, consulted

    def _with_turn_knowledge(
        self, port: EmployedModelPort, inputs: TurnInputs, relationship_id: str, run_id: str, language: str, now: Any
    ) -> TurnInputs:
        """Dynamic domain knowledge for a customer-initiated turn, under the turn's own reservation (see turn_knowledge). Off unless the professional
        declares `intelligence.knowledgeAcquisition` on, the step is composed and the acquisition layer is pinned; a turn it cannot help is unchanged."""
        knowledge = self._turn_knowledge
        if (
            knowledge is None
            or not knowledge.pin
            or self._declaration.raw.get("intelligence", {}).get("knowledgeAcquisition") != "on"
            or not inputs.goal_focus
        ):
            return inputs
        calls = {"n": 0}

        def complete(text: str) -> str | None:
            calls["n"] += 1
            if calls["n"] > MAXIMUM_KNOWLEDGE_CALLS:
                raise TimeoutError
            return port.complete(
                text, language, relationship_id, run_id, KNOWLEDGE_STEP, calls["n"], layer=knowledge.pin, prefix="knowledge"
            )

        added, _acquired, _gaps = acquire_for_turn(
            knowledge,
            readings=inputs.goal_focus,
            goals=inputs.goals,
            facts=inputs.facts,
            relationship_id=relationship_id,
            today=(now if hasattr(now, "date") else datetime.now(timezone.utc)).date(),
            now=now,
            complete=complete,
        )
        if not added:
            return inputs
        inputs = replace(inputs, facts=(*added, *inputs.facts))
        port.use_inputs(inputs)
        return inputs

    def run(
        self, body: Any, reservation: ReasoningReservation, execution_id: UUID, now: Any, trigger: tuple[str, str] | None = None
    ) -> EmployedOutcome:
        """One employed turn on a worker thread. Raises LoopOff when the loop is off for the turn or has no owner words to give.

        `trigger` is (kind, record id) for reasoning that something other than an owner turn started (a scheduled observation, an execution result, a business event, learned
        evidence): the same loop, the same governance, the same reservation, no second engine. There are no owner words to answer, so the outcome carries no conversational
        line: what the professional concludes reaches the owner only through the governed channels (a proposal for approval, or a notice the platform sends under the owner's
        consent and mute)."""
        if not self.enabled():
            raise LoopOff("PROFESSIONAL_LOOP_SWITCH_OFF")
        mandate = body.operational_mandate
        turn = self._scope.bind(mandate, str(execution_id))
        relationship_id = turn.relationship_id
        self._store.for_relationship(relationship_id)
        language = owner_language(body.content.language)
        owner_said = body.content.text
        policy_handler = PolicyToolHandler(cast(PolicyPort, self._policy_port), enabled=self._policy_port is not None)
        satisfied: Any
        offered: list[dict[str, str]] = []
        try:
            planner_context = self._contexts.snapshot(relationship_id, now)
            snapshot_domain = planner_context.domain
            satisfied = getattr(planner_context, "satisfied", frozenset())
            confirmed: Collection[str] = getattr(planner_context, "competitor_targets_confirmed", frozenset())
            offered = [
                {"target": item.target_ref, "capabilityId": item.capability_id, "purpose": item.purpose}
                for item in getattr(planner_context, "observe_targets", ())
                if not item.competitor or item.target_ref in confirmed  # an unconfirmed competitor read is never offered
            ]
        except Exception:
            snapshot_domain, satisfied = None, frozenset()
        policy = PolicyToolCheck(
            policy_handler,
            lambda: replace(self._scope.tool_context(relationship_id, self._environment), operation="EMPLOYED_TURN", mode="LIVE"),
            domain=self._domain or snapshot_domain,
        )
        recorder = LocalSettler()
        tools = frozenset(tool for capability in self._declaration.capabilities.values() for tool in capability.tools)
        # A capability of a skill other than the mandate's own runs only on authority the platform states for that skill (WC232 G1); the non-employed paths are unchanged.
        authority = (
            SkillAuthority(getattr(body, "skill_authority", None), mandate.skill_id, getattr(mandate, "exclusions", ())).permits
            if self._employed_hold
            else None
        )
        # Eligibility reads only the capability checks of the policy, which do not touch the text gate.
        eligibility = EmployedEngagementPolicy(None, declared_tools=tools, skill_eligible=authority)
        served = getattr(body, "context_snapshot", None)
        served = served if isinstance(served, Mapping) else None
        clock = self._clock or (lambda: now)
        held = (
            HeldSkills(
                getattr(body, "held_skills", None),
                getattr(body, "held_skills_unavailable", None),
                getattr(body, "held_skills_at", None),
                getattr(body, "held_skills_max_age_seconds", None),
                clock,
            )
            if self._employed_hold
            else None
        )
        stop = EmployedStopPort(
            None if self._employed_hold else self._client,
            self._scope,
            self._enabled,
            self._gateway,
            kill_switch=self._kill_switch,
            held_skills=held,
        )
        type_id = str(self._declaration.raw.get("agentType", ""))

        def read_pause() -> PauseState:
            # The pause state is the type's own loop switch; a switch that cannot be read pauses it.
            return PauseState() if self._enabled() else PauseState(frozenset({type_id}))

        planner_stop = PausableStop(stop, type_id, read_pause)
        found = None if self._admitted is None else self._discover(mandate, stop, relationship_id, satisfied, authority)
        discovered = None if found is None else set(eligible_ids(found))
        remembered = self._remembered(relationship_id, now, owner_said, served)
        verified, approved = skill_readiness_from_snapshot(served, now)
        served_entries, served_fresh = history_from_snapshot(served, now, relationship_id)
        asked = ask_from_snapshot(served, served_entries, now, served_fresh)
        inputs = replace(
            remembered,
            capability_lines={name: item.line for name, item in self._declaration.capabilities.items() if item.line},
            skills=self._admitted_skills(mandate, found, verified, satisfied, approved),
            history=self._history(served, now, relationship_id, remembered),
            observe_targets=tuple(offered),
            settled_questions=tuple(settled_questions(asked)),
        )
        # Goal-driven reasoning (WC-228 D): a reading of where each confirmed goal stands, from the platform's own records. Declared by the professional
        # (`intelligence.goalFocus`), off unless declared on; it adds no authority and no store.
        reasoner_pin, guard_pin, goal_driven = self._layer_pins.pair_for(served, relationship_id, now)
        # The existing layers are never offered what only the goal-driven layers describe: the goal reading, skill planning (the PLAN action) and expertise
        # consultation go to the goal-driven path alone, so a relationship without a confirmed goal is served exactly the existing configuration.
        declaration = self._declaration if goal_driven else replace(self._declaration, actions=self._declared_actions)
        # The goal reading goes only to the goal-driven layers that describe it; the existing layers never receive it.
        inputs = self._with_goal_focus(inputs, served, verified, now, selected=goal_driven)
        figure_aware = self._work_checks is not None and reasoner_pin in self._layer_pins.figure_aware
        if figure_aware and self._work_checks is not None:
            inputs = replace(inputs, figures_wanted=self._work_checks.figures)
        port = EmployedModelPort(
            reservation=reservation,
            identity={
                "tenantId": turn.tenant_id,
                "parentMandateId": turn.mandate_id,
                "parentMandateDigest": turn.mandate_digest,
            },
            mint=self._mint,
            generation=self._generation,
            settler=recorder,
            estimator=self._estimator,
            builder=ReasoningRequestBuilder(str(self._declaration.raw.get("agentType", "")), str(mandate.professional_version)),
            inputs=inputs,
            eligible=lambda: [
                item for item in eligible_capabilities(declaration, eligibility) if discovered is None or item in discovered
            ],
            actions=declaration.actions,
            layer=reasoner_pin,
        )
        inputs = self._with_turn_knowledge(port, inputs, relationship_id, str(execution_id), language, now)
        consulted: list[Consulted] = []
        if goal_driven:
            inputs, consulted = self._with_expertise(port, inputs, self._domain or snapshot_domain)
        citable = citable_ids(inputs.lessons, inputs.corrections)
        domain = self._domain or snapshot_domain
        guards = self._guards_for(domain)
        gate = TextGate(
            guards,
            self._declaration.texts,
            policy,
            ModelSemanticClassifier(
                port,
                layer=guard_pin,
                context=lambda: {
                    "ownerSaid": inputs.owner_said,
                    "facts": [
                        f"{item.get('key', '')}: {item.get('value', '')}" for item in inputs.facts if isinstance(item, Mapping)
                    ],
                    # what the professional holds is a platform fact: describing what a held skill does is supported
                    "skills": [
                        f"{str(item.get('skillId', '')).replace('_', ' ').title()}: {item.get('line', '')}"
                        for item in inputs.skills
                        if isinstance(item, Mapping) and item.get("skillId")
                    ],
                    "goals": _goal_lines(inputs.goals),
                    "earlierOwnerSaid": [
                        str(item.get("text", ""))
                        for item in inputs.history
                        if isinstance(item, Mapping) and item.get("class") == "OWNER_SAID"
                    ],
                },
            ),
            self._counter,
            support=lambda: _supporting_text(inputs),
            repeats=lambda text: repeated_questions(text, asked, inputs.owner_said),
            expertise_claims=lambda: self._expertise_refusals(inputs, domain),
        )
        digesting = DigestingModel(port)
        spend: Any = NoCostedSteps()
        if self._step_rates is not None and self._step_components is not None:
            spend = TurnAllowanceSpend(port, self._step_rates, self._step_components, self._credit_guard)
            spend.bind(relationship_id)
        executor = self._executor
        if executor is None and self._executor_for is not None:
            executor = self._executor_for(mandate, execution_id)
        if executor is not None and self._work_checks is not None and hasattr(executor, "use_checks"):
            checks = self._work_checks.with_refused(
                lambda: self._expertise_refusals(inputs, domain), lambda: self._expertise_unclear(inputs, domain)
            )
            executor.use_checks(lambda proposal: checks.review(proposal, inputs.facts))
        if executor is not None and hasattr(executor, "use_inputs"):
            observed_record = observation_record_from_snapshot(served, now)
            executor.use_inputs(None if observed_record is None else (lambda: {"observationRecord": observed_record}))
        if self._work_checks is not None:
            port.use_figures(self._work_checks.figures if figure_aware else None)
        verify = self._verify
        if verify is None and self._verify_for is not None:
            verify = self._verify_for(mandate, execution_id)
        planner = build_employed_planner(
            declaration,
            text_gate=gate,
            observation=self._observation,
            spend=spend,
            timeline=self._timeline,
            facts=self._facts,
            stop=planner_stop,
            chase=self._chase,
            contexts=self._contexts,
            model=digesting,
            store=self._store,
            executor=executor,
            declared_tools=tools,
            skill_eligible=authority,
            step_checks=(
                learned_from_check(lambda: citable),
                replan_check(self._facts, relationship_id, lambda: {str(item.get("id")) for item in inputs.workstreams}),
                *self._skill_checks(inputs, verified),
            ),
            salvage=self._plan_salvage(inputs, verified, asked, tuple(guards.get("commitmentTerms") or ())),
        )
        wake = (
            employed_wake(str(execution_id), relationship_id, now, owner_said, language, mode=reservation.mode)
            if trigger is None
            else employed_event_wake(trigger[0], trigger[1], relationship_id, now, language)
        )
        result = asyncio.run(run_employed_turn(planner, wake, port, UUID(turn.tenant_id), UUID(relationship_id)))
        lines = tuple(line["text"] for line in result.owner_lines if line.get("text")) if trigger is None else ()
        if not lines and trigger is None:
            lines = self._holding(result, wake)
        if not lines and trigger is None:
            raise LoopOff("NO_OWNER_WORDS")
        binding = binding_from_envelope(
            getattr(body, "binding", None),
            mandate,
            build_binding(
                professionalTypeId=str(self._declaration.raw.get("agentType", "")),
                professionalVersion=str(mandate.professional_version),
            ),
        )
        versions = cumulative_skill_versions(self._declaration, result.records)
        try:
            halted = bool(
                stop.emergency_stop(relationship_id)
                or any(
                    stop.skill_held(skill, relationship_id)
                    for skill in {item.skill_id for item in self._declaration.capabilities.values()}
                )
                or any((record.get("stop") or {}).get("reason") in STOPPED_REASONS for record in result.records)
            )
        except Exception:
            halted = True
        # A stopped relationship is not asked anything more: the verifier is not called and every verdict reads INDETERMINATE.
        verdicts = verify_executions(
            self._declaration,
            result.records,
            None if halted else verify,
            offered=discovered,
            language=wake.language,
            script=wake.script,
        )
        lines = (*lines, *(item.line for item in verdicts.values())) if trigger is None else ()
        records = []
        for record, contributing in zip(result.records, versions, strict=True):
            decision = record.get("decision") or {}
            checked = verdicts.get(int(record["stepIndex"]))
            built = build_turn_record(
                record,
                binding=binding,
                skill_versions=contributing,
                request_digest=port.request_digests.get(int(record["stepIndex"])),
                proposal_digest=digesting.proposal_digests.get(int(record["stepIndex"])),
                reservation_id=str(reservation.reservation_id),
                verification=None if checked is None else checked.verdict,
                learned_from=verified_citations(decision.get("learnedFrom", ()), citable),
                verdict=None if checked is None else checked.slot,
                discovery=[] if found is None else discovery_record(found),
            )
            built["reservation"]["settledPaise"] = recorder.settled.get(reservation.reservation_id, port.spent_paise)
            built["reservation"]["engagementMode"] = (
                reservation.mode
            )  # decision trace: the mode the turn ran in (ADR-074 Amendment 1 decision 6)
            log_turn(built, METRICS)
            records.append(built)
        logger.info(
            "Professional loop turn done: steps=%d lines=%d spent_paise=%d", len(result.records), len(lines), port.spent_paise
        )
        settled_steps = getattr(spend, "settled_count", 0)
        reasoning_spend = {
            "units": port.calls + settled_steps,
            "estimatedPaise": port.spent_paise,
            "modelCalls": port.calls,
            "turnRef": str(execution_id),
        }
        return EmployedOutcome(
            lines,
            result,
            port.spent_paise,
            recorder.settled.get(reservation.reservation_id, 0),
            records,
            verdicts,
            reasoning_spend,
            list(port.owner_points),
            [item.for_record() for item in consulted],
            [list(found) for found in getattr(gate, "advisories", [])],
        )


_PERCENT_KEY_WORDS = frozenset({"rate", "percent", "percentage", "share", "ratio", "conversion"})
_RATING_KEY_WORDS = frozenset({"rating", "ratings", "score", "stars"})
_CURRENCY_KEY_WORDS = frozenset(
    {"price", "prices", "cost", "costs", "fee", "fees", "budget", "revenue", "amount", "spend", "salary", "rent", "rupees"}
)


def _relationship_context(facts: Any, domain: str | None = None) -> RelationshipContext | None:
    """Where and what the business is: `jurisdiction` and `business_type` from the owner's confirmed or said facts; when no business type is stated, the domain
    the platform resolved for the relationship stands in for it (an archetype pack lists the domains it covers). None when nothing is known."""
    found: dict[str, str] = {}
    for item in facts or ():
        if (
            isinstance(item, Mapping)
            and isinstance(item.get("value"), str)
            and item.get("kind") in ("SAID", "OBSERVED", "CONFIRMED", "OWNER_SAID")
        ):
            key = str(item.get("key", "")).strip().lower()
            if key in ("jurisdiction", "business_type"):
                found[key] = str(item["value"]).strip()
    if "business_type" not in found and domain:
        found["business_type"] = domain
    if not found:
        return None
    return RelationshipContext(found.get("jurisdiction", ""), found.get("business_type", ""))


def _scalars(value: Any, depth: int = 0) -> list[str]:
    """Every string and number a record value holds, however it is nested; a number is written as a number so a figure can be recognised in it."""
    if isinstance(value, bool) or value is None or depth > 3:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (int, float)):
        return [format(value, "g") if isinstance(value, float) else str(value)]
    if isinstance(value, Mapping):
        return [text for item in list(value.values())[:20] for text in _scalars(item, depth + 1)]
    if isinstance(value, (list, tuple)):
        return [text for item in list(value)[:20] for text in _scalars(item, depth + 1)]
    return []


def _fact_lines(item: Mapping[str, Any]) -> list[str]:
    """A fact as the words a figure can be matched against, so the figure keeps the kind of quantity its key names: 'rating' 4.1 reads 'rating 4.1' (a
    rating), 'review_count' 112 reads '112 review count' (a count of reviews, never of patients), a price-like key gives a currency amount and a
    rate-like key a percentage."""
    words = str(item.get("key", "")).replace("_", " ").replace(".", " ").strip()
    named = set(words.lower().split())
    lines = []
    for scalar in _scalars(item.get("value")):
        if not scalar.replace(",", "").replace(".", "", 1).isdigit():
            lines.append(f"{words} {scalar}".strip())
        elif named & _CURRENCY_KEY_WORDS:
            lines.append(f"{words} \u20b9{scalar}")
        elif named & _PERCENT_KEY_WORDS:
            lines.append(f"{words} {scalar}%")
        elif named & _RATING_KEY_WORDS:
            lines.append(f"{words} {scalar}")
        else:
            lines.append(f"{scalar} {words}".strip())
    return lines


def _goal_lines(goals: Sequence[Mapping[str, Any]]) -> list[str]:
    """Each confirmed goal as one plain line of what the platform recorded about it, so a restatement of it is supported."""
    lines = []
    for goal in goals:
        if not isinstance(goal, Mapping):
            continue
        parts = [str(goal.get("line") or "")]
        for label, key in (
            ("from", "baseline"),
            ("target", "target"),
            ("measured as", "measure"),
            ("priority", "priority"),
            ("by", "deadline"),
        ):
            if goal.get(key) not in (None, ""):
                parts.append(f"{label} {goal[key]}")
        lines.append(", ".join(part for part in parts if part))
    return lines


def _supporting_text(inputs: TurnInputs) -> list[str]:
    """Everything this relationship's records can support a figure with: what the owner said now and earlier, and the facts, goals, workstreams,
    decisions, lessons and corrections the platform holds, including figures held as numbers and figures inside a structured value."""
    texts = [inputs.owner_said]
    for item in inputs.facts:
        if isinstance(item, Mapping):
            texts += _fact_lines(item)
            texts += [value for key, value in item.items() if key != "value" and isinstance(value, str)]
    for group in (inputs.goals, inputs.workstreams, inputs.decisions, inputs.lessons, inputs.corrections, inputs.history):
        for item in group:
            if isinstance(item, Mapping):
                texts += [text for value in item.values() for text in _scalars(value)]
    return texts


def lines_text(lines: Sequence[str]) -> str:
    return "\n\n".join(lines)


def _with_learning(lesson: Mapping[str, Any]) -> dict[str, Any]:
    """The lesson as the reasoner sees it: how far it has been (stage) and what applying it did (a verdict word, only once it was applied); never the raw facts."""
    learning = served_learning(lesson)
    seen = {key: value for key, value in lesson.items() if key != "applications"}
    if learning["verdict"] is not None:
        seen["appliedBefore"] = learning["verdict"]
    return {**seen, "learningStage": learning["stage"]}


__all__ = [
    "BpPolicyPort",
    "EmployedLoopRuntime",
    "EmployedOutcome",
    "EmployedStopPort",
    "LayerPins",
    "NoCostedSteps",
    "ScopeGeneration",
    "layer_aware_mint",
    "lines_text",
    "owner_language",
]
