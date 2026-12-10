"""The CONVERSATION_SERVICE kind through the governed chain: estimate first, then one generate call, idempotent per turn and purpose."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (Operation kind, GO-R019, GO-R025)
# Implements: adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md decision 3
# Constitutional basis: C-051, C-062, C-063, C-078
from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from conversation_layer.router import ConversationServiceUnavailableError
from credit.ladder import DENY, NEEDS_OWNER_YES


class ConversationGenerationPort(Protocol):  # pragma: no cover
    """AI Runtime's generation route with this workload's identity; AIR runs resolve, reserve, generate and settle."""

    def generate(self, body: dict[str, Any]) -> dict[str, Any]: ...


class ConversationEstimatePort(Protocol):  # pragma: no cover
    def estimate(self, items: list[dict[str, Any]]) -> dict[str, Any]: ...


def conversation_service_key(conversation_id: UUID, turn_id: UUID, purpose: str) -> UUID:
    """The same key AI Runtime derives, so a replay returns the original answer and never a second model call."""
    return uuid5(NAMESPACE_URL, f"waooaw:conversation-service:{conversation_id}:{turn_id}:{purpose}")


class GovernedConversationService:
    def __init__(
        self,
        generation: ConversationGenerationPort,
        estimate: ConversationEstimatePort,
        components: Mapping[str, str],
        *,
        enabled: bool,
    ) -> None:
        self._generation = generation
        self._estimate = estimate
        self._components = dict(components)
        self._enabled = enabled

    def generate(
        self, *, purpose: str, conversation_id: UUID, turn_id: UUID, relationship_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        # While the kind is off (no confirmed scrub step) neither routing nor composing calls a model (GO-R020).
        if not self._enabled:
            raise ConversationServiceUnavailableError("conversation_service_disabled")
        component = self._components.get(purpose)
        if component is None:
            raise ConversationServiceUnavailableError("purpose_unknown")
        try:
            answer = self._estimate.estimate([{"componentId": component, "units": 1}])
        except Exception as error:
            raise ConversationServiceUnavailableError("credit_service_unavailable") from error
        if answer.get("decision") in (DENY, NEEDS_OWNER_YES):
            raise ConversationServiceUnavailableError("allowance_reached")
        body = {
            "schemaVersion": "1.0",
            "relationshipRef": relationship_id,
            "conversationId": str(conversation_id),
            "executionId": str(turn_id),
            "conversationService": {"purpose": purpose, "turnId": str(turn_id)},
            "input": {"text": json.dumps(payload, ensure_ascii=False, sort_keys=True), "language": "en-IN"},
            "idempotencyKey": str(conversation_service_key(conversation_id, turn_id, purpose)),
        }
        try:
            result = self._generation.generate(body)
        except Exception as error:
            raise ConversationServiceUnavailableError("outcome_unknown") from error
        if result.get("state") != "COMPLETED" or not isinstance(result.get("text"), str):
            raise ConversationServiceUnavailableError(str(result.get("reason", "model_unavailable")))
        try:
            parsed = json.loads(result["text"])
        except ValueError:
            # A COMPOSE answer is the message text itself; a ROUTE answer must be a decision object.
            parsed = {"text": result["text"]} if purpose == "COMPOSE" else None
        if not isinstance(parsed, dict):
            raise ConversationServiceUnavailableError("answer_invalid")
        return parsed
