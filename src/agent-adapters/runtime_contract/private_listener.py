"""Private mutual-TLS listener and two-listener supervision for a domain adapter container."""

# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.1 and A.8; ADR-046 sections 3.1, 3.2, 4.1, 10.1 and Amendment 1 (cloud credential delivery)
# Constitutional basis: C-001, C-026, C-059, C-063, C-083, C-084, C-085

from __future__ import annotations

import asyncio
import logging
import os
import ssl
import subprocess
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from pathlib import Path
from typing import Protocol

import uvicorn
from cryptography import x509
from fastapi import FastAPI

from .mtls_protocol import MutualTlsH11Protocol
from .runtime_workload_credentials import (
    SOURCE_DIRECTORY,
    SOURCE_KEYVAULT,
    TARGET_WORKLOAD,
    CredentialHolder,
    CredentialSnapshot,
    authenticate_peer,
    credential_holder_from_environment,
    register_holder,
    shared_holder,
)

logger = logging.getLogger(__name__)

DEFAULT_KEY_TMPFS = "/dev/shm"  # noqa: S108
DEFAULT_PRIVATE_PORT = 8444
SOURCE_VARIABLE = "WAOOAW_WID_SOURCE"
CLOUD_ENVIRONMENTS = frozenset({"demo", "uat", "prod"})
POLL_SECONDS = 0.5
TERMINATE_GRACE_SECONDS = 10.0


class AdapterStartupError(RuntimeError):
    """A deterministic start-up configuration fault; the message never carries a value."""


def credential_source(environ: Mapping[str, str] | None = None) -> str:
    env = os.environ if environ is None else environ
    return env.get(SOURCE_VARIABLE, SOURCE_DIRECTORY).strip().lower() or SOURCE_DIRECTORY


def is_cloud_environment(environ: Mapping[str, str] | None = None) -> bool:
    env = os.environ if environ is None else environ
    return env.get("WAOOAW_WID_ENVIRONMENT", "").strip().lower() in CLOUD_ENVIRONMENTS or bool(env.get("CONTAINER_APP_NAME"))


def require_credential_source(environ: Mapping[str, str] | None = None) -> None:
    """A cloud adapter must load its credential from Key Vault; the directory source is for development, CI and compose."""
    if is_cloud_environment(environ) and credential_source(environ) != SOURCE_KEYVAULT:
        raise AdapterStartupError(f"{SOURCE_VARIABLE} must be {SOURCE_KEYVAULT} in a cloud environment")


def private_port(environ: Mapping[str, str] | None = None) -> int:
    env = os.environ if environ is None else environ
    raw = env.get("DMA_PRIVATE_PORT", "").strip() or str(DEFAULT_PRIVATE_PORT)
    try:
        port = int(raw)
    except ValueError as exc:
        raise AdapterStartupError("DMA_PRIVATE_PORT must be a port number") from exc
    if not 1 <= port <= 65535:
        raise AdapterStartupError("DMA_PRIVATE_PORT must be a port number")
    return port


def private_listener_enabled(environ: Mapping[str, str] | None = None) -> bool:
    """Cloud and Key Vault deployments always run the private listener; the directory source needs delivered credentials."""
    env = os.environ if environ is None else environ
    return credential_source(env) == SOURCE_KEYVAULT or bool(env.get("WAOOAW_WORKLOAD_CREDENTIALS"))


class CredentialGatedProtocol(MutualTlsH11Protocol):
    """Refuse every connection unless the current snapshot is live and the peer chains to the CURRENT bundle roots."""

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        holder = shared_holder()
        ssl_object = transport.get_extra_info("ssl_object")
        peer_certificate = ssl_object.getpeercert(binary_form=True) if ssl_object is not None else None
        try:
            if holder is None or not peer_certificate:
                raise ValueError("no credential or peer certificate")
            authenticate_peer(holder, x509.load_der_x509_certificate(peer_certificate))
        except Exception:
            logger.warning("private_listener connection_refused reason=PEER_OR_CREDENTIAL_REJECTED")
            transport.close()
            return
        super().connection_made(transport)


class HotReloadTlsContext:
    """Server SSLContext whose certificate chain is swapped in place from verified snapshots, via tmpfs only."""

    def __init__(self, holder: CredentialHolder, key_directory: Path) -> None:
        self.holder = holder
        self.key_directory = key_directory
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.context.verify_mode = ssl.CERT_REQUIRED
        self.context.sni_callback = self._refuse_when_unavailable
        self._roots: set[str] = set()

    def _refuse_when_unavailable(self, _ssl_object: object, _server_name: str | None, _context: object) -> int | None:
        if self.holder.current() is None:
            return ssl.ALERT_DESCRIPTION_HANDSHAKE_FAILURE
        return None

    def install(self, snapshot: CredentialSnapshot) -> None:
        if snapshot.ca_bundle_pem not in self._roots:
            self.context.load_verify_locations(cadata=snapshot.ca_bundle_pem)
            self._roots.add(snapshot.ca_bundle_pem)
        if not self.key_directory.is_dir():
            raise RuntimeError("private key tmpfs directory is unavailable")
        descriptor, name = tempfile.mkstemp(prefix="wid-", suffix=".pem", dir=self.key_directory)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(snapshot.tls_key_pem)
                handle.write(b"\n")
                handle.write(snapshot.tls_chain_pem.encode("ascii"))
            self.context.load_cert_chain(name)
        finally:
            with suppress(FileNotFoundError):
                Path(name).unlink()
        logger.info("private_listener certificate_loaded serial_digest=%s", snapshot.serial_digest)


def private_listener_config(
    app: FastAPI,
    environ: Mapping[str, str] | None = None,
) -> uvicorn.Config:
    env = os.environ if environ is None else environ
    host = env.get("DMA_PRIVATE_HOST", "0.0.0.0")  # noqa: S104
    port = private_port(env)
    if credential_source(env) == SOURCE_KEYVAULT:
        return uvicorn.Config(app, host=host, port=port, http=CredentialGatedProtocol, log_level="info")
    credentials = Path(env["WAOOAW_WORKLOAD_CREDENTIALS"])
    workload = credentials / "workloads" / TARGET_WORKLOAD
    return uvicorn.Config(
        app,
        host=host,
        port=port,
        http=MutualTlsH11Protocol,
        ssl_keyfile=str(workload / "tls-key.pem"),
        ssl_certfile=str(workload / "tls-cert.pem"),
        ssl_ca_certs=str(credentials / "trust" / "ca-bundle.pem"),
        ssl_cert_reqs=ssl.CERT_REQUIRED,
        ssl_version=ssl.PROTOCOL_TLS_SERVER,
        log_level="info",
    )


def run_private_listener(
    build_app: Callable[[CredentialHolder], FastAPI],
    environ: Mapping[str, str] | None = None,
) -> None:
    """Serve the employment application with mandatory mutual TLS; with no credential loaded every connection is refused."""
    env = os.environ if environ is None else environ
    require_credential_source(env)
    holder = credential_holder_from_environment(env)
    if holder is None:
        raise AdapterStartupError("no workload credential source is configured for the private listener")
    register_holder(holder)
    config = private_listener_config(build_app(holder), env)
    # uvicorn creates Config.ssl only inside load(), so it must not be read before this call.
    config.load()
    if config.ssl is None and credential_source(env) == SOURCE_KEYVAULT:
        tls = HotReloadTlsContext(holder, Path(env.get("WAOOAW_WID_KEY_TMPFS", DEFAULT_KEY_TMPFS)))
        holder.subscribe(tls.install)
        config.ssl = tls.context
    if config.ssl is None:
        raise AdapterStartupError("the private listener requires TLS")
    config.ssl.minimum_version = ssl.TLSVersion.TLSv1_2
    uvicorn.Server(config).run()


class Child(Protocol):
    def poll(self) -> int | None: ...

    def terminate(self) -> None: ...

    def kill(self) -> None: ...

    def wait(self, timeout: float | None = None) -> int: ...


Spawn = Callable[[Sequence[str]], Child]


def spawn_process(command: Sequence[str]) -> Child:
    return subprocess.Popen(command)  # noqa: S603


def _stop(children: Sequence[Child]) -> None:
    for child in children:
        if child.poll() is None:
            child.terminate()
    deadline = time.monotonic() + TERMINATE_GRACE_SECONDS
    for child in children:
        try:
            child.wait(timeout=max(0.0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def supervise(
    commands: Sequence[Sequence[str]],
    spawn: Spawn = spawn_process,
    sleep: Callable[[float], None] = time.sleep,
    terminated: Callable[[], bool] = lambda: False,
) -> int:
    """Run all children; the first exit (or a termination request) stops the rest and yields a non-zero status."""
    children = [spawn(command) for command in commands]
    try:
        while True:
            if terminated():
                logger.info("entrypoint termination_requested")
                return 143
            exited = [status for status in (child.poll() for child in children) if status is not None]
            if exited:
                logger.error("entrypoint child_exited status=%s", exited[0])
                return exited[0] or 1
            sleep(POLL_SECONDS)
    finally:
        _stop(children)
