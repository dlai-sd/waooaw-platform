# Implements: work-contracts/WC-179-login-defects.md WC179-R017, WC179-R018
# constitutional_basis: C-023, C-026, C-059, C-063
"""The Business Platform's real signed Trial request body through the Professional Runtime's real verifier.

tests/contract/golden/wc179-trial-start-request.json is the exact text the Business Platform's .NET serializer writes
(`+00:00` offsets) and the digest it signs. The C# test
TrialRequestContractTests pins the same file on the sending side, so either side drifting fails its own gate.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.x509.oid import NameOID
from fastapi import FastAPI
from fastapi.testclient import TestClient

import relationship_workspace as module
from relationship_workspace import RelationshipExecutionStore, WorkloadAuth
from workload_identity import (
    PEER_CERTIFICATE_STATE_KEY,
    DelegatedContext,
    DelegatedContextVerifier,
    ReplayStore,
    RouteGrant,
    sign_delegated_context,
)

GOLDEN = json.loads(
    (Path(__file__).resolve().parents[1] / "contract" / "golden" / "wc179-trial-start-request.json").read_text(encoding="utf-8")
)
TRUST_DOMAIN = "waooaw.ci"
CALLER = f"spiffe://{TRUST_DOMAIN}/workload/business-platform"
AUDIENCE = "urn:waooaw:service:professional-runtime"


def _peer_certificate_der() -> bytes:
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "business-platform")])
    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(hours=1))
        .not_valid_after(now + timedelta(hours=1))
        .add_extension(x509.SubjectAlternativeName([x509.UniformResourceIdentifier(CALLER)]), critical=False)
        .sign(key, hashes.SHA256())
    )
    return certificate.public_bytes(serialization.Encoding.DER)


class _PeerCertificate:
    """Stands in for the TLS layer, which hands the peer certificate to the application in the ASGI scope."""

    def __init__(self, app, der: bytes) -> None:
        self._app = app
        self._der = der

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http":
            scope.setdefault("state", {})[PEER_CERTIFICATE_STATE_KEY] = self._der
        await self._app(scope, receive, send)


def _runtime(private_key: Ed25519PrivateKey) -> TestClient:
    grant = RouteGrant(CALLER, AUDIENCE, GOLDEN["method"], GOLDEN["route"], GOLDEN["operation"], GOLDEN["contract_major"])
    verifier = DelegatedContextVerifier(frozenset({grant}), {(CALLER, "key-1"): private_key.public_key()}, ReplayStore())
    app = FastAPI()
    app.state.relationship_execution_store = RelationshipExecutionStore()
    app.state.relationship_workload_auth = WorkloadAuth(verifier, TRUST_DOMAIN, AUDIENCE)
    app.include_router(module.router)
    return TestClient(_PeerCertificate(app, _peer_certificate_der()))


def _envelope(private_key: Ed25519PrivateKey, digest: str) -> str:
    inputs = GOLDEN["inputs"]
    issued_at = int(time.time())
    context = DelegatedContext(
        schema_version="1.0",
        key_id="key-1",
        issuer_uri=CALLER,
        target_audience=AUDIENCE,
        method=GOLDEN["method"],
        route=GOLDEN["route"],
        operation=GOLDEN["operation"],
        contract_major=GOLDEN["contract_major"],
        actor_subject=inputs["relationshipId"],
        actor_source="BP_SESSION",
        effective_role="EVALUATOR",
        tenant_id=inputs["tenantId"],
        relationship_id=inputs["relationshipId"],
        purpose="startRelationshipTrial",
        subject_reference=inputs["relationshipId"],
        request_digest=digest,
        command_id=inputs["correlationId"],
        idempotency_key=None,
        expected_versions={},
        issued_at=issued_at,
        not_before=issued_at,
        expires_at=issued_at + 60,
        envelope_id="envelope-wc179",
        correlation_id=inputs["correlationId"],
    )
    return sign_delegated_context(context, private_key)


def _post(client: TestClient, body: str, token: str):
    inputs = GOLDEN["inputs"]
    return client.post(
        GOLDEN["route"].replace("{relationshipId}", inputs["relationshipId"]),
        content=body.encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "X-Correlation-ID": inputs["correlationId"],
        },
    )


def test_the_signing_rule_is_the_digest_of_the_exact_bytes() -> None:
    assert hashlib.sha256(GOLDEN["body"].encode("utf-8")).hexdigest() == GOLDEN["request_digest"]
    # The Business Platform writes `+00:00` offsets; a re-serialised pydantic model writes `Z`, so the digests differ.
    assert "+00:00" in GOLDEN["body"]
    assert 'Z"' not in GOLDEN["body"]


def test_the_business_platform_trial_request_verifies_and_starts_the_trial() -> None:
    private_key = Ed25519PrivateKey.generate()

    response = _post(_runtime(private_key), GOLDEN["body"], _envelope(private_key, GOLDEN["request_digest"]))

    assert response.status_code == 200, response.text
    started = response.json()
    assert started["trialId"] == GOLDEN["inputs"]["trialId"]
    assert started["workflowState"] == "TRIAL_DEMONSTRATING"
    assert started["professionalType"] == GOLDEN["inputs"]["professionalType"]
    assert started["replayed"] is False


def test_bytes_that_differ_from_the_signed_digest_are_refused_and_the_reason_is_logged(caplog) -> None:
    private_key = Ed25519PrivateKey.generate()
    changed = GOLDEN["body"].replace('"professionalVersion":"1.0.0"', '"professionalVersion":"1.0.1"')
    assert changed != GOLDEN["body"]

    with caplog.at_level(logging.WARNING, logger=module.logger.name):
        response = _post(_runtime(private_key), changed, _envelope(private_key, GOLDEN["request_digest"]))

    assert response.status_code == 401
    assert "reason_class=DELEGATED_CONTEXT_INVALID" in caplog.text


def test_a_digest_of_the_re_serialised_model_is_refused() -> None:
    private_key = Ed25519PrivateKey.generate()
    model = module.RelationshipTrialStartRequest.model_validate_json(GOLDEN["body"])
    model_digest = module._canonical_digest(model.model_dump(by_alias=True, mode="json"))
    assert model_digest != GOLDEN["request_digest"]

    response = _post(_runtime(private_key), GOLDEN["body"], _envelope(private_key, model_digest))

    assert response.status_code == 401


def test_the_runtime_model_accepts_the_dotnet_offset_form_and_the_fourteen_day_window() -> None:
    parsed = module.RelationshipTrialStartRequest.model_validate_json(GOLDEN["body"])

    assert parsed.starts_at.utcoffset() == timedelta(0)
    assert parsed.expires_at - parsed.starts_at == timedelta(days=14)
