"""ConversationRouter: rules first, then one governed ROUTE call, then one plain clarifying question."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (ConversationRouter, GO-R001 to GO-R003, GO-R017)
# Implements: adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md decisions 1 and 3
# Constitutional basis: C-049, C-062, C-063
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import UUID

from conversation_layer.planner import JourneyPlanner

RULE = "RULE"
MODEL = "MODEL"
CLARIFY = "CLARIFY"
REFUSED = "REFUSED"
CONFIDENCE_LEVELS = ("LOW", "MEDIUM", "HIGH")
ROUTING_EVENT = "conversation.routing_decision"
FORBIDDEN_DECISION_KEYS = frozenset({"text", "message", "completion", "prompt"})


class ConversationServiceUnavailableError(RuntimeError):
    """The governed inference chain refused or failed. The reason is a stable code, never model text."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class ConversationServicePort(Protocol):  # pragma: no cover
    """The CONVERSATION_SERVICE kind through the chain of pack D. Idempotent by (conversationId, turnId, purpose)."""

    def generate(
        self, *, purpose: str, conversation_id: UUID, turn_id: UUID, relationship_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]: ...


class TimelinePort(Protocol):  # pragma: no cover
    def record(self, relationship_id: str, event_type: str, data: Mapping[str, Any]) -> None: ...


class KillSwitchPort(Protocol):  # pragma: no cover
    def held(self, skill_id: str, relationship_id: str) -> bool: ...


@dataclass(frozen=True)
class PlanSkill:
    skill_id: str
    operations: tuple[str, ...]
    default_operation: str


@dataclass(frozen=True)
class RoutingInput:
    conversation_id: UUID
    turn_id: UUID
    relationship_id: str
    turn_text: str
    plan: Sequence[PlanSkill]
    pending_question_skill: str | None = None
    pending_question_operation: str | None = None
    open_approval_skill: str | None = None
    open_approval_operation: str | None = None
    explicit_command: Mapping[str, str] | None = None
    known_facts: Sequence[str] = ()


@dataclass(frozen=True)
class RoutingDecision:
    mode: str
    reason_code: str
    skill_id: str | None = None
    operation: str | None = None
    confidence: str | None = None
    owner_message: dict[str, Any] | None = field(default=None, compare=False)

    def timeline_data(self) -> dict[str, Any]:
        """Skill, operation, mode and reason code. No model text and no turn text."""
        return {"skillId": self.skill_id, "operation": self.operation, "mode": self.mode, "reasonCode": self.reason_code}


def _message(*, unknown: str | None = None, ask: str | None = None, params: Mapping[str, Any] | None = None) -> dict[str, Any]:
    def entry(code: str) -> dict[str, Any]:
        return {"code": code, **({"params": dict(params)} if params else {})}

    return {
        "observed": [],
        "unknown": [entry(unknown)] if unknown else [],
        "ask": entry(ask) if ask else None,
        "nextStep": None,
        "options": [],
        "evidenceRefs": [],
    }


class ConversationRouter:
    def __init__(
        self,
        service: ConversationServicePort | None,
        planner: JourneyPlanner,
        kill_switch: KillSwitchPort,
        timeline: TimelinePort,
        *,
        layer_enabled: bool,
        model_enabled: bool,
    ) -> None:
        self._service = service
        self._planner = planner
        self._kill_switch = kill_switch
        self._timeline = timeline
        self._layer_enabled = layer_enabled
        # The ROUTE call stays off until the scrub step is confirmed (GO-R017): while off, no model is called.
        self._model_enabled = model_enabled and service is not None

    def route(self, routing: RoutingInput) -> RoutingDecision:
        decision = self._decide(routing)
        # The event is information for the owner's timeline. It is never read back as authority.
        if self._layer_enabled:
            self._timeline.record(routing.relationship_id, ROUTING_EVENT, decision.timeline_data())
        return decision

    def _decide(self, routing: RoutingInput) -> RoutingDecision:
        plan = {skill.skill_id: skill for skill in routing.plan}
        for skill_id, operation, reason in (
            (routing.pending_question_skill, routing.pending_question_operation, "open_question"),
            (routing.open_approval_skill, routing.open_approval_operation, "open_approval_item"),
            *self._explicit(routing),
        ):
            if skill_id is not None:
                return self._admit(routing, plan, skill_id, operation, RULE, reason, None)
        if not self._model_enabled:
            return RoutingDecision(CLARIFY, "model_not_enabled", owner_message=_message(ask="which_part_to_work_on"))
        return self._classify(routing, plan)

    @staticmethod
    def _explicit(routing: RoutingInput) -> list[tuple[str | None, str | None, str]]:
        command = routing.explicit_command
        return [(command.get("skillId"), command.get("operation"), "explicit_command")] if command else []

    def _admit(
        self,
        routing: RoutingInput,
        plan: Mapping[str, PlanSkill],
        skill_id: str,
        operation: str | None,
        mode: str,
        reason: str,
        confidence: str | None,
    ) -> RoutingDecision:
        """Never a skill outside her plan, one whose prerequisites are not met, or one the kill switch holds."""
        skill = plan.get(skill_id)
        if skill is None:
            return RoutingDecision(REFUSED, "not_in_plan", owner_message=_message(unknown="skill_not_in_plan"))
        try:
            held = self._kill_switch.held(skill_id, routing.relationship_id)
        except RuntimeError:
            # The switch could not be read: fail closed, as the tool loop does.
            return RoutingDecision(REFUSED, "kill_switch_unknown", owner_message=_message(unknown="skill_not_ready"))
        if held:
            return RoutingDecision(REFUSED, "skill_held", owner_message=_message(unknown="skill_not_ready"))
        if not self._planner.can_start(skill_id):
            step = self._planner.next_step([s.skill_id for s in routing.plan])
            message = _message(unknown="skill_not_ready")
            if step.skill_id:
                message["nextStep"] = {"code": "start_prerequisite", "params": {"skillId": step.skill_id}}
            return RoutingDecision(REFUSED, "prerequisite_not_ready", owner_message=message)
        chosen = operation if operation in skill.operations else skill.default_operation
        return RoutingDecision(mode, reason, skill_id, chosen, confidence)

    def _classify(self, routing: RoutingInput, plan: Mapping[str, PlanSkill]) -> RoutingDecision:
        assert self._service is not None
        try:
            answer = self._service.generate(
                purpose="ROUTE",
                conversation_id=routing.conversation_id,
                turn_id=routing.turn_id,
                relationship_id=routing.relationship_id,
                payload={
                    "turnText": routing.turn_text,
                    "skills": [{"skillId": s.skill_id, "operations": list(s.operations)} for s in routing.plan],
                },
            )
        except ConversationServiceUnavailableError:
            return RoutingDecision(CLARIFY, "model_unavailable", owner_message=_message(ask="which_part_to_work_on"))
        skill_id, confidence = answer.get("skillId"), answer.get("confidence")
        if (
            not isinstance(skill_id, str)
            or confidence not in CONFIDENCE_LEVELS
            or not isinstance(answer.get("reasonCode"), str)
            or FORBIDDEN_DECISION_KEYS & set(answer)
        ):
            return RoutingDecision(CLARIFY, "decision_invalid", owner_message=_message(ask="which_part_to_work_on"))
        if confidence == "LOW":
            # One plain question and never "pick a skill".
            return RoutingDecision(
                CLARIFY, "low_confidence", confidence=confidence, owner_message=_message(ask="which_part_to_work_on")
            )
        return self._admit(routing, plan, skill_id, answer.get("operation"), MODEL, str(answer["reasonCode"]), confidence)
