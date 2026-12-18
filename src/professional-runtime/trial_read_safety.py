# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R067)
# Constitutional basis: C-001, C-059, C-101
"""Polite public reading: limits as data, a minimum delay per host and one token bucket per host shared by every relationship.

One noisy agent must never get the shared WAOOAW reader identity blocked by a site, so the pacing and the bucket belong to the host and not to the
relationship: a competitor page is read through the same gate as the owner's own page. A read the gate refuses is a plain `HOST_BUSY`; the planner
turns it into "I could not read it" and no fact is invented. The numbers are data in `observation/trial-observation-sources.v1.json`.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import timezone
from typing import Any
from urllib.parse import urlsplit

from observation.facts import HOST_BUSY, SourceDownError

DEFAULT_PER_RELATIONSHIP_PER_DAY = 12
DEFAULT_MIN_DELAY_SECONDS = 1.0
DEFAULT_MAX_PACE_WAIT_SECONDS = 3.0
DEFAULT_BUCKET_CAPACITY = 10
DEFAULT_BUCKET_REFILL_PER_MINUTE = 30.0
MAXIMUM_HOSTS_TRACKED = 2000


def _count(value: Any, default: int) -> int:
    """A whole non-negative count; anything else reads as zero so a malformed limit stops reading rather than lifting the limit."""
    if value is None:
        return default
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def _seconds(value: Any, default: float) -> float:
    if value is None:
        return default
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0 else 0.0


@dataclass(frozen=True)
class ReadLimits:
    per_relationship_per_day: int = DEFAULT_PER_RELATIONSHIP_PER_DAY
    per_source_per_day: Mapping[str, int] = field(default_factory=dict)
    min_delay_seconds: float = DEFAULT_MIN_DELAY_SECONDS
    max_pace_wait_seconds: float = DEFAULT_MAX_PACE_WAIT_SECONDS
    bucket_capacity: int = DEFAULT_BUCKET_CAPACITY
    bucket_refill_per_minute: float = DEFAULT_BUCKET_REFILL_PER_MINUTE

    @classmethod
    def from_document(cls, document: Mapping[str, Any]) -> ReadLimits:
        limits = document.get("limits")
        limits = limits if isinstance(limits, Mapping) else {}
        sources = limits.get("perSourcePerDay")
        bucket = limits.get("hostBucket")
        bucket = bucket if isinstance(bucket, Mapping) else {}
        total = document.get("maxReadsPerDay", limits.get("perRelationshipPerDay"))
        return cls(
            per_relationship_per_day=_count(total, DEFAULT_PER_RELATIONSHIP_PER_DAY),
            per_source_per_day={str(name): _count(value, 0) for name, value in sources.items()}
            if isinstance(sources, Mapping)
            else {},
            min_delay_seconds=_seconds(limits.get("minDelaySecondsPerHost"), DEFAULT_MIN_DELAY_SECONDS),
            max_pace_wait_seconds=_seconds(limits.get("maxPaceWaitSeconds"), DEFAULT_MAX_PACE_WAIT_SECONDS),
            bucket_capacity=_count(bucket.get("capacity"), DEFAULT_BUCKET_CAPACITY),
            bucket_refill_per_minute=_seconds(bucket.get("refillPerMinute"), DEFAULT_BUCKET_REFILL_PER_MINUTE),
        )

    def source_limit(self, source: str) -> int:
        """The most reads of one source per relationship per day; a source the table does not name has the relationship's whole allowance."""
        return self.per_source_per_day.get(source, self.per_relationship_per_day)


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().rstrip(".")


class HostGuard:
    """The gate in front of every public host: one reservation of a time slot (the minimum delay between reads of a host) and one token from the
    host's bucket. Shared by all relationships in the process; the fetch worker holds the same rule for everything that reaches it."""

    def __init__(
        self,
        limits: ReadLimits,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._limits, self._clock, self._sleep = limits, clock, sleep
        self._lock = threading.Lock()
        self._slots: dict[str, float] = {}
        self._buckets: dict[str, tuple[float, float]] = {}

    def admit(self, host: str) -> str | None:
        """None once the read may go (after waiting its turn); HOST_BUSY when the host's bucket is empty or the wait would be too long."""
        if not host:
            return HOST_BUSY
        with self._lock:
            now = self._clock()
            if host not in self._buckets and len(self._buckets) >= MAXIMUM_HOSTS_TRACKED:
                return HOST_BUSY
            tokens, stamp = self._buckets.get(host, (float(self._limits.bucket_capacity), now))
            tokens = min(
                float(self._limits.bucket_capacity), tokens + max(0.0, now - stamp) * self._limits.bucket_refill_per_minute / 60.0
            )
            if tokens < 1.0:
                self._buckets[host] = (tokens, now)
                return HOST_BUSY
            slot = max(now, self._slots.get(host, 0.0) + self._limits.min_delay_seconds) if host in self._slots else now
            wait = slot - now
            if wait > self._limits.max_pace_wait_seconds:
                self._buckets[host] = (tokens, now)
                return HOST_BUSY
            self._slots[host] = slot
            self._buckets[host] = (tokens - 1.0, now)
        if wait > 0:
            self._sleep(wait)
        return None


class PacedFetchPort:
    """FetchWorkerPort behind the host gate: a read the gate refuses never leaves this process."""

    def __init__(self, inner: Any, guard: HostGuard) -> None:
        self._inner, self._guard = inner, guard

    def audit(self, url: str) -> dict[str, Any]:
        reason = self._guard.admit(host_of(url))
        if reason is not None:
            raise SourceDownError(reason)
        result: dict[str, Any] = self._inner.audit(url)
        return result


class SourceBudget:
    """ReadBudget: per relationship per day, in total and by source, counted in the planner state. A cached read never reaches it."""

    PREFIX = "obs_reads:"

    def __init__(self, facts: Any, limits: ReadLimits, clock: Callable[[], Any]) -> None:
        self._facts, self._limits, self._clock = facts, limits, clock

    def reserve(self, relationship_id: str, source: str) -> bool:
        day = self._clock().astimezone(timezone.utc).date().isoformat()
        total_key, source_key = f"{self.PREFIX}{day}", f"{self.PREFIX}{day}:{source}"
        total = self._used(relationship_id, total_key)
        by_source = self._used(relationship_id, source_key)
        if total >= self._limits.per_relationship_per_day or by_source >= self._limits.source_limit(source):
            return False
        self._facts.put(relationship_id, total_key, total + 1)
        self._facts.put(relationship_id, source_key, by_source + 1)
        return True

    def _used(self, relationship_id: str, key: str) -> int:
        used = self._facts.get(relationship_id, key)
        return used if isinstance(used, int) and not isinstance(used, bool) else 0
