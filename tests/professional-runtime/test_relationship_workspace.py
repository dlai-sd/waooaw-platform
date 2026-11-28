# Implements: professional-runtime.openapi.yaml 1.2.0 relationship workspace operations
# constitutional_basis: C-001, C-002, C-023, C-026, C-059, C-063

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from relationship_workspace import (
    ExecutionControlRequest,
    ExecutionProjection,
    ExecutionWorkItem,
    RelationshipExecutionStore,
    RelationshipTrialStartRequest,
)
from workload_identity import DelegatedContext, ServiceAuthError


TENANT = "tenant-a"
RELATIONSHIP_ID = uuid.uuid4()


def _context(**overrides) -> DelegatedContext:
    context = DelegatedContext(
        schema_version="1.0",
        key_id="key-1",
        issuer_uri="spiffe://waooaw.ci/workload/business-platform",
        target_audience="urn:waooaw:service:professional-runtime",
        method="POST",
        route="/api/v1/internal/relationships/{relationshipId}/workspace-controls",
        operation="submitRelationshipExecutionControl",
        contract_major=1,
        actor_subject="actor-a",
        actor_source="BP_SESSION",
        effective_role="EMPLOYER",
        tenant_id=TENANT,
        relationship_id=str(RELATIONSHIP_ID),
        purpose="PAUSE_WORK",
        subject_reference="work-a",
        request_digest="a" * 64,
        command_id="command-a",
        idempotency_key="idempotency-a",
        expected_versions={"execution": "7"},
        issued_at=1,
        not_before=1,
        expires_at=2,
        envelope_id="envelope-a",
        correlation_id=str(uuid.uuid4()),
    )
    return replace(context, **overrides)


def _request(expected_version: str = "7") -> ExecutionControlRequest:
    return ExecutionControlRequest.model_validate(
        {
            "schemaVersion": "1.0",
            "expectedProjectionVersion": expected_version,
            "payload": {
                "controlKind": "PAUSE_WORK",
                "workItemId": str(uuid.uuid4()),
                "reason": "Customer requested a governed pause",
            },
        }
    )


def test_projection_is_explicitly_unavailable_until_owner_state_exists() -> None:
    projection = RelationshipExecutionStore().projection(TENANT, RELATIONSHIP_ID)

    assert projection.state == "UNAVAILABLE"
    assert projection.projection_version == "unavailable-1"
    assert projection.items == []


def test_work_revisions_preserve_instance_binding_and_tenant_isolation() -> None:
    store = RelationshipExecutionStore()
    work_item_id = uuid.uuid4()
    item = ExecutionWorkItem(
        workItemId=work_item_id,
        agentInstanceId=uuid.uuid4(),
        skillId="MARKET_RESEARCH_AND_MATURITY",
        skillVersion="1.0.0",
        invocationId=uuid.uuid4(),
        revision=1,
        state="RUNNING",
        effect="Reviewing approved public sources.",
        updatedAt=datetime.now(timezone.utc),
    )

    store.record_work(TENANT, RELATIONSHIP_ID, item)
    store.record_work(
        TENANT, RELATIONSHIP_ID, item.model_copy(update={"revision": 2, "state": "SUCCEEDED", "result_ref": "result-2"})
    )

    projection = store.projection(TENANT, RELATIONSHIP_ID)
    assert projection.items[0].revision == 2
    assert projection.items[0].result_ref == "result-2"
    assert RelationshipExecutionStore().projection("tenant-b", RELATIONSHIP_ID).items == []
    with pytest.raises(ServiceAuthError, match="EXECUTION_WORK_REVISION_CONFLICT"):
        store.record_work(TENANT, RELATIONSHIP_ID, item)
    with pytest.raises(ServiceAuthError, match="EXECUTION_WORK_REVISION_CONFLICT"):
        store.record_work(
            TENANT,
            RELATIONSHIP_ID,
            item.model_copy(update={"revision": 3, "agent_instance_id": uuid.uuid4()}),
        )


def test_current_projection_accepts_pending_control_and_exact_replay() -> None:
    store = RelationshipExecutionStore()
    store.set_projection(
        TENANT,
        ExecutionProjection(
            schemaVersion="1.0",
            relationshipId=RELATIONSHIP_ID,
            projectionVersion="7",
            state="CURRENT",
            producedAt=datetime.now(timezone.utc),
        ),
    )

    first = store.submit(_context(), _request(), "idempotency-a", "digest-a")
    replay = store.submit(_context(), _request(), "idempotency-a", "digest-a")

    assert first.status == "PENDING"
    assert replay.control_id == first.control_id
    assert replay.replayed is True


def test_stale_version_conflicts_and_unavailable_projection_blocks() -> None:
    store = RelationshipExecutionStore()
    store.set_projection(
        TENANT,
        ExecutionProjection(
            schemaVersion="1.0",
            relationshipId=RELATIONSHIP_ID,
            projectionVersion="8",
            state="CURRENT",
            producedAt=datetime.now(timezone.utc),
        ),
    )

    conflict = store.submit(_context(), _request("7"), "idempotency-a", "digest-a")
    blocked = RelationshipExecutionStore().submit(_context(), _request("7"), "idempotency-b", "digest-b")

    assert conflict.status == "CONFLICT"
    assert blocked.status == "BLOCKED"


def test_idempotency_mismatch_and_cross_tenant_read_fail_closed() -> None:
    store = RelationshipExecutionStore()
    receipt = store.submit(_context(), _request(), "idempotency-a", "digest-a")

    with pytest.raises(ServiceAuthError) as failure:
        store.submit(_context(), _request(), "idempotency-a", "digest-b")

    assert failure.value.code == "EXECUTION_IDEMPOTENCY_CONFLICT"
    assert store.outcome(_context(tenant_id="tenant-b"), receipt.control_id) is None


def _trial_request(days: int = 14) -> RelationshipTrialStartRequest:
    starts_at = datetime.now(timezone.utc)
    return RelationshipTrialStartRequest.model_validate(
        {
            "schemaVersion": "1.0",
            "agentInstanceId": str(uuid.uuid4()),
            "professionalAdmissionId": str(uuid.uuid4()),
            "professionalType": "DMA",
            "professionalVersion": "1.0.0",
            "trialId": str(uuid.uuid4()),
            "startsAt": starts_at.isoformat(),
            "expiresAt": (starts_at + timedelta(days=days)).isoformat(),
            "inferenceTier": "LOCAL",
            "paidProviderFallback": False,
            "credentialUseAllowed": False,
            "externalActionsAllowed": False,
        }
    )


def test_trial_start_is_relationship_bound_and_exactly_fourteen_days() -> None:
    store = RelationshipExecutionStore()
    trial = _trial_request()

    first = store.start_trial(_context(), RELATIONSHIP_ID, trial)
    replay = store.start_trial(_context(), RELATIONSHIP_ID, trial)

    assert first.workflow_state == "TRIAL_DEMONSTRATING"
    assert replay.replayed is True
    assert store.projection(TENANT, RELATIONSHIP_ID).state == "CURRENT"


def test_trial_start_rejects_invalid_duration_and_conflicting_binding() -> None:
    store = RelationshipExecutionStore()
    with pytest.raises(ServiceAuthError, match="TRIAL_DURATION_INVALID"):
        store.start_trial(_context(), RELATIONSHIP_ID, _trial_request(days=13))

    store.start_trial(_context(), RELATIONSHIP_ID, _trial_request())
    with pytest.raises(ServiceAuthError, match="TRIAL_BINDING_CONFLICT"):
        store.start_trial(_context(), RELATIONSHIP_ID, _trial_request())


def test_trial_replay_rejects_changed_agent_instance() -> None:
    store = RelationshipExecutionStore()
    trial = _trial_request()
    store.start_trial(_context(), RELATIONSHIP_ID, trial)

    changed_instance = trial.model_copy(update={"agent_instance_id": uuid.uuid4()})
    with pytest.raises(ServiceAuthError, match="TRIAL_BINDING_CONFLICT"):
        store.start_trial(_context(), RELATIONSHIP_ID, changed_instance)


def test_trial_start_verifies_the_digest_of_the_exact_bytes_the_business_platform_signed(monkeypatch) -> None:
    """The model re-dumps +00:00 as Z, so a digest of the model never equals the signed digest of the sent bytes."""
    import hashlib

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    import relationship_workspace as module

    starts_at = datetime(2026, 11, 28, 15, 49, 49, 729931, tzinfo=timezone.utc)
    sent = (
        '{"agentInstanceId":"%s","credentialUseAllowed":false,"expiresAt":"%s","externalActionsAllowed":false,'
        '"inferenceTier":"LOCAL","paidProviderFallback":false,"professionalAdmissionId":"%s","professionalType":"DMA",'
        '"professionalVersion":"1.0.0","schemaVersion":"1.0","startsAt":"%s","trialId":"%s"}'
    ) % (
        uuid.uuid4(),
        (starts_at + timedelta(days=14)).isoformat().replace("+", "\\u002B"),
        uuid.uuid4(),
        starts_at.isoformat().replace("+", "\\u002B"),
        uuid.uuid4(),
    )
    seen: dict[str, str] = {}

    async def authorize(request, route, operation, relationship_id, body=None, *args, request_digest=None, **kwargs):
        seen["digest"] = request_digest
        seen["model_digest"] = module._canonical_digest(body)
        return _context()

    monkeypatch.setattr(module, "authorize_service_request", authorize)
    app = FastAPI()
    app.state.relationship_execution_store = RelationshipExecutionStore()
    app.include_router(module.router)

    response = TestClient(app).post(
        f"/api/v1/internal/relationships/{RELATIONSHIP_ID}/evaluation-trial",
        content=sent.encode(),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 200, response.text
    assert seen["digest"] == hashlib.sha256(sent.encode()).hexdigest()
    assert seen["digest"] != seen["model_digest"]
