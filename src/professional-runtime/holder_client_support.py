# Implements: work-contracts/WC-220-ai-native-trial.md (D2: Business Platform clients built from the Key Vault credential holder)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Constitutional basis: C-059, C-063, C-083
# Constitutional basis: C-001, C-059, C-101
"""What an outbound workload client needs from the credential holder instead of a credentials folder.

In Key Vault mode there is no folder: the verified snapshot carries the signing key, the client certificate chain, the trust roots and the
manifest. Every request reads the holder's current snapshot, so a rotated credential is used without a restart. Nothing here relaxes a rule
the folder form applies: the delegation key must be ECDSA or Ed25519, the audience is the target workload's own, and the key must be active.
"""

from __future__ import annotations

import logging
import os
import ssl
import tempfile
import time
from collections.abc import Mapping
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import httpx
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from runtime_workload_credentials import CredentialError, CredentialHolder, CredentialSnapshot
from workload_identity import DelegationPrivateKey, certificate_uris

logger = logging.getLogger(__name__)

DEFAULT_KEY_TMPFS = "/dev/shm"  # noqa: S108


@dataclass(frozen=True)
class SigningIdentity:
    """Who signs and for whom, at one moment: the caller, its published key id, the target audience and (Key Vault form) the target's workload URI."""

    issuer_uri: str
    key_id: str
    audience: str
    private_key: DelegationPrivateKey
    peer_uri: str | None = None


def delegation_private_key(pem: bytes) -> DelegationPrivateKey:
    private_key = load_pem_private_key(pem, password=None)
    if not isinstance(private_key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
        raise ValueError("PR delegation key must be ECDSA or Ed25519")
    return private_key


def signing_identity(holder: CredentialHolder, target_workload: str) -> SigningIdentity:
    """The identity from the holder's current snapshot; a missing or expired snapshot, or an inactive key, raises and the caller keeps what it has."""
    snapshot = holder.current()
    if snapshot is None:
        raise CredentialError("CREDENTIAL_UNAVAILABLE")
    if snapshot.delegation_key_pem is None or snapshot.delegation_key_id is None:
        raise CredentialError("DELEGATION_KEY_MISSING")
    if time.time() < snapshot.delegation_activate_after:
        raise CredentialError("DELEGATION_KEY_NOT_ACTIVE")
    target = snapshot.manifest.get("workloads", {}).get(target_workload)
    if not isinstance(target, Mapping) or not target.get("audience") or not target.get("identity_uri"):
        raise CredentialError("MANIFEST_INVALID")
    return SigningIdentity(
        snapshot.identity_uri,
        snapshot.delegation_key_id,
        str(target["audience"]),
        delegation_private_key(snapshot.delegation_key_pem),
        str(target["identity_uri"]),
    )


class HotReloadClientTls:
    """Client SSLContext whose chain and roots follow verified snapshots; the private key touches tmpfs only."""

    def __init__(self, holder: CredentialHolder, key_directory: Path | None = None) -> None:
        self.key_directory = key_directory or Path(os.getenv("WAOOAW_WID_KEY_TMPFS", DEFAULT_KEY_TMPFS))
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        # Cloud leaves carry a URI SAN and no host name, so the peer is matched by workload URI after the handshake (verify_peer).
        self.context.check_hostname = False
        self.context.verify_mode = ssl.CERT_REQUIRED
        self._roots: set[str] = set()
        holder.subscribe(self.install)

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
        logger.info("client_tls certificate_loaded serial_digest=%s", snapshot.serial_digest)


def holder_async_client(tls: HotReloadClientTls, timeout: float = 15.0) -> httpx.AsyncClient:
    """An async client on the hot-reloaded context: no redirects, no proxy from the environment."""
    return httpx.AsyncClient(verify=tls.context, timeout=timeout, follow_redirects=False, trust_env=False)


def holder_sync_client(tls: HotReloadClientTls, timeout: float = 15.0) -> httpx.Client:
    """The synchronous twin, for the billing client that is called from worker threads."""
    return httpx.Client(verify=tls.context, timeout=timeout, follow_redirects=False, trust_env=False)


def verify_peer(response: httpx.Response, expected_peer: str | None) -> None:
    """The answering workload must present exactly the target's URI SAN; with no expected peer (folder form) the host name check already ran."""
    if expected_peer is None:
        return
    stream = response.extensions.get("network_stream")
    ssl_object = stream.get_extra_info("ssl_object") if stream is not None else None
    # Positional on purpose: httpcore's sync stream hands back the raw C-level socket object, which refuses keyword arguments.
    der = ssl_object.getpeercert(True) if ssl_object is not None else None
    if not der or certificate_uris(x509.load_der_x509_certificate(der)) != [expected_peer]:
        raise ValueError("peer workload identity mismatch")
