"""The PR-side pieces the delivered observation handler needs for a trial: the source rows, the read budget, the cache and the gateway."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R019, R053)
# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §4, §5, §6, §8 (registry rows, read budget, cache, gateway)
# Constitutional basis: C-041, C-062, C-063, C-101
#
# Reused unchanged: `ObservationToolHandler` (target class, registry, budget, cache, gateway, fact normaliser), `SiteAuditAdapter`, `guard`,
# `FetchWorkerClient` (the signed token to the fetch worker) and `TrialObservation` (the notice, the source rules and the hostile-page screen).
#
# Two honest differences from the full chain, both for a trial and both recorded where they are decided:
# 1. The rows, the read budget and the cache have no Business Platform route yet, so they are held in the planner state (the delivered
#    observation tables stay for the paid path). The rows are data in `observation/trial-observation-sources.v1.json`.
# 2. A trial has no employment contract, so there is no Constitutional Engine receipt to present to the Constitutional Tool Gateway. The gateway
#    below runs the same source adapters the gateway's executor runs, after the notice, the source rules, the read budget and the spend reservation
#    have all agreed and while the stop checks are clear. Whether that replaces the gateway for a trial is the Enterprise Architect's decision
#    (ADR-072 C.7 (d) names the gateway); until it is decided the read is off unless trial_observation_enabled is exactly "true".

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from observation.adapters import (
    GoogleConnectedAdapter,
    PlacesAdapter,
    SiteAuditAdapter,
    SourceAdapter,
    YouTubePublicAdapter,
    guard,
)
from observation.cache import HIT, MISS, RETENTION_EXPIRED, CacheEntry, Lookup
from observation.facts import AdapterResult, Fact, ObservationRequest
from observation.fetch_client import FetchWorkerClient
from observation.registry import ObservationSourceRegistry
from runtime_switches import switch_is_on
from tool_handlers import ToolContext
from tool_handlers.observation import ObservationToolHandler
from trial_observation_routes import BpObservationRoutes
from trial_read_safety import HostGuard, PacedFetchPort, ReadLimits, SourceBudget

SOURCES_PATH = Path(__file__).resolve().parent / "observation" / "trial-observation-sources.v1.json"
CACHE_PREFIX = "obscache:"
READS_PREFIX = "obs_reads:"
MAXIMUM_CACHE_CHARACTERS = 3000
DEFAULT_READS_PER_DAY = 6


class TrialObservationRowsInvalid(ValueError):  # noqa: N818 - a domain condition name shared with the observation tests
    """The trial source rows break their own rules; nothing is read from them."""


class DataRegistryRows:
    """RegistryRows from data: which sources a trial may read and under what policy. A row that names a missing field is refused at load."""

    REQUIRED = ("access", "threadUnit", "cacheTtlHours", "targetClasses")

    def __init__(self, document: Mapping[str, Any]) -> None:
        sources = document.get("sources")
        if not isinstance(sources, Mapping) or not sources:
            raise TrialObservationRowsInvalid("TRIAL_SOURCES_EMPTY")
        for source, row in sources.items():
            if (
                not isinstance(row, Mapping)
                or any(name not in row for name in self.REQUIRED)
                or not isinstance(row["cacheTtlHours"], int)
            ):
                raise TrialObservationRowsInvalid(f"TRIAL_SOURCE_INVALID:{source}")
        self._rows = {str(source): dict(row) for source, row in sources.items()}
        reads = document.get("maxReadsPerDay", DEFAULT_READS_PER_DAY)
        self.max_reads_per_day = reads if isinstance(reads, int) and not isinstance(reads, bool) and reads >= 0 else 0
        self.limits = ReadLimits.from_document(document)

    @classmethod
    def load(cls, path: Path = SOURCES_PATH) -> DataRegistryRows:
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def rows(self) -> Mapping[str, Mapping[str, Any]]:
        return self._rows


class StateReadBudget:
    """ReadBudget: reads per relationship per day, in total and by source, counted in the planner state. The read's cost is reserved separately by
    the spend port."""

    def __init__(
        self, facts: Any, per_day: int, clock: Callable[[], datetime] | None = None, per_source: Mapping[str, int] | None = None
    ) -> None:
        limits = ReadLimits(per_relationship_per_day=per_day, per_source_per_day=dict(per_source or {}))
        self._budget = SourceBudget(facts, limits, clock or (lambda: datetime.now(timezone.utc)))

    def reserve(self, context: ToolContext, source: str) -> bool:
        return self._budget.reserve(context.relationship_id, source)


class StateObservationCache:
    """ObservationCachePort over the planner state. An entry holds facts only (never a page), is served while fresh, and is dropped when its
    retention has passed. An entry too large for the state is simply not cached, so the page is read again."""

    def __init__(self, facts: Any) -> None:
        self._facts = facts

    @staticmethod
    def _name(key: str) -> str:
        return CACHE_PREFIX + hashlib.sha256(key.encode("utf-8")).hexdigest()[:48]

    def get(self, relationship_id: str, key: str, now: datetime, max_age_hours: int | None) -> Lookup:
        stored = self._facts.get(relationship_id, self._name(key))
        if not isinstance(stored, Mapping):
            return Lookup(MISS)
        try:
            entry = CacheEntry(
                relationship_id,
                str(stored["s"]),
                str(stored["o"]),
                datetime.fromisoformat(str(stored["t"])),
                list(stored["f"]),
                list(stored["l"]),
                int(stored["ttl"]),
                stored.get("ret"),
                stored.get("r"),
            )
        except (KeyError, ValueError, TypeError):
            return Lookup(MISS)
        if entry.retention_days is not None and now - entry.observed_at > timedelta(days=entry.retention_days):
            self._facts.put(relationship_id, self._name(key), {})
            return Lookup(RETENTION_EXPIRED)
        limit = min(entry.ttl_hours, max_age_hours if max_age_hours is not None else entry.ttl_hours)
        return Lookup(HIT, entry) if now - entry.observed_at <= timedelta(hours=limit) else Lookup(MISS)

    def put(self, key: str, entry: CacheEntry) -> None:
        stored = {
            "s": entry.source,
            "o": entry.observation_id,
            "t": entry.observed_at.isoformat(),
            "f": entry.facts,
            "l": entry.limitations,
            "ttl": entry.ttl_hours,
            "ret": entry.retention_days,
            "r": entry.source_rule,
        }
        if len(json.dumps(stored, ensure_ascii=False)) <= MAXIMUM_CACHE_CHARACTERS:
            self._facts.put(entry.relationship_id, self._name(key), stored)


class BoundFetchPort:
    """FetchWorkerPort for one relationship: the token the worker verifies names this tenant and this relationship."""

    def __init__(self, client: FetchWorkerClient, tenant: str, relationship: str) -> None:
        self._client, self._tenant, self._relationship = client, tenant, relationship

    def audit(self, url: str) -> dict[str, Any]:
        return self._client.audit(url, self._tenant, self._relationship)


class TrialSiteAuditAdapter(SiteAuditAdapter):
    """The delivered site audit plus one derived fact: `website_found` is true when the page answered with a success status, so an owner who gave
    only a website still gets a first hello from something observed. It is derived from the audit's own `http_status`, never assumed; a page that
    did not answer, or a read that returned nothing, adds nothing."""

    def read(self, request: ObservationRequest) -> AdapterResult:
        result = super().read(request)
        status = next((fact.value for fact in result.facts if fact.key == "http_status"), None)
        found = isinstance(status, int) and not isinstance(status, bool) and 200 <= status < 300
        if found and not any(fact.key == "website_found" for fact in result.facts):
            url = str(request.target.get("url", ""))
            result.facts.append(Fact("website_found", True, f"site:{url}#http_status"))
        return result


class TrialDirectGateway:
    """GatewayPort for a trial: only `observe.read`, only through a source adapter, and a source with no adapter is simply unavailable."""

    def __init__(self, adapter_for: Callable[[str, ToolContext], SourceAdapter | None]) -> None:
        self._adapter_for = adapter_for

    def call(self, tool_name: str, args: dict[str, Any], context: ToolContext) -> dict[str, Any]:
        if tool_name != "observe.read":
            raise RuntimeError("a trial gateway runs observe.read only")
        adapter = self._adapter_for(str(args["source"]), context)
        if adapter is None:
            return {"status": "source_unavailable", "facts": [], "limitations": ["The source could not be read"], "reads": 0}
        request = ObservationRequest(
            source=args["source"],
            target=args["target"],
            question=args["question"],
            purpose=args["purpose"],
            relationship_id=args["relationshipId"],
            window_days=args.get("windowDays"),
            target_class=args.get("targetClass"),
        )
        result = guard(adapter, request)
        return {
            "status": result.status,
            "facts": result.facts,
            "limitations": result.limitations,
            "reads": result.reads,
            "reason": result.reason,
        }


def fetch_client(environ: Mapping[str, str], environment: str) -> FetchWorkerClient | None:
    """The signed client of the fetch worker, or None when its address or its caller key is not configured (then no site is read)."""
    base_url, pem = environ.get("SAFE_FETCH_WORKER_URL"), environ.get("SAFE_FETCH_CALLER_PRIVATE_KEY_PEM")
    if not base_url or not pem:
        return None
    key = load_pem_private_key(pem.encode("ascii"), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("the fetch worker caller key must be Ed25519")
    return FetchWorkerClient(base_url, key, environment)


def build_observation_handler(
    *,
    facts: Any,
    environ: Mapping[str, str],
    environment: str,
    switches: object,
    book: Any,
    rules: Any,
    own_targets: Callable[[str], Sequence[Mapping[str, Any]]],
    rows: DataRegistryRows | None = None,
    client: FetchWorkerClient | None = None,
    routes: BpObservationRoutes | None = None,
    host_guard: HostGuard | None = None,
) -> ObservationToolHandler | None:
    """The delivered handler with the trial's rows, budget, cache and gateway, or None when there is nothing to read through: neither the fetch
    worker (public pages) nor the Business Platform observation route (the owner's Google page, a public place, a public channel) is configured.

    Every public host is read through one gate shared by all relationships (a minimum delay and a token bucket), and a source with no way to be
    read is unavailable and says so."""
    from trial_observation import ConfirmedTargetPolicy, SourceRuleCache

    worker = client if client is not None else fetch_client(environ, environment)
    if worker is None and routes is None:
        return None
    data = rows or DataRegistryRows.load()
    gate = host_guard or HostGuard(
        ReadLimits(
            per_relationship_per_day=data.max_reads_per_day,
            per_source_per_day=data.limits.per_source_per_day,
            min_delay_seconds=data.limits.min_delay_seconds,
            max_pace_wait_seconds=data.limits.max_pace_wait_seconds,
            bucket_capacity=data.limits.bucket_capacity,
            bucket_refill_per_minute=data.limits.bucket_refill_per_minute,
        )
    )

    def adapter_for(source: str, context: ToolContext) -> SourceAdapter | None:
        if source == "site.audit" and worker is not None:
            return TrialSiteAuditAdapter(
                PacedFetchPort(BoundFetchPort(worker, context.tenant_ref, context.relationship_id), gate)
            )
        if routes is None:
            return None
        bound = routes.bound(context.relationship_id)
        if source == "google.connected":
            return GoogleConnectedAdapter(bound)
        if source == "google.place_public":
            return PlacesAdapter(bound)
        if source == "youtube.public":
            return YouTubePublicAdapter(bound)
        return None

    return ObservationToolHandler(
        ObservationSourceRegistry(
            data, lambda unit: switch_is_on(switches, "trial_observation_enabled", environ), fetch_worker_qualified=False
        ),
        ConfirmedTargetPolicy(book, own_targets),
        StateReadBudget(facts, data.max_reads_per_day, per_source=data.limits.per_source_per_day),
        SourceRuleCache(StateObservationCache(facts), rules),
        TrialDirectGateway(adapter_for),
    )


__all__ = [
    "BoundFetchPort",
    "DataRegistryRows",
    "StateObservationCache",
    "StateReadBudget",
    "TrialDirectGateway",
    "TrialObservationRowsInvalid",
    "TrialSiteAuditAdapter",
    "build_observation_handler",
    "fetch_client",
]
