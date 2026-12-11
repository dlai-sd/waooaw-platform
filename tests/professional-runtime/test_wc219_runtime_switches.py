# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (package W2: runtime switches, media tool registration)
# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §4 and §8 (MediaToolHandler registered with its gateway)
# Constitutional basis: C-051, C-058, C-059, C-061, C-063
"""The Founder's runtime switches in Professional Runtime and the media tools registered behind them."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import professional_runtime_main as main_module
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from professional_runtime_main import app, lifespan
from unittest.mock import AsyncMock

from activities.scheduler_dispatch import HOLD_SYSTEM, SchedulerActivities, SchedulerPorts
from media_wiring import AirMediaGateway, SwitchedMediaToolHandler, build_media_tool_handlers
from runtime_switches import EnvironmentOverlay, PlatformSwitchesClient, RuntimeSwitches, acceptable
from scheduler.contracts import RETRYABLE_FAILURE, DispatchOutcome
from scheduler.runtime import policy_checks_enabled
from scheduler.settings import ScheduleSettingsError, load_scheduler_settings, scheduler_enabled
from tool_handlers import ToolContext

SCHEDULER_ENVIRONMENT = {
    "Scheduler__Enabled": "true",
    "DMA_DAILY_CAP_INSTAGRAM": "2",
    "DMA_DAILY_CAP_FACEBOOK": "1",
    "DMA_DAILY_CAP_GOOGLE": "1",
    "DMA_PUBLISH_QUIET_WINDOW": "22:00-08:00",
    "Scheduler__TimeZone": "Asia/Kolkata",
    "DMA_POST_GAP_MINUTES": "30",
    "DMA_RETRY_DELAY_MINUTES": "5",
}


def _fetch(values: dict[str, Any] | Exception) -> Callable[[], Any]:
    async def fetch() -> Any:
        if isinstance(values, Exception):
            raise values
        return values

    return fetch


# -- the switches ---------------------------------------------------------------------------------------------------


async def test_a_failed_poll_keeps_the_environment_value_and_never_turns_anything_on() -> None:
    switches = RuntimeSwitches(_fetch(OSError("down")))
    assert await switches.refresh() is False
    assert switches.failures == 1
    assert switches.overlay({"DMA_SCHEDULER_ENABLED": "false"})["DMA_SCHEDULER_ENABLED"] == "false"
    assert await RuntimeSwitches(None).refresh() is False


async def test_a_failed_poll_after_a_good_one_keeps_the_last_good_answer() -> None:
    answers: list[Any] = [{"dma_scheduler_enabled": "false"}, OSError("down")]

    async def fetch() -> Any:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    switches = RuntimeSwitches(fetch)
    assert await switches.refresh() is True
    assert await switches.refresh() is False
    assert switches.overlay({"Scheduler__Enabled": "true"})["Scheduler__Enabled"] == "false"


async def test_only_known_keys_with_exact_closed_words_are_read() -> None:
    reply = {
        "dma_scheduler_enabled": "yes",
        "dma_media_image_vendor": "GEMINI_IMAGE",
        "dma_policy_checks_enabled": True,
        "wallet_authority": "WALLET",
        "dma_media_images_enabled": "true",
    }
    switches = RuntimeSwitches(_fetch(reply))
    await switches.refresh()
    assert switches.value("dma_media_image_vendor") == "GEMINI_IMAGE"
    assert switches.value("dma_media_images_enabled") == "true"
    for ignored in ("dma_scheduler_enabled", "dma_policy_checks_enabled", "wallet_authority"):
        assert switches.value(ignored) is None
    assert not acceptable("dma_media_image_vendor", "true") and acceptable("dma_scheduler_enabled", "false")


async def test_the_overlay_is_a_whole_mapping() -> None:
    switches = RuntimeSwitches(_fetch({"dma_scheduler_enabled": "true", "dma_media_image_vendor": "NONE"}))
    await switches.refresh()
    overlay = EnvironmentOverlay({"OTHER": "x", "Scheduler__Enabled": "false"}, switches)
    assert overlay["Scheduler__Enabled"] == "true" and overlay["DMA_SCHEDULER_ENABLED"] == "true"
    assert overlay["MEDIA_IMAGE_VENDOR"] == "NONE" and overlay["OTHER"] == "x"
    assert set(overlay) == {"OTHER", "Scheduler__Enabled", "DMA_SCHEDULER_ENABLED", "MEDIA_IMAGE_VENDOR"}
    assert len(overlay) == 4
    with pytest.raises(KeyError):
        overlay["DMA_POLICY_CHECKS_ENABLED"]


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


async def test_the_scheduler_switch_applies_at_the_next_read_in_both_directions() -> None:
    answers: list[dict[str, str]] = [{"dma_scheduler_enabled": "false"}, {"dma_scheduler_enabled": "true"}]

    async def fetch() -> Any:
        return answers.pop(0)

    switches = RuntimeSwitches(fetch)
    live = switches.overlay(SCHEDULER_ENVIRONMENT)
    assert scheduler_enabled(live) and load_scheduler_settings(live) is not None
    await switches.refresh()
    assert not scheduler_enabled(live) and load_scheduler_settings(live) is None
    await switches.refresh()
    assert scheduler_enabled(live) and load_scheduler_settings(live) is not None
    off_in_environment = switches.overlay({**SCHEDULER_ENVIRONMENT, "Scheduler__Enabled": "false"})
    assert scheduler_enabled(off_in_environment)


def _activities(policy_enabled: bool | Callable[[], bool]) -> SchedulerActivities:
    ports = SchedulerPorts(store=object(), publisher=object())  # type: ignore[arg-type]
    return SchedulerActivities(ports, lambda _tenant, _relationship: None, policy_enabled=policy_enabled)


async def test_the_policy_check_switch_is_read_at_every_dispatch() -> None:
    switches = RuntimeSwitches(_fetch({"dma_policy_checks_enabled": "true"}))
    live = switches.overlay({"DMA_POLICY_CHECKS_ENABLED": "false"})
    activities = _activities(lambda: policy_checks_enabled(live))
    assert await activities._policy_recheck(None, None) is None  # type: ignore[arg-type]
    await switches.refresh()
    held = await activities._policy_recheck(None, None)  # type: ignore[arg-type]
    assert held == DispatchOutcome(RETRYABLE_FAILURE, HOLD_SYSTEM)
    assert await _activities(True)._policy_recheck(None, None) == held  # type: ignore[arg-type]
    assert await _activities(False)._policy_recheck(None, None) is None  # type: ignore[arg-type]


def _client(handler: Callable[[httpx.Request], httpx.Response]) -> PlatformSwitchesClient:
    key = ec.generate_private_key(ec.SECP256R1())
    return PlatformSwitchesClient(
        "https://bp.internal/",
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        "spiffe://demo.waooaw.internal/workload/professional-runtime",
        "key-1",
        "business-platform",
        key,
    )


async def test_the_client_posts_an_empty_body_with_a_tenant_free_workload_envelope() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"values": {"dma_scheduler_enabled": "true", "ignored": 3}})

    client = _client(handler)
    assert await client() == {"dma_scheduler_enabled": "true"}
    request = seen[0]
    assert (request.method, str(request.url), request.content) == (
        "POST",
        "https://bp.internal/internal/v1/switches",
        b"{}",
    )
    payload = request.headers["Authorization"].removeprefix("Bearer ").split(".")[0]
    envelope = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    assert (envelope["purpose"], envelope["operation"], envelope["route"]) == (
        "PLATFORM_SWITCHES_READ",
        "readSwitches",
        "/internal/v1/switches",
    )
    assert (envelope["actor_source"], envelope["tenant_id"], envelope["target_audience"]) == (
        "WORKLOAD",
        "platform",
        "business-platform",
    )
    assert envelope["request_digest"] == hashlib.sha256(b"{}").hexdigest()
    await client.close()


async def test_the_client_raises_on_a_refusal_or_an_unreadable_answer_so_the_poll_keeps_what_it_has() -> None:
    refused = _client(lambda request: httpx.Response(403))
    with pytest.raises(httpx.HTTPStatusError):
        await refused()
    unreadable = _client(lambda request: httpx.Response(200, json={"values": []}))
    with pytest.raises(ValueError):
        await unreadable()
    switches = RuntimeSwitches(unreadable)
    assert await switches.refresh() is False


def _credentials(tmp_path: Path, key: Any) -> Path:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.x509.oid import NameOID

    workload = tmp_path / "workloads" / "professional-runtime"
    workload.mkdir(parents=True)
    (tmp_path / "trust").mkdir()
    manifest = {
        "workloads": {
            "professional-runtime": {"identity_uri": "spiffe://x/pr", "delegation_key_id": "k1"},
            "business-platform": {"audience": "business-platform"},
        }
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    pem = serialization.Encoding.PEM
    plain = serialization.NoEncryption()
    (workload / "delegation-key.pem").write_bytes(key.private_bytes(pem, serialization.PrivateFormat.PKCS8, plain))
    tls_key = ec.generate_private_key(ec.SECP256R1())
    (workload / "tls-key.pem").write_bytes(tls_key.private_bytes(pem, serialization.PrivateFormat.PKCS8, plain))
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "pr")])
    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(tls_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=1))
        .sign(tls_key, hashes.SHA256())
    )
    (workload / "tls-cert.pem").write_bytes(certificate.public_bytes(pem))
    (tmp_path / "trust" / "ca-bundle.pem").write_bytes(certificate.public_bytes(pem))
    return tmp_path


async def test_the_client_is_built_from_the_workload_credentials(tmp_path: Path) -> None:
    client = PlatformSwitchesClient.from_credentials(
        "https://bp.internal", _credentials(tmp_path, ec.generate_private_key(ec.SECP256R1()))
    )
    await client.close()


def test_the_client_refuses_a_delegation_key_that_is_neither_ecdsa_nor_ed25519(tmp_path: Path) -> None:
    from cryptography.hazmat.primitives.asymmetric import rsa

    with pytest.raises(ValueError, match="ECDSA or Ed25519"):
        PlatformSwitchesClient.from_credentials(
            "https://bp.internal", _credentials(tmp_path, rsa.generate_private_key(65537, 2048))
        )


# -- the media tools ------------------------------------------------------------------------------------------------

CONTEXT = ToolContext(
    environment="demo",
    tenant_ref="11111111-1111-4111-8111-111111111111",
    relationship_id="33333333-3333-4333-8333-333333333333",
    agent_instance_id="agent-1",
    skill_id="SKILL",
    skill_version="1",
    operation="OP",
    invocation_id="inv-1",
    step_number=2,
    ce_decision_ref="ce-1",
    evidence_context_ref="ev-1",
    correlation_id="corr-1",
    mode="LIVE",
)
RENDER_ARGS: dict[str, Any] = {
    "rung": "preview",
    "kind": "image",
    "count": 1,
    "brief": {"artifactId": "44444444-4444-4444-8444-444444444444", "digest": "a" * 64},
    "rights": {"usesPersonLikeness": False},
}
GEMINI_ON = {"DMA_MEDIA_IMAGES_ENABLED": "true", "MEDIA_IMAGE_VENDOR": "GEMINI_IMAGE"}


class Air:
    """A stand-in for AI Runtime's media route that records what it was asked."""

    def __init__(self, *, healthy: bool = True, fail: bool = False) -> None:
        self.requests: list[httpx.Request] = []
        self.healthy, self.fail = healthy, fail

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.fail:
            return httpx.Response(503, json={})
        name = request.url.path.rsplit("/", 1)[1]
        if name == "health":
            return httpx.Response(200, json={"healthy": self.healthy})
        if name == "estimate":
            return httpx.Response(200, json={"state": "ESTIMATED", "costRupees": 3.6})
        return httpx.Response(200, json={"state": "READY", "costRupees": 3.6, "assets": []})

    def paths(self) -> list[str]:
        return [request.url.path.rsplit("/", 1)[1] for request in self.requests]


def _handlers(air: Air, environment: dict[str, str], switches: RuntimeSwitches | None = None, **kwargs: Any) -> Any:
    client = httpx.Client(transport=httpx.MockTransport(air))
    return build_media_tool_handlers(
        environment,
        switches or RuntimeSwitches(None),
        air_base_url="http://ai-runtime",
        service_secret="service-secret-value",
        client=client,
        **kwargs,
    )


def test_both_tools_are_registered_only_with_an_address_and_a_service_credential() -> None:
    assert build_media_tool_handlers({}, RuntimeSwitches(None), air_base_url=None, service_secret="s") == {}
    assert build_media_tool_handlers({}, RuntimeSwitches(None), air_base_url="http://air", service_secret=None) == {}
    handlers = _handlers(Air(), GEMINI_ON)
    assert set(handlers) == {"media.estimate", "media.render"} and handlers["media.estimate"] is handlers["media.render"]
    assert isinstance(handlers["media.render"], SwitchedMediaToolHandler)


def test_pictures_off_answers_not_enabled_and_no_vendor_answers_vendor_not_enabled_without_calling_air() -> None:
    air = Air()
    request = {"tool": "media.estimate", "id": "r1", "args": RENDER_ARGS}
    off = _handlers(air, {})["media.estimate"].handle(CONTEXT, request)
    assert (off.status, off.error_code) == ("REFUSED", "not_enabled")
    none = _handlers(air, {"DMA_MEDIA_IMAGES_ENABLED": "true"})["media.estimate"].handle(CONTEXT, request)
    assert (none.status, none.error_code) == ("REFUSED", "vendor_not_enabled")
    unknown = _handlers(air, {"DMA_MEDIA_IMAGES_ENABLED": "true", "MEDIA_IMAGE_VENDOR": "OTHER"})["media.estimate"].handle(
        CONTEXT, request
    )
    assert unknown.error_code == "vendor_not_enabled"
    assert air.requests == []


def test_the_vendor_choice_and_the_picture_switch_apply_at_the_next_call() -> None:
    air = Air()
    answers: list[dict[str, str]] = [
        {"dma_media_images_enabled": "true", "dma_media_image_vendor": "GEMINI_IMAGE"},
        {"dma_media_images_enabled": "true", "dma_media_image_vendor": "NONE"},
    ]

    async def fetch() -> Any:
        return answers.pop(0)

    switches = RuntimeSwitches(fetch)
    handler = _handlers(air, {}, switches)["media.estimate"]
    request = {"tool": "media.estimate", "id": "r1", "args": RENDER_ARGS}
    assert handler.handle(CONTEXT, request).error_code == "not_enabled"
    asyncio.run(switches.refresh())
    assert handler.handle(CONTEXT, request).status == "OK"
    asyncio.run(switches.refresh())
    assert handler.handle(CONTEXT, request).error_code == "vendor_not_enabled"


def test_an_estimate_goes_to_air_with_the_platform_identity_and_a_media_scope_credential() -> None:
    air = Air()
    outcome = _handlers(air, GEMINI_ON)["media.estimate"].handle(
        CONTEXT, {"tool": "media.estimate", "id": "r1", "args": RENDER_ARGS}
    )
    assert outcome.status == "OK" and air.paths() == ["estimate"]
    request = air.requests[0]
    body = json.loads(request.content)
    assert body["identity"] == {
        "tenantId": CONTEXT.tenant_ref,
        "relationshipId": CONTEXT.relationship_id,
        "invocationId": "inv-1",
        "toolRequestId": "2-r1",
    }
    assert "toolRequestId" not in body["args"] and body["args"]["kind"] == "image"
    token = request.headers["Authorization"].removeprefix("Bearer ")
    claims = json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "=="))
    assert (claims["iss"], claims["aud"], claims["scope"]) == ("professional-runtime", "ai-runtime", "media:render")
    assert request.url.path == "/api/v1/internal/media/estimate"
    assert (
        "service-secret-value" not in request.headers["Authorization"] and "service-secret-value" not in request.content.decode()
    )


def test_a_render_without_a_reservation_is_refused_after_the_estimate_and_never_reaches_the_render_route() -> None:
    air = Air()
    outcome = _handlers(air, GEMINI_ON)["media.render"].handle(CONTEXT, {"tool": "media.render", "id": "r1", "args": RENDER_ARGS})
    assert (outcome.status, outcome.error_code) == ("REFUSED", "reservation_missing")
    assert air.paths() == ["health", "estimate"]


def test_a_reserved_render_reaches_the_render_route_with_the_receipt_and_a_plain_request_id() -> None:
    air = Air()
    reserved: list[dict[str, Any]] = []

    def reserver(context: ToolContext, args: dict[str, Any], estimate: dict[str, Any]) -> dict[str, Any]:
        reserved.append(estimate)
        return {"status": "RESERVED", "reservationId": "res-9"}

    request = {"tool": "media.render", "id": "not a plain id!", "args": RENDER_ARGS}
    outcome = _handlers(air, GEMINI_ON, reserver=reserver)["media.render"].handle(CONTEXT, request)
    assert outcome.status == "OK" and outcome.cost_rupees == 3.6
    assert air.paths() == ["health", "estimate", "render"] and reserved[0]["state"] == "ESTIMATED"
    render = json.loads(air.requests[2].content)
    assert render["receipt"] == {"status": "RESERVED", "reservationId": "res-9"}
    assert render["identity"]["toolRequestId"] == f"2-{hashlib.sha256(b'not a plain id!').hexdigest()[:32]}"


def test_an_unhealthy_scanner_costs_nothing_and_an_unreachable_air_is_media_service_unavailable() -> None:
    sick = Air(healthy=False)
    outcome = _handlers(sick, GEMINI_ON)["media.render"].handle(
        CONTEXT, {"tool": "media.render", "id": "r1", "args": RENDER_ARGS}
    )
    assert outcome.error_code == "safety_unavailable" and sick.paths() == ["health"]
    down = Air(fail=True)
    outcome = _handlers(down, GEMINI_ON)["media.estimate"].handle(
        CONTEXT, {"tool": "media.estimate", "id": "r1", "args": RENDER_ARGS}
    )
    assert outcome.error_code == "media_service_unavailable"


def test_the_gateway_refuses_an_answer_that_is_not_an_object() -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=[1])))
    gateway = AirMediaGateway("http://air", "secret", client)
    with pytest.raises(ValueError):
        gateway.estimate(CONTEXT, RENDER_ARGS)


# -- the lifespan ---------------------------------------------------------------------------------------------------


class _FakeSwitchesClient:
    def __init__(self, values: dict[str, str]) -> None:
        self.values, self.closed = values, False

    async def __call__(self) -> dict[str, str]:
        return self.values

    async def close(self) -> None:
        self.closed = True


class _FakeRealWorkGateway:
    async def close(self) -> None:
        return None


def _quiet_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main_module, "connect_temporal_client", AsyncMock(side_effect=ValueError("unavailable")))
    monkeypatch.setenv("TEMPORAL_STARTUP_ATTEMPTS", "1")
    for name in ("Scheduler__Enabled", "BP_REAL_WORK_BASE_URL", "WAOOAW_WORKLOAD_CREDENTIALS", "AIR_TRANSCRIPTION_BASE_URL"):
        monkeypatch.delenv(name, raising=False)


async def test_the_lifespan_registers_the_media_tools_and_polls_the_switches(monkeypatch: pytest.MonkeyPatch) -> None:
    _quiet_startup(monkeypatch)
    monkeypatch.setenv("AIR_TRANSCRIPTION_BASE_URL", "http://ai-runtime")
    monkeypatch.setenv("PR_SERVICE_JWT_SECRET", "service-secret-value")
    async with lifespan(app):
        assert isinstance(app.state.runtime_switches, RuntimeSwitches)
        assert set(app.state.media_tool_handlers) == {"media.estimate", "media.render"}
    assert app.state.runtime_switches is None and app.state.media_tool_handlers == {}


async def test_the_lifespan_registers_no_media_tool_without_the_ai_runtime_address(monkeypatch: pytest.MonkeyPatch) -> None:
    _quiet_startup(monkeypatch)
    async with lifespan(app):
        assert app.state.media_tool_handlers == {}


def _with_credentials(monkeypatch: pytest.MonkeyPatch, values: dict[str, str]) -> _FakeSwitchesClient:
    _quiet_startup(monkeypatch)
    monkeypatch.setenv("BP_REAL_WORK_BASE_URL", "https://bp.internal")
    monkeypatch.setenv("WAOOAW_WORKLOAD_CREDENTIALS", "/credentials")
    client = _FakeSwitchesClient(values)
    monkeypatch.setattr(main_module.PlatformSwitchesClient, "from_credentials", classmethod(lambda cls, *_args: client))
    monkeypatch.setattr(
        main_module.BusinessPlatformRealWorkGateway, "from_credentials", classmethod(lambda cls, *_args: _FakeRealWorkGateway())
    )
    monkeypatch.setattr(main_module, "build_owner_notification_declarer", lambda *_args: object())
    return client


async def test_a_scheduler_switched_on_at_runtime_with_incomplete_settings_never_stops_the_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _with_credentials(monkeypatch, {"dma_scheduler_enabled": "true"})
    async with lifespan(app):
        assert app.state.runtime_switches.value("dma_scheduler_enabled") == "true"
        assert app.state.scheduler_runtime is None
    assert client.closed is True


async def test_a_scheduler_on_in_the_environment_with_incomplete_settings_still_stops_start_up(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _with_credentials(monkeypatch, {})
    monkeypatch.setenv("Scheduler__Enabled", "true")
    with pytest.raises(ScheduleSettingsError):
        async with lifespan(app):
            pass


async def test_a_scheduler_off_at_runtime_is_not_composed_even_when_the_environment_is_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _with_credentials(monkeypatch, {"dma_scheduler_enabled": "false"})
    monkeypatch.setenv("Scheduler__Enabled", "true")
    async with lifespan(app):
        assert app.state.scheduler_runtime is None
