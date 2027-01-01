"""VoiceComposer: renders an OwnerMessage in one voice, her language and her channel. It never composes a customer draft."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (VoiceComposer, GO-R004 to GO-R009, GO-R024)
# Implements: adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md decisions 4 and 8
# Constitutional basis: C-049, C-062, C-063
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from conversation_layer.expression import CUSTOMER_DRAFT_KINDS, ExpressedWorkProduct, ExpressionStage
from conversation_layer.language import FALLBACK, LanguageService
from conversation_layer.owner_message import validate_owner_message
from conversation_layer.router import ConversationServicePort, ConversationServiceUnavailableError
from conversation_layer.voice_conduct import CHANNEL_CAPS, VoiceConductLinter, VoiceInput

PHRASES = {
    "skill_not_in_plan": "That part is not in your plan.",
    "skill_not_ready": "That part is not ready yet.",
    "which_part_to_work_on": "Which part of your marketing would you like to work on first?",
    "start_prerequisite": "The step that makes it ready is the {skillId} step.",
    "start_next_skill": "Your next step is the {skillId} step.",
}
HONEST_FALLBACK = "template"


class CustomerDraftNotComposedError(ValueError):
    """A customer-facing draft belongs to the skill that wrote it; this layer neither writes nor rewrites it."""


@dataclass(frozen=True)
class ComposedMessage:
    text: str
    language: str
    source: str
    lint_rules: tuple[str, ...] = ()


@dataclass(frozen=True)
class ApprovalItem:
    """A customer draft as the owner reads it: the exact text the skill wrote, with the result of the same house-voice check."""

    kind: str
    text: str
    lint_rules: tuple[str, ...]


def humanise(code: str) -> str:
    return code.replace("_", " ").replace(".", " ")


def _item_text(item: Mapping[str, Any], phrases: Mapping[str, str] = PHRASES) -> str:
    template = phrases.get(item["code"])
    params = item.get("params") or {}
    if template is not None:
        return template.format_map(defaultdict(str, params))
    detail = ", ".join(str(value) for value in params.values())
    return f"{humanise(item['code'])}: {detail}" if detail else humanise(item["code"])


def _anchors(items: Sequence[Mapping[str, Any]], phrases: Mapping[str, str] = PHRASES) -> list[str]:
    anchors: list[str] = []
    for item in items:
        values = [str(value) for value in (item.get("params") or {}).values() if value is not None and str(value).strip()]
        anchors.extend(values or [_item_text(item, phrases)])
    return anchors


def _is_question(text: str) -> bool:
    return text.rstrip().endswith("?")


class VoiceComposer:
    def __init__(
        self,
        service: ConversationServicePort | None,
        languages: LanguageService,
        linter: VoiceConductLinter | None = None,
        *,
        model_enabled: bool,
        phrases: Mapping[str, str] | None = None,
    ) -> None:
        self._phrases = {**PHRASES, **(phrases or {})}
        self._service = service
        self._languages = languages
        self._linter = linter or VoiceConductLinter()
        self._expression = ExpressionStage(self._linter)
        # COMPOSE stays off until the scrub step is confirmed (GO-R017): the deterministic template still words every message.
        self._model_enabled = model_enabled and service is not None

    def compose(
        self,
        message: Mapping[str, Any],
        *,
        conversation_id: UUID,
        turn_id: UUID,
        relationship_id: str,
        language: str | None = None,
        channel: str = "portal",
        known_topics: Sequence[str] = (),
        closes: bool = False,
    ) -> ComposedMessage:
        owner_message = validate_owner_message(message)
        choice = self._languages.choose(language)
        observed_anchors = _anchors(owner_message["observed"], self._phrases)
        unknown_anchors = _anchors(owner_message["unknown"], self._phrases)
        has_next_step = owner_message["nextStep"] is not None
        if self._model_enabled and not choice.honest_line:
            composed = self._from_model(owner_message, choice.language, channel, conversation_id, turn_id, relationship_id)
            if composed is not None:
                result = self._linter.lint(
                    VoiceInput(composed, channel, observed_anchors, unknown_anchors, known_topics, closes, has_next_step)
                )
                if result.ok:
                    return ComposedMessage(composed, choice.language, "model")
        # The template is English, so a requested language that is not English gets the one honest line (GO-R011).
        honest = choice.honest_line or self._languages.english_only(language).honest_line
        text = self._template(owner_message, honest, channel)
        result = self._linter.lint(
            VoiceInput(text, channel, observed_anchors, unknown_anchors, known_topics, closes, has_next_step)
        )
        return ComposedMessage(text, FALLBACK, HONEST_FALLBACK, tuple(result.rules))

    def _from_model(
        self,
        message: Mapping[str, Any],
        language: str,
        channel: str,
        conversation_id: UUID,
        turn_id: UUID,
        relationship_id: str,
    ) -> str | None:
        assert self._service is not None
        try:
            answer = self._service.generate(
                purpose="COMPOSE",
                conversation_id=conversation_id,
                turn_id=turn_id,
                relationship_id=relationship_id,
                payload={"ownerMessage": dict(message), "language": language, "channel": channel},
            )
        except ConversationServiceUnavailableError:
            return None
        text = answer.get("text")
        return text.strip() if isinstance(text, str) else None

    def _template(self, message: Mapping[str, Any], honest_line: str | None, channel: str) -> str:
        cap = CHANNEL_CAPS.get(channel, min(CHANNEL_CAPS.values()))
        observed = [_item_text(item, self._phrases) for item in message["observed"]]
        # An unknown with a worded phrase is a plain sentence of its own; the others are listed after "I do not know yet".
        stated = [_item_text(item, self._phrases) for item in message["unknown"] if item["code"] in self._phrases]
        unknown = [_item_text(item, self._phrases) for item in message["unknown"] if item["code"] not in self._phrases]
        ask, step = message["ask"], message["nextStep"]
        closing = _item_text(ask, self._phrases) if ask else (_item_text(step, self._phrases) if step else "")
        while True:
            parts = [honest_line] if honest_line else []
            if observed:
                parts.append("Here is what I can see: " + "; ".join(observed) + ".")
            parts.extend(stated)
            if unknown:
                parts.append("I do not know yet: " + "; ".join(unknown) + ".")
            if closing:
                parts.append(closing if closing.endswith(("?", ".")) else closing + ".")
            text = "\n\n".join(parts)
            if len(text) <= cap or not (observed or unknown):
                return text
            # Shed the lowest-priority statement first: observed facts go before unknowns, last first.
            (observed if observed and (len(observed) > 1 or not unknown) else unknown).pop()

    def customer_draft(self, proposal: Mapping[str, Any]) -> ApprovalItem:
        """A MESSAGE_REPLY or MESSAGE_OUTBOUND draft reaches the owner exactly as written, checked with the same linter."""
        kind = proposal.get("kind")
        text = proposal.get("draftText")
        if kind not in CUSTOMER_DRAFT_KINDS or not isinstance(text, str):
            raise ValueError("not a customer draft")
        expressed = self._expression.work_product(kind, text)
        return ApprovalItem(expressed.kind, expressed.text, expressed.lint_rules)

    def work_product(self, kind: object, text: object) -> ExpressedWorkProduct:
        """Content, screenplay and advertisement copy keep their professional meaning: the one expression stage returns them as written."""
        return self._expression.work_product(kind, text)

    def compose_proposal(self, proposal: Mapping[str, Any]) -> ComposedMessage:
        """The one refusal of the boundary: a customer draft is never composed or rewritten here (GO-R024)."""
        if proposal.get("kind") in CUSTOMER_DRAFT_KINDS:
            raise CustomerDraftNotComposedError(str(proposal["kind"]))
        raise ValueError("only an owner message is composed")
