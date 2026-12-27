"""The fetch worker app. One route, no secret, no route to the platform. Logs hold the host, a path hash, status, bytes and the refusal reason."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §7 and §9 (GC-R014)
# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 (POST /v1/fetch, limits, observability)
# Constitutional basis: C-041, C-062, C-063
from __future__ import annotations

import logging
import re
import os
import time
from typing import Any
from urllib.parse import urlsplit

from fetch_auth import TokenVerifier, UnauthorizedError
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from safe_fetch import (
    HOST_BUCKET_CAPACITY,
    HOST_BUCKET_REFILL_PER_MINUTE,
    HOST_INTERVAL_SECONDS,
    HostBucket,
    RefusedError,
    SafeFetcher,
    url_digest,
)

logger = logging.getLogger("safe-fetch-worker")
MAX_CONCURRENT = 20


class FetchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: str = Field(alias="requestId", min_length=1, max_length=64)
    url: str = Field(min_length=10, max_length=2048)
    max_bytes: int = Field(alias="maxBytes", ge=1024, le=2 * 1024 * 1024)
    timeout_ms: int = Field(alias="timeoutMs", ge=1000, le=10000)
    robots: bool = True


def create_app(verifier: TokenVerifier, fetcher: SafeFetcher, text_mode: bool = False) -> FastAPI:
    app = FastAPI(title="WAOOAW safe fetch worker", docs_url=None, redoc_url=None, openapi_url=None)
    state = {"active": 0}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/fetch")
    def fetch(body: FetchRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        digest = url_digest(body.url)
        try:
            if not authorization or not authorization.startswith("Bearer "):
                raise UnauthorizedError
            claims = verifier.verify(authorization[7:], digest)
        except UnauthorizedError:
            raise HTTPException(status_code=401, detail="unauthorized") from None
        if state["active"] >= MAX_CONCURRENT:
            raise HTTPException(status_code=429, detail="busy")
        state["active"] += 1
        started = time.monotonic()
        # The host comes from the caller: keep only characters a host name can hold, so a log line cannot be forged.
        host = re.sub(r"[^a-z0-9.-]", "_", (urlsplit(body.url).hostname or "").lower())[:253]
        tenant = re.sub(r"[^A-Za-z0-9_.-]", "_", str(claims["tenant"]))[:64]
        try:
            result = fetcher.audit(body.url)
            outcome, reason = "ok", None
            payload = {
                "requestId": body.request_id,
                "status": "ok",
                "facts": result.facts,
                "robotsBlocked": result.robots_blocked,
            }
        except RefusedError as refusal:
            outcome, reason = "refused", refusal.reason
            payload = {"requestId": body.request_id, "status": "refused", "reason": refusal.reason, "facts": []}
        finally:
            state["active"] -= 1
        logger.info(
            "fetch host=%s path_hash=%s outcome=%s reason=%s ms=%d tenant=%s",
            host,
            digest[-16:],
            outcome,
            reason,
            int((time.monotonic() - started) * 1000),
            tenant,
        )
        return payload

    if text_mode:

        @app.post("/v1/read-text")
        def read_text(body: FetchRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
            """Visible text of one public page for reading and quoting. Off unless the deployment turns it on; needs a token made for this purpose."""
            digest = url_digest(body.url)
            try:
                if not authorization or not authorization.startswith("Bearer "):
                    raise UnauthorizedError
                claims = verifier.verify(authorization[7:], digest)
                if claims.get("purpose") != "knowledge-text":
                    raise UnauthorizedError
            except UnauthorizedError:
                raise HTTPException(status_code=401, detail="unauthorized") from None
            if state["active"] >= MAX_CONCURRENT:
                raise HTTPException(status_code=429, detail="busy")
            state["active"] += 1
            try:
                page = fetcher.read_text(body.url)
                payload = {
                    "requestId": body.request_id,
                    "status": "ok",
                    "text": page.text,
                    "title": page.title,
                    "properties": page.properties,
                    "lastModified": page.last_modified,
                }
                outcome, reason = "ok", None
            except RefusedError as refusal:
                outcome, reason = "refused", refusal.reason
                payload = {"requestId": body.request_id, "status": "refused", "reason": refusal.reason}
            finally:
                state["active"] -= 1
            logger.info(
                "read-text host=%s path_hash=%s outcome=%s reason=%s",
                re.sub(r"[^a-z0-9.-]", "_", (urlsplit(body.url).hostname or "").lower())[:253],
                digest[-16:],
                outcome,
                re.sub(r"[^A-Za-z0-9_.:-]", "_", str(reason))[:100] if reason else None,
            )
            return payload

    return app


def build_from_environment() -> FastAPI:  # pragma: no cover
    """The public key and environment name are configuration, not secrets; the worker holds nothing else."""
    key = load_pem_public_key(os.environ["SAFE_FETCH_CALLER_PUBLIC_KEY_PEM"].encode("ascii"))
    blocked = [name for name in os.environ.get("SAFE_FETCH_BLOCKED_HOSTS", "").split(",") if name]
    interval = float(os.environ.get("SAFE_FETCH_HOST_INTERVAL_SECONDS", "") or HOST_INTERVAL_SECONDS)
    bucket = HostBucket(
        int(os.environ.get("SAFE_FETCH_HOST_BUCKET_CAPACITY", "") or HOST_BUCKET_CAPACITY),
        float(os.environ.get("SAFE_FETCH_HOST_REFILL_PER_MINUTE", "") or HOST_BUCKET_REFILL_PER_MINUTE),
    )
    return create_app(
        TokenVerifier(key, os.environ["WAOOAW_ENVIRONMENT"]),
        SafeFetcher(
            blocked_hosts=blocked,
            hostile_screen=os.environ.get("SAFE_FETCH_HOSTILE_SCREEN", "").strip() == "true",
            host_interval=interval,
            bucket=bucket,
        ),
        text_mode=os.environ.get("SAFE_FETCH_TEXT_MODE", "").strip() == "true",
    )  # type: ignore[arg-type]
