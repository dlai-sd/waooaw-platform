# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Constitutional basis: C-001, C-059, C-101
"""The trial planner's clients and the free-text reader work from the Key Vault credential holder (no credentials folder), and fail closed."""

from __future__ import annotations

import asyncio
import base64
import json
import sys
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

sys.path.insert(0, str(Path(__file__).parent))

import employment_air_gateway
import owner_notifications
import trial_spend
import wid_pr_cloud_fixture as fx
from employment_air_gateway import EmploymentAirGateway
from owner_notifications import BusinessPlatformCallError
from runtime_workload_credentials import SOURCE_KEYVAULT, CredentialHolder
from trial_induction import AdapterTrialInductionClient, TrialInductionError
from trial_planner_runtime import (
    STATE_ROUTE,
    GatedPlannerHook,
    ToolHandlerModel,
    _bp_post,
    build_trial_planner_hook,
    load_agent_data,
    piece_catalogue,
    plausible_reading,
    reader_settings,
)
from trial_replay import InMemorySpendPort
from trial_spend import TrialSpendClient
from workload_identity import DelegatedContext

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "src/digital-marketing-agent/contracts"
TARGET = "professional-runtime"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000a1"
TENANT = "7d0c1b6e-0000-4000-8000-000000000001"

_LOOP = asyncio.new_event_loop()
threading.Thread(target=_LOOP.run_forever, daemon=True, name="wc222-service-loop").start()


class _Reader:
    def __init__(self, values: dict[str, str]) -> None:
        self.values = values

    def get_secret(self, name: str) -> str:
        return self.values[name]


def _secrets(pair: fx.Pair) -> dict[str, str]:
    return {"wid-trust-bundle": pair.texts[0], f"wid-bundle-{TARGET}": pair.texts[1]}


def _signing(pair: fx.Pair) -> ec.EllipticCurvePrivateKey:
    key, certificate, _ = pair.cloud.delegation(uri=fx.PR_URI, activate_after=timedelta(minutes=-1))
    pair.bundle.update(
        delegation_key_pem=fx.key_pem(key),
        delegation_cert_pem=fx.pem(certificate),
        delegation_key_id=fx.key_id(key),
        delegation_activate_after=(pair.cloud.now + timedelta(minutes=-1)).isoformat(),
    )
    return key


def _holder(cloud: fx.Cloud, values: dict[str, str]) -> CredentialHolder:
    holder = CredentialHolder(
        SOURCE_KEYVAULT,
        TARGET,
        fx.TRUST_DOMAIN,
        environment="demo",
        reader=_Reader(values),
        clock=lambda: cloud.now,  # type: ignore[arg-type]
    )
    if values:
        holder.refresh_once()
    return holder


def _envelope(request: httpx.Request, key: ec.EllipticCurvePrivateKey) -> dict[str, Any]:
    def decode(part: str) -> bytes:
        return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))

    payload, signature = request.headers["Authorization"].removeprefix("Bearer ").split(".")
    key.public_key().verify(decode(signature), decode(payload), ec.ECDSA(hashes.SHA256()))
    return json.loads(decode(payload))


@pytest.fixture
def cloud() -> fx.Cloud:
    return fx.new_cloud()


@pytest.fixture
def peers(monkeypatch: pytest.MonkeyPatch) -> list[str | None]:
    """A mock transport has no TLS stream, so the peer each client expects is recorded here."""
    expected: list[str | None] = []
    for module in (owner_notifications, employment_air_gateway, trial_spend):
        monkeypatch.setattr(module, "verify_peer", lambda _response, peer: expected.append(peer))
    return expected


async def test_a_holder_post_signs_for_business_platform_and_follows_a_rotated_snapshot(
    cloud: fx.Cloud, peers: list[str | None]
) -> None:
    first = fx.build_pair(cloud, 100, 100)
    first_key = _signing(first)
    values = _secrets(first)
    holder = _holder(cloud, values)
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"ok": True})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    post = _bp_post("https://bp.internal", client, None, STATE_ROUTE, holder)
    body = {"tenantId": TENANT, "relationshipId": RELATIONSHIP}
    assert await post.post(body, "k1") == {"ok": True}

    second = fx.build_pair(cloud, 101, 101)
    second_key = _signing(second)
    values.update(_secrets(second))
    assert holder.refresh_once() is True
    await post.post(body, "k2")

    first_context, second_context = _envelope(seen[0], first_key), _envelope(seen[1], second_key)
    assert (first_context["issuer_uri"], first_context["target_audience"], first_context["route"]) == (
        fx.PR_URI,
        "urn:waooaw:service:business-platform",
        STATE_ROUTE[0],
    )
    assert second_context["key_id"] == fx.key_id(second_key) != first_context["key_id"]
    assert peers == [fx.BP_URI, fx.BP_URI]


async def test_a_holder_post_without_a_verified_snapshot_makes_no_request_and_says_unavailable(cloud: fx.Cloud) -> None:
    seen: list[httpx.Request] = []
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda request: seen.append(request) or httpx.Response(200)))
    post = _bp_post("https://bp.internal", client, None, STATE_ROUTE, _holder(cloud, {}))
    with pytest.raises(BusinessPlatformCallError) as refused:
        await post.post({"tenantId": TENANT, "relationshipId": RELATIONSHIP}, "k")
    assert refused.value.code == "workload_credential_unavailable" and seen == []


async def test_the_air_gateway_and_the_spend_client_sign_from_the_holder_and_refuse_without_a_usable_target(
    cloud: fx.Cloud, peers: list[str | None]
) -> None:
    pair = fx.build_pair(cloud)
    key = _signing(pair)
    holder = _holder(cloud, _secrets(pair))
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"state": "COMPLETED"})

    gateway = EmploymentAirGateway.from_holder(
        "https://air.internal", holder, client=httpx.AsyncClient(transport=httpx.MockTransport(handle))
    )
    context = DelegatedContext(
        schema_version="1.0",
        key_id="trial-model-pass",
        issuer_uri="",
        target_audience="",
        method="POST",
        route="",
        operation="generateConversation",
        contract_major=1,
        actor_subject="owner-1",
        actor_source="BP_SESSION",
        effective_role="CUSTOMER",
        tenant_id=TENANT,
        relationship_id=RELATIONSHIP,
        purpose="CONVERSATION_GENERATION",
        subject_reference="s",
        request_digest="a" * 64,
        command_id="c",
        idempotency_key=str(uuid.uuid4()),
        expected_versions={},
        issued_at=0,
        not_before=0,
        expires_at=0,
        envelope_id=str(uuid.UUID(int=0)),
        correlation_id=str(uuid.uuid4()),
    )
    response = await gateway.generate(context, uuid.uuid4(), {"relationshipRef": RELATIONSHIP, "input": {"text": "x"}})
    assert response.status_code == 200
    signed = _envelope(seen[0], key)
    assert (signed["target_audience"], signed["operation"], signed["issuer_uri"]) == (
        "urn:waooaw:service:ai-runtime",
        "generateConversation",
        fx.PR_URI,
    )
    assert peers[-1] == "spiffe://" + fx.TRUST_DOMAIN + "/workload/ai-runtime"

    # The test manifest has no billing-engine entry: the spend client has nothing to sign for, so it raises the transport error callers read as "no".
    spend_seen: list[httpx.Request] = []
    spend = TrialSpendClient.from_holder(
        "https://billing.internal",
        httpx.Client(transport=httpx.MockTransport(lambda r: spend_seen.append(r) or httpx.Response(200))),
        holder,
    )
    with pytest.raises(httpx.TransportError):
        spend.post_json("/r", "/r", "op", uuid.UUID(TENANT), uuid.UUID(RELATIONSHIP), {}, uuid.uuid4())
    assert spend_seen == []

    empty = EmploymentAirGateway.from_holder(
        "https://air.internal", _holder(cloud, {}), client=httpx.AsyncClient(transport=httpx.MockTransport(handle))
    )
    with pytest.raises(httpx.TransportError):
        await empty.generate(context, uuid.uuid4(), {"relationshipRef": RELATIONSHIP, "input": {"text": "x"}})
    assert len(seen) == 1


def test_the_planner_hook_builds_from_the_holder_when_there_is_no_folder_and_not_without_either(
    cloud: fx.Cloud, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("WAOOAW_WID_KEY_TMPFS", str(tmp_path))
    pair = fx.build_pair(cloud)
    _signing(pair)
    holder = _holder(cloud, _secrets(pair))
    common: dict[str, Any] = {
        "loop": _LOOP,
        "environ": {},
        "switches": None,
        "bp_base_url": "https://bp.internal",
        "billing_base_url": "https://billing.internal",
        "data_directory": DATA,
        "environment": "demo",
    }
    hook = build_trial_planner_hook(**common, credentials=None, holder=holder)
    assert isinstance(hook, GatedPlannerHook)
    assert build_trial_planner_hook(**common, credentials=None, holder=None) is None
    # No llm handler here (no AI Runtime gateway), so there is no reader: the words go to the agent's rules without a call.
    assert hook.read_words(RELATIONSHIP, "we sell cakes", execution_ref="e1") is None


# -- the free-text reader ---------------------------------------------------------------------------------------------------------------


class _Handler:
    def __init__(self, outcome: SimpleNamespace) -> None:
        self.outcome, self.requests = outcome, []

    def handle(self, context: Any, request: dict[str, Any]) -> SimpleNamespace:
        self.requests.append(request)
        return self.outcome


class _Passes:
    def __init__(self, grant: Any | None) -> None:
        self.grant = grant

    def enabled(self) -> bool:
        return True

    def grant_for(self, *_args: Any) -> Any | None:
        return self.grant


SCOPE = SimpleNamespace(tool_context=lambda relationship_id, environment: SimpleNamespace())
READING = {"schemaVersion": "1.0", "facts": [{"pieceId": "name", "status": "STATED", "value": "Asha Cakes"}]}


def _reader_model(handler: _Handler, spend: Any, passes: Any | None = None) -> ToolHandlerModel:
    return ToolHandlerModel(
        handler, spend, SCOPE, "demo", layer="skill_understanding_reader@1", tier="mid", reserve_paise=40, passes=passes
    )


def test_the_reader_reserves_calls_under_its_own_layer_and_settles() -> None:
    handler, spend = (
        _Handler(SimpleNamespace(status="OK", data={"text": json.dumps(READING)}, error_code=None, cost_rupees=0.04)),
        InMemorySpendPort(),
    )
    answer = _reader_model(handler, spend).read_words(RELATIONSHIP, "reader:e1", "{}")
    assert answer == READING
    assert handler.requests[0]["args"]["promptLayers"] == {"L4": "skill_understanding_reader@1"}
    assert len(spend.reservations) == 1 and len(spend.settled) == 1


@pytest.mark.parametrize(
    ("spend", "passes", "outcome", "calls"),
    [
        (InMemorySpendPort(cap_paise=5), None, SimpleNamespace(status="OK", data={"text": "{}"}, error_code=None), 0),
        (InMemorySpendPort(), _Passes(None), SimpleNamespace(status="OK", data={"text": "{}"}, error_code=None), 0),
        (InMemorySpendPort(), None, SimpleNamespace(status="FAILED", data={}, error_code="model_unavailable"), 1),
        (InMemorySpendPort(), None, SimpleNamespace(status="OK", data={"text": "not json"}, error_code=None), 1),
    ],
    ids=["allowance-spent", "no-pass", "timeout", "not-json"],
)
def test_a_reader_that_cannot_answer_gives_nothing_and_never_raises(
    spend: Any, passes: Any, outcome: SimpleNamespace, calls: int
) -> None:
    handler = _Handler(outcome)
    assert _reader_model(handler, spend, passes).read_words(RELATIONSHIP, "reader:e1", "{}") is None
    assert len(handler.requests) == calls


def test_the_hook_passes_a_plausible_reading_and_otherwise_leaves_the_words_to_the_rules() -> None:
    declaration, _ = load_agent_data(DATA)

    class Reader:
        def __init__(self, answer: Any) -> None:
            self.answer, self.asked = answer, []

        def read_words(self, relationship_id: str, turn_id: str, text: str, language: str) -> Any:
            self.asked.append((turn_id, json.loads(text)))
            if isinstance(self.answer, Exception):
                raise self.answer
            return self.answer

    def hook(answer: Any, active: bool = True) -> tuple[GatedPlannerHook, Reader]:
        reader = Reader(answer)
        gated = GatedPlannerHook(SimpleNamespace(), None, {}, declaration, reader=reader)  # type: ignore[arg-type]
        if active:
            gated._active.add(RELATIONSHIP)
        return gated, reader

    good, reader = hook(READING)
    assert good.read_words(RELATIONSHIP, "Asha Cakes", execution_ref="e1", pointed_piece_id="name", language="en-IN") == READING
    assert reader.asked == [
        (
            "reader:e1",
            {
                "message": "Asha Cakes",
                "language": "en",
                "pointedPieceId": "name",
                "openQuestion": "name",
                "pieceStates": {},
                "known": {},
                "pieces": [],
            },
        )
    ]
    assert hook(READING, active=False)[0].read_words(RELATIONSHIP, "x", execution_ref="e1") is None
    assert hook(RuntimeError("down"))[0].read_words(RELATIONSHIP, "x", execution_ref="e1") is None
    assert hook({"action": "WAIT"})[0].read_words(RELATIONSHIP, "x", execution_ref="e1") is None
    assert hook(READING)[0].read_words(RELATIONSHIP, "  ", execution_ref="e1") is None


def test_the_reader_defaults_to_its_own_layer_and_needs_paise() -> None:
    declaration, _ = load_agent_data(DATA)
    default = reader_settings(declaration, {})
    assert default is not None and default[0] == "skill_trial_reader@2" and default[2] > 0
    layer = {"TRIAL_READER_PROMPT_LAYER": "skill_understanding_reader@1"}
    configured = reader_settings(declaration, layer)
    assert configured is not None and configured[0] == "skill_understanding_reader@1"
    assert reader_settings(declaration, {"TRIAL_READER_RESERVE_PAISE": "0"}) is None
    assert reader_settings(declaration, {"TRIAL_READER_RESERVE_PAISE": "x"}) is None
    assert plausible_reading(READING) and not plausible_reading({"schemaVersion": "1.0", "facts": [{"pieceId": 1}]})
    assert not plausible_reading({"schemaVersion": "1.0", "facts": [], "action": "WAIT"})


def test_a_choice_answer_is_plausible_and_an_answer_that_read_nothing_leaves_the_words_to_the_rules() -> None:
    assert plausible_reading({"schemaVersion": "1.0", "facts": [], "choice": {"pieceId": "fb", "pick": 2}})
    assert not plausible_reading({"schemaVersion": "1.0", "facts": []})
    assert not plausible_reading({"schemaVersion": "1.0", "facts": [], "choice": None})


def test_the_reader_is_given_the_pieces_of_the_business_type_pack_else_the_general_pack() -> None:
    general = piece_catalogue(DATA, None)
    assert general and all(set(piece) == {"pieceId", "label"} for piece in general)
    assert piece_catalogue(DATA, "Dental Clinic")
    assert piece_catalogue(DATA, "no such business") == general
    assert piece_catalogue(None, "dental clinic") == []


async def test_the_reading_reaches_the_agent_as_reader_result_and_only_when_there_is_one() -> None:
    sent: list[dict[str, Any]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content)["payload"])
        return httpx.Response(500)

    client = AdapterTrialInductionClient(
        "http://dma-adapter", "secret", fx.PR_URI, httpx.AsyncClient(transport=httpx.MockTransport(handle))
    )
    mandate = SimpleNamespace(
        tenant_id=TENANT,
        relationship_id=RELATIONSHIP,
        agent_instance_id=str(uuid.uuid4()),
        professional_type="DIGITAL_MARKETING_LOCAL_SERVICE",
        professional_version="1.0.0",
        skill_id="CUSTOMER_PROFILING",
        skill_version="1.0.0",
        admission_content_digest="sha256:" + "cd" * 32,
        artifact_digest="sha256:" + "ab" * 32,
        customer_contract_digest="sha256:" + "88" * 32,
        decision_space_revision=1,
        configuration_revision=1,
        goal_revision=1,
        constitutional_decision_ref="d",
        constitutional_evidence_ref="e",
        deadline=datetime.now(timezone.utc),
    )
    for extra in ({"reader_result": READING}, {}):
        with pytest.raises(TrialInductionError):
            await client.induction_turn(
                mandate=mandate,
                execution_id=uuid.uuid4(),
                idempotency_key=uuid.uuid4(),
                correlation_id=uuid.uuid4(),
                customer_text="Asha Cakes",
                piece_states={},
                **extra,
            )
    assert sent[0]["readerResult"] == READING and "readerResult" not in sent[1]
