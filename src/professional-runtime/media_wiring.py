# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §4 and §8 (the gateway side of MediaToolHandler; WC-219 package W2)
# Constitutional basis: C-051, C-058, C-061, C-088
"""Registers MediaToolHandler for media.estimate and media.render and gives it its signed route to AI Runtime.

The image vendor and the picture switch are read live (the Founder's runtime switches overlay the environment). Nothing here holds a
vendor key: AI Runtime fetches it at call time. The reservation of the owner's allowance is a port; until the offering reservation
client exists the port answers "not reserved", so a render is refused before any spend (`reservation_missing`).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from collections.abc import Callable, Mapping
from typing import Any

import httpx

from runtime_switches import RuntimeSwitches
from tool_handlers import ToolContext, ToolHandler, ToolOutcome
from tool_handlers.media import MediaToolHandler

IMAGES_ENVIRONMENT = "DMA_MEDIA_IMAGES_ENABLED"
VENDOR_ENVIRONMENT = "MEDIA_IMAGE_VENDOR"
IMAGE_VENDOR = "GEMINI_IMAGE"
MEDIA_PATH = "/api/v1/internal/media"
SCOPE = "media:render"
_PLAIN = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.:")

Reserver = Callable[[ToolContext, dict[str, Any], dict[str, Any]], dict[str, Any]]


def _not_reserved(_context: ToolContext, _args: dict[str, Any], _estimate: dict[str, Any]) -> dict[str, Any]:
    return {"status": "NOT_RESERVED", "reason": "RESERVATION_MISSING"}


class AirMediaGateway:
    """The signed route to AI Runtime's media job (the same service credential as the voice transcription route)."""

    def __init__(self, base_url: str, secret: str, client: httpx.Client, reserver: Reserver | None = None) -> None:
        self._base_url = base_url.rstrip("/")
        self._secret = secret
        self._client = client
        self._reserver = reserver or _not_reserved

    def _token(self) -> str:
        def encode(value: bytes) -> str:
            return base64.urlsafe_b64encode(value).rstrip(b"=").decode()

        header = encode(b'{"alg":"HS256","typ":"JWT"}')
        claims = {"iss": "professional-runtime", "sub": "professional-runtime", "aud": "ai-runtime", "scope": SCOPE}
        payload = encode(json.dumps({**claims, "exp": int(time.time()) + 30}, separators=(",", ":")).encode())
        signature = encode(hmac.new(self._secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
        return f"{header}.{payload}.{signature}"

    def _post(self, name: str, body: dict[str, Any]) -> dict[str, Any]:
        response = self._client.post(
            f"{self._base_url}{MEDIA_PATH}/{name}", json=body, headers={"Authorization": f"Bearer {self._token()}"}
        )
        response.raise_for_status()
        answer = response.json()
        if not isinstance(answer, dict):
            raise ValueError("media route answered with something other than an object")
        return answer

    @staticmethod
    def _identity(context: ToolContext, args: dict[str, Any]) -> tuple[dict[str, str], dict[str, Any]]:
        clean = dict(args)
        request_id = str(clean.pop("toolRequestId", ""))
        identity = {
            "tenantId": context.tenant_ref,
            "relationshipId": context.relationship_id,
            "invocationId": context.invocation_id,
            "toolRequestId": f"{context.step_number}-{request_id}",
        }
        return identity, clean

    def scanner_healthy(self, context: ToolContext) -> bool:
        return self._post("health", {}).get("healthy") is True

    def estimate(self, context: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
        identity, clean = self._identity(context, args)
        return self._post("estimate", {"identity": identity, "args": clean})

    def reserve(self, context: ToolContext, args: dict[str, Any], estimate: dict[str, Any]) -> dict[str, Any]:
        return self._reserver(context, args, estimate)

    def render(self, context: ToolContext, args: dict[str, Any], receipt: dict[str, Any]) -> dict[str, Any]:
        identity, clean = self._identity(context, args)
        sent = {"status": receipt.get("status"), "reservationId": receipt.get("reservationId", "")}
        return self._post("render", {"identity": identity, "args": clean, "receipt": sent})


class SwitchedMediaToolHandler:
    """MediaToolHandler behind the live switches: pictures off answers not_enabled and no vendor answers vendor_not_enabled."""

    def __init__(self, port: AirMediaGateway, switches: RuntimeSwitches, environment: Mapping[str, str]) -> None:
        self._inner = MediaToolHandler(port, enabled=True)
        self._live = switches.overlay(environment)

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        if self._live.get(IMAGES_ENVIRONMENT, "").strip().lower() != "true":
            return ToolOutcome.refused("not_enabled")
        if self._live.get(VENDOR_ENVIRONMENT, "NONE").strip().upper() != IMAGE_VENDOR:
            return ToolOutcome.refused("vendor_not_enabled")
        args = dict(request.get("args", {}))
        raw_id = str(request.get("id", ""))
        # AI Runtime keys a job by (invocation, tool request): the skill's id when it is plain, otherwise its digest.
        args["toolRequestId"] = (
            raw_id
            if raw_id and len(raw_id) <= 100 and all(ch in _PLAIN for ch in raw_id)
            else hashlib.sha256(raw_id.encode()).hexdigest()[:32]
        )
        return self._inner.handle(context, {**request, "args": args})


def build_media_tool_handlers(
    environment: Mapping[str, str],
    switches: RuntimeSwitches,
    *,
    air_base_url: str | None,
    service_secret: str | None,
    client: httpx.Client | None = None,
    reserver: Reserver | None = None,
) -> dict[str, ToolHandler]:
    """Both media tools, or none while AI Runtime's address or the service credential is absent (an undeclared tool is refused)."""
    if not air_base_url or not service_secret:
        return {}
    gateway = AirMediaGateway(air_base_url, service_secret, client or httpx.Client(timeout=60.0), reserver)
    handler = SwitchedMediaToolHandler(gateway, switches, environment)
    return {"media.estimate": handler, "media.render": handler}
