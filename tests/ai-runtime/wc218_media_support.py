# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §11 (test harness for GE-R001 to GE-R027)
# Constitutional basis: C-058, C-061
"""Builds a media job service on fakes: fake vendor, fake scanner, in-memory blob store and proof store, fake meter and approvals."""

from __future__ import annotations

import itertools
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src" / "ai-runtime"))

from media import models as m
from media.fakes import FakeApprovals, FakeEvents, FakeHalt, FakeMeter, FakeVisibleLabelRenderer
from media.job_service import MediaJobService
from media.label import LabelStamper
from media.proof import InMemoryProofStore
from media.repository import InMemoryMediaRepository
from media.rules import LabelPlan, OutputRules, PromptLayer, ScannerRules, VendorRegistry
from media.safety import FakeScanner
from media.settings import MediaSettings
from media.store import InMemoryBlobPort, MediaAssetStore
from media.vendors.fake import FakeVendor

TENANT = "11111111-1111-4111-8111-111111111111"
OTHER_TENANT = "22222222-2222-4222-8222-222222222222"
RELATIONSHIP = "33333333-3333-4333-8333-333333333333"
BRIEF = "44444444-4444-4444-8444-444444444444"
SKETCH = "55555555-5555-4555-8555-555555555555"
PREVIEW = "66666666-6666-4666-8666-666666666666"
CONSENT = "77777777-7777-4777-8777-777777777777"
DIGEST = "a" * 64
NOW = datetime(2026, 12, 11, 6, 0, tzinfo=UTC)

REGISTRY = {
    "version": "test",
    "rows": [
        {
            "kind": "image",
            "provider": "fake",
            "model": "fake-image-1",
            "adapter": "fake",
            "enabled": True,
            "retiresOn": None,
            "processingRegion": "global",
            "component": "media.image",
        },
        {
            "kind": "clip",
            "provider": "fake",
            "model": "fake-clip",
            "adapter": "none",
            "enabled": False,
            "retiresOn": None,
            "processingRegion": "us",
            "component": "media.clip_5s",
        },
    ],
}


@dataclass
class Rig:
    service: MediaJobService
    vendor: FakeVendor
    scanner: FakeScanner
    blobs: InMemoryBlobPort
    store: MediaAssetStore
    proof: InMemoryProofStore
    repository: InMemoryMediaRepository
    approvals: FakeApprovals
    meter: FakeMeter
    halt: FakeHalt
    events: FakeEvents
    renderer: FakeVisibleLabelRenderer
    clock: list[datetime]


def build(
    *,
    approved: set[str] | None = None,
    images_enabled: bool = True,
    uploads_enabled: bool = False,
    vendor: FakeVendor | None = None,
    scanner: FakeScanner | None = None,
    meter: FakeMeter | None = None,
    proof: InMemoryProofStore | None = None,
    registry: dict[str, Any] | None = None,
    label_plan: dict[str, Any] | None = None,
    renderer: FakeVisibleLabelRenderer | None = None,
    transcoder: Any = None,
    adapters: dict[str, Any] | None = None,
    service_cls: type[MediaJobService] = MediaJobService,
    text_reader: Any = None,
) -> Rig:
    vendor = vendor or FakeVendor()
    scanner = scanner or FakeScanner()
    blobs = InMemoryBlobPort()
    renderer = renderer or FakeVisibleLabelRenderer()
    plan = LabelPlan.load() if label_plan is None else LabelPlan.from_dict(label_plan)
    ids = itertools.count(1)
    clock = [NOW]
    approvals = FakeApprovals({BRIEF} if approved is None else approved)
    meter = meter or FakeMeter()
    proof = proof or InMemoryProofStore()
    repository = InMemoryMediaRepository()
    halt, events = FakeHalt(), FakeEvents()
    store = MediaAssetStore(blobs)
    service = service_cls(
        settings=MediaSettings(images_enabled=images_enabled, uploads_enabled=uploads_enabled),
        registry=VendorRegistry.from_dict(registry or REGISTRY),
        output_rules=OutputRules.load(),
        prompt_layer=PromptLayer.load(),
        stamper=LabelStamper(plan, renderer),
        scanner=scanner,
        scanner_region=ScannerRules.load().region,
        scan_rule_set_version=ScannerRules.load().version,
        store=store,
        proof=proof,
        repository=repository,
        approvals=approvals,
        meter=meter,
        vendors={"fake": vendor} if adapters is None else adapters,
        halt=halt,
        events=events,
        clock=lambda: clock[0],
        monotonic=lambda: 0.0,
        new_id=lambda: f"{next(ids):012d}",
        transcoder=transcoder,
        text_reader=text_reader,
    )
    return Rig(service, vendor, scanner, blobs, store, proof, repository, approvals, meter, halt, events, renderer, clock)


def request(**overrides: Any) -> m.MediaRequest:
    fields: dict[str, Any] = {
        "tenant_id": TENANT,
        "relationship_id": RELATIONSHIP,
        "invocation_id": "inv-1",
        "tool_request_id": "tr-1",
        "rung": "preview",
        "kind": "image",
        "count": 1,
        "brief_artifact_id": BRIEF,
        "brief_digest": DIGEST,
        "theme": "festive sweets display",
    }
    fields.update(overrides)
    return m.MediaRequest(**fields)


RESERVED = m.Receipt("RESERVED", "res-1")
