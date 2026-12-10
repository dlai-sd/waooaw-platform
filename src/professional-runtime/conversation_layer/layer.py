"""ContinuityStore and ConversationLayer: the hand-over between skills, and the turn from router to composer."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (ContinuityStore, GO-R014 to GO-R016, GO-R018)
# Implements: adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md decisions 2 and 7
# Constitutional basis: C-049, C-062, C-063
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from conversation_layer.composer import ComposedMessage, VoiceComposer, humanise
from conversation_layer.planner import JourneyPlanner
from conversation_layer.router import CLARIFY, REFUSED, ConversationRouter, RoutingDecision, RoutingInput, TimelinePort
from conversation_layer.voice_conduct import VoiceConductLinter, VoiceInput
from trial_induction import render_reply

HANDOVER_EVENT = "conversation.skill_handover"
INDUCTION_EVENT = "conversation.induction_turn"
CONTEXT_KINDS = ["facts", "profile", "goals"]


class ContextReadPort(Protocol):  # pragma: no cover
    """The context.read tool of the loop, called for the new skill. Holds facts the owner said and the platform observed."""

    def read(self, relationship_id: str, kinds: Sequence[str]) -> dict[str, Any]: ...


class SkillRunnerPort(Protocol):  # pragma: no cover
    """Runs one skill operation through the tool loop and returns its closed OwnerMessage."""

    def run(self, skill_id: str, operation: str, context: Mapping[str, Any], turn_text: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class HandOver:
    context: dict[str, Any]
    known_topics: tuple[str, ...]


class ContinuityStore:
    """When the conversation moves to another skill, that skill receives what is known and the owner is not asked again."""

    def __init__(self, context: ContextReadPort, timeline: TimelinePort, *, layer_enabled: bool) -> None:
        self._context = context
        self._timeline = timeline
        self._layer_enabled = layer_enabled

    def hand_over(self, relationship_id: str, from_skill: str | None, to_skill: str) -> HandOver:
        read = self._context.read(relationship_id, CONTEXT_KINDS)
        facts = read.get("facts", [])
        # A fact may carry the plain label the owner knows it by; the key is only the fallback.
        topics = tuple(dict.fromkeys(str(fact.get("label") or humanise(str(fact["key"]))) for fact in facts if "key" in fact))
        if self._layer_enabled and from_skill != to_skill:
            self._timeline.record(relationship_id, HANDOVER_EVENT, {"fromSkillId": from_skill, "toSkillId": to_skill})
        return HandOver(read, topics)


@dataclass(frozen=True)
class LayerReply:
    text: str
    decision: RoutingDecision
    composed: ComposedMessage
    skill_id: str | None = None
    lint_rules: tuple[str, ...] = field(default_factory=tuple)


class ConversationLayer:
    def __init__(
        self,
        router: ConversationRouter,
        composer: VoiceComposer,
        planner: JourneyPlanner,
        continuity: ContinuityStore,
        skills: SkillRunnerPort,
        timeline: TimelinePort,
        *,
        layer_enabled: bool,
    ) -> None:
        self._router = router
        self._composer = composer
        self._planner = planner
        self._continuity = continuity
        self._skills = skills
        self._timeline = timeline
        self._layer_enabled = layer_enabled
        self._linter = VoiceConductLinter()

    def handle_turn(
        self,
        routing: RoutingInput,
        *,
        language: str | None = None,
        channel: str = "portal",
        current_skill: str | None = None,
    ) -> LayerReply:
        decision = self._router.route(routing)
        if decision.mode in (REFUSED, CLARIFY) or decision.skill_id is None:
            message = decision.owner_message or {
                "observed": [],
                "unknown": [],
                "ask": None,
                "nextStep": None,
                "options": [],
                "evidenceRefs": [],
            }
            composed = self._compose(message, routing, language, channel, ())
            return LayerReply(composed.text, decision, composed, None, composed.lint_rules)
        handed = self._continuity.hand_over(routing.relationship_id, current_skill, decision.skill_id)
        message = dict(self._skills.run(decision.skill_id, decision.operation or "", handed.context, routing.turn_text))
        if message.get("ask") is None and message.get("nextStep") is None:
            step = self._planner.next_step([skill.skill_id for skill in routing.plan])
            if step.skill_id:
                message["nextStep"] = {"code": "start_next_skill", "params": {"skillId": step.skill_id}}
        composed = self._compose(message, routing, language, channel, handed.known_topics)
        return LayerReply(composed.text, decision, composed, decision.skill_id, composed.lint_rules)

    def _compose(
        self,
        message: Mapping[str, Any],
        routing: RoutingInput,
        language: str | None,
        channel: str,
        known_topics: Sequence[str],
    ) -> ComposedMessage:
        return self._composer.compose(
            message,
            conversation_id=routing.conversation_id,
            turn_id=routing.turn_id,
            relationship_id=routing.relationship_id,
            language=language,
            channel=channel,
            known_topics=known_topics,
            closes=False,
        )

    def induction_reply(
        self,
        turn: Mapping[str, Any],
        relationship_id: str,
        *,
        include_notice: bool = True,
        note: str | None = None,
    ) -> str:
        """The induction turn passes through the layer: its words and meaning are the agent's, unchanged; the layer checks and records it."""
        text = render_reply(dict(turn), include_notice=include_notice, note=note)
        result = self._linter.lint(VoiceInput(text, "portal", closes=turn.get("nextQuestion") is None, has_next_step=True))
        if self._layer_enabled:
            self._timeline.record(relationship_id, INDUCTION_EVENT, {"lintRules": result.rules})
        return text
