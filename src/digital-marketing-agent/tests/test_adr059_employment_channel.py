# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md fitness checks F1 and F2, section A.2, A.5, A.6 and B.3
# constitutional_basis: C-002, C-003, C-005, C-023, C-059, C-063, C-065

from __future__ import annotations

import hashlib
import json
import os
import socket
import ssl
import sys
import threading
import time
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from digital_marketing.private_server import create_employment_service_app  # noqa: E402
from digital_marketing.service import create_service_app  # noqa: E402
from runtime_contract.mtls_protocol import MutualTlsH11Protocol  # noqa: E402
from runtime_contract.runtime_workload_credentials import (  # noqa: E402
    SOURCE_KEYVAULT,
    CredentialHolder,
    load_directory_snapshot,
)
from runtime_contract.workload_identity import (  # noqa: E402
    PEER_CERTIFICATE_STATE_KEY,
    DelegatedContext,
    sign_delegated_context,
)
from scripts.bootstrap_workload_identity import bootstrap  # noqa: E402

REGISTRY = ROOT / "infrastructure/workload-identity/registry.yaml"
TARGET = "domain-adapter-dma"
AUDIENCE = "urn:waooaw:service:domain-adapter:dma"
MANIFEST_ROUTE = "/internal/v1/employment-interface/manifest"
MANIFEST_OPERATION = "getEmploymentInterfaceManifest"
INDUCTION_ROUTE = "/internal/v1/relationships/{relationshipId}/employment/induction-requirements"
EMPTY_DIGEST = hashlib.sha256(b"").hexdigest()
RELATIONSHIP = "11111111-1111-1111-1111-111111111111"
OTHER_RELATIONSHIP = "22222222-2222-2222-2222-222222222222"
QUERY = "?agentType=DIGITAL_MARKETING_LOCAL_SERVICE&agentVersion=1.0.0&manifestVersion=1.2.0"


class Pki:
    def __init__(self, directory: Path, manifest: dict[str, Any]) -> None:
        self.directory = directory
        self.manifest = manifest
        self.trust_domain = manifest["trust_domain"]
        self.intermediate_key = serialization.load_pem_private_key((directory / "trust/intermediate-key.pem").read_bytes(), None)
        self.intermediate = x509.load_pem_x509_certificate((directory / "trust/intermediate.pem").read_bytes())

    def uri(self, workload: str) -> str:
        return str(self.manifest["workloads"][workload]["identity_uri"])

    def certificate_der(self, workload: str) -> bytes:
        certificate = x509.load_pem_x509_certificate((self.directory / f"workloads/{workload}/tls-cert.pem").read_bytes())
        return certificate.public_bytes(serialization.Encoding.DER)

    def issue(self, uri: str, signer: Any = None) -> bytes:
        """A client certificate with an arbitrary URI SAN, issued by this PKI's intermediate unless a signer is given."""
        key = ec.generate_private_key(ec.SECP256R1())
        signing_key = signer or self.intermediate_key
        now = datetime.now(timezone.utc)
        issuer = self.intermediate.subject if signer is None else x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "rogue")])
        certificate = (
            x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "peer")]))
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.SubjectAlternativeName([x509.UniformResourceIdentifier(uri)]), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]), critical=True)
            .sign(signing_key, hashes.SHA256())
        )
        return certificate.public_bytes(serialization.Encoding.DER)

    def envelope(self, signer: str = "business-platform", **changes: Any) -> str:
        now = int(time.time())
        values: dict[str, Any] = {
            "schema_version": "1.0",
            "key_id": self.manifest["workloads"][signer]["delegation_key_id"],
            "issuer_uri": self.uri(signer),
            "target_audience": AUDIENCE,
            "method": "GET",
            "route": MANIFEST_ROUTE,
            "operation": MANIFEST_OPERATION,
            "contract_major": 1,
            "actor_subject": "customer-subject",
            "actor_source": "BP_SESSION",
            "effective_role": "CUSTOMER",
            "tenant_id": str(uuid4()),
            "relationship_id": RELATIONSHIP,
            "purpose": "employment",
            "subject_reference": RELATIONSHIP,
            "request_digest": EMPTY_DIGEST,
            "command_id": RELATIONSHIP,
            "idempotency_key": None,
            "expected_versions": {"manifest": "1.2.0"},
            "issued_at": now - 1,
            "not_before": now - 1,
            "expires_at": now + 59,
            "envelope_id": str(uuid4()),
            "correlation_id": CORRELATION,
        }
        values.update(changes)
        key = serialization.load_pem_private_key((self.directory / f"workloads/{signer}/delegation-key.pem").read_bytes(), None)
        return sign_delegated_context(DelegatedContext(**values), key)


CORRELATION = str(uuid4())


@pytest.fixture(scope="module")
def pki(tmp_path_factory: pytest.TempPathFactory) -> Pki:
    directory = tmp_path_factory.mktemp("wid") / "ci"
    return Pki(directory, bootstrap(REGISTRY, "ci", directory))


def _enforced_holder(pki: Pki) -> CredentialHolder:
    snapshot = load_directory_snapshot(pki.directory, TARGET)
    return CredentialHolder(SOURCE_KEYVAULT, TARGET, pki.trust_domain, snapshot=replace(snapshot, source=SOURCE_KEYVAULT))


def _with_peer(app: Any, certificate_der: bytes | None) -> Any:
    async def wrapped(scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http" and certificate_der is not None:
            scope.setdefault("state", {})[PEER_CERTIFICATE_STATE_KEY] = certificate_der
        await app(scope, receive, send)

    return wrapped


async def _call(
    pki: Pki,
    app: Any,
    peer: bytes | None,
    token: str | None,
    path: str = MANIFEST_ROUTE + QUERY,
    method: str = "GET",
    body: bytes = b"",
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    request_headers = {"X-Correlation-ID": CORRELATION, **(headers or {})}
    if token is not None:
        request_headers["Authorization"] = f"Bearer {token}"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=_with_peer(app, peer)), base_url="http://adapter") as client:
        return await client.request(method, path, content=body, headers=request_headers)


@pytest.fixture
def employment_app(pki: Pki) -> Any:
    return create_employment_service_app(_enforced_holder(pki))


@pytest.mark.asyncio
async def test_business_platform_reads_the_embedded_manifest(pki: Pki, employment_app: Any) -> None:
    response = await _call(pki, employment_app, pki.certificate_der("business-platform"), pki.envelope())

    assert response.status_code == 200
    manifest = response.json()
    assert manifest["agentType"] == "DIGITAL_MARKETING_LOCAL_SERVICE"
    assert manifest["manifestVersion"] == "1.2.0"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "query",
    [
        "?agentType=OTHER&agentVersion=1.0.0&manifestVersion=1.2.0",
        "?agentType=DIGITAL_MARKETING_LOCAL_SERVICE&agentVersion=9.9.9&manifestVersion=1.2.0",
        "?agentType=DIGITAL_MARKETING_LOCAL_SERVICE&agentVersion=1.0.0&manifestVersion=9.9.9",
    ],
)
async def test_unknown_agent_type_or_version_is_distinguished_from_an_outage(pki: Pki, employment_app: Any, query: str) -> None:
    version = query.rsplit("=", 1)[1]
    token = pki.envelope(expected_versions={"manifest": version})

    response = await _call(pki, employment_app, pki.certificate_der("business-platform"), token, MANIFEST_ROUTE + query)

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "DOMAIN_EMPLOYMENT_VERSION_UNSUPPORTED"


F1_CASES: list[tuple[str, str]] = [
    ("no_certificate", "SERVICE_AUTHENTICATION_FAILED"),
    ("professional_runtime_certificate", "SERVICE_AUTHORIZATION_DENIED"),
    ("professional_runtime_certificate_and_own_envelope", "SERVICE_AUTHORIZATION_DENIED"),
    ("wrong_trust_domain_uri_san", "SERVICE_AUTHENTICATION_FAILED"),
    ("untrusted_issuer_with_business_platform_uri", "SERVICE_AUTHENTICATION_FAILED"),
    ("bearer_and_workload_uri_header_only", "SERVICE_AUTHENTICATION_FAILED"),
    ("bearer_secret_with_business_platform_certificate", "DELEGATED_CONTEXT_INVALID"),
    ("wrong_audience", "DELEGATED_CONTEXT_INVALID"),
    ("wrong_route", "DELEGATED_CONTEXT_INVALID"),
    ("wrong_operation", "DELEGATED_CONTEXT_INVALID"),
    ("wrong_digest", "DELEGATED_CONTEXT_INVALID"),
    ("wrong_manifest_version", "SERVICE_AUTHORIZATION_DENIED"),
    ("wrong_correlation", "SERVICE_AUTHORIZATION_DENIED"),
    ("expired_envelope", "DELEGATED_CONTEXT_EXPIRED"),
    ("lifetime_over_sixty_seconds", "DELEGATED_CONTEXT_INVALID"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(("case", "code"), F1_CASES, ids=[case for case, _ in F1_CASES])
async def test_f1_adapter_refuses_every_untrusted_employment_call(pki: Pki, employment_app: Any, case: str, code: str) -> None:
    business_platform = pki.certificate_der("business-platform")
    now = int(time.time())
    peer: bytes | None = business_platform
    token: str | None = pki.envelope()
    headers: dict[str, str] = {}
    if case == "no_certificate":
        peer = None
    elif case == "professional_runtime_certificate":
        peer = pki.certificate_der("professional-runtime")
    elif case == "professional_runtime_certificate_and_own_envelope":
        peer = pki.certificate_der("professional-runtime")
        token = pki.envelope(signer="professional-runtime")
    elif case == "wrong_trust_domain_uri_san":
        peer = pki.issue("spiffe://demo.waooaw.internal/workload/business-platform")
    elif case == "untrusted_issuer_with_business_platform_uri":
        peer = pki.issue(pki.uri("business-platform"), signer=ec.generate_private_key(ec.SECP256R1()))
    elif case == "bearer_and_workload_uri_header_only":
        peer = None
        token = "test-service-assertion"
        headers = {"X-WAOOAW-Workload-URI": pki.uri("business-platform")}
    elif case == "bearer_secret_with_business_platform_certificate":
        token = "test-service-assertion"
        headers = {"X-WAOOAW-Workload-URI": pki.uri("business-platform")}
    elif case == "wrong_audience":
        token = pki.envelope(target_audience="urn:waooaw:service:domain-adapter")
    elif case == "wrong_route":
        token = pki.envelope(route=INDUCTION_ROUTE)
    elif case == "wrong_operation":
        token = pki.envelope(operation="getInductionRequirementSet")
    elif case == "wrong_digest":
        token = pki.envelope(request_digest=hashlib.sha256(b"other").hexdigest())
    elif case == "wrong_manifest_version":
        token = pki.envelope(expected_versions={"manifest": "1.1.0"})
    elif case == "wrong_correlation":
        token = pki.envelope(correlation_id=str(uuid4()))
    elif case == "expired_envelope":
        token = pki.envelope(issued_at=now - 120, not_before=now - 120, expires_at=now - 60)
    elif case == "lifetime_over_sixty_seconds":
        token = pki.envelope(expires_at=now + 120)

    response = await _call(pki, employment_app, peer, token, headers=headers)

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == code
    assert set(response.json()) == {"type", "title", "status", "code", "correlationId"}


@pytest.mark.asyncio
async def test_f1_wrong_relationship_is_refused_before_any_lookup(pki: Pki, employment_app: Any) -> None:
    path = f"/internal/v1/relationships/{OTHER_RELATIONSHIP}/employment/induction-requirements?manifestVersion=1.2.0"
    token = pki.envelope(route=INDUCTION_ROUTE, operation="getInductionRequirementSet")

    response = await _call(pki, employment_app, pki.certificate_der("business-platform"), token, path)

    assert response.status_code == 401
    assert response.json()["code"] == "SERVICE_AUTHORIZATION_DENIED"


@pytest.mark.asyncio
async def test_f1_replayed_envelope_is_refused(pki: Pki, employment_app: Any) -> None:
    peer = pki.certificate_der("business-platform")
    token = pki.envelope()

    first = await _call(pki, employment_app, peer, token)
    second = await _call(pki, employment_app, peer, token)

    assert first.status_code == 200
    assert second.status_code == 401
    assert second.json()["code"] == "DELEGATED_CONTEXT_REPLAYED"


@pytest.mark.asyncio
async def test_no_loaded_credential_refuses_every_call(pki: Pki) -> None:
    holder = CredentialHolder(SOURCE_KEYVAULT, TARGET, pki.trust_domain)
    app = create_employment_service_app(holder)

    response = await _call(pki, app, pki.certificate_der("business-platform"), pki.envelope())

    assert response.status_code == 503
    assert response.json()["code"] == "SERVICE_IDENTITY_UNAVAILABLE"


@pytest.mark.asyncio
async def test_link_probe_requires_the_probe_grant_for_the_exact_peer(pki: Pki, employment_app: Any) -> None:
    allowed = await _call(pki, employment_app, pki.certificate_der("business-platform"), None, "/internal/v1/service-link")
    denied = await _call(pki, employment_app, pki.certificate_der("professional-runtime"), None, "/internal/v1/service-link")
    anonymous = await _call(pki, employment_app, None, None, "/internal/v1/service-link")

    assert allowed.status_code == 200
    assert allowed.json()["peer_identity_uri"] == pki.uri("business-platform")
    assert denied.status_code == 401
    assert denied.json()["code"] == "SERVICE_AUTHORIZATION_DENIED"
    assert anonymous.status_code == 401


PLAN_BODY = {
    "schemaVersion": "1.0",
    "manifestVersion": "1.2.0",
    "requirementSetVersion": "1.1.0",
    "planVersion": "plan-1",
    "goalType": "UNDERSTAND_CURRENT_POSITION",
    "skillRefs": ["CUSTOMER_PROFILING"],
    "milestoneTypes": ["PROFILE_CONFIRMED"],
    "sourceVersion": "profile-1",
}
MATERIAL_BODY = {
    "schemaVersion": "1.0",
    "manifestVersion": "1.2.0",
    "currentPlanVersion": "plan-1",
    "candidatePatchRef": str(uuid4()),
    "protectedCategoryFlags": ["CALENDAR"],
}
ISOLATION_BODY = {
    "schemaVersion": "1.0",
    "manifestVersion": "1.2.0",
    "dependencyRef": "dependency-1",
    "dependencyState": "LOST",
    "candidateAffectedSkillRefs": ["CUSTOMER_PROFILING"],
}
CONTEXT_ROUTES = [
    ("GET", "induction-requirements?manifestVersion=1.2.0", "getInductionRequirementSet", INDUCTION_ROUTE, None),
    (
        "GET",
        "performance-assessments/2026-11",
        "getPerformanceAssessment",
        "/internal/v1/relationships/{relationshipId}/employment/performance-assessments/{reviewPeriodRef}",
        None,
    ),
    (
        "POST",
        "plan-validation",
        "validatePlanCandidate",
        "/internal/v1/relationships/{relationshipId}/employment/plan-validation",
        PLAN_BODY,
    ),
    (
        "POST",
        "material-change-classification",
        "classifyMaterialChange",
        "/internal/v1/relationships/{relationshipId}/employment/material-change-classification",
        MATERIAL_BODY,
    ),
    (
        "POST",
        "dependency-isolation",
        "evaluateDependencyIsolation",
        "/internal/v1/relationships/{relationshipId}/employment/dependency-isolation",
        ISOLATION_BODY,
    ),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "suffix", "operation", "route", "body"), CONTEXT_ROUTES, ids=[row[2] for row in CONTEXT_ROUTES]
)
async def test_context_routes_are_mounted_and_answer_context_unavailable(
    pki: Pki, employment_app: Any, method: str, suffix: str, operation: str, route: str, body: dict[str, Any] | None
) -> None:
    raw = b"" if body is None else json.dumps(body).encode()
    idempotency = str(uuid4())
    token = pki.envelope(
        method=method,
        route=route,
        operation=operation,
        request_digest=hashlib.sha256(raw).hexdigest(),
        idempotency_key=idempotency if body is not None else None,
    )
    headers = {"Idempotency-Key": idempotency, "Content-Type": "application/json"} if body is not None else {}

    response = await _call(
        pki,
        employment_app,
        pki.certificate_der("business-platform"),
        token,
        f"/internal/v1/relationships/{RELATIONSHIP}/employment/{suffix}",
        method,
        raw,
        headers,
    )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    problem = response.json()
    assert problem["code"] == "DOMAIN_CONTEXT_UNAVAILABLE"
    assert problem["retryable"] is False
    assert RELATIONSHIP not in response.text


@pytest.mark.asyncio
async def test_f2_plain_port_serves_no_employment_route(pki: Pki) -> None:
    plain = create_service_app()
    paths = {route.path for route in plain.routes}

    assert not [path for path in paths if "employment" in path]
    for path in (MANIFEST_ROUTE + QUERY, f"/internal/v1/relationships/{RELATIONSHIP}/employment/induction-requirements"):
        response = await _call(
            pki,
            plain,
            pki.certificate_der("business-platform"),
            pki.envelope(),
            path,
            headers={"X-WAOOAW-Workload-URI": pki.uri("business-platform"), "Authorization": "Bearer test-service-assertion"},
        )
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_plain_port_keeps_serving_the_professional_runtime_leg(pki: Pki) -> None:
    plain = create_service_app()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=plain), base_url="http://adapter") as client:
        live = await client.get("/health/live")
        descriptor = await client.get(
            "/internal/v1/descriptor",
            headers={
                "X-WAOOAW-Workload-URI": os.environ["PR_WORKLOAD_URI"],
                "Authorization": "Bearer test-service-assertion",
            },
        )

    assert live.json() == {"status": "ALIVE"}
    assert descriptor.status_code == 200


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


class _Listener:
    def __init__(self, pki: Pki) -> None:
        self.port = _free_port()
        workload = pki.directory / "workloads" / TARGET
        config = uvicorn.Config(
            create_employment_service_app(CredentialHolder.static(load_directory_snapshot(pki.directory, TARGET))),
            host="127.0.0.1",
            port=self.port,
            http=MutualTlsH11Protocol,
            ssl_keyfile=str(workload / "tls-key.pem"),
            ssl_certfile=str(workload / "tls-cert.pem"),
            ssl_ca_certs=str(pki.directory / "trust/ca-bundle.pem"),
            ssl_cert_reqs=ssl.CERT_REQUIRED,
            log_level="warning",
        )
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def __enter__(self) -> _Listener:
        self.thread.start()
        deadline = time.monotonic() + 10
        while not self.server.started and time.monotonic() < deadline:
            time.sleep(0.05)
        assert self.server.started
        return self

    def __exit__(self, *_exc: object) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=10)


def _client_context(pki: Pki, workload: str | None) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.load_verify_locations(cafile=str(pki.directory / "trust/ca-bundle.pem"))
    if workload is not None:
        directory = pki.directory / "workloads" / workload
        context.load_cert_chain(str(directory / "tls-cert.pem"), str(directory / "tls-key.pem"))
    return context


def test_f1_real_private_listener_refuses_plaintext_and_certificate_less_clients_and_serves_the_business_platform(
    pki: Pki,
) -> None:
    with _Listener(pki) as listener:
        base = f"https://127.0.0.1:{listener.port}"
        headers = {"X-Correlation-ID": CORRELATION}

        with httpx.Client(verify=_client_context(pki, "business-platform")) as client:
            allowed = client.get(base + MANIFEST_ROUTE + QUERY, headers={**headers, "Authorization": f"Bearer {pki.envelope()}"})
        with httpx.Client(verify=_client_context(pki, "professional-runtime")) as client:
            wrong_peer = client.get(
                base + MANIFEST_ROUTE + QUERY, headers={**headers, "Authorization": f"Bearer {pki.envelope()}"}
            )
        with pytest.raises(httpx.TransportError), httpx.Client(verify=_client_context(pki, None)) as client:
            client.get(base + MANIFEST_ROUTE + QUERY, headers=headers)
        with pytest.raises(httpx.TransportError), httpx.Client() as client:
            client.get(f"http://127.0.0.1:{listener.port}{MANIFEST_ROUTE}{QUERY}", headers=headers)

    assert allowed.status_code == 200
    assert wrong_peer.status_code == 401
    assert wrong_peer.json()["code"] == "SERVICE_AUTHORIZATION_DENIED"
