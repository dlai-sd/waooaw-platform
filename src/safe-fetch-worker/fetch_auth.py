"""Caller authentication of the fetch worker: a PR-signed asymmetric service token, verified with a public key held as configuration."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §1a U3a (conditions of the bounded JWT-only exception)
# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 (How PR calls it) and 4.2 item 2.3
# Constitutional basis: C-041, C-062, C-063
# NOTE: the choice of JWT-only over mutual TLS is the Security Architect's and the Enterprise Architect's (R111 stop condition). This code
# verifies the token and is inert until the worker is deployed, which the Founder has not authorised.
from __future__ import annotations

import base64
import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

AUDIENCE = "urn:waooaw:service:safe-fetch-worker"
MAX_LIFETIME_SECONDS = 60


class UnauthorizedError(Exception):
    """The caller has no valid token. The reason is never returned to the caller."""


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


@dataclass
class TokenVerifier:
    public_key: Ed25519PublicKey
    environment: str
    clock: Callable[[], float] = time.time
    _seen: dict[str, float] = field(default_factory=dict)

    def verify(self, token: str, url_digest: str) -> dict[str, Any]:
        """Signature, audience, environment, expiry, lifetime, URL binding and single use (the replay set is in memory per replica)."""
        try:
            header_part, payload_part, signature_part = token.split(".")
            header = json.loads(b64url_decode(header_part))
            claims = json.loads(b64url_decode(payload_part))
            if header.get("alg") != "EdDSA":
                raise UnauthorizedError
            self.public_key.verify(b64url_decode(signature_part), f"{header_part}.{payload_part}".encode("ascii"))
        except (ValueError, KeyError, InvalidSignature, TypeError) as error:
            raise UnauthorizedError from error
        now = self.clock()
        if (
            claims.get("aud") != AUDIENCE
            or claims.get("env") != self.environment
            or not isinstance(claims.get("exp"), (int, float))
            or not isinstance(claims.get("iat"), (int, float))
            or claims["exp"] <= now
            or claims["exp"] - claims["iat"] > MAX_LIFETIME_SECONDS
            or claims.get("urlDigest") != url_digest
            or not claims.get("tenant")
            or not claims.get("relationship")
            or not isinstance(claims.get("jti"), str)
        ):
            raise UnauthorizedError
        self._seen = {jti: expiry for jti, expiry in self._seen.items() if expiry > now}
        if claims["jti"] in self._seen:
            raise UnauthorizedError
        self._seen[claims["jti"]] = float(claims["exp"])
        return claims
