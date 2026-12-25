# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §5.4, §6, §7, §9
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 PR D: the dispatch of the employed loop. The loop runs only with the envelope's reasoning reservation AND the Founder switch; anything
else (switch off, no reservation, unpublished layer, a failure) leaves the delivered journey planner exactly as it was."""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_conversation_execution import _body
from wc225_support import (
    EXECUTION_REF,
    NOW,
    RELATIONSHIP,
    RESERVATION_ID,
    TENANT,
    FakeMint,
    synthetic_declaration,
    v2,
)

from intelligence.employed_model_port import LoopOff, ReasoningReservation
from intelligence.employed_runtime import EmployedLoopRuntime, EmployedOutcome, layer_aware_mint, owner_language
from intelligence.loop import reservation_of
from intelligence.semantic_classifier import GUARD_SCHEMA
from owner_notifications import BusinessPlatformCallError
from routers import conversation_execution as router
from routers.conversation_execution import BPServiceContext, ConstitutionalDecision
from routers.conversation_models import ReasoningReservationV1, StartExecutionRequestV1
from runtime_switches import RuntimeSwitches, switch_is_on
from trial_planner import InMemoryTrajectoryStore, RunResult
from trial_planner_runtime import TenantScope
from trial_ports import PlannerContext
from trial_replay import (
    InMemoryChase,
    InMemoryFacts,
    InMemoryObservationPort,
    InMemoryTimeline,
    StaticContexts,
)

KEY = uuid.uuid4()
RESERVATION = {"id": RESERVATION_ID, "paise": 500, "expiresAt": "2099-01-01T00:00:00Z"}
CONTEXT = BPServiceContext("contract-a", "tenant-a", "relationship-a", "participant-a", "CUSTOMER")
OWNER_LINE = "This is the next useful step."


def parsed(**changes: Any) -> StartExecutionRequestV1:
    return StartExecutionRequestV1.model_validate({**_body(), **changes})


def legacy_digest(model: StartExecutionRequestV1) -> str:
    dumped = model.model_dump(by_alias=True, mode="json")
    return hashlib.sha256(json.dumps(dumped, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


# The envelope field and the serializer.


def test_a_request_without_the_reservation_keeps_exactly_its_canonical_form_and_digest() -> None:
    body = _body()
    model = StartExecutionRequestV1.model_validate(body)

    dumped = model.model_dump(by_alias=True, mode="json")

    assert "reasoningReservation" not in dumped and "reasoning_reservation" not in dumped
    assert model.reasoning_reservation is None
    assert set(dumped) == set(body) | {"activeGoalContextId", "inductionContext"}
    model_python = model.model_dump(mode="json")
    assert "reasoning_reservation" not in model_python and "reasoningReservation" not in model_python


def test_a_request_with_the_reservation_serialises_it_and_the_digest_changes() -> None:
    plain = parsed()
    with_reservation = parsed(reasoningReservation={**RESERVATION, "executionRef": EXECUTION_REF})

    dumped = with_reservation.model_dump(by_alias=True, mode="json")

    assert dumped["reasoningReservation"] == {
        "id": RESERVATION_ID,
        "paise": 500,
        "expiresAt": "2099-01-01T00:00:00Z",
        "executionRef": EXECUTION_REF,
    }
    assert legacy_digest(plain) != legacy_digest(with_reservation)


def test_an_absent_execution_ref_is_omitted_from_the_reservation_form() -> None:
    dumped = parsed(reasoningReservation=RESERVATION).model_dump(by_alias=True, mode="json")

    assert set(dumped["reasoningReservation"]) == {"id", "paise", "expiresAt"}


@pytest.mark.parametrize(
    "bad",
    [
        {**RESERVATION, "paise": 0},
        {**RESERVATION, "extra": 1},
        {"id": RESERVATION_ID, "paise": 5},
        {**RESERVATION, "expiresAt": "2099-01-01T00:00:00"},
    ],
    ids=["zero-paise", "unknown-key", "missing-expiry", "naive-expiry"],
)
def test_a_malformed_reservation_is_refused_by_the_envelope_model(bad: dict[str, Any]) -> None:
    with pytest.raises(Exception, match=r"reasoningReservation|reasoning_reservation"):
        parsed(reasoningReservation=bad)


def test_the_loop_reads_the_reservation_from_the_validated_request_and_from_nothing_else() -> None:
    reservation = reservation_of(parsed(reasoningReservation={**RESERVATION, "executionRef": EXECUTION_REF}))

    assert reservation == ReasoningReservation(
        uuid.UUID(RESERVATION_ID), 500, datetime(2099, 1, 1, tzinfo=timezone.utc), uuid.UUID(EXECUTION_REF)
    )
    assert (
        reservation_of(parsed()) is None and reservation_of({}) is None and reservation_of({"reasoningReservation": "x"}) is None
    )
    assert (
        reservation_of(ReasoningReservationV1.model_validate(RESERVATION)) is None
    )  # the envelope, not the member, is what is read


def test_the_switch_is_mapped_and_is_off_without_any_value() -> None:
    assert switch_is_on(None, "dma_professional_loop_enabled", {}) is False
    assert switch_is_on(None, "dma_professional_loop_enabled", {"DMA_PROFESSIONAL_LOOP_ENABLED": "true"}) is True
    assert switch_is_on(None, "dma_professional_loop_enabled", {"DMA_PROFESSIONAL_LOOP_ENABLED": "TRUE"}) is False
    switches = RuntimeSwitches()
    switches._values = {"dma_professional_loop_enabled": "false"}
    assert switch_is_on(switches, "dma_professional_loop_enabled", {"DMA_PROFESSIONAL_LOOP_ENABLED": "true"}) is False


# The mint contract.


def test_a_layer_unknown_mint_refusal_is_loop_off_and_any_other_refusal_stays_a_plain_failure() -> None:
    def refuse(code: str) -> Any:
        def call(relationship_id: str, body: dict[str, Any]) -> Any:
            raise BusinessPlatformCallError(code)

        return call

    with pytest.raises(LoopOff):
        layer_aware_mint(refuse("TRIAL_PASS_LAYER_UNKNOWN"))(RELATIONSHIP, {})
    with pytest.raises(BusinessPlatformCallError):
        layer_aware_mint(refuse("TRIAL_PASS_RESERVATION_INVALID"))(RELATIONSHIP, {})
    assert layer_aware_mint(lambda relationship_id, body: {"status": "MINTED"})(RELATIONSHIP, {}) == {"status": "MINTED"}


def test_the_conversation_language_maps_to_the_loop_language() -> None:
    assert [owner_language(raw) for raw in ("en", "hi", "mr-IN", "fr", None)] == ["en-IN", "hi-IN", "mr-IN", "en-IN", "en-IN"]


# The runtime over the real planner, with every network boundary faked.


class Store(InMemoryTrajectoryStore):
    def for_relationship(self, relationship_id: str) -> None:
        self.bound = relationship_id


class Client:
    def state(self, op: str, relationship_id: str, **fields: Any) -> dict[str, Any]:
        return {"held": False}


class Generation:
    """What `TrialPassGeneration.generate(context, body)` is: the AIR adapter, answered here from the proposals and the guard label."""

    def __init__(self, proposals: list[Any]) -> None:
        self.proposals, self.bodies = list(proposals), []

    def generate(self, context: Any, body: dict[str, Any]) -> dict[str, Any]:
        text = body["input"]["text"]
        self.bodies.append(text)
        if json.loads(text).get("schema") == GUARD_SCHEMA:
            return {"text": json.dumps({"label": "NONE"}), "costPaise": 5}
        return {"text": json.dumps(self.proposals.pop(0) if self.proposals else v2("WAIT")), "costPaise": 10}


class Policy:
    def __init__(self) -> None:
        self.bodies: list[dict[str, Any]] = []

    def check(self, context: Any, body: dict[str, Any]) -> dict[str, Any]:
        self.bodies.append(body)
        check = {"id": "claims.domain", "result": "pass", "rule": None, "suggestion": None, "code": None}
        return {"verdict": "ALLOW", "ruleSetVersion": "1", "artifactDigest": "ab" * 32, "checks": [check], "requiredChanges": []}


def mandate(**changes: Any) -> SimpleNamespace:
    base = {
        "tenant_id": str(TENANT),
        "relationship_id": RELATIONSHIP,
        "agent_instance_id": "agent-1",
        "skill_id": "ALPHA_SKILL",
        "skill_version": "1.0.0",
        "stopped": False,
        "relationship_lifecycle": "ACTIVE",
        "engagement_mode": "LIVE",
        "constitutional_decision_ref": "ce-1",
        "constitutional_evidence_ref": "ev-1",
        "actor_id": "participant-a",
        "actor_role": "OWNER",
        "mandate_id": "mandate-1",
        "mandate_digest": "sha256:" + "a" * 64,
        "professional_version": "1.0.0",
    }
    return SimpleNamespace(**{**base, **changes})


def runtime_body(text: str = "Please help me with this week.") -> SimpleNamespace:
    return SimpleNamespace(operational_mandate=mandate(), content=SimpleNamespace(text=text, language="en"))


def runtime(
    *,
    enabled: bool = True,
    proposals: list[Any] | None = None,
    mint: Any = None,
    policy_port: Any | None = None,
) -> tuple[EmployedLoopRuntime, Generation, FakeMint, Policy]:
    facts = InMemoryFacts({"public_observation_notice": True})
    generation, fake_mint, policy = (
        Generation(proposals if proposals is not None else [v2("WAIT")]),
        FakeMint(),
        policy_port or Policy(),
    )
    built = EmployedLoopRuntime(
        declaration=synthetic_declaration("ALPHA"),
        scope=TenantScope(),
        client=Client(),
        facts=facts,
        timeline=InMemoryTimeline(),
        store=Store(),
        chase=InMemoryChase(),
        observation=InMemoryObservationPort({}, facts),
        contexts=StaticContexts(PlannerContext()),
        mint=mint or fake_mint,
        generation=generation,
        policy_port=policy,
        estimator=lambda _text: 50,
        enabled=lambda: enabled,
        environment="demo",
    )
    return built, generation, fake_mint, policy


def reservation() -> ReasoningReservation:
    return ReasoningReservation(
        uuid.UUID(RESERVATION_ID), 500, datetime(2099, 1, 1, tzinfo=timezone.utc), uuid.UUID(EXECUTION_REF)
    )


def test_the_runtime_is_loop_off_when_its_switch_is_off() -> None:
    built, generation, mint, _ = runtime(enabled=False)

    with pytest.raises(LoopOff):
        built.run(runtime_body(), reservation(), uuid.uuid4(), NOW)
    assert mint.bodies == [] and generation.bodies == []


def test_an_unpublished_layer_is_loop_off_and_nothing_is_said() -> None:
    def unpublished(relationship_id: str, body: dict[str, Any]) -> Any:
        raise BusinessPlatformCallError("TRIAL_PASS_LAYER_UNKNOWN")

    built, generation, _, _ = runtime(mint=unpublished)

    with pytest.raises(LoopOff):
        built.run(runtime_body(), reservation(), uuid.uuid4(), NOW)
    assert generation.bodies == []


def test_a_turn_with_no_owner_words_is_loop_off(monkeypatch: pytest.MonkeyPatch) -> None:
    from intelligence import employed_runtime

    async def silent(*_args: Any, **_kwargs: Any) -> RunResult:
        return RunResult("run")

    monkeypatch.setattr(employed_runtime, "run_employed_turn", silent)
    built, _generation, _mint, _policy = runtime(proposals=[v2("WAIT")])

    with pytest.raises(LoopOff, match="NO_OWNER_WORDS"):
        built.run(runtime_body(), reservation(), uuid.uuid4(), NOW)


def test_the_loop_turn_runs_the_planner_inside_the_reservation_over_the_employed_mint_contract() -> None:
    proposal = v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="prepare it", text="We offer check-ups. Open 10 to 7.")
    built, _generation, mint, policy = runtime(proposals=[proposal])

    outcome = built.run(runtime_body(), reservation(), uuid.uuid4(), NOW)

    assert isinstance(outcome, EmployedOutcome) and isinstance(outcome.result, RunResult)
    # WC-227 D-020: the owner reads the words the model wrote for them, not its one-sentence rationale.
    assert outcome.lines == ("We offer check-ups. Open 10 to 7.",) and OWNER_LINE not in outcome.lines
    first = mint.bodies[0]
    assert first["engagementKind"] == "EMPLOYED" and first["executionRef"] == EXECUTION_REF and "purpose" not in first
    assert first["parentMandateId"] == "mandate-1" and first["reservationId"] == RESERVATION_ID
    assert first["layer"] == "professional_reasoner@1"
    assert any(body["layer"] == "professional_guard@1" for body in mint.bodies), "the guard classifier shares the pass chain"
    assert policy.bodies and all(body["kind"] == "MESSAGE_REPLY" for body in policy.bodies)
    assert 0 < outcome.spent_paise <= 500 and outcome.settled_paise == outcome.spent_paise
    assert outcome.turn_records and all(r["reservation"]["settledPaise"] == outcome.spent_paise for r in outcome.turn_records)
    assert all(
        r["reservation"]["id"] == RESERVATION_ID and r["binding"]["bindingCompleteness"] == "ADMISSION_ONLY"
        for r in outcome.turn_records
    )


def test_a_loop_turn_without_a_policy_route_fails_closed_and_says_so_in_one_plain_line() -> None:
    proposal = v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="prepare it", text="We offer check-ups.")
    built, _, _, _ = runtime(proposals=[proposal, proposal])
    built._policy_port = None

    outcome = built.run(runtime_body(), reservation(), uuid.uuid4(), NOW)

    assert OWNER_LINE not in outcome.lines and len(outcome.lines) == 1
    assert outcome.result.escalations and outcome.result.escalations[0]["to"] == "OWNER"


# The dispatch.


def dispatch_rig(
    body: StartExecutionRequestV1, loop: Any | None, *, monkeypatch: pytest.MonkeyPatch
) -> tuple[Any, Any, Any, Any]:
    gateway = SimpleNamespace(propose=AsyncMock(side_effect=ValueError("the delivered planner ran")))
    handle = MagicMock()
    handle.signal = AsyncMock()
    temporal = MagicMock()
    temporal.get_workflow_handle = MagicMock(return_value=handle)
    execution_id, conversation_id = uuid.uuid4(), uuid.uuid4()
    state = {
        "state": "ACCEPTED",
        "messageId": str(body.message_id),
        "decisionSpaceVersion": body.decision_space_version,
        "requestHash": "h",
    }
    monkeypatch.setattr(router, "_query_state", AsyncMock(return_value=state))
    monkeypatch.setattr(router, "_state_is_authorized", lambda *args: True)
    monkeypatch.setattr(router, "_mandate_is_valid", lambda *args: True)
    hook = SimpleNamespace(employed_loop=loop) if loop is not None else None
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(employment_air_gateway=gateway, trial_planner_hook=hook)))
    constitutional = SimpleNamespace(authorize_execution=AsyncMock(return_value=ConstitutionalDecision.ALLOW))

    async def run() -> None:
        await router._dispatch_employment_proposal(
            request, temporal, execution_id, body, CONTEXT, KEY, uuid.uuid4(), constitutional, conversation_id, "h"
        )

    return run, gateway, handle, execution_id


class Loop:
    def __init__(self, *, enabled: bool = True, answer: Any = None) -> None:
        self._enabled, self.answer, self.calls = enabled, answer, []

    def enabled(self) -> bool:
        return self._enabled

    def run(self, body: Any, reservation: Any, execution_id: Any, now: Any) -> Any:
        self.calls.append((body, reservation, execution_id))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def said(lines: list[str]) -> EmployedOutcome:
    return EmployedOutcome(tuple(lines), RunResult("run"), 10, 10)


def signals(handle: Any) -> list[Any]:
    return [call.args[1] for call in handle.signal.await_args_list if len(call.args) > 1]


def test_with_the_switch_off_the_delivered_journey_planner_runs_and_the_loop_is_never_asked_to_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loop = Loop(enabled=False, answer=said(["unused"]))
    run, gateway, _handle, _ = dispatch_rig(
        parsed(reasoningReservation={**RESERVATION, "executionRef": EXECUTION_REF}), loop, monkeypatch=monkeypatch
    )

    asyncio.run(run())

    assert loop.calls == [] and gateway.propose.await_count == 1


def test_without_a_reservation_the_loop_is_off_for_the_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    loop = Loop(answer=said(["unused"]))
    run, gateway, _handle, _ = dispatch_rig(parsed(), loop, monkeypatch=monkeypatch)

    asyncio.run(run())

    assert loop.calls == [] and gateway.propose.await_count == 1


def test_without_a_built_loop_the_delivered_planner_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    run, gateway, _, _ = dispatch_rig(parsed(reasoningReservation=RESERVATION), None, monkeypatch=monkeypatch)

    asyncio.run(run())

    assert gateway.propose.await_count == 1


@pytest.mark.parametrize(
    "failure",
    [LoopOff("TRIAL_PASS_LAYER_UNKNOWN"), RuntimeError("anything else before a word was said")],
    ids=["loop-off", "failure"],
)
def test_a_loop_off_or_a_failure_falls_back_to_the_delivered_planner_with_no_event_from_the_loop(
    monkeypatch: pytest.MonkeyPatch, failure: Exception
) -> None:
    loop = Loop(answer=failure)
    run, gateway, handle, _ = dispatch_rig(parsed(reasoningReservation=RESERVATION), loop, monkeypatch=monkeypatch)

    asyncio.run(run())

    assert len(loop.calls) == 1 and gateway.propose.await_count == 1
    assert not any(getattr(signal, "dispatch_result_key", "").startswith("professional-loop") for signal in signals(handle))


def test_with_the_loop_on_the_owner_hears_the_loop_and_the_delivered_planner_does_not_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loop = Loop(answer=said(["First line.", "Second line."]))
    body = parsed(reasoningReservation={**RESERVATION, "executionRef": EXECUTION_REF})
    run, gateway, handle, execution_id = dispatch_rig(body, loop, monkeypatch=monkeypatch)

    asyncio.run(run())

    assert gateway.propose.await_count == 0 and len(loop.calls) == 1
    assert loop.calls[0][1].execution_ref == uuid.UUID(EXECUTION_REF)
    sent = signals(handle)
    assert [s.event_type for s in sent] == ["response.delta", "execution.completed"]
    assert sent[0].data["appendText"] == "First line.\n\nSecond line."
    assert sent[1].dispatch_result_key == f"professional-loop-completion:{execution_id}"


def test_a_trial_relationship_never_runs_the_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    body = _body()
    body["operationalMandate"]["engagementMode"] = "TRIAL"
    body["reasoningReservation"] = RESERVATION
    loop = Loop(answer=said(["unused"]))
    model = StartExecutionRequestV1.model_validate(body)
    run, _gateway, _, _ = dispatch_rig(model, loop, monkeypatch=monkeypatch)

    asyncio.run(run())

    assert loop.calls == []
