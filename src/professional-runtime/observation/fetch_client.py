"""The PR-side client of the fetch worker: signs a short-lived token bound to the URL digest and returns facts only."""

# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 (How PR calls it)
# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §1a U3a (claims: audience, environment, tenant, relationship, URL digest, jti, 60 seconds)
# Constitutional basis: C-041, C-062, C-063
from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid
from collections.abc import Callable
from typing import Any, Protocol

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from observation.facts import BLOCKED_BY_SITE, HOST_BUSY, ROBOTS, TIMEOUT, WORKER_DOWN, SourceDownError

AUDIENCE = "urn:waooaw:service:safe-fetch-worker"
LIFETIME_SECONDS = 30
WORKER_REASONS = {"robots_disallowed": ROBOTS, "too_slow": TIMEOUT, "host_rate_limited": HOST_BUSY}


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


class FetchTransport(Protocol):  # pragma: no cover
    def post(self, url: str, json: dict[str, Any], headers: dict[str, str], timeout: float) -> httpx.Response: ...


class FetchWorkerClient:
    """Reaches the worker only through its private endpoint; with no endpoint configured, every call is refused locally."""

    def __init__(
        self,
        base_url: str | None,
        key: Ed25519PrivateKey,
        environment: str,
        transport: FetchTransport | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._base_url = base_url.rstrip("/") if base_url else None
        self._key = key
        self._environment = environment
        self._transport = transport or httpx.Client()
        self._clock = clock

    def token(self, url: str, tenant: str, relationship: str, purpose: str | None = None) -> str:
        now = int(self._clock())
        header = _b64(json.dumps({"alg": "EdDSA", "typ": "JWT"}, separators=(",", ":")).encode())
        claims = _b64(
            json.dumps(
                {
                    "aud": AUDIENCE,
                    "env": self._environment,
                    "tenant": tenant,
                    "relationship": relationship,
                    "urlDigest": "sha256:" + hashlib.sha256(url.encode("utf-8")).hexdigest(),
                    "jti": uuid.uuid4().hex,
                    "iat": now,
                    "exp": now + LIFETIME_SECONDS,
                    **({"purpose": purpose} if purpose else {}),
                },
                separators=(",", ":"),
            ).encode()
        )
        return f"{header}.{claims}.{_b64(self._key.sign(f'{header}.{claims}'.encode('ascii')))}"

    def read_text(self, url: str, tenant: str, relationship: str) -> dict[str, Any]:
        """The visible text of a public page for reading and quoting, through the worker's text mode (a token made for that purpose). Refusals use the
        same closed reasons as an audit."""
        if self._base_url is None:
            raise SourceDownError(WORKER_DOWN)
        try:
            response = self._transport.post(
                f"{self._base_url}/v1/read-text",
                json={"requestId": uuid.uuid4().hex, "url": url, "maxBytes": 2 * 1024 * 1024, "timeoutMs": 10000, "robots": True},
                headers={"Authorization": f"Bearer {self.token(url, tenant, relationship, 'knowledge-text')}"},
                timeout=12.0,
            )
        except httpx.TimeoutException as error:
            raise SourceDownError(TIMEOUT) from error
        except (httpx.HTTPError, OSError) as error:
            raise SourceDownError(WORKER_DOWN) from error
        if response.status_code == 429:
            raise SourceDownError(HOST_BUSY)
        if response.status_code != 200:
            raise SourceDownError(WORKER_DOWN)
        data = response.json()
        if data.get("status") != "ok":
            raise SourceDownError(reason_of(str(data.get("reason", ""))))
        return {
            "text": str(data.get("text", "")),
            "title": str(data.get("title", "")),
            "properties": [str(item) for item in data.get("properties", [])],
            "lastModified": data.get("lastModified"),
        }

    def audit(self, url: str, tenant: str, relationship: str) -> dict[str, Any]:
        if self._base_url is None:
            raise SourceDownError(WORKER_DOWN)
        try:
            response = self._transport.post(
                f"{self._base_url}/v1/fetch",
                json={"requestId": uuid.uuid4().hex, "url": url, "maxBytes": 2 * 1024 * 1024, "timeoutMs": 10000, "robots": True},
                headers={"Authorization": f"Bearer {self.token(url, tenant, relationship)}"},
                timeout=12.0,
            )
        except httpx.TimeoutException as error:
            raise SourceDownError(TIMEOUT) from error
        except (httpx.HTTPError, OSError) as error:
            raise SourceDownError(WORKER_DOWN) from error
        if response.status_code == 429:
            raise SourceDownError(HOST_BUSY)
        if response.status_code != 200:
            raise SourceDownError(WORKER_DOWN)
        data = response.json()
        if data.get("status") != "ok":
            raise SourceDownError(reason_of(str(data.get("reason", ""))))
        return {"facts": data.get("facts", []), "robots_blocked": bool(data.get("robotsBlocked"))}


def reason_of(worker_reason: str) -> str:
    """The closed read reason of a worker refusal. A hostile page keeps its own word, which the observation handler reads as hostile."""
    if worker_reason == "hostile_page":
        return worker_reason
    return WORKER_REASONS.get(worker_reason, BLOCKED_BY_SITE)
