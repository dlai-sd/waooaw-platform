"""ADR-059 C.4: the Professional Runtime accepts the Business Platform's TRIAL_ADVISORY mandate unchanged."""

# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md C.4, implementation step 7
# Constitutional basis: C-023, C-049, C-059, C-063
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from pydantic import ValidationError

from routers.conversation_execution import BPServiceContext, _mandate_digest, _mandate_is_valid
from routers.conversation_models import StartExecutionRequestV1

# The Business Platform has no customer revision to report in a Trial, and this runtime requires every revision to be
# at least 1, so the profile carries its own platform-defined revision (OperationalMandateResolver.TrialAdvisoryProfileRevision).
PROFILE_REVISION = 1
KEY = uuid.UUID("22222222-2222-2222-2222-222222222222")
TENANT = "6a0f1d92-0b0d-4a3b-9a62-0c8bf7d0b001"
RELATIONSHIP = "6a0f1d92-0b0d-4a3b-9a62-0c8bf7d0b002"
ACTOR = "6a0f1d92-0b0d-4a3b-9a62-0c8bf7d0b003"
EVIDENCE = "6a0f1d92-0b0d-4a3b-9a62-0c8bf7d0b004"


def _trial_advisory_body(**mandate_overrides: Any) -> dict[str, Any]:
    """The mandate as `OperationalMandateResolver.ResolveTrialAdvisoryAsync` emits it for CUSTOMER_PROFILING."""
    mandate: dict[str, Any] = {
        "schemaVersion": "1.0",
        "mandateId": str(uuid.uuid4()),
        "mandateDigest": "sha256:" + "0" * 64,
        "tenantId": TENANT,
        "relationshipId": RELATIONSHIP,
        "agentInstanceId": str(uuid.uuid4()),
        "actorId": ACTOR,
        "actorRole": "EMPLOYER",
        "relationshipLifecycle": "TRIAL_ACTIVE",
        "engagementMode": "TRIAL",
        "professionalType": "DIGITAL_MARKETING_LOCAL_SERVICE",
        "releaseSequence": 1,
        "professionalVersion": "1.0.0",
        "specificationRevision": "3.1",
        "specificationDigest": "sha256:" + "22" * 32,
        "admissionRevision": 1,
        "admissionContentDigest": "sha256:" + "33" * 32,
        "artifactDigest": "sha256:" + "44" * 32,
        "baseSpecVersion": "1.0",
        "constitutionalDnaVersion": "2.0",
        "pacVersion": "1.0.0",
        "adapterProtocolVersion": "1.0.0",
        "customerContractDigest": "sha256:" + "88" * 32,
        "skillId": "CUSTOMER_PROFILING",
        "skillVersion": "1.0.0",
        "inputSchemaDigest": "sha256:" + "55" * 32,
        "outputSchemaDigest": "sha256:" + "66" * 32,
        "promptVersion": "1.0.0",
        "promptDigest": "sha256:" + "77" * 32,
        "contextRevision": PROFILE_REVISION,
        "configurationRevision": PROFILE_REVISION,
        "goalRevision": PROFILE_REVISION,
        "decisionSpaceRevision": PROFILE_REVISION,
        "budgetAllowanceRef": f"profile:TRIAL_ADVISORY:{RELATIONSHIP}:no-spend",
        "reviewPolicyRevision": 1,
        "approvalRefs": [f"trial-binding:{uuid.uuid4()}"],
        "stopped": False,
        "stopEvidenceRef": None,
        "operationalPurpose": "Tell me about my business",
        "permittedActions": ["PRESENT_PROFILE_PROPOSAL"],
        "exclusions": ["UNDECLARED_ACTION"],
        "deadline": (datetime.now(timezone.utc) + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "idempotencyIdentity": str(KEY),
        "constitutionalDecisionRef": f"ce-decision:{EVIDENCE}",
        "constitutionalEvidenceRef": f"ce-evidence:{EVIDENCE}",
        "billingReservationRef": None,
        "billingAttributionRef": None,
    }
    mandate.update(mandate_overrides)
    return {
        "schemaVersion": "1.0",
        "messageId": str(uuid.uuid4()),
        "decisionSpaceVersion": mandate["decisionSpaceRevision"],
        "locale": "en-IN",
        "operationalMandate": mandate,
        "content": {"schemaVersion": "1.0", "contentType": "TEXT", "text": "Tell me about my business", "language": "en"},
    }


def _signed(body: dict[str, Any]) -> StartExecutionRequestV1:
    body["operationalMandate"]["mandateDigest"] = _mandate_digest(StartExecutionRequestV1.model_validate(body))
    return StartExecutionRequestV1.model_validate(body)


def _context() -> BPServiceContext:
    return BPServiceContext(
        contract_id="contract-a",
        tenant_id=TENANT,
        relationship_id=RELATIONSHIP,
        delegated_actor_id=ACTOR,
        participant_role="EMPLOYER",
    )


def test_trial_advisory_mandate_is_accepted_and_reaches_the_deterministic_trial_path() -> None:
    request = _signed(_trial_advisory_body())
    mandate = request.operational_mandate

    assert _mandate_is_valid(request, _context(), KEY)
    assert (mandate.engagement_mode, mandate.relationship_lifecycle) == ("TRIAL", "TRIAL_ACTIVE")
    # No conversation operation, so the runtime takes its deterministic Trial induction path (no model, no paid call).
    assert mandate.conversation_operation is None
    assert mandate.permitted_actions == ("PRESENT_PROFILE_PROPOSAL",)


@pytest.mark.parametrize(
    "field",
    ["contextRevision", "configurationRevision", "goalRevision", "decisionSpaceRevision", "reviewPolicyRevision"],
)
def test_runtime_validation_rejects_zero_revision_counters(field: str) -> None:
    """Finding for ADR-059 step 7: zero counters are refused, so the profile carries a platform profile revision."""
    with pytest.raises(ValidationError):
        StartExecutionRequestV1.model_validate(_trial_advisory_body(**{field: 0}))


def test_runtime_validation_requires_at_least_one_approval_reference_and_a_contract_digest() -> None:
    with pytest.raises(ValidationError):
        StartExecutionRequestV1.model_validate(_trial_advisory_body(approvalRefs=[]))
    with pytest.raises(ValidationError):
        StartExecutionRequestV1.model_validate(_trial_advisory_body(customerContractDigest=""))


def test_a_tampered_trial_advisory_mandate_is_refused() -> None:
    request = _signed(_trial_advisory_body())
    tampered = request.model_copy(
        update={"operational_mandate": request.operational_mandate.model_copy(update={"permitted_actions": ("PUBLISH_POST",)})}
    )

    assert not _mandate_is_valid(tampered, _context(), KEY)
