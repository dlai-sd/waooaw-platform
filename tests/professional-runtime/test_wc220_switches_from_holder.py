# Implements: work-contracts/WC-220-ai-native-trial.md (D2: the switches poll when credentials come from Key Vault, not a folder)
# Constitutional basis: C-059, C-063, C-083
"""The Founder switches reach Professional Runtime in Key Vault mode: signed, audience-bound and following a rotated snapshot."""

from __future__ import annotations

import asyncio
import base64
import json
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import httpx
import professional_runtime_main as main_module
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from professional_runtime_main import app, lifespan

sys.path.insert(0, str(Path(__file__).parent))

import runtime_switches
import wid_pr_cloud_fixture as fx
from holder_client_support import verify_peer
from runtime_switches import PlatformSwitchesClient, RuntimeSwitches, switch_is_on
from runtime_workload_credentials import SOURCE_KEYVAULT, CredentialError, CredentialHolder

TARGET = "professional-runtime"
BP_AUDIENCE = "urn:waooaw:service:business-platform"


class _Reader:
    def __init__(self, values: dict[str, str]) -> None:
        self.values = values

    def get_secret(self, name: str) -> str:
        return self.values[name]


def _signing(pair: fx.Pair, activate_after: timedelta = timedelta(minutes=-1)) -> ec.EllipticCurvePrivateKey:
    key, certificate, _ = pair.cloud.delegation(uri=fx.PR_URI, activate_after=activate_after)
    pair.bundle.update(
        delegation_key_pem=fx.key_pem(key),
        delegation_cert_pem=fx.pem(certificate),
        delegation_key_id=fx.key_id(key),
        delegation_activate_after=(pair.cloud.now + activate_after).isoformat(),
    )
    return key


def _secrets(pair: fx.Pair) -> dict[str, str]:
    return {"wid-trust-bundle": pair.texts[0], f"wid-bundle-{TARGET}": pair.texts[1]}


def _holder(cloud: fx.Cloud, values: dict[str, str]) -> CredentialHolder:
    return CredentialHolder(
        SOURCE_KEYVAULT,
        TARGET,
        fx.TRUST_DOMAIN,
        environment="demo",
        reader=_Reader(values),
        clock=lambda: cloud.now,  # type: ignore[arg-type]
    )


def _decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


class _Transport:
    def __init__(self, values: dict[str, str]) -> None:
        self.values, self.seen = values, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.seen.append(request)
        return httpx.Response(200, json={"values": self.values})

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self))

    def envelope(self, index: int, key: ec.EllipticCurvePrivateKey) -> dict[str, Any]:
        """The signed context of one request, after its signature has been checked against the key it names."""
        payload, signature = self.seen[index].headers["Authorization"].removeprefix("Bearer ").split(".")
        key.public_key().verify(_decode(signature), _decode(payload), ec.ECDSA(hashes.SHA256()))
        return json.loads(_decode(payload))


@pytest.fixture
def cloud() -> fx.Cloud:
    return fx.new_cloud()


@pytest.fixture
def peers(monkeypatch: pytest.MonkeyPatch) -> list[str | None]:
    """A mock transport has no TLS stream, so the peer check is recorded here and exercised directly in its own test."""
    expected: list[str | None] = []
    monkeypatch.setattr(runtime_switches, "verify_peer", lambda _response, peer: expected.append(peer))
    return expected


async def test_a_holder_built_client_polls_signed_and_reads_ai_native_trial_ui(
    cloud: fx.Cloud, tmp_path: Path, peers: list[str | None]
) -> None:
    pair = fx.build_pair(cloud)
    key = _signing(pair)
    holder = _holder(cloud, _secrets(pair))
    assert holder.refresh_once() is True
    transport = _Transport({"ai_native_trial_ui": "true", "ignored": "x"})
    client = PlatformSwitchesClient.from_holder("https://bp.internal", holder, tmp_path, transport.client())

    switches = RuntimeSwitches(client)
    assert switch_is_on(switches, "ai_native_trial_ui", {"AI_NATIVE_TRIAL_UI": "false"}) is False
    assert await switches.refresh() is True
    assert switch_is_on(switches, "ai_native_trial_ui", {"AI_NATIVE_TRIAL_UI": "false"}) is True

    request = transport.seen[0]
    assert (request.method, str(request.url), request.content) == ("POST", "https://bp.internal/internal/v1/switches", b"{}")
    context = transport.envelope(0, key)
    assert (context["issuer_uri"], context["key_id"], context["target_audience"]) == (fx.PR_URI, fx.key_id(key), BP_AUDIENCE)
    assert (context["operation"], context["route"], context["purpose"], context["actor_source"]) == (
        "readSwitches",
        "/internal/v1/switches",
        "PLATFORM_SWITCHES_READ",
        "WORKLOAD",
    )
    assert peers == [fx.BP_URI]
    await client.close()


async def test_a_rotated_snapshot_is_used_by_the_next_poll_without_rebuilding_the_client(
    cloud: fx.Cloud, tmp_path: Path, peers: list[str | None]
) -> None:
    first = fx.build_pair(cloud, 100, 100)
    first_key = _signing(first)
    values = _secrets(first)
    holder = _holder(cloud, values)
    holder.refresh_once()
    transport = _Transport({"ai_native_trial_ui": "true"})
    client = PlatformSwitchesClient.from_holder("https://bp.internal", holder, tmp_path, transport.client())
    await client()

    second = fx.build_pair(cloud, 101, 101)
    second_key = _signing(second)
    values.update(_secrets(second))
    assert holder.refresh_once() is True
    await client()

    assert transport.envelope(0, first_key)["key_id"] == fx.key_id(first_key)
    assert transport.envelope(1, second_key)["key_id"] == fx.key_id(second_key) != fx.key_id(first_key)
    await client.close()


@pytest.mark.parametrize(
    ("prepare", "code"),
    [
        (lambda pair: None, "DELEGATION_KEY_MISSING"),
        (lambda pair: _signing(pair, timedelta(minutes=5)), "DELEGATION_KEY_NOT_ACTIVE"),
    ],
)
async def test_a_snapshot_without_a_usable_signing_key_is_never_signed_for(
    cloud: fx.Cloud, tmp_path: Path, prepare: Any, code: str
) -> None:
    pair = fx.build_pair(cloud)
    prepare(pair)
    holder = _holder(cloud, _secrets(pair))
    holder.refresh_once()
    transport = _Transport({"ai_native_trial_ui": "true"})
    client = PlatformSwitchesClient.from_holder("https://bp.internal", holder, tmp_path, transport.client())
    with pytest.raises(CredentialError) as refused:
        await client()
    assert refused.value.code == code and transport.seen == []
    switches = RuntimeSwitches(client)
    assert await switches.refresh() is False and switches.value("ai_native_trial_ui") is None
    await client.close()


async def test_before_the_first_verified_snapshot_the_poll_fails_without_a_request(cloud: fx.Cloud, tmp_path: Path) -> None:
    holder = _holder(cloud, {})
    transport = _Transport({})
    client = PlatformSwitchesClient.from_holder("https://bp.internal", holder, tmp_path, transport.client())
    with pytest.raises(CredentialError):
        await client()
    assert transport.seen == []
    await client.close()


def test_the_answering_workload_must_present_the_target_uri() -> None:
    verify_peer(httpx.Response(200), None)
    with pytest.raises(ValueError, match="peer workload identity mismatch"):
        verify_peer(httpx.Response(200), fx.BP_URI)


# -- the lifespan ---------------------------------------------------------------------------------------------------


class _FakeHolder:
    refreshable = True

    def __init__(self) -> None:
        self.refreshed = 0

    def refresh_once(self) -> bool:
        self.refreshed += 1
        return True

    async def run(self, stop: asyncio.Event) -> None:
        await stop.wait()


class _FakeClient:
    def __init__(self) -> None:
        self.closed = False

    async def __call__(self) -> dict[str, str]:
        return {"ai_native_trial_ui": "true"}

    async def close(self) -> None:
        self.closed = True


async def test_the_lifespan_builds_the_switches_client_from_the_holder_when_there_is_no_credentials_folder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main_module, "connect_temporal_client", AsyncMock(side_effect=ValueError("unavailable")))
    monkeypatch.setenv("TEMPORAL_STARTUP_ATTEMPTS", "1")
    for name in ("Scheduler__Enabled", "WAOOAW_WORKLOAD_CREDENTIALS", "AIR_TRANSCRIPTION_BASE_URL", "AI_NATIVE_TRIAL_UI"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("BP_REAL_WORK_BASE_URL", "https://bp.internal")
    holder, client = _FakeHolder(), _FakeClient()
    built: list[tuple[str, object]] = []

    def from_holder(cls: object, base_url: str, given: object, *_rest: object) -> _FakeClient:
        built.append((base_url, given))
        return client

    monkeypatch.setattr(app.state, "workload_credentials", holder, raising=False)
    monkeypatch.setattr(main_module.PlatformSwitchesClient, "from_holder", classmethod(from_holder))
    async with lifespan(app):
        assert built == [("https://bp.internal", holder)]
        assert switch_is_on(app.state.runtime_switches, "ai_native_trial_ui", {}) is True
    assert holder.refreshed == 1 and client.closed is True


async def test_the_lifespan_builds_no_switches_client_without_a_business_platform_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main_module, "connect_temporal_client", AsyncMock(side_effect=ValueError("unavailable")))
    monkeypatch.setenv("TEMPORAL_STARTUP_ATTEMPTS", "1")
    for name in ("Scheduler__Enabled", "BP_REAL_WORK_BASE_URL", "WAOOAW_WORKLOAD_CREDENTIALS", "AIR_TRANSCRIPTION_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(app.state, "workload_credentials", _FakeHolder(), raising=False)
    monkeypatch.setattr(
        main_module.PlatformSwitchesClient, "from_holder", classmethod(lambda *_args: pytest.fail("no address, no client"))
    )
    async with lifespan(app):
        assert app.state.runtime_switches.value("ai_native_trial_ui") is None
