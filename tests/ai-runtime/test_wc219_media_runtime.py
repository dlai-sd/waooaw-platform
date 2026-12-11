# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §4, §8 and §10 (WC-219 package W2: media job mounted, live switches)
# Constitutional basis: C-058, C-061, C-062, C-063
"""The media job in AI Runtime: the vendor is NONE unless chosen, the key is read at call time, the Founder's switches apply live."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent))
from wc218_media_support import BRIEF, DIGEST, RELATIONSHIP, TENANT

from conversation_generation_owner import BusinessPlatformGenerationOwner
from media import models as m
from media.fakes import FakeApprovals, FakeMeter
from media.safety import FakeScanner
from media.wiring import (
    GEMINI_ADAPTER,
    IMAGE_PROVIDER_NAME,
    ClosedApprovals,
    ClosedEvents,
    ClosedHalt,
    ClosedMeter,
    ClosedScanner,
    MediaPorts,
    build_media_service,
    closed_ports,
    configured_vendor,
)
from media_routes import router as media_router
from runtime_switches import EnvironmentOverlay, RuntimeSwitches, acceptable

SECRET = "test-service-assertion"
ON = {"DMA_MEDIA_IMAGES_ENABLED": "true"}
GEMINI = {**ON, "MEDIA_IMAGE_VENDOR": "GEMINI_IMAGE", "MEDIA_IMAGE_VERTEX_PROJECT": "demo-project"}


def _fetch(values: dict[str, Any] | Exception) -> Any:
    async def fetch() -> Any:
        if isinstance(values, Exception):
            raise values
        return values

    return fetch


def _media_request() -> m.MediaRequest:
    return m.MediaRequest(
        tenant_id=TENANT,
        relationship_id=RELATIONSHIP,
        invocation_id="inv-1",
        tool_request_id="tr-1",
        rung="preview",
        kind="image",
        count=1,
        brief_artifact_id=BRIEF,
        brief_digest=DIGEST,
        theme="festive sweets display",
    )


# -- the switches ---------------------------------------------------------------------------------------------------


async def test_a_failed_poll_keeps_the_environment_value_and_never_turns_anything_on() -> None:
    switches = RuntimeSwitches(_fetch(OSError("down")))
    assert await switches.refresh() is False
    assert switches.failures == 1
    assert switches.overlay({"DMA_MEDIA_IMAGES_ENABLED": "false"})["DMA_MEDIA_IMAGES_ENABLED"] == "false"
    assert await RuntimeSwitches(None).refresh() is False


async def test_a_failed_poll_after_a_good_one_keeps_the_last_good_answer() -> None:
    answers: list[Any] = [{"dma_media_images_enabled": "false"}, OSError("down")]

    async def fetch() -> Any:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    switches = RuntimeSwitches(fetch)
    assert await switches.refresh() is True
    assert await switches.refresh() is False
    assert switches.value("dma_media_images_enabled") == "false"
    assert switches.overlay({"DMA_MEDIA_IMAGES_ENABLED": "true"})["DMA_MEDIA_IMAGES_ENABLED"] == "false"


async def test_only_known_keys_with_exact_closed_words_are_read() -> None:
    reply = {
        "dma_media_images_enabled": "TRUE",
        "dma_media_uploads_enabled": "true",
        "dma_media_image_vendor": "OTHER",
        "dma_scheduler_enabled": True,
        "wallet_authority": "WALLET",
        "dma_policy_checks_enabled": "false",
    }
    switches = RuntimeSwitches(_fetch(reply))
    await switches.refresh()
    assert switches.value("dma_media_uploads_enabled") == "true"
    assert switches.value("dma_policy_checks_enabled") == "false"
    for ignored in ("dma_media_images_enabled", "dma_media_image_vendor", "dma_scheduler_enabled", "wallet_authority"):
        assert switches.value(ignored) is None
    assert acceptable("dma_media_image_vendor", "GEMINI_IMAGE") and not acceptable("dma_media_image_vendor", "true")


async def test_a_later_answer_without_a_key_returns_to_the_environment() -> None:
    answers: list[dict[str, str]] = [{"dma_media_images_enabled": "true"}, {}]

    async def fetch() -> Any:
        return answers.pop(0)

    switches = RuntimeSwitches(fetch)
    await switches.refresh()
    assert switches.overlay({"DMA_MEDIA_IMAGES_ENABLED": "false"})["DMA_MEDIA_IMAGES_ENABLED"] == "true"
    await switches.refresh()
    assert switches.overlay({"DMA_MEDIA_IMAGES_ENABLED": "false"})["DMA_MEDIA_IMAGES_ENABLED"] == "false"


async def test_the_overlay_is_a_whole_mapping() -> None:
    switches = RuntimeSwitches(_fetch({"dma_scheduler_enabled": "true", "dma_media_image_vendor": "GEMINI_IMAGE"}))
    await switches.refresh()
    overlay = EnvironmentOverlay({"OTHER": "x", "Scheduler__Enabled": "false"}, switches)
    assert overlay["Scheduler__Enabled"] == "true" and overlay["DMA_SCHEDULER_ENABLED"] == "true"
    assert overlay["MEDIA_IMAGE_VENDOR"] == "GEMINI_IMAGE" and overlay["OTHER"] == "x"
    assert set(overlay) == {"OTHER", "Scheduler__Enabled", "DMA_SCHEDULER_ENABLED", "MEDIA_IMAGE_VENDOR"}
    assert len(overlay) == 4
    with pytest.raises(KeyError):
        overlay["DMA_MEDIA_UPLOADS_ENABLED"]


async def test_the_poll_loop_reads_until_stopped() -> None:
    reads = 0

    async def fetch() -> Any:
        nonlocal reads
        reads += 1
        return {}

    stop = asyncio.Event()
    task = asyncio.create_task(RuntimeSwitches(fetch).run(stop, interval=0.01))
    await asyncio.sleep(0.08)
    stop.set()
    await task
    assert reads >= 2


async def test_the_owner_reads_the_switches_with_a_tenant_free_workload_envelope() -> None:
    owner = BusinessPlatformGenerationOwner.__new__(BusinessPlatformGenerationOwner)
    owner.issuer, owner.key_id, owner.audience = "spiffe://x/ai-runtime", "kid", "bp"
    sent: list[tuple[Any, bytes]] = []

    class Reply:
        def json(self) -> dict[str, Any]:
            return {"values": {"dma_media_images_enabled": "true", "ignored": 5}}

    async def send(delegated: Any, payload: bytes, correlation_id: str | None = None) -> Reply:
        sent.append((delegated, payload))
        return Reply()

    owner._send = send  # type: ignore[method-assign]
    assert await owner.read_platform_switches() == {"dma_media_images_enabled": "true"}
    delegated, payload = sent[0]
    assert payload == b"{}"
    assert (delegated.route, delegated.operation, delegated.purpose) == (
        "/internal/v1/switches",
        "readSwitches",
        "PLATFORM_SWITCHES_READ",
    )
    assert (delegated.actor_source, delegated.tenant_id, delegated.method) == ("WORKLOAD", "platform", "POST")
    assert delegated.request_digest == hashlib.sha256(b"{}").hexdigest()

    class Bad:
        def json(self) -> dict[str, Any]:
            return {"values": []}

    async def bad(delegated: Any, payload: bytes, correlation_id: str | None = None) -> Bad:
        return Bad()

    owner._send = bad  # type: ignore[method-assign]
    with pytest.raises(ValueError):
        await owner.read_platform_switches()


# -- the media job --------------------------------------------------------------------------------------------------


def test_the_vendor_is_none_unless_exactly_chosen() -> None:
    assert configured_vendor({}) == "NONE"
    assert configured_vendor({"MEDIA_IMAGE_VENDOR": "gemini_image"}) == "GEMINI_IMAGE"
    assert configured_vendor({"MEDIA_IMAGE_VENDOR": "anything"}) == "NONE"


async def test_the_default_refuses_before_any_call_with_vendor_not_enabled() -> None:
    service = build_media_service({}, RuntimeSwitches(None), closed_ports())
    assert (await service.estimate(_media_request()))["errorCode"] == m.VENDOR_NOT_ENABLED
    on_without_vendor = build_media_service(ON, RuntimeSwitches(None), closed_ports())
    assert (await on_without_vendor.estimate(_media_request()))["errorCode"] == m.VENDOR_NOT_ENABLED


async def test_a_chosen_vendor_without_the_project_key_source_or_client_stays_not_enabled() -> None:
    no_project = build_media_service({**ON, "MEDIA_IMAGE_VENDOR": "GEMINI_IMAGE"}, RuntimeSwitches(None), closed_ports())
    assert (await no_project.estimate(_media_request()))["errorCode"] == m.VENDOR_NOT_ENABLED
    no_keys = build_media_service(GEMINI, RuntimeSwitches(None), closed_ports())
    assert (await no_keys.estimate(_media_request()))["errorCode"] == m.VENDOR_NOT_ENABLED


async def test_the_closed_ports_refuse_after_the_vendor_gate_so_nothing_is_spent() -> None:
    async def key_source(name: str) -> str:
        return "unused"

    service = build_media_service(
        GEMINI, RuntimeSwitches(None), closed_ports(), key_source=key_source, client=httpx.AsyncClient()
    )
    assert (await service.estimate(_media_request()))["errorCode"] == m.BRIEF_NOT_APPROVED
    ports = closed_ports()
    ports.approvals = FakeApprovals({BRIEF})
    priced = build_media_service(GEMINI, RuntimeSwitches(None), ports, key_source=key_source, client=httpx.AsyncClient())
    assert (await priced.estimate(_media_request()))["errorCode"] == m.PRICE_UNKNOWN
    ports.meter = FakeMeter()
    unscanned = build_media_service(GEMINI, RuntimeSwitches(None), ports, key_source=key_source, client=httpx.AsyncClient())
    assert (await unscanned.estimate(_media_request()))["errorCode"] == m.SAFETY_UNAVAILABLE
    ports.scanner = FakeScanner()
    ready = build_media_service(GEMINI, RuntimeSwitches(None), ports, key_source=key_source, client=httpx.AsyncClient())
    estimate = await ready.estimate(_media_request())
    assert estimate["state"] == m.ESTIMATED and estimate["vendor"] == "gemini-3.1-flash-lite-image"


async def test_the_picture_switches_and_the_vendor_apply_at_the_next_call() -> None:
    answers: list[dict[str, str]] = [
        {"dma_media_images_enabled": "true", "dma_media_image_vendor": "GEMINI_IMAGE"},
        {"dma_media_image_vendor": "NONE"},
    ]

    async def fetch() -> Any:
        return answers.pop(0)

    async def key_source(name: str) -> str:
        return "unused"

    switches = RuntimeSwitches(fetch)
    service = build_media_service(
        {"MEDIA_IMAGE_VERTEX_PROJECT": "demo-project"},
        switches,
        closed_ports(),
        key_source=key_source,
        client=httpx.AsyncClient(),
    )
    assert (await service.estimate(_media_request()))["errorCode"] == m.VENDOR_NOT_ENABLED
    await switches.refresh()
    assert (await service.estimate(_media_request()))["errorCode"] == m.BRIEF_NOT_APPROVED
    await switches.refresh()
    assert (await service.estimate(_media_request()))["errorCode"] == m.VENDOR_NOT_ENABLED


async def test_uploads_follow_the_live_switch_and_clips_never_reach_a_vendor() -> None:
    switches = RuntimeSwitches(_fetch({"dma_media_uploads_enabled": "true"}))
    service = build_media_service(ON, switches, closed_ports())
    upload = _media_request().__class__(**{**_media_request().__dict__, "kind": "upload"})
    assert (await service.estimate(upload))["errorCode"] == m.UPLOAD_NOT_ENABLED
    await switches.refresh()
    assert (await service.estimate(upload))["errorCode"] == m.HASH_MATCHING_MISSING
    clip = _media_request().__class__(**{**_media_request().__dict__, "kind": "clip"})
    gemini = build_media_service(GEMINI, RuntimeSwitches(None), closed_ports())
    assert (await gemini.estimate(clip))["errorCode"] == m.VENDOR_NOT_ENABLED


async def test_the_vendor_key_is_fetched_at_each_call_and_never_leaves_the_header() -> None:
    fetched: list[str] = []
    seen: list[httpx.Request] = []
    key = "vendor-key-value-1234"

    async def key_source(name: str) -> str:
        fetched.append(name)
        return key

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(500, json={"error": "no"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    from media.wiring import _gemini_adapters
    from media.rules import VendorRegistry

    adapters = _gemini_adapters(GEMINI, VendorRegistry.load(), key_source, client)
    adapter = adapters[GEMINI_ADAPTER]
    for _ in range(2):
        with pytest.raises(Exception) as caught:
            await adapter.generate("a plain greeting", aspect="1:1")
        assert key not in str(caught.value)
    assert fetched == [IMAGE_PROVIDER_NAME, IMAGE_PROVIDER_NAME]
    assert [request.headers["Authorization"] for request in seen] == [f"Bearer {key}"] * 2
    assert all(key not in str(request.url) for request in seen)
    assert _gemini_adapters({}, VendorRegistry.load(), key_source, client) == {}


async def test_the_closed_ports_say_no_and_hold_nothing() -> None:
    ports = closed_ports()
    assert isinstance(ports, MediaPorts)
    assert await ClosedApprovals().is_approved("t", "r", "a") is False
    meter = ClosedMeter()
    assert await meter.unit_price_paise("media.image") is None
    for call in (meter.settle("r", "k", "c", 1, 1), meter.release("r", "k"), meter.absorb("k", "c", 1)):
        with pytest.raises(OSError):
            await call
    with pytest.raises(OSError):
        await ClosedHalt().halt_relationship("t", "r", "why")
    with pytest.raises(OSError):
        await ClosedEvents().raise_event("N", "t", "r", {})
    scanner = ClosedScanner()
    assert await scanner.healthy() is False
    from media.safety import ScanContext, ScanDirection, ScannerUnavailable

    with pytest.raises(ScannerUnavailable):
        await scanner.scan(b"x", "text", ScanContext(ScanDirection.INPUT_PROMPT, "d", "v"))


# -- the route ------------------------------------------------------------------------------------------------------


def _token(*, scope: str = "media:render", secret: str = SECRET, expires: int = 30, issuer: str = "professional-runtime") -> str:
    def encode(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode()

    header = encode(b'{"alg":"HS256","typ":"JWT"}')
    claims = {
        "iss": issuer,
        "sub": "professional-runtime",
        "aud": "ai-runtime",
        "scope": scope,
        "exp": int(time.time()) + expires,
    }
    payload = encode(json.dumps(claims, separators=(",", ":")).encode())
    return f"{header}.{payload}.{encode(hmac.new(secret.encode(), f'{header}.{payload}'.encode(), hashlib.sha256).digest())}"


def _app(*, service: Any = None, scanner: Any = None) -> TestClient:
    app = FastAPI()
    app.state.pr_service_jwt_secret = SECRET
    app.state.media_service = service
    app.state.media_scanner = scanner
    app.include_router(media_router)
    return TestClient(app)


BODY: dict[str, Any] = {
    "identity": {"tenantId": TENANT, "relationshipId": RELATIONSHIP, "invocationId": "inv-1", "toolRequestId": "tr-1"},
    "args": {
        "rung": "preview",
        "kind": "image",
        "count": 1,
        "brief": {"artifactId": BRIEF, "digest": DIGEST, "theme": "festive sweets display", "aspect": "4:5"},
        "rights": {"usesPersonLikeness": False},
    },
}


def _post(client: TestClient, path: str, body: Any, token: str | None) -> httpx.Response:
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    return client.post(f"/api/v1/internal/media/{path}", json=body, headers=headers)


def test_the_route_refuses_a_caller_without_the_media_scope_or_with_a_bad_credential() -> None:
    client = _app()
    for token in (None, _token(scope="voice:transcribe"), _token(secret="other"), _token(expires=-5), _token(issuer="other")):
        for path in ("estimate", "render", "health"):
            assert _post(client, path, BODY, token).status_code == 401
    assert _post(client, "estimate", BODY, "not.a.jwt.at.all").status_code == 401
    unconfigured = _app()
    unconfigured.app.state.pr_service_jwt_secret = None  # type: ignore[attr-defined]
    assert _post(unconfigured, "estimate", BODY, _token()).status_code == 401


def test_the_route_answers_vendor_not_enabled_while_no_service_is_mounted() -> None:
    client = _app()
    for path in ("estimate", "render"):
        answer = _post(client, path, BODY, _token())
        assert answer.status_code == 200
        assert answer.json() == {"state": "REFUSED", "errorCode": "vendor_not_enabled", "decision": None}


def test_the_route_rejects_a_malformed_body() -> None:
    client = _app()
    bad_args = {**BODY, "args": {**BODY["args"], "count": "many"}}
    for body in ({"identity": {}, "args": {}}, {**BODY, "extra": 1}, bad_args):
        assert _post(client, "estimate", body, _token()).status_code == 422


def test_the_route_runs_the_job_and_passes_the_receipt() -> None:
    class Service:
        def __init__(self) -> None:
            self.calls: list[tuple[str, Any]] = []

        async def estimate(self, request: m.MediaRequest) -> dict[str, Any]:
            self.calls.append(("estimate", request.tool_request_id))
            return {"state": "ESTIMATED"}

        async def render(self, request: m.MediaRequest, receipt: m.Receipt | None) -> dict[str, Any]:
            self.calls.append(("render", receipt))
            return {"state": "READY"}

    service = Service()
    client = _app(service=service)
    assert _post(client, "estimate", BODY, _token()).json() == {"state": "ESTIMATED"}
    assert _post(client, "render", {**BODY, "receipt": {"status": "RESERVED", "reservationId": "res-1"}}, _token()).json() == {
        "state": "READY"
    }
    assert _post(client, "render", BODY, _token()).json() == {"state": "READY"}
    assert service.calls == [("estimate", "tr-1"), ("render", m.Receipt("RESERVED", "res-1")), ("render", None)]


def test_the_health_route_reports_the_scanner() -> None:
    assert _post(_app(), "health", {}, _token()).json() == {"healthy": False}
    assert _post(_app(scanner=ClosedScanner()), "health", {}, _token()).json() == {"healthy": False}
    assert _post(_app(scanner=FakeScanner()), "health", {}, _token()).json() == {"healthy": True}


async def test_the_lifespan_mounts_the_media_job_and_polls_the_switches(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    import main

    for name in ("DATABASE_URL", "AIR_CONVERSATION_GENERATION_OWNER_URL", "WAOOAW_WORKLOAD_CREDENTIALS"):
        monkeypatch.delenv(name, raising=False)
    application = SimpleNamespace(state=SimpleNamespace(workload_credentials=None))
    async with main.lifespan(application):
        assert application.state.runtime_switches is not None
        assert application.state.media_scanner is not None
        assert (await application.state.media_service.estimate(_media_request()))["errorCode"] == m.VENDOR_NOT_ENABLED
    assert application.state.media_service is None and application.state.runtime_switches is None
