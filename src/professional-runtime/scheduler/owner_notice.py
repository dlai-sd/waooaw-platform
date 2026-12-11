# Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §6, §8 (the declarer the scheduler tells a slip through; WC217-R200)
# Constitutional basis: C-023, C-049, C-059, C-063, ADR-046
"""Builds the owner-notice declarer from the runtime's workload credentials. It carries no class and no channel: Business Platform's policy chooses both."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from owner_notifications import NotificationDeclarer, OwnerNotificationClient, alert_transport


def build_owner_notification_declarer(
    base_url: str, credentials: Path, client: httpx.AsyncClient | None = None
) -> NotificationDeclarer:
    manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
    caller = manifest["workloads"]["professional-runtime"]
    target = manifest["workloads"]["business-platform"]
    workload = credentials / "workloads" / "professional-runtime"
    private_key = load_pem_private_key((workload / "delegation-key.pem").read_bytes(), password=None)
    if not isinstance(private_key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
        raise ValueError("PR delegation key must be ECDSA or Ed25519")
    http = client or httpx.AsyncClient(
        verify=str(credentials / "trust" / "ca-bundle.pem"),
        cert=(str(workload / "tls-cert.pem"), str(workload / "tls-key.pem")),
        timeout=15.0,
    )
    transport = alert_transport(
        base_url=base_url,
        client=http,
        issuer_uri=caller["identity_uri"],
        key_id=caller["delegation_key_id"],
        audience=target["audience"],
        private_key=private_key,
    )
    return NotificationDeclarer(OwnerNotificationClient(transport))
