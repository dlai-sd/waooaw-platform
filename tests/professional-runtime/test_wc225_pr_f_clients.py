# Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md §4.2
# Implements: architecture/reference/components/professional-runtime.md §7
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 PR F clients, with fakes at the HTTP boundary only: the credit estimate client and the adapter gateway factory. Both are off by default."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric import ed25519

sys.path.insert(0, str(Path(__file__).parent))

from wc225_f_support import SUBJECT, VERIFIER, declaration

from adapter_gateway_factory import ConfiguredAdapterResolver, HttpAdapterClient, build_adapter_gateway
from admission_guard import AdmissionActivationBinding
from adapter_gateway import AdapterGatewayError, AgentRuntimeAdapterGateway
from holder_client_support import SigningIdentity
from intelligence.adapter_call import AdapterCall, AdapterVerify
from intelligence.employed_spend import EstimateUnavailableError, TurnAllowanceSpend
from offering_usage_client import EstimateRefused, OfferingUsageClient, credit_guard, estimate_enabled

TENANT = UUID("c2a1d0b3-0000-4000-8000-000000000002")
RELATIONSHIP = UUID("b1f0c9a2-0000-4000-8000-000000000001")
KEY = ed25519.Ed25519PrivateKey.generate()
IDENTITY = SigningIdentity("spiffe://waooaw.internal/workload/professional-runtime", "key-1", "billing-engine", KEY)
ANSWER = {
    "schemaVersion": "1.0",
    "decision": "PROCEED",
    "estimate": {"lowUnits": 1, "highUnits": 2, "lowPaise": 10, "highPaise": 20, "basis": "CATALOGUE"},
    "allowance": {"remainingUnits": 9},
    "ladder": {"required": None, "satisfied": None},
    "reason": None,
}


def billing(handler: Any) -> OfferingUsageClient:
    return OfferingUsageClient("https://billing.internal", httpx.Client(transport=httpx.MockTransport(handler)), lambda: IDENTITY)


def estimate(client: OfferingUsageClient) -> dict[str, Any]:
    return client.estimate(TENANT, RELATIONSHIP, UUID(int=7), UUID(int=8), "SKILL", "1.0.0", [("model.mid", 2)])


def test_the_estimate_is_off_unless_the_switch_is_exactly_true() -> None:
    assert [
        estimate_enabled(env)
        for env in ({}, {"OFFERING_USAGE_ESTIMATE_ENABLED": "TRUE"}, {"OFFERING_USAGE_ESTIMATE_ENABLED": "true"})
    ] == [
        False,
        False,
        True,
    ]


def test_the_estimate_is_a_signed_post_of_components_and_units_only() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=ANSWER)

    assert estimate(billing(handler)) == ANSWER

    request = seen[0]
    assert request.method == "POST" and request.url.path == f"/internal/v1/relationships/{RELATIONSHIP}/offering-usage/estimate"
    assert (
        request.headers["Authorization"].startswith("Bearer ")
        and request.headers["Idempotency-Key"] == request.headers["X-Correlation-ID"]
    )
    body = json.loads(request.content)
    assert (
        body["items"] == [{"componentId": "model.mid", "units": 2}]
        and body["ladder"] is None
        and "paise" not in json.dumps(body).lower()
    )


def test_the_balance_is_a_signed_get_with_no_body() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"components": []})

    assert billing(handler).balance(TENANT, RELATIONSHIP) == {"components": []}
    assert seen[0].method == "GET" and seen[0].content == b"" and seen[0].url.path.endswith("/offering-usage/balance")


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(404, json={"detail": "WBE_CREDIT_ESTIMATE_DISABLED"}),
        httpx.Response(401, json={}),
        httpx.Response(200, json={"decision": "PROCEED"}),
        httpx.Response(200, json={**ANSWER, "decision": "MAYBE"}),
        httpx.Response(200, json=["not", "an", "object"]),
        httpx.Response(200, content=b"not json"),
    ],
    ids=["disabled", "unauthorised", "no-schema", "unknown-decision", "not-an-object", "not-json"],
)
def test_anything_but_the_documented_answer_is_no_estimate(response: httpx.Response) -> None:
    with pytest.raises(EstimateRefused):
        estimate(billing(lambda request: response))


def test_a_transport_failure_is_no_estimate() -> None:
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(EstimateRefused):
        estimate(billing(down))


def test_the_estimate_is_the_credit_guard_of_the_employed_spend_port() -> None:
    answers = [ANSWER, {**ANSWER, "decision": "NEEDS_OWNER_YES"}]
    sent: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return httpx.Response(200, json=answers.pop(0))

    turn = SimpleNamespace(execution_ref=str(UUID(int=5)), skill_id="ALPHA_SKILL", skill_version="1.0.0")
    guard = credit_guard(billing(handler), lambda relationship: TENANT, lambda relationship: turn)
    allowance = SimpleNamespace(remaining_paise=100)
    spend = TurnAllowanceSpend(allowance, {"model.mid": 40}, lambda step: [("model.mid", 1)], guard)  # type: ignore[arg-type]
    spend.bind(str(RELATIONSHIP))

    assert spend.estimate(object()) == 40
    with pytest.raises(EstimateUnavailableError):
        spend.estimate(object())
    assert sent[0]["skillId"] == "ALPHA_SKILL" and sent[0]["items"] == [{"componentId": "model.mid", "units": 1}]


# The adapter gateway factory.

DIGEST = "sha256:" + "a" * 64
DESCRIPTOR = {
    "protocolVersion": "1.0.0",
    "compatibleMinorVersions": ["1.0.0"],
    "professionalTypeId": "SYNTHETIC_ALPHA",
    "professionalVersion": "1.0.0",
    "artifactDigest": DIGEST,
    "admissionContentDigest": "sha256:" + "b" * 64,
    "pacDigest": "sha256:" + "c" * 64,
    "skillVersions": {"ALPHA_SKILL": "1.0.0"},
    "capabilities": ["planning"],
}


def listed(*entries: Any) -> str:
    return json.dumps(list(entries))


ENTRY = {"name": "adapter-alpha", "baseUrl": "https://alpha.internal"}
ON = {"EMPLOYED_ADAPTER_GATEWAY_ENABLED": "true", "EMPLOYED_ADAPTERS": listed(ENTRY)}
WORKLOAD = "spiffe://waooaw.internal/workload/professional-runtime"


@pytest.mark.parametrize(
    ("environ", "bearer", "workload"),
    [
        ({}, "s", WORKLOAD),
        ({"EMPLOYED_ADAPTERS": listed(ENTRY)}, "s", WORKLOAD),
        ({**ON, "EMPLOYED_ADAPTER_GATEWAY_ENABLED": "yes"}, "s", WORKLOAD),
        ({"EMPLOYED_ADAPTER_GATEWAY_ENABLED": "true"}, "s", WORKLOAD),
        ({**ON, "EMPLOYED_ADAPTERS": listed({**ENTRY, "baseUrl": "http://alpha.internal"})}, "s", WORKLOAD),
        ({**ON, "EMPLOYED_ADAPTERS": "not json"}, "s", WORKLOAD),
        ({**ON, "EMPLOYED_ADAPTERS": json.dumps({"name": "x"})}, "s", WORKLOAD),
        ({**ON, "EMPLOYED_ADAPTERS": listed({"baseUrl": "https://x"}, "junk")}, "s", WORKLOAD),
        (ON, None, WORKLOAD),
        (ON, "s", None),
    ],
    ids=[
        "off",
        "switch-off",
        "wrong-word",
        "no-list",
        "not-https",
        "bad-json",
        "not-a-list",
        "bad-entries",
        "no-bearer",
        "no-workload",
    ],
)
def test_the_gateway_is_none_unless_switched_on_and_fully_configured(
    environ: dict[str, str], bearer: str | None, workload: str | None
) -> None:
    assert build_adapter_gateway(environ, bearer=bearer, workload_uri=workload) is None


def test_a_configured_gateway_is_built_for_the_listed_adapters_only() -> None:
    other = {"name": "adapter-beta", "baseUrl": "https://beta.internal"}
    gateway = build_adapter_gateway(
        {**ON, "EMPLOYED_ADAPTERS": listed(ENTRY, other, {"name": "Bad Name", "baseUrl": "https://x"})},
        bearer="s",
        workload_uri=WORKLOAD,
    )
    assert isinstance(gateway, AgentRuntimeAdapterGateway)


def adapter(handler: Any) -> AgentRuntimeAdapterGateway:
    client = HttpAdapterClient("https://alpha.internal", "secret", WORKLOAD, httpx.Client(transport=httpx.MockTransport(handler)))
    resolver = ConfiguredAdapterResolver(
        {"adapter-alpha": client},
        {"adapter-alpha": "spiffe://waooaw.internal/workload/adapter-alpha"},
        {"adapter-alpha": "https://alpha.internal"},
    )
    return AgentRuntimeAdapterGateway(resolver)


def activation(**changes: str) -> AdmissionActivationBinding:
    values = {
        "professional_type_id": "SYNTHETIC_ALPHA",
        "professional_version": "1.0.0",
        "admission_state": "ACTIVE",
        "admission_content_digest": DESCRIPTOR["admissionContentDigest"],
        "artifact_digest": DIGEST,
        "runtime_version": "1.0.0",
        "customer_contract_digest": "sha256:" + "e" * 64,
    }
    return AdmissionActivationBinding(**{**values, **changes})


def routes(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/internal/v1/descriptor":
        return httpx.Response(200, json=DESCRIPTOR)
    if request.url.path == "/internal/v1/invocations":
        return httpx.Response(202, json={"state": "SUCCEEDED"})
    verdict = {
        "schema": "waooaw.verdict/v1",
        "verdict": "VERIFIED",
        "observedAt": "2026-12-22T09:00:00Z",
        "evidenceRefs": ["ev-1"],
        "note": "",
    }
    return httpx.Response(200, json={"state": "SUCCEEDED", "output": verdict})


def test_the_gateway_resolves_the_pinned_adapter_and_the_verifier_runs_through_it() -> None:
    gateway = adapter(routes)
    pinned = SimpleNamespace(
        mandate_id="m-1",
        tenant_id="tenant-1",
        relationship_id="rel-1",
        agent_instance_id="agent-1",
        professional_type="SYNTHETIC_ALPHA",
        professional_version="1.0.0",
        admission_content_digest=DESCRIPTOR["admissionContentDigest"],
        artifact_digest=DIGEST,
        customer_contract_digest="sha256:" + "e" * 64,
        constitutional_decision_ref="ce",
        constitutional_evidence_ref="ev",
        engagement_mode="LIVE",
    )
    decl = declaration()
    verify = AdapterVerify(
        decl, AdapterCall(gateway, "demo", pinned, activation(), lambda: datetime(2026, 12, 22, 9, 0, tzinfo=timezone.utc))
    )

    answer = verify({"executionRef": "run:0", "capabilityId": VERIFIER, "target": SUBJECT, "claimRef": "run:0:ALPHA_DRAFT"})

    assert answer is not None and answer.result["verdict"] == "VERIFIED"


@pytest.mark.parametrize(
    "changes",
    [
        {"professional_version": "2.0.0"},
        {"artifact_digest": "sha256:" + "f" * 64},
        {"admission_content_digest": "sha256:" + "f" * 64},
    ],
)
def test_an_adapter_that_is_not_the_pinned_one_is_not_accessible_or_mismatched(changes: dict[str, str]) -> None:
    with pytest.raises(AdapterGatewayError):
        adapter(routes).resolve_and_verify("demo", activation(**changes))


def test_an_unreachable_adapter_is_not_accessible() -> None:
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(AdapterGatewayError, match="ADAPTER_NOT_ACCESSIBLE"):
        adapter(down).resolve_and_verify("demo", activation())
