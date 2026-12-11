# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §7 (retention and erasure; WC218-R017)
# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §5.2 (MediaRetentionRunner)
# Constitutional basis: C-061, C-063; FD-21
"""Retention and erasure remove the blob first and then write a deletion record with ids and digests, never content."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from media.models import DeletionRecord
from media.repository import MediaRepository
from media.rules import RetentionRules
from media.store import AIR_WRITER, MediaAssetStore, StoreCaller


class MediaRetentionService:
    def __init__(
        self,
        repository: MediaRepository,
        store: MediaAssetStore,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        retention: RetentionRules | None = None,
    ) -> None:
        self._repository = repository
        self._store = store
        self._clock = clock
        self._retention = retention or RetentionRules.load()
        self._caller = StoreCaller(AIR_WRITER)

    async def purge_discarded(self) -> list[DeletionRecord]:
        """A discarded draft is deleted once its ``discard_after`` has passed."""
        now = self._clock()
        grouped: dict[tuple[str, str], list[str]] = {}
        for asset in await self._repository.due_for_deletion(now):
            await self._store.delete(self._caller, asset.tenant_id, asset.relationship_id, asset.digest)
            await self._repository.remove_asset(asset.tenant_id, asset.relationship_id, asset.asset_id)
            grouped.setdefault((asset.tenant_id, asset.relationship_id), []).append(asset.digest)
        records = []
        for (tenant, relationship), digests in grouped.items():
            record = DeletionRecord(tenant, relationship, "DISCARDED_DRAFT_RETENTION", len(digests), tuple(digests), now)
            await self._repository.add_deletion(record)
            records.append(record)
        return records

    async def end_of_relationship(self, tenant: str, relationship: str, ended_at: datetime) -> DeletionRecord | None:
        """Everything under the relationship goes 90 days after it ended (FD-21); before that, nothing is touched."""
        if self._clock() < ended_at + timedelta(days=self._retention.relationship_tail_days):
            return None
        return await self._erase(tenant, relationship, "RELATIONSHIP_END_PLUS_90_DAYS", None)

    async def erase(self, tenant: str, relationship: str, request_ref: str) -> DeletionRecord:
        """A data request: now. The record is the evidence."""
        return await self._erase(tenant, relationship, "DATA_REQUEST", request_ref)

    async def _erase(self, tenant: str, relationship: str, reason: str, request_ref: str | None) -> DeletionRecord:
        digests = await self._store.delete_relationship(self._caller, tenant, relationship)
        for asset in await self._repository.assets(tenant, relationship):
            await self._repository.remove_asset(tenant, relationship, asset.asset_id)
        record = DeletionRecord(tenant, relationship, reason, len(digests), tuple(sorted(digests)), self._clock(), request_ref)
        await self._repository.add_deletion(record)
        return record
