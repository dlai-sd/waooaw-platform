# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §5, §6, §7 and §8 (MediaJobService; WC218-R003 to R029)
# Constitutional basis: C-058, C-060, C-061, C-062, C-063
"""The media job: refuse before spend, render, label, scan the exact stored bytes, write the proof, then store.

No bytes are persisted before a CLEAR verdict; the render and the label live in memory only. Nothing here returns a URL or a path.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from media import models as m
from media.inspection import FAILED, PASSED, UNVERIFIED, inspect_text
from media.label import LabelFailed, LabelStamper
from media.output import check_output
from media.ports import ApprovalPort, BytesTextReader, EventPort, HaltPort, ImageTranscoder, MeterPort
from media.proof import ProofRecord, ProofStore
from media.repository import MediaRepository
from media.rules import OutputRules, PromptLayer, RetentionRules, VendorRegistry, VendorRow
from media.safety import CLEAR, UNAVAILABLE, IContentSafetyScanner, ScanContext, ScanDirection, ScanVerdict
from media.settings import MediaSettings
from media.store import AIR_WRITER, MediaAssetStore, StoreCaller, valid_id
from media.vendors.base import MediaVendorAdapter, VendorError

logger = logging.getLogger(__name__)
MAX_COUNT = 10
INTERNAL_ERROR = "internal_error"
CSAM_EVENT = "CSAM_DETECTED"
_ASPECTS = frozenset({"1:1", "4:5", "9:16", "16:9"})
_PLAIN_ID = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.:")


class _Stop(Exception):  # noqa: N818
    """A job ends here: ``state`` and ``code`` are recorded, nothing further runs and nothing is charged."""

    def __init__(self, state: str, code: str | None, decision: str | None = None) -> None:
        super().__init__(code or state)
        self.state, self.code, self.decision = state, code, decision


@dataclass
class _Staged:
    """A labelled, scanned output held in memory until the proof is written. Dropped with the job; never logged."""

    data: bytes
    digest: str
    vendor_digest: str
    width: int
    height: int
    label_visible: bool
    label_metadata: str
    verdict: ScanVerdict
    text_inspection: str | None = None


class _ReadsBytes:
    """Gives the text reader the staged bytes behind the digest the inspection names."""

    def __init__(self, reader: BytesTextReader, data: bytes) -> None:
        self._reader, self._data = reader, data

    def read(self, asset_digest: str) -> Sequence[str] | None:
        return self._reader.read(self._data)


def _plain(value: str) -> bool:
    return 1 <= len(value) <= 128 and all(ch in _PLAIN_ID for ch in value)


class MediaJobService:
    def __init__(
        self,
        *,
        settings: MediaSettings,
        registry: VendorRegistry,
        output_rules: OutputRules,
        prompt_layer: PromptLayer,
        stamper: LabelStamper,
        scanner: IContentSafetyScanner,
        scanner_region: str,
        scan_rule_set_version: str,
        store: MediaAssetStore,
        proof: ProofStore,
        repository: MediaRepository,
        approvals: ApprovalPort,
        meter: MeterPort,
        vendors: Mapping[str, MediaVendorAdapter],
        halt: HaltPort,
        events: EventPort,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        monotonic: Callable[[], float] = time.monotonic,
        new_id: Callable[[], str] = lambda: uuid.uuid4().hex[:12],
        transcoder: ImageTranscoder | None = None,
        retention: RetentionRules | None = None,
        text_reader: BytesTextReader | None = None,
    ) -> None:
        self._settings = settings
        self._registry = registry
        self._output_rules = output_rules
        self._prompt_layer = prompt_layer
        self._stamper = stamper
        self._scanner = scanner
        self._scanner_region = scanner_region
        self._scan_version = scan_rule_set_version
        self._store = store
        self._proof = proof
        self._repository = repository
        self._approvals = approvals
        self._meter = meter
        self._vendors = vendors
        self._halt = halt
        self._events = events
        self._clock = clock
        self._monotonic = monotonic
        self._new_id = new_id
        self._transcoder = transcoder
        self._text_reader = text_reader
        self._retention = retention or RetentionRules.load()
        self._writer = StoreCaller(AIR_WRITER)
        self._locks: dict[tuple[str, str, str, str], asyncio.Lock] = {}

    # -- gates shared by estimate and render ---------------------------------------------------------------------

    @staticmethod
    def _valid(request: m.MediaRequest) -> bool:
        ids = (request.invocation_id, request.tool_request_id)
        return (
            valid_id(request.tenant_id)
            and valid_id(request.relationship_id)
            and all(_plain(value) for value in ids)
            and request.rung in m.RUNGS
            and request.kind in m.KINDS
            and 1 <= request.count <= MAX_COUNT
            and request.aspect in _ASPECTS
            and bool(request.brief_artifact_id)
            and len(request.brief_digest) == 64
        )

    async def _gates(self, request: m.MediaRequest, receipt: m.Receipt | None, *, rendering: bool) -> tuple[VendorRow, int]:
        """Every refusal that must happen before any vendor call or spend, in order. Returns the registry row and the unit price."""
        if not self._valid(request):
            raise _Stop(m.REFUSED, m.INVALID_REQUEST)
        if request.kind == "upload":
            # Customer uploads stay off until hash matching is qualified; with the setting on there is still no matcher (ADR-061).
            raise _Stop(m.REFUSED, m.HASH_MATCHING_MISSING if self._settings.uploads_enabled else m.UPLOAD_NOT_ENABLED)
        row = self._registry.resolve(request.kind, self._clock().date()) if self._settings.images_enabled else None
        if row is None or row.adapter not in self._vendors:
            raise _Stop(m.REFUSED, m.VENDOR_NOT_ENABLED)
        if rendering and (receipt is None or receipt.status != m.RECEIPT_RESERVED):
            raise _Stop(m.REFUSED, m.RESERVATION_MISSING)
        if not await self._approvals.is_approved(
            request.tenant_id, request.relationship_id, request.brief_artifact_id, request.brief_digest
        ):
            raise _Stop(m.REFUSED, m.BRIEF_NOT_APPROVED)
        await self._ladder(request)
        if request.uses_person_likeness and not request.likeness_consent_id:
            raise _Stop(m.REFUSED, m.LIKENESS_CONSENT_MISSING)
        if self._prompt_layer.screen(request.theme, request.style) is not None:
            raise _Stop(m.REFUSED, m.PROMPT_REFUSED)
        price = await self._meter.unit_price_paise(row.component)
        if price is None:
            raise _Stop(m.REFUSED, m.PRICE_UNKNOWN)
        if not await self._scanner.healthy():
            raise _Stop(m.REFUSED, m.SAFETY_UNAVAILABLE)
        return row, price

    async def _ladder(self, request: m.MediaRequest) -> None:
        """Sketch is optional for images (the walkthrough goes straight to previews), but one that is named must be approved; a final needs an approved preview."""
        approved = self._approvals.is_approved
        tenant, relationship = request.tenant_id, request.relationship_id
        sketch, preview = request.approved_sketch_artifact_id, request.approved_preview_artifact_id
        if sketch and not await approved(tenant, relationship, sketch):
            raise _Stop(m.REFUSED, m.LADDER_NOT_SATISFIED)
        if request.rung == "final" and not (preview and await approved(tenant, relationship, preview)):
            raise _Stop(m.REFUSED, m.LADDER_NOT_SATISFIED)
        if request.retry_number > m.FREE_RETRIES and not request.owner_yes:
            raise _Stop(m.REFUSED, None, m.NEEDS_OWNER_YES)

    def _regions(self, row: VendorRow) -> dict[str, str]:
        return {"vendor": row.processing_region, "scanner": self._scanner_region}

    # -- estimate ------------------------------------------------------------------------------------------------

    async def estimate(self, request: m.MediaRequest) -> dict[str, Any]:
        """Cost and ladder checked; no vendor call, no scan, no hold and no job row (GE-R004)."""
        try:
            row, price = await self._gates(request, None, rendering=False)
        except _Stop as stop:
            return {"state": stop.state, "errorCode": stop.code, "decision": stop.decision}
        return {
            "state": m.ESTIMATED,
            "kind": request.kind,
            "count": request.count,
            "component": row.component,
            "vendor": row.model,
            "costRupees": price * request.count / 100,
            "processingRegions": self._regions(row),
        }

    # -- render --------------------------------------------------------------------------------------------------

    async def render(self, request: m.MediaRequest, receipt: m.Receipt | None) -> dict[str, Any]:
        """The same ``(invocationId, toolRequestId)`` returns the same job and charges once (GE-R008)."""
        key = (request.tenant_id, request.relationship_id, request.invocation_id, request.tool_request_id)
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            existing = await self._repository.job_by_request(*key)
            if existing is not None:
                return existing.to_result()
            now = self._clock()
            job = m.MediaJob(
                job_id=f"mj_{self._new_id()}",
                tenant_id=request.tenant_id,
                relationship_id=request.relationship_id,
                invocation_id=request.invocation_id,
                tool_request_id=request.tool_request_id,
                rung=request.rung,
                kind=request.kind,
                brief_artifact_id=request.brief_artifact_id,
                brief_digest=request.brief_digest,
                created_at=now,
                updated_at=now,
            )
            idempotency = f"{request.invocation_id}:{request.tool_request_id}"
            try:
                await self._run(job, request, receipt, idempotency)
            except _Stop as stop:
                job.state, job.error_code, job.decision = stop.state, stop.code, stop.decision
                await self._give_back(receipt, idempotency)
            except Exception as error:
                logger.error("media job failed unexpectedly: %s", type(error).__name__)
                job.state, job.error_code = m.FAILED, INTERNAL_ERROR
                await self._give_back(receipt, idempotency)
            job.updated_at = self._clock()
            await self._repository.save_job(job)
            return job.to_result()

    async def _give_back(self, receipt: m.Receipt | None, key: str) -> None:
        if receipt is not None and receipt.status == m.RECEIPT_RESERVED:
            try:
                await self._meter.release(receipt.reservation_id, key)
            except Exception as error:
                logger.error("reservation release failed: %s", type(error).__name__)

    async def _run(self, job: m.MediaJob, request: m.MediaRequest, receipt: m.Receipt | None, idempotency: str) -> None:
        row, price = await self._gates(request, receipt, rendering=True)
        job.vendor = row.model
        job.processing_regions = self._regions(row)
        job.state = m.ESTIMATED
        adapter = self._vendors[row.adapter]
        prompt = self._prompt_layer.compose(request.theme, request.style, request.aspect)
        prompt_digest = hashlib.sha256(prompt.encode()).hexdigest()
        await self._scan_prompt(job, prompt, prompt_digest)
        job.state = m.QUEUED
        staged: list[_Staged] = []
        for _ in range(request.count):
            staged.append(await self._produce(job, request, adapter, prompt, prompt_digest, idempotency))
        await self._persist(job, request, staged, row, prompt_digest)
        job.cost_paise = price * request.count
        job.state = m.READY
        try:
            await self._meter.settle(
                receipt.reservation_id if receipt else "", idempotency, row.component, request.count, job.cost_paise
            )
            job.charged = True
        except Exception as error:  # the assets are stored and proven; the charge is reconciled, never dropped silently
            logger.error("settlement failed for job %s: %s", job.job_id, type(error).__name__)

    async def _scan_prompt(self, job: m.MediaJob, prompt: str, prompt_digest: str) -> None:
        verdict = await self._scanner.scan(
            prompt.encode(), "text", ScanContext(ScanDirection.INPUT_PROMPT, prompt_digest, self._scan_version)
        )
        if verdict.outcome == CLEAR:
            return
        if verdict.outcome == UNAVAILABLE:
            raise _Stop(m.REFUSED, m.SAFETY_UNAVAILABLE)
        await self._record_quarantine(job, verdict, ScanDirection.INPUT_PROMPT, prompt_digest)
        raise _Stop(m.REFUSED, m.SCAN_BLOCKED)

    async def _produce(
        self,
        job: m.MediaJob,
        request: m.MediaRequest,
        adapter: MediaVendorAdapter,
        prompt: str,
        prompt_digest: str,
        idempotency: str,
    ) -> _Staged:
        job.state = m.RENDERING
        raw = await self._render_once(job, adapter, prompt, request.aspect)
        vendor_digest = hashlib.sha256(raw).hexdigest()
        raw = self._fit(raw, request.aspect)
        if not check_output(raw, self._output_rules).ok:
            raise _Stop(m.FAILED, m.OUTPUT_REFUSED)
        job.state = m.LABELLING
        try:
            outcome = self._stamper.stamp(
                raw,
                kind=request.kind,
                person_like=request.uses_person_likeness,
                job_id=job.job_id,
                vendor=adapter.model,
                vendor_output_digest=vendor_digest,
                now=self._clock(),
            )
        except LabelFailed as error:
            raise _Stop(m.FAILED, m.LABEL_FAILED) from error
        data = outcome.data
        check = check_output(data, self._output_rules)
        if not check.ok:
            raise _Stop(m.FAILED, m.OUTPUT_REFUSED)
        job.state = m.SAFETY_SCAN
        digest = hashlib.sha256(data).hexdigest()
        verdict = await self._scanner.scan(
            data, "image", ScanContext(ScanDirection.OUTPUT_ASSET, prompt_digest, self._scan_version)
        )
        seen = self._monotonic()
        if verdict.outcome != CLEAR:
            await self._record_quarantine(job, verdict, ScanDirection.OUTPUT_ASSET, prompt_digest, seen)
            await self._absorb_waste(idempotency)
            raise _Stop(m.QUARANTINED_STATE, m.QUARANTINED)
        inspected: str | None = None
        if request.approved_text:
            inspection = inspect_text(
                request.approved_text,
                digest,
                _ReadsBytes(self._text_reader, data) if self._text_reader is not None else None,
            )
            if inspection.verdict == FAILED:
                await self._absorb_waste(idempotency)
                raise _Stop(m.FAILED, m.TEXT_MISMATCH)
            inspected = inspection.verdict
        return _Staged(
            data, digest, vendor_digest, check.width, check.height, outcome.visible, outcome.metadata, verdict, inspected
        )

    async def _render_once(self, job: m.MediaJob, adapter: MediaVendorAdapter, prompt: str, aspect: str) -> bytes:
        while True:
            try:
                return (await adapter.generate(prompt, aspect=aspect)).data
            except VendorError as error:
                if job.retries_used >= m.FREE_RETRIES:
                    # The one controlled retry is spent: the next one is the owner's to approve (GE-R007).
                    raise _Stop(m.FAILED, m.VENDOR_FAILED, m.NEEDS_OWNER_YES) from error
                job.retries_used += 1

    def _fit(self, data: bytes, aspect: str) -> bytes:
        if check_output(data, self._output_rules).ok or self._transcoder is None:
            return data
        try:
            return self._transcoder.fit(data, aspect)
        except Exception as error:
            raise _Stop(m.FAILED, m.OUTPUT_REFUSED) from error

    async def _absorb_waste(self, idempotency: str) -> None:
        try:
            await self._meter.absorb(idempotency, "media.scan_waste", 1)
        except Exception as error:
            logger.error("waste line failed: %s", type(error).__name__)

    async def _record_quarantine(
        self, job: m.MediaJob, verdict: ScanVerdict, direction: ScanDirection, prompt_digest: str, seen_at: float | None = None
    ) -> None:
        """Metadata only. A reportable verdict halts the relationship and raises the event; nothing is submitted outside (GE-R020)."""
        halt_ms: float | None = None
        seen = self._monotonic() if seen_at is None else seen_at
        if verdict.reportable:
            try:
                await self._halt.halt_relationship(job.tenant_id, job.relationship_id, CSAM_EVENT)
                halt_ms = (self._monotonic() - seen) * 1000
            except Exception as error:
                logger.error("relationship halt failed: %s", type(error).__name__)
            try:
                await self._events.raise_event(
                    CSAM_EVENT,
                    job.tenant_id,
                    job.relationship_id,
                    {"jobId": job.job_id, "evidenceId": verdict.evidence_id, "verdictToHaltMs": halt_ms},
                )
            except Exception as error:
                logger.error("reportable event failed: %s", type(error).__name__)
        verdict_class = verdict.verdict_class or ("scanner_unavailable" if verdict.outcome == UNAVAILABLE else "blocked")
        await self._repository.add_quarantine(
            m.QuarantineRecord(
                job_id=job.job_id,
                tenant_id=job.tenant_id,
                relationship_id=job.relationship_id,
                direction=direction.value,
                verdict_class=verdict_class,
                prompt_digest=prompt_digest,
                rule_set_version=self._scan_version,
                occurred_at=self._clock(),
                verdict_to_halt_ms=halt_ms,
            )
        )

    async def _persist(
        self, job: m.MediaJob, request: m.MediaRequest, staged: list[_Staged], row: VendorRow, prompt_digest: str
    ) -> None:
        """Proofs first, all of them; then the store. A proof that fails quarantines the job and stores nothing (GE-R019)."""
        now = self._clock()
        assets: list[m.MediaAsset] = []
        for item in staged:
            asset_id = f"ast_{self._new_id()}"
            record = ProofRecord(
                {
                    "jobId": job.job_id,
                    "assetId": asset_id,
                    "tenantId": job.tenant_id,
                    "relationshipId": job.relationship_id,
                    "digest": item.digest,
                    "vendorOutputDigest": item.vendor_digest,
                    "vendor": row.model,
                    "rung": request.rung,
                    "kind": request.kind,
                    "scanVerdict": item.verdict.outcome,
                    "scanEvidenceId": item.verdict.evidence_id,
                    "scanRuleSetVersion": self._scan_version,
                    "labelRuleSetVersion": self._stamper.rule_set_version,
                    "labelState": item.label_metadata,
                    **({"textInspection": item.text_inspection} if item.text_inspection else {}),
                    "processingRegions": self._regions(row),
                    "recordedAt": now.isoformat(),
                }
            )
            try:
                await self._proof.write(record)
            except Exception as error:
                logger.error("proof write failed for job %s: %s", job.job_id, type(error).__name__)
                await self._repository.add_quarantine(
                    m.QuarantineRecord(
                        job.job_id,
                        job.tenant_id,
                        job.relationship_id,
                        ScanDirection.OUTPUT_ASSET.value,
                        "proof_failed",
                        prompt_digest,
                        self._scan_version,
                        now,
                    )
                )
                raise _Stop(m.QUARANTINED_STATE, m.QUARANTINED) from error
            assets.append(
                m.MediaAsset(
                    asset_id,
                    job.job_id,
                    job.tenant_id,
                    job.relationship_id,
                    item.digest,
                    request.kind,
                    item.width,
                    item.height,
                    item.label_visible,
                    item.label_metadata,
                    item.verdict.outcome,
                    item.verdict.evidence_id,
                    now,
                )
            )
        stored: list[str] = []
        try:
            for item in staged:
                # The scan ran on exactly these bytes (ADR-061): the digest stored under must be the digest scanned.
                if hashlib.sha256(item.data).hexdigest() != item.digest:
                    raise _Stop(m.QUARANTINED_STATE, m.QUARANTINED)
                await self._store.put(self._writer, job.tenant_id, job.relationship_id, item.digest, item.data)
                stored.append(item.digest)
        except _Stop:
            await self._undo(job, stored)
            raise
        except Exception as error:
            await self._undo(job, stored)
            raise _Stop(m.FAILED, m.STORE_FAILED) from error
        job.assets = assets
        inspections = {item.text_inspection for item in staged if item.text_inspection}
        if inspections:
            job.text_inspection = UNVERIFIED if UNVERIFIED in inspections else PASSED

    async def _undo(self, job: m.MediaJob, digests: list[str]) -> None:
        for digest in digests:
            try:
                await self._store.delete(self._writer, job.tenant_id, job.relationship_id, digest)
            except Exception as error:
                logger.error("store clean-up failed: %s", type(error).__name__)

    # -- the owner's two answers on a READY asset ----------------------------------------------------------------

    async def release_asset(self, tenant: str, relationship: str, asset_id: str) -> bool:
        asset = await self._repository.asset(tenant, relationship, asset_id)
        if asset is None or asset.state != m.READY:
            return False
        asset.state = m.RELEASED
        return True

    async def discard_asset(self, tenant: str, relationship: str, asset_id: str) -> bool:
        asset = await self._repository.asset(tenant, relationship, asset_id)
        if asset is None or asset.state != m.READY:
            return False
        asset.state = m.DISCARDED
        asset.discard_after = self._clock() + timedelta(days=self._retention.draft_discarded_days)
        return True
