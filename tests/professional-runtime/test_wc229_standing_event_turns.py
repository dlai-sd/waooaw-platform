# Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md (runtime side, WC-229)
# Constitutional basis: C-001, C-023, C-041, C-059

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import standing_event_turns as module
from routers.conversation_models import OperationalMandateV1

RELATIONSHIP = uuid.uuid4()
DISPATCH = uuid.uuid4()
DIGEST = "sha256:" + "a" * 64
NOW = datetime.now(timezone.utc)


def mandate(**change: Any) -> dict[str, Any]:
    fields: dict[str, Any] = {
        "schemaVersion": "1.0",
        "mandateId": str(uuid.uuid4()),
        "mandateDigest": DIGEST,
        "tenantId": "tenant-a",
        "relationshipId": str(RELATIONSHIP),
        "agentInstanceId": str(uuid.uuid4()),
        "actorId": str(uuid.uuid4()),
        "actorRole": "EMPLOYER",
        "relationshipLifecycle": "ACTIVE",
        "engagementMode": "LIVE",
        "professionalType": "SOME_TYPE",
        "releaseSequence": 1,
        "professionalVersion": "1.0.0",
        "specificationRevision": "1",
        "specificationDigest": DIGEST,
        "admissionRevision": 1,
        "admissionContentDigest": DIGEST,
        "artifactDigest": DIGEST,
        "baseSpecVersion": "1.0",
        "constitutionalDnaVersion": "1.0",
        "pacVersion": "1.0.0",
        "adapterProtocolVersion": "1.0.0",
        "customerContractDigest": DIGEST,
        "skillId": "SOME_SKILL",
        "skillVersion": "1.0.0",
        "inputSchemaDigest": DIGEST,
        "outputSchemaDigest": DIGEST,
        "promptVersion": "1.0.0",
        "promptDigest": DIGEST,
        "contextRevision": 1,
        "configurationRevision": 1,
        "goalRevision": 1,
        "decisionSpaceRevision": 1,
        "budgetAllowanceRef": "allowance",
        "reviewPolicyRevision": 1,
        "approvalRefs": [f"standing-authority:{RELATIONSHIP}:2"],
        "stopped": False,
        "operationalPurpose": module.PURPOSE,
        "permittedActions": ["PRESENT_STRATEGY_PROPOSAL", "RESEARCH_PUBLIC_SOURCE"],
        "exclusions": [],
        "deadline": (NOW + timedelta(minutes=5)).replace(microsecond=0).isoformat(),
        "idempotencyIdentity": str(DISPATCH),
        "constitutionalDecisionRef": "ce-decision:x",
        "constitutionalEvidenceRef": "ce-evidence:x",
    }
    fields.update(change)
    draft = OperationalMandateV1.model_validate(fields)
    fields["mandateDigest"] = module.mandate_digest(draft)
    return fields


def payload(**change: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "schemaVersion": "1.0",
        "dispatchId": str(DISPATCH),
        "mandate": mandate(),
        "reservation": {
            "id": str(uuid.uuid4()),
            "paise": 360,
            "expiresAt": (NOW + timedelta(minutes=5)).isoformat(),
            "executionRef": str(DISPATCH),
        },
        "triggerIdentity": DIGEST,
        "records": [{"kind": "OBSERVATION_RESULT", "ref": "obs-0001"}],
        "lineageId": "L-aaaa",
        "stage": 0,
        "authorityRevision": 2,
    }
    body.update(change)
    return body


def code(**change: Any) -> str | None:
    return module.validation_code(module.StandingEventTurnRequest.model_validate(payload(**change)), RELATIONSHIP, NOW)


def test_a_well_formed_dispatch_is_accepted() -> None:
    assert code() is None


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"mandate": lambda: mandate(operationalPurpose="CONVERSATION_MESSAGE")}, "STANDING_PURPOSE_INVALID"),
        ({"mandate": lambda: mandate(engagementMode="TRIAL")}, "STANDING_MANDATE_INVALID"),
        ({"mandate": lambda: mandate(stopped=True)}, "STANDING_MANDATE_INVALID"),
        ({"mandate": lambda: {**mandate(), "mandateDigest": DIGEST}}, "STANDING_MANDATE_INVALID"),
        ({"mandate": lambda: mandate(idempotencyIdentity=str(uuid.uuid4()))}, "STANDING_IDENTITY_MISMATCH"),
        ({"mandate": lambda: mandate(deadline=(NOW - timedelta(minutes=1)).isoformat())}, "STANDING_MANDATE_EXPIRED"),
        ({"mandate": lambda: mandate(approvalRefs=["contract-acceptance:x"])}, "STANDING_AUTHORITY_NOT_CITED"),
        ({"mandate": lambda: mandate(permittedActions=["PRESENT_X", "PUBLISH_POST"])}, "STANDING_ACTION_NOT_ALLOWED"),
        ({"records": [{"kind": "OWNER_MESSAGE", "ref": "msg-0001"}]}, "TRIGGER_KIND_INVALID"),
        ({"authorityRevision": 3}, "STANDING_AUTHORITY_NOT_CITED"),
    ],
)
def test_anything_business_platform_did_not_sign_or_beyond_reading_and_proposing_is_refused(
    change: dict[str, Any], expected: str
) -> None:
    resolved = {key: value() if callable(value) else value for key, value in change.items()}
    assert code(**resolved) == expected


# covers R07-02: no-action is concluded only when nothing was produced
def test_conclusion_is_no_action_only_when_nothing_was_produced() -> None:
    empty = SimpleNamespace(result=SimpleNamespace(proposals=[], escalations=[], owner_lines=[]), turn_records=[])
    assert module.conclusion_of(empty) == "NO_ACTION_REQUIRED"
    proposed = SimpleNamespace(result=SimpleNamespace(proposals=[{"id": "p"}], escalations=[], owner_lines=[]), turn_records=[])
    assert module.conclusion_of(proposed) == "COMPLETED"


class Loop:
    def __init__(self, outcome: Any, cancel: Any = None) -> None:
        self.outcome, self.calls, self.cancel = outcome, [], cancel

    def enabled(self) -> bool:
        return True

    def run(self, body: Any, reservation: Any, execution_id: Any, now: Any, trigger: Any = None) -> Any:
        self.calls.append((body, reservation, execution_id, trigger))
        if self.cancel is not None:
            self.cancel()
        return self.outcome


def client(monkeypatch: pytest.MonkeyPatch, loop: Any) -> tuple[TestClient, FastAPI]:
    async def authorize(
        request: Any,
        route: str,
        operation: str,
        relationship_id: Any,
        body: Any = None,
        *args: Any,
        request_digest: str | None = None,
        **kwargs: Any,
    ) -> Any:
        return SimpleNamespace()

    monkeypatch.setattr(module, "authorize_service_request", authorize)
    app = FastAPI()
    app.state.trial_planner_hook = SimpleNamespace(employed_loop=loop)
    app.include_router(module.router)
    return TestClient(app), app


def send(test: TestClient, body: dict[str, Any]) -> Any:
    return test.post(
        f"/api/v1/internal/relationships/{RELATIONSHIP}/standing-event-turns",
        content=json.dumps(body, separators=(",", ":")).encode(),
        headers={"Content-Type": "application/json"},
    )


SPEND = {"units": 1, "estimatedPaise": 360, "modelCalls": 1, "turnRef": "turn-0001"}


def test_the_route_runs_the_existing_loop_with_the_first_record_as_the_wake_and_reports_the_spend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outcome = SimpleNamespace(
        result=SimpleNamespace(proposals=[{"id": "p"}], escalations=[], owner_lines=[]), turn_records=[], reasoning_spend=SPEND
    )
    loop = Loop(outcome)
    test, _ = client(monkeypatch, loop)
    request = payload()
    first = send(test, request)
    assert first.status_code == 200, first.text
    assert first.json()["conclusion"] == "COMPLETED" and first.json()["reasoningSpend"] == SPEND
    body, reservation, execution_id, trigger = loop.calls[0]
    assert execution_id == DISPATCH and trigger == ("OBSERVATION_RESULT", "obs-0001") and body.content.text == ""
    assert str(reservation.reservation_id) == request["reservation"]["id"]
    replay = send(test, request)
    assert replay.json() == first.json() and len(loop.calls) == 1


def test_a_changed_body_for_a_known_dispatch_conflicts_and_a_refused_dispatch_runs_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loop = Loop(
        SimpleNamespace(
            result=SimpleNamespace(proposals=[], escalations=[], owner_lines=[]), turn_records=[], reasoning_spend=None
        )
    )
    test, _ = client(monkeypatch, loop)
    assert send(test, payload()).json()["conclusion"] == "NO_ACTION_REQUIRED"
    assert send(test, payload(stage=1)).status_code == 409
    other = payload(dispatchId=str(uuid.uuid4()), mandate=mandate(operationalPurpose="CONVERSATION_MESSAGE"))
    assert send(test, other).status_code == 400 and len(loop.calls) == 1


def test_a_cancelled_dispatch_is_not_reported_as_done_but_its_spend_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    outcome = SimpleNamespace(
        result=SimpleNamespace(proposals=[{"id": "p"}], escalations=[], owner_lines=[]), turn_records=[], reasoning_spend=SPEND
    )
    loop = Loop(outcome)
    test, app = client(monkeypatch, loop)
    loop.cancel = lambda: app.state.standing_turn_ledger.cancel(DISPATCH)
    app.state.standing_turn_ledger = module.StandingTurnLedger()
    result = send(test, payload()).json()
    assert (result["conclusion"], result["code"], result["reasoningSpend"]) == ("FAILED", "STANDING_AUTHORITY_REVOKED", SPEND)
    cancel = test.delete(f"/api/v1/internal/relationships/{RELATIONSHIP}/standing-event-turns/{uuid.uuid4()}")
    assert cancel.status_code == 202


def test_without_a_loop_the_turn_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    test, _ = client(monkeypatch, None)
    assert send(test, payload()).json()["code"] == "PROFESSIONAL_LOOP_OFF"


def test_the_shared_fixture_the_business_platform_sends_is_accepted_by_the_runtime_model_and_digest() -> None:
    from pathlib import Path

    raw = json.loads((Path(__file__).resolve().parents[1] / "fixtures/wc229/standing-event-turn-request.json").read_text())
    request = module.StandingEventTurnRequest.model_validate(raw)
    assert request.mandate.mandate_digest == module.mandate_digest(request.mandate)
    later = datetime(2098, 1, 1, tzinfo=timezone.utc)
    assert module.validation_code(request, uuid.UUID(raw["mandate"]["relationshipId"]), later) is None


# covers M05-A04-02, M05-A04-04, P04-A01-02: a revoked standing turn registers no further proposal
def test_the_fence_stops_proposal_registration_for_a_revoked_turn_and_never_touches_other_turns() -> None:
    import asyncio

    from intelligence import standing_fence
    from proposal_applier import ProposalApplier

    class Gateway:
        calls = 0

        async def propose_artifact(self, *args: Any, **kwargs: Any) -> Any:
            Gateway.calls += 1
            return SimpleNamespace(json=lambda: {"artifactId": "a1", "digest": "0" * 64})

    proposal = {"kind": "FINDING", "summary": "A finding", "content": {"a": 1}}
    applier = ProposalApplier(Gateway())  # type: ignore[arg-type]
    plain = asyncio.run(applier.apply(uuid.uuid4(), uuid.uuid4(), "obs-0001:cap", [proposal]))
    assert plain[0].artifact_id == "a1"
    standing_fence.set_fence(lambda: True)
    try:
        fenced = asyncio.run(applier.apply(uuid.uuid4(), uuid.uuid4(), "obs-0001:cap", [proposal]))
    finally:
        standing_fence.set_fence(None)
    assert (fenced[0].artifact_id, fenced[0].refusal) == (None, "STANDING_AUTHORITY_REVOKED")
    assert Gateway.calls == 1


# covers M05-A04-03: a cancel (stop) arriving mid-turn fences the turn's effects
def test_a_cancel_that_arrives_while_the_loop_runs_fences_its_effects(monkeypatch: pytest.MonkeyPatch) -> None:
    from intelligence import standing_fence

    seen: dict[str, bool] = {}
    box: dict[str, Any] = {}

    class Running(Loop):
        def run(self, *args: Any, **kwargs: Any) -> Any:
            box["app"].state.standing_turn_ledger.cancel(DISPATCH)
            seen["fenced"] = standing_fence.revoked()
            return self.outcome

    outcome = SimpleNamespace(
        result=SimpleNamespace(proposals=[], escalations=[], owner_lines=[]), turn_records=[], reasoning_spend=None
    )
    test, app = client(monkeypatch, Running(outcome))
    app.state.standing_turn_ledger = module.StandingTurnLedger()
    box["app"] = app
    send(test, payload())
    assert seen["fenced"] is True and standing_fence.revoked() is False


def _gateway(handler: Any) -> Any:
    import httpx
    from cryptography.hazmat.primitives.asymmetric import ed25519

    from real_work_gateway import BusinessPlatformRealWorkGateway

    return BusinessPlatformRealWorkGateway(
        "https://bp.test",
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        "spiffe://waooaw.test/workload/professional-runtime",
        "key-1",
        "urn:waooaw:service:business-platform",
        ed25519.Ed25519PrivateKey.generate(),
    )


# covers M05-A01-03: an autonomous turn declares its outcome durably by naming its dispatch on each artifact
def test_an_autonomous_turn_names_its_dispatch_on_each_artifact_and_other_turns_do_not() -> None:
    import asyncio

    import httpx

    from intelligence import standing_fence

    seen: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return httpx.Response(201, json={"artifactId": "a1", "digest": "0" * 64})

    gateway = _gateway(handler)
    proposal = {"artifactType": "FINDING", "content": {"a": 1}, "plainLanguageSummary": "A finding"}
    asyncio.run(gateway.propose_artifact(uuid.uuid4(), uuid.uuid4(), proposal))
    standing_fence.set_fence(lambda: False, str(DISPATCH))
    try:
        asyncio.run(gateway.propose_artifact(uuid.uuid4(), uuid.uuid4(), proposal))
    finally:
        standing_fence.set_fence(None)
    assert "originDispatchId" not in seen[0] and seen[1]["originDispatchId"] == str(DISPATCH)


@pytest.mark.parametrize("code", ["STANDING_AUTHORITY_REVOKED", "STANDING_DISPATCH_NOT_IN_FLIGHT"])
def test_a_business_platform_refusal_is_the_authority_even_when_no_cancel_arrived(code: str) -> None:
    import asyncio

    import httpx

    from proposal_applier import ProposalApplier

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"code": code})

    applier = ProposalApplier(_gateway(handler))
    applied = asyncio.run(
        applier.apply(
            uuid.uuid4(), uuid.uuid4(), "obs-0001:cap", [{"kind": "FINDING", "summary": "A finding", "content": {"a": 1}}]
        )
    )
    assert (applied[0].artifact_id, applied[0].refusal) == (None, code)
