"""Trial induction reply: the agent's deterministic induction turn, reached through its admitted adapter."""

# Implements: work-contracts/WC-176-customer-journeys-registration-trial-hire-and-pages.md WC176-R009
# Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.2 (WC220-R061)
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R029, WC220-R030)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R002, WC223-R003
# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R010
# Constitutional basis: C-001, C-023, C-035, C-059, C-063, C-071, C-079, C-101

from __future__ import annotations

import hashlib
import hmac
import json
import re
import uuid
from datetime import timezone
from pathlib import Path
from typing import Any

import httpx

from goal_state import goal_state_is_valid
from piece_states import piece_states_are_valid

INDUCTION_OPERATION = "INDUCTION_TURN"
ADAPTER_SCHEMA_VERSION = "1.0.0"
MAXIMUM_REPLY_CHARACTERS = 1200
MAXIMUM_SENTENCE_CHARACTERS = 400
MAXIMUM_CUSTOMER_TEXT_CHARACTERS = 2000
MAXIMUM_DECLARATION_CHARACTERS = 65536
MAXIMUM_FALLBACK_BLOCKS = 8
MAXIMUM_FALLBACK_TEXT_CHARACTERS = 2000
MAXIMUM_OUTPUTS = 6
FALLBACK_BLOCK_TYPES = frozenset({"TEXT", "LIST"})
# The output kinds added after the puzzle (pack 9 section 6.7), each with the states it may declare and the one flag it can never raise.
ADDITIVE_KIND_STATES = {
    "GOALS": frozenset({"DRAFT"}),
    "PROFILE": frozenset({"DRAFT", "WAITING_ON_YOU"}),
    "PLAN": frozenset({"DRAFT"}),
    "PREVIEW": frozenset({"PREVIEW"}),
}
SUMMARY_STATES = frozenset({"READY", "PARTIAL", "INCOMPLETE"})
TRIAL_NOTICE = (
    "This is your Trial. Here I only ask questions and give advice: I do not use paid services, "
    "post anywhere, or act on any of your accounts."
)
# WC236-R010: on any engagement, whatever the goal's readiness, the professional introduces itself, says what it will do first and begins to
# understand the business. Advice-only: it names no agent and promises no action (the skill's own question follows it).
HIRE_WELCOME = (
    "Welcome. I am the professional you hired. Until we agree a goal together, I only ask questions and give advice: "
    "I do not use paid services, post anywhere, or act on any of your accounts."
)
INDUCTION_AGENDA = (
    "Here is how we will begin: I learn about your business, tell you what I notice and what matters most, "
    "and only then do we talk about next steps."
)
INDUCTION_COMPLETE = "I have what I need for now. Your next step is to review the profile in your workspace."
# Said only when nothing is confirmed and the agent has no question of its own; two wordings so consecutive turns never repeat a sentence.
NOTHING_CONFIRMED_QUESTIONS = (
    "I do not have anything confirmed about your business yet. What does your business do?",
    "Nothing is confirmed on my side yet. Could you tell me, in a sentence, what your business does?",
)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class TrialInductionError(RuntimeError):
    """Stable, privacy-safe reason the Trial reply could not be produced."""

    def __init__(self, code: str, adapter_code: str | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.adapter_code = adapter_code


def canonical_digest(value: dict[str, Any]) -> str:
    encoded = json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return f"sha256:{hashlib.sha256(encoded).hexdigest()}"


def workload_uri_from_credentials(credentials: Path) -> str | None:
    try:
        manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
        uri = manifest["workloads"]["professional-runtime"]["identity_uri"]
    except (OSError, KeyError, TypeError, ValueError):
        return None
    return uri if isinstance(uri, str) and uri.startswith("spiffe://") else None


def _sentence(value: Any) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > MAXIMUM_SENTENCE_CHARACTERS or _CONTROL.search(value):
        raise TrialInductionError("TRIAL_REPLY_INVALID")
    return value.strip()


_COMPONENT_KIND = re.compile(r"^[A-Z][A-Z_]{0,39}$")
_FORBIDDEN_NAMES = frozenset({"action", "actions", "button", "buttons", "script", "onclick", "html"})


def _carries_forbidden_name(value: Any) -> bool:
    if isinstance(value, dict):
        return any(str(key).lower() in _FORBIDDEN_NAMES or _carries_forbidden_name(child) for key, child in value.items())
    if isinstance(value, list):
        return any(_carries_forbidden_name(child) for child in value)
    return False


def _bounded_text(value: Any, maximum: int) -> bool:
    return isinstance(value, str) and 0 < len(value) <= maximum and "\x00" not in value


def _additive_kind_is_valid(declaration: dict[str, Any]) -> bool:
    """GOALS, PROFILE, PLAN and PREVIEW (pack 9 section 6.7): a data object, a state the kind may have, no goal or plan locked in a trial
    (R029) and no preview that claims to be published or to use a package unit (R030). The closed shapes stay with the agent and the web."""
    kind = declaration["componentKind"]
    allowed = ADDITIVE_KIND_STATES.get(kind)
    if allowed is None:
        return True
    data = declaration.get("data")
    if declaration.get("state") not in allowed or not isinstance(data, dict):
        return False
    if kind == "GOALS":
        goals = data.get("goals", [])
        return isinstance(goals, list) and not any(isinstance(goal, dict) and goal.get("locked") is not False for goal in goals)
    if kind == "PLAN":
        return data.get("locked") is False
    if kind == "PREVIEW":
        return data.get("published") is False and data.get("consumesUnit") is False
    return True


def _declaration_is_valid(declaration: Any) -> bool:
    """The boundary shape of an OutputDeclaration (pack 2 section 6.2); the closed component schema stays with the agent and the web."""
    if not isinstance(declaration, dict) or len(json.dumps(declaration, ensure_ascii=False)) > MAXIMUM_DECLARATION_CHARACTERS:
        return False
    version = declaration.get("kindVersion")
    fallback = declaration.get("fallback")
    if (
        not _bounded_text(declaration.get("outputId"), 128)
        or not _bounded_text(declaration.get("componentId"), 128)
        or not isinstance(declaration.get("componentKind"), str)
        or _COMPONENT_KIND.fullmatch(declaration["componentKind"]) is None
        or type(version) is not int
        or version < 1
        or _carries_forbidden_name(declaration)
        or not isinstance(fallback, list)
        or not 1 <= len(fallback) <= MAXIMUM_FALLBACK_BLOCKS
        or not _additive_kind_is_valid(declaration)
    ):
        return False
    for block in fallback:
        if (
            not isinstance(block, dict)
            or block.get("type") not in FALLBACK_BLOCK_TYPES
            or not isinstance(block.get("data"), dict)
        ):
            return False
        if block["type"] == "TEXT" and not _bounded_text(block["data"].get("text"), MAXIMUM_FALLBACK_TEXT_CHARACTERS):
            return False
    return True


def declared_outputs(turn: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """The agent's optional `outputs` list as event payloads (declaration plus its fallback blocks), and how many were refused.

    A declaration that fails the boundary shape is refused and never forwarded; the plain reply still goes out, so a malformed
    declaration can never leave the customer without an answer.
    """
    declared = turn.get("outputs")
    if declared is None:
        return [], 0
    if not isinstance(declared, list):
        return [], 1
    accepted: list[dict[str, Any]] = []
    refused = 0
    for declaration in declared:
        if len(accepted) < MAXIMUM_OUTPUTS and _declaration_is_valid(declaration):
            accepted.append({"declaration": declaration, "fallback": declaration["fallback"]})
        else:
            refused += 1
    return accepted, refused


def declared_piece_states(turn: dict[str, Any]) -> dict[str, Any] | None:
    """The agent's full map of piece states after this turn, or None when it sent none or sent a malformed or oversized one.

    A refused map is never trimmed: the Business Platform then keeps the previous states and the agent reads the next message against them.
    """
    states = turn.get("pieceStates")
    return states if states is not None and piece_states_are_valid(states) else None


def declared_goal_state(turn: dict[str, Any]) -> dict[str, Any] | None:
    """The agent's goal state after this turn, or None when it sent none or sent a malformed or oversized one.

    A refused state is never trimmed: the Business Platform then keeps the previous state and the next goal turn reads against it.
    """
    state = turn.get("goalState")
    return state if state is not None and goal_state_is_valid(state) else None


def declared_offer_connection(turn: dict[str, Any]) -> str | None:
    """`"google"` when the agent offers the connection card this turn, else None; any other value is dropped, never forwarded."""
    return "google" if turn.get("offerConnection") == "google" else None


def understanding_counts(turn: dict[str, Any]) -> dict[str, int] | None:
    """Counts only of the agent's optional `understanding` result: never a quote, a value or a piece text."""
    understanding = turn.get("understanding")
    if not isinstance(understanding, dict):
        return None
    return {
        name: len(understanding[name]) if isinstance(understanding.get(name), list) else 0
        for name in ("facts", "unrouted", "refused")
    }


def _has_confirmed_pieces(turn: dict[str, Any]) -> bool:
    """True only when the agent itself reports something confirmed: a requirement it confirmed or a piece in the CONFIRMED state."""
    refs = turn.get("confirmedRequirementRefs")
    if isinstance(refs, list) and refs:
        return True
    states = turn.get("pieceStates")
    return isinstance(states, dict) and any(
        isinstance(state, dict) and state.get("state") == "CONFIRMED" for state in states.values()
    )


HIRE_ADVISORY_BUDGET_PREFIX = "profile:HIRE_ADVISORY:"


def profiling_engagement(mandate: Any) -> str | None:
    """WC236-R001: which engagement runs the profiling journey, decided by the signed mandate's envelope and never by the trial state alone.
    "TRIAL": an active Trial. "HIRE": a live, active, not stopped relationship whose mandate is the hire's advice-only profile (no conversation
    operation, no verified goal needed) and whose budget reference names that profile. Anything else is not this journey."""
    if getattr(mandate, "conversation_operation", None) is not None or getattr(mandate, "stopped", False):
        return None
    if mandate.engagement_mode == "TRIAL" and mandate.relationship_lifecycle == "TRIAL_ACTIVE":
        return "TRIAL"
    if (
        mandate.engagement_mode == "LIVE"
        and mandate.relationship_lifecycle == "ACTIVE"
        and str(getattr(mandate, "budget_allowance_ref", "")).startswith(HIRE_ADVISORY_BUDGET_PREFIX)
    ):
        return "HIRE"
    return None


def render_reply(
    turn: dict[str, Any],
    *,
    include_notice: bool = True,
    note: str | None = None,
    turn_number: int = 0,
    engagement: str = "TRIAL",
) -> str:
    """Bounded words for the customer; refuses any turn that claims a side effect. The Trial notice is stated once.

    A note is a sentence the platform wrote for a message that was not an answer; it replaces the agent's opening and the same
    question follows it. Readiness is never claimed unless the agent reports a confirmed piece; with no question and nothing
    confirmed the reply is one plain question, worded by the turn number so consecutive replies differ.
    """
    if turn.get("kind") != INDUCTION_OPERATION or turn.get("sideEffects") != [] or turn.get("summaryState") not in SUMMARY_STATES:
        raise TrialInductionError("TRIAL_REPLY_INVALID")
    welcome = HIRE_WELCOME if engagement == "HIRE" else TRIAL_NOTICE
    parts = [welcome, INDUCTION_AGENDA] if include_notice and note is None else []
    if note is not None:
        parts.append(_sentence(note))
    elif turn.get("opening") is not None:
        parts.append(_sentence(turn["opening"]))
    question = turn.get("nextQuestion")
    if question is None:
        ready = turn.get("summaryState") == "READY" and _has_confirmed_pieces(turn)
        parts.append(INDUCTION_COMPLETE if ready else NOTHING_CONFIRMED_QUESTIONS[turn_number % len(NOTHING_CONFIRMED_QUESTIONS)])
    elif isinstance(question, dict):
        parts.append(_sentence(question.get("text")))
    else:
        raise TrialInductionError("TRIAL_REPLY_INVALID")
    reply = "\n\n".join(parts)
    if len(reply) > MAXIMUM_REPLY_CHARACTERS:
        raise TrialInductionError("TRIAL_REPLY_INVALID")
    return reply


class AdapterTrialInductionClient:
    """Calls the admitted agent adapter over the private Agent Runtime Adapter transport, in Trial mode only."""

    def __init__(self, base_url: str, bearer: str, workload_uri: str, client: httpx.AsyncClient) -> None:
        self._base_url = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {bearer}", "X-WAOOAW-Workload-URI": workload_uri}
        self._client = client

    async def close(self) -> None:
        await self._client.aclose()

    async def induction_turn(
        self,
        *,
        mandate: Any,
        execution_id: uuid.UUID,
        idempotency_key: uuid.UUID,
        correlation_id: uuid.UUID,
        customer_text: str | None = None,
        answered_turns: int = 0,
        pointed_piece_id: str | None = None,
        piece_states: dict[str, Any] | None = None,
        active_tab: str | None = None,
        goal_state: dict[str, Any] | None = None,
        packages: list[dict[str, Any]] | None = None,
        profile_signals: list[dict[str, Any]] | None = None,
        observed_inputs: list[dict[str, Any]] | None = None,
        preview_edit: dict[str, Any] | None = None,
        induction_approved: bool | None = None,
        as_of: str | None = None,
        registered_business: dict[str, str] | None = None,
        planner_context: dict[str, Any] | None = None,
        reader_result: dict[str, Any] | None = None,
        language: str | None = None,
        preferred_piece_id: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "operation": INDUCTION_OPERATION,
            "engagementMode": "TRIAL",
            "answeredTurns": answered_turns,
        }
        # WC220-R061: only when the AI Native trial is on; the reader places facts against the piece states, not the turn count.
        if pointed_piece_id is not None:
            payload["pointedPieceId"] = pointed_piece_id
        if piece_states is not None:
            payload["pieceStates"] = piece_states
        # WC220 story 4: the goal tabs. The agent reads the words as goals and returns GOALS, PROFILE, PLAN and PREVIEW outputs of that tab.
        for name, value in (
            ("tab", active_tab),
            ("goalState", goal_state),
            ("packages", packages),
            ("profileSignals", profile_signals),
            ("observedInputs", observed_inputs),
            ("previewEdit", preview_edit),
            ("approved", induction_approved),
            ("asOf", as_of),
            ("registeredBusiness", registered_business),
            ("planner", planner_context),
            # WC223-R002, R003: the reading is the agent's UnderstandingResult, which carries the concerns the model raised and the piece a bare
            # reply answered beside the facts; it is forwarded whole and the agent checks it.
            ("readerResult", reader_result),
            # WC223-R005: the owner's language, so the agent speaks Hindi and Marathi to a Hindi or Marathi owner; the agent falls back to English.
            ("language", language),
            # WC223-R002: the piece the model would ask about next; the agent follows it only when that piece is still askable.
            ("preferredPieceId", preferred_piece_id),
        ):
            if value is not None:
                payload[name] = value
        if customer_text:
            payload["customerText"] = customer_text[:MAXIMUM_CUSTOMER_TEXT_CHARACTERS]
        deadline = mandate.deadline if mandate.deadline.tzinfo else mandate.deadline.replace(tzinfo=timezone.utc)
        envelope = {
            "schemaVersion": ADAPTER_SCHEMA_VERSION,
            "tenantRef": mandate.tenant_id,
            "relationshipId": mandate.relationship_id,
            "agentInstanceId": mandate.agent_instance_id,
            "professionalTypeId": mandate.professional_type,
            "professionalVersion": mandate.professional_version,
            "skillId": mandate.skill_id,
            "skillVersion": mandate.skill_version,
            "admissionContentDigest": mandate.admission_content_digest,
            "artifactDigest": mandate.artifact_digest,
            "customerContractDigest": mandate.customer_contract_digest,
            "decisionSpaceVersion": str(mandate.decision_space_revision),
            "configurationRevision": str(mandate.configuration_revision),
            "goalRevision": str(mandate.goal_revision),
            "invocationId": str(execution_id),
            "idempotencyKey": str(idempotency_key),
            "payloadDigest": canonical_digest(payload),
            "ceDecisionRef": mandate.constitutional_decision_ref,
            "evidenceContextRef": mandate.constitutional_evidence_ref,
            "deadline": deadline.isoformat(),
            "correlationId": str(correlation_id),
            "mode": "TRIAL",
        }
        try:
            started = await self._client.post(
                f"{self._base_url}/internal/v1/invocations",
                json={"envelope": envelope, "payload": payload},
                headers=self._headers,
            )
            if started.status_code != 202 or started.json().get("state") != "SUCCEEDED":
                refusal = started.json().get("code") if started.status_code != 202 else None
                raise TrialInductionError(
                    "ADAPTER_REFUSED",
                    refusal if isinstance(refusal, str) and re.fullmatch(r"[A-Z_]{1,64}", refusal) else None,
                )
            fetched = await self._client.request(
                "GET",
                f"{self._base_url}/internal/v1/invocations/{execution_id}/result",
                json={"envelope": envelope},
                headers=self._headers,
            )
            if fetched.status_code != 200:
                raise TrialInductionError("ADAPTER_RESULT_UNAVAILABLE")
            result = fetched.json()
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise TrialInductionError("ADAPTER_UNAVAILABLE") from error
        if not isinstance(result, dict):
            raise TrialInductionError("ADAPTER_RESULT_INVALID")
        output = result.get("output")
        if (
            result.get("state") != "SUCCEEDED"
            or result.get("invocationId") != str(execution_id)
            or not isinstance(output, dict)
            or not isinstance(result.get("outputPayloadDigest"), str)
            or not hmac.compare_digest(result["outputPayloadDigest"], canonical_digest(output))
        ):
            raise TrialInductionError("ADAPTER_RESULT_INVALID")
        return output
