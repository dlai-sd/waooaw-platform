# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (package W2, Founder runtime switches, WC-219 session addition 1)
# Constitutional basis: C-059, C-063, C-088
"""The Founder's runtime switches as Professional Runtime sees them: the environment value, overlaid by a 15 second poll of Business Platform.

A failed poll keeps the last good answer, or the environment value when there has been none: it never invents a value and never turns
anything on. A value that is not exactly one of the closed words is ignored. No secret is part of any value.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import ssl
import time
from collections.abc import Awaitable, Callable, Iterator, Mapping
from pathlib import Path
from typing import Final
from uuid import uuid4

import httpx
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from workload_identity import DelegatedContext, DelegationPrivateKey, sign_delegated_context

logger = logging.getLogger(__name__)

POLL_SECONDS: Final = 15.0
SWITCHES_ROUTE: Final = "/internal/v1/switches"
SWITCHES_OPERATION: Final = "readSwitches"
SWITCHES_PURPOSE: Final = "PLATFORM_SWITCHES_READ"
# The live switches (feature_settings key -> the environment names this service reads them under).
SWITCH_ENVIRONMENT: Final[dict[str, tuple[str, ...]]] = {
    "dma_scheduler_enabled": ("Scheduler__Enabled", "DMA_SCHEDULER_ENABLED"),
    "dma_policy_checks_enabled": ("DMA_POLICY_CHECKS_ENABLED",),
    "dma_media_images_enabled": ("DMA_MEDIA_IMAGES_ENABLED",),
    "dma_media_uploads_enabled": ("DMA_MEDIA_UPLOADS_ENABLED",),
    "dma_media_image_vendor": ("MEDIA_IMAGE_VENDOR",),
    "ai_native_trial_ui": ("AI_NATIVE_TRIAL_UI",),
    "trial_planner_enabled": ("TRIAL_PLANNER_ENABLED",),
    "trial_spend_enabled": ("TRIAL_SPEND_ENABLED",),
    "trial_observation_enabled": ("TRIAL_OBSERVATION_ENABLED",),
    "trial_model_pass_enabled": ("TRIAL_MODEL_PASS_ENABLED",),
}
CLOSED_WORDS: Final[dict[str, tuple[str, ...]]] = {
    "dma_media_image_vendor": ("NONE", "GEMINI_IMAGE"),
}
BOOLEAN_WORDS: Final = ("true", "false")

Fetch = Callable[[], Awaitable[Mapping[str, str]]]


def switch_is_on(switches: object, key: str, environ: Mapping[str, str] | None = None) -> bool:
    """A Founder switch is on only when its polled runtime value, else its environment value, is exactly "true". An absent value, an unreadable
    poll and any other word are off, so with no value anywhere the delivered behaviour is unchanged (WC220-R056)."""
    value = switches.value(key) if switches is not None and hasattr(switches, "value") else None  # type: ignore[attr-defined]
    if value is None and environ is not None:
        value = next((environ[name] for name in SWITCH_ENVIRONMENT.get(key, ()) if name in environ), None)
    return value == "true"


def acceptable(key: str, value: object) -> bool:
    """Only a known key with exactly one of its closed words is read; everything else is ignored."""
    if key not in SWITCH_ENVIRONMENT or not isinstance(value, str):
        return False
    return value in CLOSED_WORDS.get(key, BOOLEAN_WORDS)


class RuntimeSwitches:
    def __init__(self, fetch: Fetch | None = None) -> None:
        self._fetch = fetch
        self._values: dict[str, str] = {}
        self.failures = 0

    async def refresh(self) -> bool:
        if self._fetch is None:
            return False
        try:
            raw = await self._fetch()
        except Exception as error:  # keep what we have: the environment value, or the last answer
            self.failures += 1
            logger.warning("runtime switches unavailable: %s", type(error).__name__)
            return False
        self._values = {key: value for key, value in raw.items() if acceptable(key, value)}
        self.failures = 0
        return True

    def value(self, key: str) -> str | None:
        return self._values.get(key)

    def overlay(self, base: Mapping[str, str]) -> Mapping[str, str]:
        return EnvironmentOverlay(base, self)

    async def run(self, stop: asyncio.Event, interval: float = POLL_SECONDS) -> None:
        while not stop.is_set():
            await self.refresh()
            try:
                await asyncio.wait_for(stop.wait(), timeout=interval)
            except TimeoutError:
                pass


class EnvironmentOverlay(Mapping[str, str]):
    """The environment, with each live switch read through the latest runtime value; every other name is the environment's own."""

    def __init__(self, base: Mapping[str, str], switches: RuntimeSwitches) -> None:
        self._base = base
        self._switches = switches
        self._names = {name: key for key, names in SWITCH_ENVIRONMENT.items() for name in names}

    def __getitem__(self, name: str) -> str:
        key = self._names.get(name)
        if key is not None and (value := self._switches.value(key)) is not None:
            return value
        return self._base[name]

    def __iter__(self) -> Iterator[str]:
        seen = set(self._base)
        yield from seen
        for name, key in self._names.items():
            if name not in seen and self._switches.value(key) is not None:
                yield name

    def __len__(self) -> int:
        return sum(1 for _ in self)


class PlatformSwitchesClient:
    """The workload-signed read of the effective switch values (the caller identity is the same as the other internal clients)."""

    def __init__(
        self,
        base_url: str,
        client: httpx.AsyncClient,
        issuer_uri: str,
        key_id: str,
        audience: str,
        private_key: DelegationPrivateKey,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = client
        self._issuer_uri = issuer_uri
        self._key_id = key_id
        self._audience = audience
        self._private_key = private_key

    @classmethod
    def from_credentials(cls, base_url: str, credentials: Path) -> PlatformSwitchesClient:
        manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
        caller = manifest["workloads"]["professional-runtime"]
        target = manifest["workloads"]["business-platform"]
        workload = credentials / "workloads" / "professional-runtime"
        private_key = load_pem_private_key((workload / "delegation-key.pem").read_bytes(), password=None)
        if not isinstance(private_key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
            raise ValueError("PR delegation key must be ECDSA or Ed25519")
        tls = ssl.create_default_context(cafile=str(credentials / "trust" / "ca-bundle.pem"))
        tls.load_cert_chain(str(workload / "tls-cert.pem"), str(workload / "tls-key.pem"))
        client = httpx.AsyncClient(verify=tls, timeout=10.0, follow_redirects=False, trust_env=False)
        return cls(base_url, client, caller["identity_uri"], caller["delegation_key_id"], target["audience"], private_key)

    async def __call__(self) -> Mapping[str, str]:
        body = b"{}"
        command = str(uuid4())
        now = int(time.time())
        context = DelegatedContext(
            schema_version="1.0",
            key_id=self._key_id,
            issuer_uri=self._issuer_uri,
            target_audience=self._audience,
            method="POST",
            route=SWITCHES_ROUTE,
            operation=SWITCHES_OPERATION,
            contract_major=1,
            actor_subject=self._issuer_uri,
            actor_source="WORKLOAD",
            effective_role="WORKLOAD",
            tenant_id="platform",
            relationship_id="platform-switches",
            purpose=SWITCHES_PURPOSE,
            subject_reference="platform-switches",
            request_digest=hashlib.sha256(body).hexdigest(),
            command_id=command,
            idempotency_key=None,
            expected_versions={},
            issued_at=now,
            not_before=now,
            expires_at=now + 60,
            envelope_id=str(uuid4()),
            correlation_id=command,
        )
        response = await self._client.post(
            f"{self._base_url}{SWITCHES_ROUTE}",
            content=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {sign_delegated_context(context, self._private_key)}",
                "X-Correlation-ID": command,
            },
        )
        response.raise_for_status()
        values = response.json().get("values")
        if not isinstance(values, dict):
            raise ValueError("platform switches reply has no values")
        return {str(key): value for key, value in values.items() if isinstance(value, str)}

    async def close(self) -> None:
        await self._client.aclose()
