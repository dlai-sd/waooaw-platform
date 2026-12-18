"""The observation cache: per relationship, source, target and parameters. A fresh hit costs nothing; an expired fact is purged, never returned."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §6 and §8 (ObservationCache, GC-R006, GC-R009, GC-R010)
# Constitutional basis: C-063, FD-22
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

HIT = "HIT"
MISS = "MISS"
RETENTION_EXPIRED = "RETENTION_EXPIRED"


def cache_key(relationship_id: str, source: str, target: Mapping[str, Any], question: str, window_days: int | None) -> str:
    """The relationship is part of the key, so another relationship can never read this entry (FD-22)."""
    body = json.dumps([relationship_id, source, target, question, window_days], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CacheEntry:
    relationship_id: str
    source: str
    observation_id: str
    observed_at: datetime
    facts: list[dict[str, Any]]
    limitations: list[str]
    ttl_hours: int
    retention_days: int | None
    # The source rule this entry was stored under (store, derive_only or live_only; WC220-R058). None for entries the delivered path wrote.
    source_rule: str | None = None


@dataclass(frozen=True)
class Lookup:
    state: str
    entry: CacheEntry | None = None


class ObservationCachePort(Protocol):  # pragma: no cover
    """Business Platform's observation tables over a signed internal route, with row security by relationship."""

    def get(self, relationship_id: str, key: str, now: datetime, max_age_hours: int | None) -> Lookup: ...

    def put(self, key: str, entry: CacheEntry) -> None: ...


class InMemoryObservationCache:
    def __init__(self) -> None:
        self._entries: dict[tuple[str, str], CacheEntry] = {}
        self.purged = 0

    def get(self, relationship_id: str, key: str, now: datetime, max_age_hours: int | None) -> Lookup:
        entry = self._entries.get((relationship_id, key))
        if entry is None:
            return Lookup(MISS)
        if entry.retention_days is not None and now - entry.observed_at > timedelta(days=entry.retention_days):
            del self._entries[(relationship_id, key)]
            self.purged += 1
            return Lookup(RETENTION_EXPIRED)
        age = now - entry.observed_at
        limit = min(entry.ttl_hours, max_age_hours if max_age_hours is not None else entry.ttl_hours)
        return Lookup(HIT, entry) if age <= timedelta(hours=limit) else Lookup(MISS)

    def put(self, key: str, entry: CacheEntry) -> None:
        self._entries[(entry.relationship_id, key)] = entry


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


Clock = Callable[[], datetime]
