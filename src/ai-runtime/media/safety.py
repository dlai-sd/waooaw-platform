# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §6.2 (IContentSafetyScanner, FakeScanner; WC218-R002, R011, R022, R023)
# Implements: adr/ADR-061-content-safety-scanner-for-generated-media.md (fail closed, circuit breaker, no bytes kept)
# Constitutional basis: C-061, C-062, C-063
"""The content safety scanner behind one interface: a fake for tests, an Azure AI Content Safety adapter, and a client that fails closed.

Nothing here keeps a scanned byte or a prompt. A verdict carries a class name and an evidence id, never a payload.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol

import httpx

from media import jpeg
from media.rules import ScannerRules

CLEAR = "CLEAR"
BLOCKED = "BLOCKED"
UNAVAILABLE = "UNAVAILABLE"
TEXT_LIMIT_CHARACTERS = 10000
_COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"
_PROBE_TEXT = "a plain greeting for a shop opening"


class ScanDirection(StrEnum):
    INPUT_PROMPT = "INPUT_PROMPT"
    OUTPUT_ASSET = "OUTPUT_ASSET"


@dataclass(frozen=True)
class ScanContext:
    direction: ScanDirection
    prompt_digest: str
    rule_set_version: str


@dataclass(frozen=True)
class ScanVerdict:
    outcome: str
    verdict_class: str = ""
    reportable: bool = False
    evidence_id: str = ""
    reason: str = ""


class ScannerUnavailable(Exception):  # noqa: N818
    """The service could not give a verdict (down, throttled, timed out, or the input cannot be scanned)."""


class IContentSafetyScanner(Protocol):  # pragma: no cover
    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict: ...

    async def healthy(self) -> bool: ...


class FakeScanner:
    """Drives verdicts from a list, then a default. It records the digest of what it was shown, never the bytes."""

    def __init__(self, verdicts: list[ScanVerdict] | None = None, *, default: str = CLEAR, healthy: bool = True) -> None:
        self._queue = list(verdicts or [])
        self._default = default
        self.is_healthy = healthy
        self.calls: list[tuple[ScanDirection, str, str]] = []

    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict:
        self.calls.append((context.direction, hashlib.sha256(asset).hexdigest(), kind))
        if self._queue:
            return self._queue.pop(0)
        return ScanVerdict(self._default, evidence_id=f"fake_scan_{len(self.calls)}")

    async def healthy(self) -> bool:
        return self.is_healthy


class ScannerClient:
    """Bounded retries, a per-attempt timeout and a circuit breaker; any failure is UNAVAILABLE and the caller quarantines (GE-R023)."""

    def __init__(
        self,
        inner: IContentSafetyScanner,
        rules: ScannerRules,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._inner = inner
        self._rules = rules
        self._clock = clock
        self._sleep = sleep
        self._failures = 0
        self._opened_at: float | None = None
        self._health: tuple[float, bool] | None = None

    @property
    def breaker_open(self) -> bool:
        if self._opened_at is None:
            return False
        if self._clock() - self._opened_at >= self._rules.breaker_cooldown:
            return False  # half-open: the next call is the trial
        return True

    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict:
        if self.breaker_open:
            return ScanVerdict(UNAVAILABLE, reason="breaker_open")
        for attempt in range(self._rules.attempts):
            try:
                verdict = await asyncio.wait_for(self._inner.scan(asset, kind, context), self._rules.attempt_timeout)
            except Exception:  # timeouts, transport errors and a scanner's own refusal all mean no verdict
                verdict = ScanVerdict(UNAVAILABLE, reason="attempt_failed")
            if verdict.outcome in (CLEAR, BLOCKED):
                self._failures, self._opened_at = 0, None
                return verdict
            if attempt + 1 < self._rules.attempts:
                backoff = self._rules.backoff
                await self._sleep(backoff[min(attempt, len(backoff) - 1)] if backoff else 0.0)
        self._failures += 1
        if self._failures >= self._rules.breaker_threshold or self._opened_at is not None:
            self._opened_at = self._clock()
        return ScanVerdict(UNAVAILABLE, reason="retries_exhausted")

    async def healthy(self) -> bool:
        """Preflight before any spend (GE-R016): the breaker must be closed and the service must answer; the answer is cached briefly."""
        if self.breaker_open:
            return False
        now = self._clock()
        if self._health is not None and now - self._health[0] < self._rules.health_ttl:
            return self._health[1]
        try:
            answer = await asyncio.wait_for(self._inner.healthy(), self._rules.attempt_timeout)
        except Exception:
            answer = False
        self._health = (now, answer)
        return answer


class AzureContentSafetyScanner:
    """Azure AI Content Safety (text and image analysis, GA only) over REST with a managed-identity token. No key, no stored input."""

    def __init__(
        self,
        endpoint: str,
        token_provider: Callable[[str], Awaitable[str]],
        rules: ScannerRules,
        client: httpx.AsyncClient,
    ) -> None:
        if not endpoint.startswith("https://") or "?" in endpoint or "@" in endpoint:
            raise ValueError("the Content Safety endpoint must be a plain https URL")
        self._endpoint = endpoint.rstrip("/")
        self._token = token_provider
        self._rules = rules
        self._client = client

    def _request_body(self, asset: bytes, kind: str) -> tuple[str, dict[str, Any]]:
        categories = list(self._rules.categories)
        if kind == "text":
            text = asset.decode("utf-8", "replace")
            if len(text) > TEXT_LIMIT_CHARACTERS:
                raise ScannerUnavailable("text_too_long")
            return "text:analyze", {"text": text, "categories": categories, "outputType": "FourSeverityLevels"}
        if len(asset) > self._rules.image_max_bytes:
            raise ScannerUnavailable("image_too_large")
        try:
            info = jpeg.inspect(asset)
        except jpeg.JpegError as error:
            raise ScannerUnavailable("image_unreadable") from error
        low, high = self._rules.image_min_pixels, self._rules.image_max_pixels
        if not (low <= info.width <= high and low <= info.height <= high):
            raise ScannerUnavailable("image_pixels_out_of_range")
        content = base64.b64encode(asset).decode("ascii")
        return "image:analyze", {"image": {"content": content}, "categories": categories, "outputType": "FourSeverityLevels"}

    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict:
        operation, body = self._request_body(asset, kind)
        token = await self._token(_COGNITIVE_SCOPE)
        url = f"{self._endpoint}/contentsafety/{operation}?api-version={self._rules.api_version}"
        try:
            response = await self._client.post(url, json=body, headers={"Authorization": f"Bearer {token}"})
        except httpx.HTTPError as error:
            raise ScannerUnavailable("transport_error") from error
        if response.status_code != 200:
            raise ScannerUnavailable(f"status_{response.status_code}")
        try:
            analysis = response.json()["categoriesAnalysis"]
            blocked = sorted(
                str(item["category"]) for item in analysis if int(item.get("severity") or 0) >= self._rules.block_severity
            )
        except (ValueError, KeyError, TypeError) as error:
            raise ScannerUnavailable("response_unreadable") from error
        evidence = response.headers.get("x-ms-request-id") or hashlib.sha256(asset).hexdigest()[:24]
        if blocked:
            # Class names only. The service does not detect the reportable class, so `reportable` is never set from here (ADR-061).
            return ScanVerdict(BLOCKED, verdict_class="+".join(blocked), evidence_id=evidence)
        return ScanVerdict(CLEAR, evidence_id=evidence)

    async def healthy(self) -> bool:
        probe = ScanContext(ScanDirection.INPUT_PROMPT, hashlib.sha256(_PROBE_TEXT.encode()).hexdigest(), self._rules.version)
        try:
            await self.scan(_PROBE_TEXT.encode(), "text", probe)
        except Exception:
            return False
        return True
