# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.1, A.7 and A.8, Implementation Sequence step 3
# constitutional_basis: C-002, C-003, C-005, C-023, C-059, C-063, C-065

from __future__ import annotations

import socket
import ssl
import sys
import threading
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx
import pytest
import uvicorn
from digital_marketing.entrypoint import child_commands
from digital_marketing.private_server import create_employment_service_app
from runtime_contract.http import create_app, professional_runtime_workload_uri
from runtime_contract.private_listener import (
    AdapterStartupError,
    CredentialGatedProtocol,
    HotReloadTlsContext,
    private_port,
    require_credential_source,
    supervise,
)
from runtime_contract.runtime_workload_credentials import (
    SOURCE_KEYVAULT,
    STATE_READY,
    CredentialError,
    CredentialHolder,
)
from runtime_contract.workload_identity import RouteGrant

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/professional-runtime"))

import wid_pr_cloud_fixture as fx  # noqa: E402

TARGET = "domain-adapter-dma"
ADAPTER_URI = f"spiffe://{fx.TRUST_DOMAIN}/workload/domain-adapter/dma"
ADAPTER_AUDIENCE = "urn:waooaw:service:domain-adapter:dma"
PROBE_GRANT = {
    "caller": "business-platform",
    "target": TARGET,
    "method": "GET",
    "route": "/internal/v1/service-link",
    "operation": "probeServiceLink",
    "contract_major": 1,
}


class FakeVault:
    def __init__(self, cloud: fx.Cloud, usages: list[Any]) -> None:
        self.available = True
        leaf_key, leaf = cloud.issue(ADAPTER_URI, usages)
        _, _, delegation = cloud.delegation()
        trust = cloud.trust_bundle(100, [delegation])
        trust["manifest"]["workloads"][TARGET] = {"identity_uri": ADAPTER_URI, "audience": ADAPTER_AUDIENCE}
        trust["manifest"]["route_grants"] = [PROBE_GRANT]
        self.secrets = {
            "wid-trust-bundle": fx.text(fx.sign(trust, cloud.intermediate_key)),
            f"wid-bundle-{TARGET}": fx.text(cloud.workload_bundle(100, leaf_key, leaf, uri=ADAPTER_URI, workload=TARGET)),
        }

    def get_secret(self, name: str) -> str:
        if not self.available:
            raise CredentialError("VAULT_UNAVAILABLE")
        return self.secrets[name]


def _holder(vault: FakeVault, cloud: fx.Cloud) -> CredentialHolder:
    return CredentialHolder(
        SOURCE_KEYVAULT,
        TARGET,
        cloud.trust_domain,
        environment=cloud.environment,
        reader=vault,  # type: ignore[arg-type]
    )


def test_server_authentication_alone_is_enough_for_the_adapter_leaf_and_it_carries_the_probe_grant() -> None:
    cloud = fx.new_cloud()
    holder = _holder(FakeVault(cloud, [fx.SERVER]), cloud)

    assert holder.refresh_once() is True

    snapshot = holder.current()
    assert snapshot is not None
    assert holder.state() == STATE_READY
    assert snapshot.identity_uri == ADAPTER_URI
    assert snapshot.audience == ADAPTER_AUDIENCE
    assert snapshot.grants == {RouteGrant(fx.BP_URI, ADAPTER_AUDIENCE, "GET", "/internal/v1/service-link", "probeServiceLink", 1)}


def test_a_leaf_without_server_authentication_is_never_loaded() -> None:
    cloud = fx.new_cloud()
    holder = _holder(FakeVault(cloud, [fx.CLIENT]), cloud)

    assert holder.refresh_once() is False

    assert holder.current() is None
    assert holder.status()["lastReason"] == "LEAF_USAGE_INVALID"


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _client_files(cloud: fx.Cloud, directory: Path) -> tuple[Path, Path]:
    key, certificate = cloud.issue(fx.BP_URI, [fx.CLIENT])
    certificate_file = directory / "client-cert.pem"
    key_file = directory / "client-key.pem"
    certificate_file.write_text(fx.pem(certificate, cloud.intermediate), encoding="ascii")
    key_file.write_text(fx.key_pem(key), encoding="ascii")
    return certificate_file, key_file


def test_private_listener_refuses_every_connection_until_a_credential_loads_and_picks_up_the_swap(tmp_path: Path) -> None:
    from runtime_contract import runtime_workload_credentials as credentials

    cloud = fx.new_cloud()
    vault = FakeVault(cloud, [fx.SERVER])
    vault.available = False
    holder = _holder(vault, cloud)
    credentials.register_holder(holder)
    tls = HotReloadTlsContext(holder, tmp_path)
    holder.subscribe(tls.install)
    port = _free_port()
    config = uvicorn.Config(
        create_employment_service_app(holder), host="127.0.0.1", port=port, http=CredentialGatedProtocol, log_level="warning"
    )
    config.load()
    config.ssl = tls.context
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)
    assert server.started
    certificate_file, key_file = _client_files(cloud, tmp_path)

    def client() -> httpx.Client:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.load_verify_locations(cadata=fx.pem(cloud.root, cloud.intermediate))
        context.load_cert_chain(str(certificate_file), str(key_file))
        return httpx.Client(verify=context)

    try:
        with pytest.raises(httpx.TransportError), client() as unloaded:
            unloaded.get(f"https://127.0.0.1:{port}/internal/v1/service-link")

        vault.available = True
        assert holder.refresh_once() is True
        with client() as loaded:
            response = loaded.get(
                f"https://127.0.0.1:{port}/internal/v1/service-link", headers={"X-Correlation-ID": fx.TRUST_DOMAIN}
            )
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        credentials.register_holder(None)

    assert response.status_code == 200
    assert response.json()["peer_identity_uri"] == fx.BP_URI


def test_creating_the_plain_app_without_a_professional_runtime_identity_setting_is_a_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from digital_marketing.adapter import create_adapter

    monkeypatch.delenv("PR_WORKLOAD_URI", raising=False)
    monkeypatch.delenv("WAOOAW_WID_TRUST_DOMAIN", raising=False)

    with pytest.raises(RuntimeError, match="PR_WORKLOAD_URI or WAOOAW_WID_TRUST_DOMAIN is required"):
        create_app(create_adapter())


def test_professional_runtime_identity_is_explicit_or_derived_from_the_trust_domain_and_never_demo_by_default() -> None:
    assert professional_runtime_workload_uri({"PR_WORKLOAD_URI": "spiffe://x.y/workload/professional-runtime"}) == (
        "spiffe://x.y/workload/professional-runtime"
    )
    assert professional_runtime_workload_uri({"WAOOAW_WID_TRUST_DOMAIN": "uat.waooaw.internal"}) == (
        "spiffe://uat.waooaw.internal/workload/professional-runtime"
    )
    with pytest.raises(RuntimeError):
        professional_runtime_workload_uri({})


@pytest.mark.parametrize(
    "environ",
    [
        {"WAOOAW_WID_ENVIRONMENT": "demo"},
        {"WAOOAW_WID_ENVIRONMENT": "uat", "WAOOAW_WID_SOURCE": "directory"},
        {"WAOOAW_WID_ENVIRONMENT": "prod", "WAOOAW_WID_SOURCE": "file"},
        {"CONTAINER_APP_NAME": "ca-demo-dma"},
    ],
)
def test_cloud_adapter_refuses_to_start_unless_the_credential_source_is_keyvault(environ: dict[str, str]) -> None:
    with pytest.raises(AdapterStartupError, match="WAOOAW_WID_SOURCE must be keyvault"):
        require_credential_source(environ)
    with pytest.raises(AdapterStartupError):
        child_commands(environ)


def test_local_and_keyvault_sources_are_accepted() -> None:
    require_credential_source({})
    require_credential_source({"WAOOAW_WID_ENVIRONMENT": "ci", "WAOOAW_WID_SOURCE": "directory"})
    require_credential_source({"WAOOAW_WID_ENVIRONMENT": "demo", "WAOOAW_WID_SOURCE": "keyvault"})


def test_entrypoint_runs_both_listeners_in_cloud_and_only_the_plain_one_without_local_credentials() -> None:
    cloud = child_commands({"WAOOAW_WID_ENVIRONMENT": "demo", "WAOOAW_WID_SOURCE": "keyvault"})
    local_without = child_commands({})
    local_with = child_commands({"WAOOAW_WORKLOAD_CREDENTIALS": "/credentials"})

    assert len(cloud) == 2 and "uvicorn" in cloud[0] and cloud[1][-1] == "digital_marketing.private_server"
    assert len(local_without) == 1 and "8443" in local_without[0]
    assert len(local_with) == 2
    assert "digital_marketing.private_server" in local_with[1]


def test_private_port_defaults_to_8444_and_rejects_invalid_values() -> None:
    assert private_port({}) == 8444
    assert private_port({"DMA_PRIVATE_PORT": "9444"}) == 9444
    for invalid in ("abc", "0", "70000"):
        with pytest.raises(AdapterStartupError):
            private_port({"DMA_PRIVATE_PORT": invalid})


class FakeChild:
    def __init__(self, exits_after: int | None = None, status: int = 0) -> None:
        self.polls = 0
        self.exits_after = exits_after
        self.status = status
        self.terminated = False

    def poll(self) -> int | None:
        self.polls += 1
        if self.terminated:
            return 0
        return self.status if self.exits_after is not None and self.polls > self.exits_after else None

    def terminate(self) -> None:
        self.terminated = True

    def kill(self) -> None:
        self.terminated = True

    def wait(self, timeout: float | None = None) -> int:
        return 0


@pytest.mark.parametrize("failing_index", [0, 1])
def test_the_process_exits_when_either_listener_stops(failing_index: int) -> None:
    children = [FakeChild(), FakeChild()]
    children[failing_index] = FakeChild(exits_after=2, status=3)
    spawned = iter(children)

    def spawn(_command: Sequence[str]) -> FakeChild:
        return next(spawned)

    status = supervise([["plain"], ["private"]], spawn=spawn, sleep=lambda _seconds: None)

    assert status == 3
    assert all(child.terminated for child in children if child is not children[failing_index])


def test_a_clean_listener_exit_is_still_a_failure_of_the_container() -> None:
    children = [FakeChild(exits_after=0, status=0), FakeChild()]
    spawned = iter(children)

    assert supervise([["plain"], ["private"]], spawn=lambda _command: next(spawned), sleep=lambda _seconds: None) == 1
    assert children[1].terminated
