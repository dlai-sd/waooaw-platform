# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §4, §8 and §13 (mounting MediaJobService in AI Runtime; WC-219 package W2)
# Constitutional basis: C-058, C-061, C-062, C-063
"""Builds the media job for AI Runtime. The image vendor and the picture switches are read live; every port the platform has not built is closed.

``MEDIA_IMAGE_VENDOR`` is ``NONE`` unless the Founder chooses ``GEMINI_IMAGE``; ``NONE`` answers ``vendor_not_enabled`` before any call or
spend. The vendor key is fetched from the provider credential resolver at the moment of the call and is never stored, logged or returned.
The approvals, the offering meter, the halt route and the event path have no platform implementation yet, so they refuse, and no visible
label renderer exists, so a render that needs one fails closed: nothing renders, nothing is charged and nothing is stored until the lead
supplies them. The in-memory repository, proof and blob stores here are therefore never reached in a real run and are not durable.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

import httpx

from media.job_service import MediaJobService
from media.label import LabelStamper
from media.ports import ApprovalPort, EventPort, HaltPort, MeterPort
from media.proof import InMemoryProofStore, ProofStore
from media.repository import InMemoryMediaRepository, MediaRepository
from media.rules import LabelPlan, OutputRules, PromptLayer, ScannerRules, VendorRegistry, VendorRow
from media.safety import IContentSafetyScanner, ScanContext, ScannerUnavailable, ScanVerdict
from media.settings import MediaSettings
from media.store import BlobPort, InMemoryBlobPort, MediaAssetStore
from media.vendors.base import MediaVendorAdapter
from media.vendors.gemini_image import GeminiImageAdapter
from runtime_switches import RuntimeSwitches

VENDOR_ENVIRONMENT = "MEDIA_IMAGE_VENDOR"
PROJECT_ENVIRONMENT = "MEDIA_IMAGE_VERTEX_PROJECT"
VENDOR_NONE = "NONE"
VENDOR_GEMINI = "GEMINI_IMAGE"
GEMINI_ADAPTER = "gemini_image"
# The provider-registry name the Founder's key is entered under on the Admin > Providers screen.
IMAGE_PROVIDER_NAME = "gemini-image"

KeySource = Callable[[str], Awaitable[str]]


class NotWiredError(OSError):
    """A port the platform has not built: the call fails and the job refuses or records the failure; nothing is guessed."""


class ClosedApprovals:
    async def is_approved(self, tenant: str, relationship: str, artifact_id: str, digest: str | None = None) -> bool:
        return False


class ClosedMeter:
    async def unit_price_paise(self, component: str) -> int | None:
        return None

    async def settle(self, reservation_id: str, key: str, component: str, units: int, cost_paise: int) -> None:
        raise NotWiredError("meter")

    async def release(self, reservation_id: str, key: str) -> None:
        raise NotWiredError("meter")

    async def absorb(self, key: str, component: str, units: int) -> None:
        raise NotWiredError("meter")


class ClosedHalt:
    async def halt_relationship(self, tenant: str, relationship: str, reason: str) -> None:
        raise NotWiredError("halt")


class ClosedEvents:
    async def raise_event(self, name: str, tenant: str, relationship: str, details: dict[str, Any]) -> None:
        raise NotWiredError("events")


class ClosedScanner:
    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict:
        raise ScannerUnavailable("not_wired")

    async def healthy(self) -> bool:
        return False


@dataclass
class MediaPorts:
    approvals: ApprovalPort
    meter: MeterPort
    halt: HaltPort
    events: EventPort
    scanner: IContentSafetyScanner
    repository: MediaRepository
    proof: ProofStore
    blobs: BlobPort


def closed_ports() -> MediaPorts:
    return MediaPorts(
        ClosedApprovals(),
        ClosedMeter(),
        ClosedHalt(),
        ClosedEvents(),
        ClosedScanner(),
        InMemoryMediaRepository(),
        InMemoryProofStore(),
        InMemoryBlobPort(),
    )


def configured_vendor(live: Mapping[str, str]) -> str:
    value = live.get(VENDOR_ENVIRONMENT, VENDOR_NONE).strip().upper()
    return value if value == VENDOR_GEMINI else VENDOR_NONE


class LiveMediaSettings(MediaSettings):
    """The two picture switches read at every call, so a Founder change applies without a restart."""

    def __init__(self, live: Mapping[str, str]) -> None:
        object.__setattr__(self, "_live", live)

    def _flag(self, name: str) -> bool:
        live: Mapping[str, str] = object.__getattribute__(self, "_live")
        return live.get(name, "").strip().lower() == "true"

    @property
    def images_enabled(self) -> bool:
        return self._flag("DMA_MEDIA_IMAGES_ENABLED")

    @property
    def uploads_enabled(self) -> bool:
        return self._flag("DMA_MEDIA_UPLOADS_ENABLED")


@dataclass(frozen=True)
class LiveVendorRegistry(VendorRegistry):
    """The registry's image rows stay disabled in data; the Founder's vendor choice enables the one named row at call time."""

    vendor: Callable[[], str] = field(default=lambda: VENDOR_NONE)

    def resolve(self, kind: str, today: date, model: str | None = None) -> VendorRow | None:
        if kind != "image" or self.vendor() != VENDOR_GEMINI:
            return None
        for row in self.rows:
            if row.kind != kind or row.adapter != GEMINI_ADAPTER or (model is not None and row.model != model):
                continue
            if row.retires_on is not None and today >= row.retires_on:
                continue
            return replace(row, enabled=True)
        return None


def _gemini_adapters(
    environment: Mapping[str, str], registry: VendorRegistry, key_source: KeySource | None, client: httpx.AsyncClient | None
) -> dict[str, MediaVendorAdapter]:
    """The adapter exists only with a key source, a client and the non-secret project; without any of them the vendor is not enabled."""
    project = environment.get(PROJECT_ENVIRONMENT, "").strip()
    row = next((item for item in registry.rows if item.kind == "image" and item.adapter == GEMINI_ADAPTER), None)
    if key_source is None or client is None or not project or row is None:
        return {}

    async def token(_scope: str) -> str:
        return await key_source(IMAGE_PROVIDER_NAME)

    return {GEMINI_ADAPTER: GeminiImageAdapter(project, row.model, token, client)}


def build_media_service(
    environment: Mapping[str, str],
    switches: RuntimeSwitches,
    ports: MediaPorts,
    *,
    key_source: KeySource | None = None,
    client: httpx.AsyncClient | None = None,
) -> MediaJobService:
    live = switches.overlay(environment)
    base = VendorRegistry.load()
    registry = LiveVendorRegistry(base.version, base.rows, lambda: configured_vendor(live))
    scanner_rules = ScannerRules.load()
    return MediaJobService(
        settings=LiveMediaSettings(live),
        registry=registry,
        output_rules=OutputRules.load(),
        prompt_layer=PromptLayer.load(),
        stamper=LabelStamper(LabelPlan.load()),
        scanner=ports.scanner,
        scanner_region=scanner_rules.region,
        scan_rule_set_version=scanner_rules.version,
        store=MediaAssetStore(ports.blobs),
        proof=ports.proof,
        repository=ports.repository,
        approvals=ports.approvals,
        meter=ports.meter,
        vendors=_gemini_adapters(environment, base, key_source, client),
        halt=ports.halt,
        events=ports.events,
    )
