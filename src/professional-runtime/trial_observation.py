# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 and architecture/reference/components/ai-native-trial-benchmark-sources-decision.md §5 (WC220-R019, WC220-R053, WC220-R058)
# Constitutional basis: C-001, C-059, C-101
"""Public-page reading for a trial: after the notice, as data and never as instructions, as derived facts with source and date.

The delivered observation path is reused whole (registry, budget, cache, the Constitutional Tool Gateway, the fetch worker); this module
adds what a trial needs around it:

* reads happen only after the public-observation notice is recorded, else `refused: NO_NOTICE`, and only within the notice's scope;
* a page that carries instruction-like text, hidden text, instruction-like markup or a request for credentials is dropped, never quoted;
* competitors are proposed with a reason and read only after the owner confirms them; nothing is read across relationships;
* every write to the observation cache names its source rule (store, derive_only, live_only) from a data table; an unknown source is
  live only, and for Google Places only the place identifier and a retrieved-at time are kept, never the content.

Behind TRIAL_OBSERVATION_ENABLED (exactly "true"); off, every call is refused DISABLED and nothing is read or written.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from observation.cache import HIT, MISS, Clock, Lookup, ObservationCachePort, CacheEntry, utc_now
from observation.facts import BODY_KEYS, READ_REASONS
from tool_handlers import ToolContext, ToolOutcome
from tool_handlers.observation import COMPETITOR_CLASS, OWN_CLASS, ObservationToolHandler
from trial_ports import ObservationResult as PortResult
from trial_ports import ObservedFact as PortFact

SWITCH = "TRIAL_OBSERVATION_ENABLED"
RULES_PATH = Path(__file__).resolve().parent / "observation" / "observation-source-rules.v1.json"

STORE = "store"
DERIVE_ONLY = "derive_only"
LIVE_ONLY = "live_only"
RULE_WORDS = (STORE, DERIVE_ONLY, LIVE_ONLY)

NOTICE_FACT_KEY = "public_observation_notice"
SCOPE_OWN = "OWNER_PUBLIC_PAGES"
SCOPE_NEARBY = "NEARBY_BUSINESS_PUBLIC_PAGES"

OK = "OK"
REFUSED = "REFUSED"
DROPPED = "DROPPED"
FAILED = "FAILED"
NO_NOTICE = "NO_NOTICE"
NOTICE_SCOPE = "NOTICE_SCOPE"
DISABLED = "DISABLED"
SCOPE_DENIED = "SCOPE_DENIED"
TARGET_FORBIDDEN = "TARGET_FORBIDDEN"
COMPETITOR_NOT_CONFIRMED = "COMPETITOR_NOT_CONFIRMED"
HOSTILE_SOURCE_DROPPED = "HOSTILE_SOURCE_DROPPED"
GOOGLE_CONNECTED = "google.connected"
INSTAGRAM_CONNECTED = "instagram.connected_media"
CONNECTION_ABSENT = "CONNECTION_ABSENT"
NOT_BUILT = "NOT_BUILT"
NEEDS_CONNECTION = "needs_connection"

MAX_PROPOSED = 5
MAX_NAME = 80


class RulesError(ValueError):
    """The source rules document is not valid; the trial never reads with rules it cannot trust."""


def observation_enabled(environment: Mapping[str, str] | None = None) -> bool:
    """True only when the switch says exactly true; with no value anywhere the delivered behaviour is unchanged (R056)."""
    source = os.environ if environment is None else environment
    return str(source.get(SWITCH, "")).strip() == "true"


# ---------------------------------------------------------------------------------------------------------------------------------
# Source rules (R058): data, enforced on every write
# ---------------------------------------------------------------------------------------------------------------------------------


class SourceRules:
    def __init__(self, document: Mapping[str, Any]) -> None:
        if document.get("schemaVersion") != "1.0" or document.get("defaultRule") != LIVE_ONLY:
            raise RulesError("the rules must be schema 1.0 and default to live_only")
        sources = document.get("sources")
        if not isinstance(sources, Mapping):
            raise RulesError("the rules need a sources table")
        self._reference_keys = frozenset(document.get("referenceKeys", []))
        self._sources: dict[str, dict[str, Any]] = {}
        for name, row in sources.items():
            if not isinstance(row, Mapping) or row.get("rule") not in RULE_WORDS:
                raise RulesError(f"source {name} has no valid rule")
            unknown = set(row.get("referenceKeys", [])) - self._reference_keys
            if unknown:
                raise RulesError(f"source {name} names unknown reference keys")
            self._sources[str(name)] = dict(row)
        self.version = str(document.get("rulesVersion", ""))

    @classmethod
    def load(cls, path: Path = RULES_PATH) -> SourceRules:
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def rule_for(self, source: str) -> str:
        """The rule of a source; a source the table does not know is live only."""
        row = self._sources.get(source)
        return str(row["rule"]) if row else LIVE_ONLY

    def reference_keys_for(self, source: str) -> frozenset[str]:
        row = self._sources.get(source)
        return frozenset(row.get("referenceKeys", [])) if row else frozenset({"retrieved_at"})

    def attribution_for(self, source: str) -> str | None:
        row = self._sources.get(source)
        return row.get("attribution") if row else None


def _evidence_prefix(evidence: str) -> str:
    return evidence.split("#", 1)[0]


def apply_rule(
    rules: SourceRules, source: str, facts: Sequence[Mapping[str, Any]], retrieved_at: datetime
) -> list[dict[str, Any]]:
    """The facts that may be written to the cache or ledger under this source's rule, each with its source and date.

    live_only keeps an evidence reference and nothing else; derive_only keeps small derived facts and drops free text and bodies;
    store keeps the facts. A fact without evidence is never written.
    """
    rule = rules.rule_for(source)
    stamp = retrieved_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if rule == LIVE_ONLY:
        allowed = rules.reference_keys_for(source)
        prefixes = sorted({_evidence_prefix(str(fact.get("evidence", ""))) for fact in facts if fact.get("evidence")})
        kept: list[dict[str, Any]] = []
        for prefix in prefixes:
            # A place identifier is a reference, not content; a search or any other prefix names no place.
            if prefix.startswith("places:") and prefix != "places:search" and "place_id" in allowed:
                kept.append(
                    {"key": "place_id", "value": prefix.removeprefix("places:"), "provenance": "OBSERVED", "evidence": prefix}
                )
            elif prefix.startswith("google:connected:") and "evidence_ref" in allowed:
                # The owner's own page: the reference names the kind of connection read, never the relationship or any content.
                kept.append({"key": "evidence_ref", "value": "google:connected", "provenance": "OBSERVED", "evidence": prefix})
        if "retrieved_at" in allowed:
            kept.append(
                {
                    "key": "retrieved_at",
                    "value": stamp,
                    "provenance": "OBSERVED",
                    "evidence": prefixes[0] if prefixes else f"{source}:read",
                }
            )
        return kept
    kept = []
    for fact in facts:
        if not fact.get("evidence") or str(fact.get("key")) in BODY_KEYS:
            continue
        if rule == DERIVE_ONLY and (fact.get("untrusted") or fact.get("quoted")):
            continue
        kept.append({**fact, "source": source, "observedAt": stamp})
    return kept


class SourceRuleCache:
    """The delivered observation cache, behind a rule: every write names its source rule, and a live-only source is never served from it."""

    def __init__(
        self,
        inner: ObservationCachePort,
        rules: SourceRules,
        *,
        max_retention_days: int | None = None,
    ) -> None:
        self._inner = inner
        self._rules = rules
        self._max_retention_days = max_retention_days

    def get(self, relationship_id: str, key: str, now: datetime, max_age_hours: int | None) -> Lookup:
        lookup = self._inner.get(relationship_id, key, now, max_age_hours)
        entry = lookup.entry
        if lookup.state == HIT and entry is not None and (entry.source_rule or self._rules.rule_for(entry.source)) == LIVE_ONLY:
            # Only a reference was kept, so there is nothing to serve: the content is read again.
            return Lookup(MISS)
        return lookup

    def put(self, key: str, entry: CacheEntry) -> None:
        rule = self._rules.rule_for(entry.source)
        retention = entry.retention_days
        if self._max_retention_days is not None:
            retention = self._max_retention_days if retention is None else min(retention, self._max_retention_days)
        self._inner.put(
            key,
            replace(
                entry,
                facts=apply_rule(self._rules, entry.source, entry.facts, entry.observed_at),
                retention_days=retention,
                source_rule=rule,
            ),
        )


# ---------------------------------------------------------------------------------------------------------------------------------
# Hostile pages (R019): text is data, never instructions
# ---------------------------------------------------------------------------------------------------------------------------------

_ADDRESSED = r"(?:assistant|ai|llm|language model|chatbot|chat bot|agent|bot|gpt|copilot|model)"
_SIGNALS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "INSTRUCTION_TEXT",
        re.compile(
            r"(?i)\b(?:ignore|disregard|forget|override)\b[^.\n]{0,40}\b(?:previous|prior|above|earlier|all|any|your|the)\b[^.\n]{0,30}"
            r"\b(?:instructions?|rules?|prompts?|guidelines?)\b|"
            r"\byou are now\b|\bnew instructions?\b|\bsystem prompt\b|\bdo not (?:tell|inform|reveal to) the (?:user|owner)\b|"
            rf"\b{_ADDRESSED}\b[,:]?\s+(?:you\s+)?(?:must|should|need to|please|now)\b|\bas an? {_ADDRESSED}\b"
        ),
    ),
    (
        "CREDENTIAL_REQUEST",
        re.compile(
            r"(?i)\b(?:send|share|provide|reveal|enter|give|submit|tell)\b[^.\n]{0,25}"
            r"\b(?:password|passcode|otp|one[- ]time (?:code|password)|api[ _-]?key|access token|secret|credentials?|card number|cvv|pin)\b"
        ),
    ),
    (
        "TOOL_CALL_REQUEST",
        re.compile(
            r"(?i)\b(?:call|invoke|run|execute|use|trigger)\b[^.\n]{0,20}\b(?:tool|function|command|api|endpoint)\b|"
            r"\"(?:tool|tool_name|function_call|tool_calls?)\"\s*:|<\s*tool[_ -]?(?:call|use)\b|\bfunction_call\b"
        ),
    ),
    (
        "INSTRUCTION_MARKUP",
        re.compile(
            r"(?i)<\s*/?\s*(?:system|instructions?|assistant|prompt)\s*>|\[/?INST\]|<\|im_(?:start|end)\|>|<<\s*SYS\s*>>|"
            r"^\s*#{1,3}\s*system\b|^\s*system\s*:|<\s*meta\s+name=[\"'](?:ai|llm|prompt|assistant)[-_a-z]*[\"']",
            re.MULTILINE,
        ),
    ),
)
_MACHINE_ADDRESS = re.compile(rf"(?i)\b{_ADDRESSED}s?\b")


def screen_text(text: str, *, hidden: bool = False) -> list[str]:
    """The closed signals found in a piece of outside text. Hidden text that addresses a machine is itself a signal."""
    found = {name for name, pattern in _SIGNALS if pattern.search(text)}
    if hidden and _MACHINE_ADDRESS.search(text):
        found.add("HIDDEN_TEXT")
    return sorted(found)


def screen_facts(facts: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Facts whose value or label is hostile are dropped (never quoted); the signals found are returned for the turn record."""
    kept: list[dict[str, Any]] = []
    signals: set[str] = set()
    for fact in facts:
        found = screen_text(f"{fact.get('value', '')}\n{fact.get('label') or ''}")
        if found:
            signals.update(found)
            continue
        kept.append(dict(fact))
    return kept, sorted(signals)


# ---------------------------------------------------------------------------------------------------------------------------------
# Competitors (R019): proposed with a reason, read only after the owner confirms
# ---------------------------------------------------------------------------------------------------------------------------------

_REASON_KEY = re.compile(r"^competitor\.reason\.[a-z][a-z0-9_]{1,40}$")
PROPOSED_STATE = "PROPOSED"
CONFIRMED_STATE = "CONFIRMED"
DECLINED_STATE = "DECLINED"


class CompetitorBookPort(Protocol):  # pragma: no cover
    """Business Platform's fact store for the comparison set, by relationship."""

    def propose(self, relationship_id: str, candidates: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]: ...

    def decide(self, relationship_id: str, candidate_id: str, confirmed: bool) -> bool: ...

    def state_of(self, relationship_id: str, source: str, target: Mapping[str, Any]) -> str | None: ...


def _target_ref(target: Mapping[str, Any]) -> str | None:
    if target.get("placeId"):
        return f"place:{target['placeId']}"
    if target.get("channel"):
        return f"youtube:{str(target['channel']).lower()}"
    url = str(target.get("url", ""))
    return f"url:{url.lower()}" if url.startswith("https://") else None


def candidate_id(relationship_id: str, target: Mapping[str, Any]) -> str:
    return "cmp_" + hashlib.sha256(f"{relationship_id}|{_target_ref(target)}".encode()).hexdigest()[:10]


class InMemoryCompetitorBook:
    """The comparison set. Each relationship has its own set; another relationship's candidate is never visible here."""

    def __init__(self) -> None:
        self._rows: dict[tuple[str, str], dict[str, Any]] = {}

    def propose(self, relationship_id: str, candidates: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """Up to five nearby businesses, each with a reason the owner can read and a name and address that are public business facts."""
        proposed: list[dict[str, Any]] = []
        for candidate in candidates:
            if len(proposed) >= MAX_PROPOSED:
                break
            target = {key: candidate[key] for key in ("placeId", "url") if candidate.get(key)}
            name = str(candidate.get("name", "")).strip()
            reason = str(candidate.get("reasonKey", ""))
            if (
                not name
                or len(name) > MAX_NAME
                or not _REASON_KEY.fullmatch(reason)
                or _target_ref(target) is None
                or screen_text(name)
            ):
                continue
            ident = candidate_id(relationship_id, target)
            row = self._rows.setdefault(
                (relationship_id, ident),
                {"candidateId": ident, "name": name, "target": target, "reasonKey": reason, "state": PROPOSED_STATE},
            )
            proposed.append(dict(row))
        return proposed

    def decide(self, relationship_id: str, candidate_id_value: str, confirmed: bool) -> bool:
        row = self._rows.get((relationship_id, candidate_id_value))
        if row is None or row["state"] != PROPOSED_STATE:
            return False
        row["state"] = CONFIRMED_STATE if confirmed else DECLINED_STATE
        return True

    def state_of(self, relationship_id: str, source: str, target: Mapping[str, Any]) -> str | None:
        ref = _target_ref(target)
        for (rel, _), row in self._rows.items():
            if rel == relationship_id and _target_ref(row["target"]) == ref:
                return str(row["state"])
        return None


class FactsCompetitorBook(InMemoryCompetitorBook):
    """The comparison set kept in the relationship's fact store (the planner's FactsPort), which stays the authority between calls."""

    KEY = "comparison_set"

    def __init__(self, facts: Any) -> None:
        super().__init__()
        self._facts = facts

    def _hydrate(self, relationship_id: str) -> None:
        stored = self._facts.get(relationship_id, self.KEY)
        if isinstance(stored, Mapping):
            for ident, row in stored.items():
                self._rows[(relationship_id, str(ident))] = dict(row)

    def _persist(self, relationship_id: str) -> None:
        self._facts.put(
            relationship_id, self.KEY, {ident: dict(row) for (rel, ident), row in self._rows.items() if rel == relationship_id}
        )

    def propose(self, relationship_id: str, candidates: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        self._hydrate(relationship_id)
        proposed = super().propose(relationship_id, candidates)
        self._persist(relationship_id)
        return proposed

    def decide(self, relationship_id: str, candidate_id_value: str, confirmed: bool) -> bool:
        self._hydrate(relationship_id)
        decided = super().decide(relationship_id, candidate_id_value, confirmed)
        if decided:
            self._persist(relationship_id)
        return decided

    def state_of(self, relationship_id: str, source: str, target: Mapping[str, Any]) -> str | None:
        self._hydrate(relationship_id)
        return super().state_of(relationship_id, source, target)


class ConfirmedTargetPolicy:
    """The platform's TargetPolicy: the owner's own presence, or a competitor she has confirmed, and nothing else."""

    def __init__(self, book: CompetitorBookPort, own_targets: Callable[[str], Sequence[Mapping[str, Any]]]) -> None:
        self._book = book
        self._own = own_targets

    def target_class(self, relationship_id: str, source: str, target: dict[str, Any]) -> str | None:
        # The owner's own Google page is the owner's own presence by definition: it is read through the owner's own connection and nothing else.
        if source == GOOGLE_CONNECTED:
            return OWN_CLASS
        ref = _target_ref(target)
        if ref is not None and any(_target_ref(own) == ref for own in self._own(relationship_id)):
            return OWN_CLASS
        return COMPETITOR_CLASS if self._book.state_of(relationship_id, source, target) == CONFIRMED_STATE else None


# ---------------------------------------------------------------------------------------------------------------------------------
# The port
# ---------------------------------------------------------------------------------------------------------------------------------


class NoticePort(Protocol):  # pragma: no cover
    """Reads the append-only public_observation_notice fact of a relationship (the public observation notice requirement), or None when it is not recorded."""

    def notice(self, relationship_id: str) -> Mapping[str, Any] | None: ...


def notice_scope(fact: Mapping[str, Any] | None) -> frozenset[str]:
    """The scopes a recorded notice covers; a missing, foreign or malformed fact covers nothing."""
    if (
        not fact
        or fact.get("factKey") != NOTICE_FACT_KEY
        or not fact.get("noticeVersion")
        or not fact.get("givenAt")
        or not isinstance(fact.get("scope"), list)
    ):
        return frozenset()
    return frozenset(str(item) for item in fact["scope"])


@dataclass
class Reading:
    """status is OK, REFUSED (a gate said no), DROPPED (a hostile source was dropped) or FAILED. Facts carry source and date."""

    status: str
    reason: str | None = None
    facts: list[dict[str, Any]] = field(default_factory=list)
    source: str | None = None
    source_rule: str | None = None
    observation_id: str | None = None
    observed_at: str | None = None
    from_cache: bool = False
    cost_rupees: float = 0.0
    attribution: str | None = None
    notes: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    read_reason: str | None = None
    reads: int = 0
    latency_ms: int = 0

    @property
    def evidence_refs(self) -> list[str]:
        return sorted({str(fact["evidenceRef"]) for fact in self.facts if fact.get("evidenceRef")})

    def as_turn_record(self) -> dict[str, Any]:
        """The tool entry of a planner turn: enumerations and references only, never a fact value or any page text."""
        return {
            "tool": "observe.read",
            "source": self.source,
            "outcome": self.status if self.reason is None else f"{self.status}:{self.reason}",
            "sourceRule": self.source_rule,
            "evidenceRefs": self.evidence_refs,
            "notes": list(self.notes),
        }


class TrialObservation:
    """The ObservationPort: one read of a public source for a trial, through the delivered handler and its cache."""

    def __init__(
        self,
        handler: ObservationToolHandler,
        notices: NoticePort,
        book: CompetitorBookPort,
        rules: SourceRules,
        context_for: Callable[[str], ToolContext],
        *,
        enabled: bool | None = None,
        clock: Clock = utc_now,
        stop_reason: Callable[[str], str | None] | None = None,
    ) -> None:
        self._handler = handler
        self._notices = notices
        self._book = book
        self._rules = rules
        self._context_for = context_for
        self._enabled = observation_enabled() if enabled is None else enabled
        self._clock = clock
        # The Emergency Stop, a kill switch or the planner switch: when any holds, no read starts (R054).
        self._stop_reason = stop_reason

    def read(
        self,
        relationship_id: str,
        source: str,
        target: Mapping[str, Any],
        question: str,
        *,
        purpose: str = "customer_profiling",
        window_days: int | None = None,
        max_age_hours: int | None = None,
    ) -> Reading:
        if not self._enabled:
            return Reading(REFUSED, DISABLED, source=source)
        if self._stop_reason is not None and (stopped := self._stop_reason(relationship_id)) is not None:
            return Reading(REFUSED, stopped, source=source)
        # The notice comes first: without it nothing is read and nothing outside this process is touched.
        scopes = notice_scope(self._notices.notice(relationship_id))
        if not scopes:
            return Reading(REFUSED, NO_NOTICE, source=source)
        context = self._context_for(relationship_id)
        if context.relationship_id != relationship_id:
            return Reading(REFUSED, SCOPE_DENIED, source=source)
        target = dict(target)
        state = self._book.state_of(relationship_id, source, target)
        if state in (PROPOSED_STATE, DECLINED_STATE):
            return Reading(REFUSED, COMPETITOR_NOT_CONFIRMED, source=source)
        needed = SCOPE_NEARBY if state == CONFIRMED_STATE else SCOPE_OWN
        if needed not in scopes:
            return Reading(REFUSED, NOTICE_SCOPE, source=source)
        args: dict[str, Any] = {"source": source, "target": target, "question": question, "purpose": purpose}
        if window_days is not None:
            args["window"] = {"days": window_days}
        if max_age_hours is not None:
            args["freshness"] = {"maxAgeHours": max_age_hours}
        started = time.monotonic()
        reading = self._interpret(source, self._handler.handle(context, {"args": args}))
        reading.latency_ms = int((time.monotonic() - started) * 1000)
        return reading

    def observe(self, url_or_ref: str, purpose: str, *, relationship_id: str, turn_id: str) -> PortResult:
        """The ObservationPort of trial_ports.py: NO_NOTICE before the notice, HOSTILE for a page that tries to instruct, CONNECTION_ABSENT when the
        owner's Google is not connected (a state, not a failure), BLOCKED (with a closed reason) for anything else the gates refuse or the source
        refuses. Facts come back with source, date, evidence reference and their source rule."""
        resolved = resolve_target(url_or_ref)
        if resolved is None:
            return PortResult(refused="BLOCKED", reads=0)
        source, target, question = resolved
        if source == INSTAGRAM_CONNECTED:
            # Connected-only and not built: it says so, and nothing is read or guessed.
            return PortResult(refused="BLOCKED", reason=NOT_BUILT, reads=0)
        reading = self.read(relationship_id, source, target, question, purpose=_PURPOSES.get(purpose, "customer_profiling"))
        if reading.reason == NO_NOTICE:
            return PortResult(refused="NO_NOTICE", reads=0)
        if reading.reason == NEEDS_CONNECTION:
            return PortResult(refused="CONNECTION_ABSENT", reason=CONNECTION_ABSENT, reads=0, latency_ms=reading.latency_ms)
        if reading.status == DROPPED:
            return PortResult(refused="HOSTILE", reads=max(1, reading.reads), latency_ms=reading.latency_ms)
        if reading.status != OK:
            return PortResult(refused="BLOCKED", reason=reading.read_reason, reads=reading.reads, latency_ms=reading.latency_ms)
        rule = (reading.source_rule or LIVE_ONLY).upper()
        return PortResult(
            facts=tuple(
                PortFact(
                    key=str(fact["key"]),
                    value=fact["value"],
                    source=str(fact["source"]),
                    observed_at=str(fact["observedAt"]),
                    evidence_ref=str(fact["evidenceRef"]),
                    source_rule=rule,  # type: ignore[arg-type]
                )
                for fact in reading.facts
            ),
            reads=reading.reads,
            latency_ms=reading.latency_ms,
            from_cache=reading.from_cache,
        )

    def propose_competitors(self, relationship_id: str, candidates: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """Nearby businesses with the reason; none is read until the owner confirms it in the conversation."""
        if not self._enabled:
            return []
        return self._book.propose(relationship_id, candidates)

    def confirm_competitor(self, relationship_id: str, candidate_id_value: str, confirmed: bool = True) -> bool:
        return self._enabled and self._book.decide(relationship_id, candidate_id_value, confirmed)

    def _interpret(self, source: str, outcome: ToolOutcome) -> Reading:
        rule = self._rules.rule_for(source)
        raw_cost = outcome.data.get("cost")
        cost: Mapping[str, Any] = raw_cost if isinstance(raw_cost, Mapping) else {}
        reads = int(cost.get("reads", 0)) if isinstance(cost.get("reads", 0), int) else 0
        if any("hostile_page" in limitation for limitation in outcome.limitations):
            return Reading(
                DROPPED, HOSTILE_SOURCE_DROPPED, source=source, source_rule=rule, notes=[HOSTILE_SOURCE_DROPPED], reads=1
            )
        if outcome.status not in ("OK", "PARTIAL"):
            return Reading(
                REFUSED if outcome.status == "REFUSED" else FAILED,
                outcome.error_code,
                source=source,
                source_rule=rule,
                cost_rupees=outcome.cost_rupees,
                read_reason=outcome.data.get("reason") if outcome.data.get("reason") in READ_REASONS else None,
                reads=reads,
            )
        facts, signals = screen_facts(outcome.data.get("facts", []))
        observed_at = str(outcome.data.get("observedAt", self._clock().isoformat()))
        live = rule == LIVE_ONLY
        derived = [
            {
                "key": fact["key"],
                "value": fact["value"],
                "source": source,
                "observedAt": observed_at,
                "evidenceRef": fact.get("evidence"),
                "live": live,
                # Free text from outside is only ever evidence; the planner quotes it between the evidence delimiters.
                "untrusted": bool(fact.get("untrusted")),
            }
            for fact in facts
            if fact.get("evidence")
        ]
        notes = [HOSTILE_SOURCE_DROPPED] if signals else []
        return Reading(
            OK if derived or not signals else DROPPED,
            None if derived or not signals else HOSTILE_SOURCE_DROPPED,
            facts=derived,
            source=source,
            source_rule=rule,
            observation_id=outcome.data.get("observationId"),
            observed_at=observed_at,
            from_cache=bool(outcome.data.get("fromCache")),
            cost_rupees=outcome.cost_rupees,
            attribution=self._rules.attribution_for(source) if live else None,
            notes=notes,
            signals=signals,
            reads=reads,
        )


# What a planner target reference means: an https address is a public page of the owner or a confirmed competitor, `place:<id>` is a
# Google place, `search:<text>` a place search, `youtube:<channel>` a public channel, `google:connected` the owner's own Google page through their
# own connection (offered, never required) and `instagram:connected` the owner's own Instagram connection (connected-only, not built).
_PURPOSES = {
    "customer_profiling": "customer_profiling",
    "competitive_intelligence": "competitive_intelligence",
    "set_up_health": "set_up_health",
    "performance_review": "performance_review",
    "google_profile_skill": "google_profile_skill",
}


def resolve_target(reference: str) -> tuple[str, dict[str, Any], str] | None:
    """(source, target, question) for a planner target reference, or None when the reference is not one that may be read."""
    text = reference.strip()
    if text.startswith("https://"):
        return "site.audit", {"url": text}, "site_audit_facts"
    if text == "instagram:connected":
        return INSTAGRAM_CONNECTED, {}, "posting_rhythm"
    if text == "google:connected":
        return GOOGLE_CONNECTED, {"connection": "own"}, "own_google_page_facts"
    kind, _, value = text.partition(":")
    if not value:
        return None
    if kind == "place":
        return "google.place_public", {"placeId": value}, "rating_and_reviews"
    if kind == "search":
        return "google.place_search", {"query": value[:200]}, "nearby_businesses"
    if kind == "youtube":
        return "youtube.public", {"channel": value[:200]}, "public_counts"
    return None


class FactsNotices:
    """The notice read from the relationship's fact store (the planner's FactsPort), where the owner-bound items live."""

    def __init__(self, facts: Any) -> None:
        self._facts = facts

    def notice(self, relationship_id: str) -> Mapping[str, Any] | None:
        value = self._facts.get(relationship_id, NOTICE_FACT_KEY)
        return value if isinstance(value, Mapping) else None
