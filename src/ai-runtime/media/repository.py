# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §8 (data: media_jobs, media_assets, media_quarantine; WC218-R014, R016, R024, R027)
# Constitutional basis: C-061, C-063
"""Where jobs, assets, quarantine metadata and deletion records are kept. The in-memory form scopes every read by tenant and relationship, as row security does."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from media.models import DeletionRecord, MediaAsset, MediaJob, QuarantineRecord


class MediaRepository(Protocol):  # pragma: no cover
    async def job_by_request(
        self, tenant: str, relationship: str, invocation_id: str, tool_request_id: str
    ) -> MediaJob | None: ...

    async def save_job(self, job: MediaJob) -> None: ...

    async def asset(self, tenant: str, relationship: str, asset_id: str) -> MediaAsset | None: ...

    async def assets(self, tenant: str, relationship: str) -> list[MediaAsset]: ...

    async def due_for_deletion(self, now: datetime) -> list[MediaAsset]: ...

    async def remove_asset(self, tenant: str, relationship: str, asset_id: str) -> None: ...

    async def add_quarantine(self, record: QuarantineRecord) -> None: ...

    async def quarantine(self, tenant: str, relationship: str) -> list[QuarantineRecord]: ...

    async def add_deletion(self, record: DeletionRecord) -> None: ...

    async def deletions(self, tenant: str, relationship: str) -> list[DeletionRecord]: ...


class InMemoryMediaRepository:
    def __init__(self) -> None:
        self._jobs: dict[tuple[str, str, str, str], MediaJob] = {}
        self._assets: dict[str, MediaAsset] = {}
        self._quarantine: list[QuarantineRecord] = []
        self._deletions: list[DeletionRecord] = []

    async def job_by_request(self, tenant: str, relationship: str, invocation_id: str, tool_request_id: str) -> MediaJob | None:
        return self._jobs.get((tenant, relationship, invocation_id, tool_request_id))

    async def save_job(self, job: MediaJob) -> None:
        self._jobs[(job.tenant_id, job.relationship_id, job.invocation_id, job.tool_request_id)] = job
        for asset in job.assets:
            self._assets.setdefault(asset.asset_id, asset)

    async def asset(self, tenant: str, relationship: str, asset_id: str) -> MediaAsset | None:
        found = self._assets.get(asset_id)
        return found if found is not None and (found.tenant_id, found.relationship_id) == (tenant, relationship) else None

    async def assets(self, tenant: str, relationship: str) -> list[MediaAsset]:
        return [a for a in self._assets.values() if (a.tenant_id, a.relationship_id) == (tenant, relationship)]

    async def due_for_deletion(self, now: datetime) -> list[MediaAsset]:
        return [a for a in self._assets.values() if a.discard_after is not None and a.discard_after <= now]

    async def remove_asset(self, tenant: str, relationship: str, asset_id: str) -> None:
        if await self.asset(tenant, relationship, asset_id) is not None:
            del self._assets[asset_id]

    async def add_quarantine(self, record: QuarantineRecord) -> None:
        self._quarantine.append(record)

    async def quarantine(self, tenant: str, relationship: str) -> list[QuarantineRecord]:
        return [r for r in self._quarantine if (r.tenant_id, r.relationship_id) == (tenant, relationship)]

    async def add_deletion(self, record: DeletionRecord) -> None:
        self._deletions.append(record)

    async def deletions(self, tenant: str, relationship: str) -> list[DeletionRecord]:
        return [r for r in self._deletions if (r.tenant_id, r.relationship_id) == (tenant, relationship)]
