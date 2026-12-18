"""observe.read: a read of a registered source, through the budget, the cache and the Constitutional Tool Gateway, in that order."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §5, §6, §8 and §10 (ObservationToolHandler, GC-R001 to GC-R012)
# Implements: adr/ADR-063-skill-tool-surface-and-fetch-worker.md sections 2 and 4
# Constitutional basis: C-041, C-062, C-063, C-091
from __future__ import annotations

import hashlib
from typing import Any, Protocol

from observation.cache import HIT, RETENTION_EXPIRED, CacheEntry, Clock, ObservationCachePort, cache_key, utc_now
from observation.executor import GatewayPort
from observation.facts import Fact, normalise
from observation.registry import ObservationSourceRegistry, SourceNotEnabledError, SourceRow
from tool_handlers import ToolContext, ToolOutcome

COMPETITOR_CLASS = "OWNER_NAMED_COMPETITOR"
OWN_CLASS = "OWN_PRESENCE"
STATUS_MAP = {
    "ok": ("OK", None),
    "partial": ("PARTIAL", None),
    "needs_connection": ("REFUSED", "needs_connection"),
    "scope_missing": ("REFUSED", "scope_missing"),
    "source_unavailable": ("FAILED", "source_unavailable"),
    "rate_limited": ("FAILED", "rate_limited"),
    "terms_blocked": ("REFUSED", "terms_blocked"),
}
_RETENTION_REASON = "Google-derived data"


class TargetPolicy(Protocol):  # pragma: no cover
    """The platform decides what a target is: the owner's own presence, a place she named or confirmed, or neither. A skill cannot say."""

    def target_class(self, relationship_id: str, source: str, target: dict[str, Any]) -> str | None: ...


class ReadBudget(Protocol):  # pragma: no cover
    """Business Platform's ObservationCallLedger: counts the read against the plan's monthly budget and refuses before the provider."""

    def reserve(self, context: ToolContext, source: str) -> bool: ...


class ObservationToolHandler:
    def __init__(
        self,
        registry: ObservationSourceRegistry,
        policy: TargetPolicy,
        budget: ReadBudget,
        cache: ObservationCachePort,
        gateway: GatewayPort,
        clock: Clock = utc_now,
    ) -> None:
        self._registry = registry
        self._policy = policy
        self._budget = budget
        self._cache = cache
        self._gateway = gateway
        self._clock = clock

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        args = request["args"]
        source, target = args["source"], dict(args["target"])
        # The class comes from the platform; any permission a skill typed into the target is not read.
        target_class = self._policy.target_class(context.relationship_id, source, target)
        competitor = target_class == COMPETITOR_CLASS
        try:
            row = self._registry.resolve(source, competitor=competitor)
        except SourceNotEnabledError:
            return ToolOutcome.refused("source_not_enabled", "This source is not available yet")
        if target_class is None or (row.target_classes and target_class not in row.target_classes):
            return ToolOutcome.refused("target_forbidden", "This target is not one the owner named or owns")
        window = args.get("window", {}).get("days")
        key = cache_key(context.relationship_id, source, target, args["question"], window)
        now = self._clock()
        lookup = self._cache.get(context.relationship_id, key, now, args.get("freshness", {}).get("maxAgeHours"))
        limitations: list[str] = []
        if lookup.state == HIT and lookup.entry is not None:
            return self._ok(lookup.entry, row, True, 0.0, 0, list(lookup.entry.limitations), "ok")
        if lookup.state == RETENTION_EXPIRED:
            limitations.append("Earlier Google-derived facts expired after 30 days and were removed")
        try:
            allowed = self._budget.reserve(context, source)
        except Exception:
            return ToolOutcome.refused("read_budget_unavailable")
        if not allowed:
            return ToolOutcome.refused("read_budget_reached", "This month's reads are used up")
        try:
            answer = self._gateway.call(
                "observe.read",
                {
                    "provider": source,
                    "source": source,
                    "target": target,
                    "question": args["question"],
                    "purpose": args["purpose"],
                    "windowDays": window,
                    "relationshipId": context.relationship_id,
                    "targetClass": target_class,
                },
                context,
            )
        except RuntimeError:
            # No RESERVED receipt: the gateway ran no source adapter.
            return ToolOutcome.refused("reservation_required")
        except Exception as blocked:
            return ToolOutcome.refused(
                "constitutional_blocked" if type(blocked).__name__ == "ConstitutionalBlockError" else "source_unavailable"
            )
        return self._finish(context, row, key, now, args, answer, limitations, lookup.state == RETENTION_EXPIRED)

    def _finish(
        self,
        context: ToolContext,
        row: SourceRow,
        key: str,
        now: Any,
        args: dict[str, Any],
        answer: dict[str, Any],
        limitations: list[str],
        expired: bool,
    ) -> ToolOutcome:
        status = str(answer.get("status", "source_unavailable"))
        limitations = [*limitations, *answer.get("limitations", [])]
        facts = normalise([fact for fact in answer.get("facts", []) if isinstance(fact, Fact)], limitations)
        cost = float(answer.get("costRupees", 0.0))
        reads = int(answer.get("reads", 1))
        if status not in ("ok", "partial") or (not facts and status == "ok"):
            mapped = STATUS_MAP.get(status, ("FAILED", "source_unavailable"))
            code = "retention_expired" if expired and mapped[1] == "source_unavailable" else mapped[1]
            return ToolOutcome(
                status=mapped[0],
                error_code=code,
                limitations=limitations,
                data={
                    "status": code or status,
                    "facts": [],
                    "fromCache": False,
                    "cost": {"rupees": cost, "reads": reads},
                    "reason": answer.get("reason"),
                },
                cost_rupees=cost,
                untrusted=True,
            )
        observation_id = "obs_" + hashlib.sha256(f"{key}{now.isoformat()}".encode()).hexdigest()[:8]
        entry = CacheEntry(
            context.relationship_id,
            row.source,
            observation_id,
            now,
            [fact.as_dict(row.retention_days, _RETENTION_REASON if row.google_derived else None) for fact in facts],
            limitations,
            row.cache_ttl_hours,
            row.retention_days,
        )
        self._cache.put(key, entry)
        return self._ok(entry, row, False, cost, reads, limitations, status)

    @staticmethod
    def _ok(
        entry: CacheEntry, row: SourceRow, from_cache: bool, cost: float, reads: int, limitations: list[str], status: str
    ) -> ToolOutcome:
        data = {
            "status": status,
            "observationId": entry.observation_id,
            "observedAt": entry.observed_at.isoformat().replace("+00:00", "Z"),
            "fromCache": from_cache,
            "facts": entry.facts,
            "cost": {"rupees": cost, "reads": reads},
        }
        # Quoted free text from outside stays flagged and is only ever evidence (L5), never part of a layer.
        return ToolOutcome(
            status="PARTIAL" if status == "partial" else "OK",
            data=data,
            cost_rupees=cost,
            limitations=limitations,
            untrusted=True,
        )
