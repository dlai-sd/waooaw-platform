"""The production adapters of the trial planner: its ports over the delivered Business Platform stores and routes, built behind the Founder switches."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.4 to §6.13 (WC220-R011, R016, R019 to R021, R023, R025, R049, R052 to R054)
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5 to §6.9 (WC220-R018)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001, WC223-R002
# Constitutional basis: C-001, C-023, C-059, C-063, C-101, ADR-046
#
# Nothing here is on until the Founder switches ai_native_trial_ui and trial_planner_enabled are exactly "true"; the spend and the observation have
# their own switches and each fails closed when its switch, its data or its dependency is missing. Business Platform is the store: the planner state
# and the trajectory live in two small tables behind one signed route, the chase goes through the delivered alert declaration (NUDGE) and its cancel
# route, the lessons come from the delivered ledger context route, and the kill switch is read from the delivered skill kill switch store.

from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypeVar, cast
from uuid import NAMESPACE_URL, UUID, uuid5

import httpx
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from conversation_layer.expression import checked_model_reply, violates_guards
from holder_client_support import HotReloadClientTls, holder_async_client, holder_sync_client, signing_identity
from owner_notifications import (
    ALERT_OPERATION,
    ALERT_PURPOSE,
    ALERT_ROUTE,
    NUDGE,
    BusinessPlatformCallError,
    OwnerNotificationClient,
    SignedBusinessPlatformPost,
    alert_transport,
)
from planner_declaration import PlannerDeclaration
from runtime_switches import BUSINESS_PLATFORM, switch_is_on
from runtime_workload_credentials import CredentialHolder
from tool_handlers import ToolContext
from tool_loop import DocumentDeclarations
from trial_induction_planner import HookGate, InductionPlannerHook
from trial_induction import profiling_engagement
from trial_measure import KIND_MODEL, MEASURES, RateUnavailable, paise_from_rupees, paise_from_tokens
from trial_measure import logger as measure_logger
from trial_model_pass import MINT_ROUTE, ReservedEstimate, TrialPassGeneration, TrialPassSource, use_grant
from trial_observation_routes import OBSERVATION_ROUTE, BpObservationRoutes, request_key
from trial_planner import StopChecks, TurnPlanner, Wake
from trial_reader import (
    TRUST_EMPTY_VERDICT_WORDS,
    parse_json_object,
    piece_catalogue,
    plausible_reading,
    reader_input,
    sanitise_reading,
)
from trial_ports import (
    AskCandidate,
    CapReached,
    MomentCandidate,
    ObservationResult,
    ObserveTarget,
    PlannerContext,
    Reservation,
)
from trial_tools import TrialToolSet
from turn_degradation import DEPENDENCY_OUTAGE, UNCERTAINTY, cause_for_refusal, cause_for_tool, classify

logger = logging.getLogger(__name__)
T = TypeVar("T")

STATE_ROUTE = ("/internal/v1/trial-planner/state", "trialPlannerState", "TRIAL_PLANNER_STATE")
CANCEL_ROUTE = ("/internal/v1/alerts/cancel-nudges", "cancelNudges", "ALERT_CANCEL_NUDGES")
LEDGER_ROUTE = ("/internal/v1/ledger/context", "readLedgerContext", "LEDGER_READ")
KNOWLEDGE_ROUTE = ("/internal/v1/knowledge/industry", "writeIndustryKnowledge", "KNOWLEDGE_WRITE")
DATA_FILES = ("planner-declaration.v1.json", "trial-tools.v1.json", "tool-declarations.v1.json")
EMPLOYED_CAPABILITIES_FILE = "employed-capabilities.v1.json"
CONTEXT_KEY = "planner_context"
EVENTS_KEY = "trial_events"
REFS_KEY = "observation_refs"
EXPIRY_KEY = "trial_expires_at"
FINDINGS_KEY = "findings_confirmed"
MAXIMUM_STATE_CHARACTERS = 3400
MAXIMUM_EVENTS = 60
MAXIMUM_LESSONS = 12
ONCE_ONLY_EVENTS = frozenset({"trial.started", "public_observation_notice.recorded", "picture.ready"})


class PlannerStateUnavailable(RuntimeError):  # noqa: N818 - a domain condition name shared with the planner tests
    """The state, the tenant or a signal could not be read. A planner step that needs it stops and records a wait; it never guesses."""


class AsyncBridge:
    """Calls a coroutine on the service's event loop from a worker thread, where the planner runs. It refuses to be called from the loop itself."""

    def __init__(self, loop: asyncio.AbstractEventLoop, timeout: float = 12.0) -> None:
        self._loop, self._timeout = loop, timeout

    def call(self, coroutine: Awaitable[T]) -> T:
        try:
            if asyncio.get_running_loop() is self._loop:
                raise RuntimeError("the bridge is for worker threads, not for the event loop")
        except RuntimeError as error:
            if "bridge" in str(error):
                raise
        future: Future[T] = asyncio.run_coroutine_threadsafe(coroutine, self._loop)  # type: ignore[arg-type]
        try:
            return future.result(self._timeout)
        except Exception:
            future.cancel()
            raise


@dataclass(frozen=True)
class BoundTurn:
    tenant_id: str
    relationship_id: str
    agent_instance_id: str
    skill_id: str
    skill_version: str
    stopped: bool
    lifecycle: str
    engagement_mode: str
    ce_decision_ref: str
    ce_evidence_ref: str
    execution_ref: str
    actor_id: str = ""
    actor_role: str = ""
    mandate_id: str = ""
    mandate_digest: str = ""
    # WC236-R001: "TRIAL" or "HIRE" when the signed envelope is a profiling engagement (see trial_induction.profiling_engagement), else empty.
    engagement: str = ""
    professional_type: str = ""
    professional_version: str = ""


class TenantScope:
    """Who the turn in flight is for, from the authoritative mandate Business Platform signed. The planner knows only a relationship; the tenant,
    the stop flag and the tool context come from here. A relationship that was never bound is unknown, and unknown stops the step."""

    def __init__(self) -> None:
        self._bound: dict[str, BoundTurn] = {}
        self._traffic = threading.local()

    def note_state_call(self) -> None:
        """WC236-R022: one more planner-state call made by the turn running on this thread (measured per turn, never stored)."""
        self._traffic.count = getattr(self._traffic, "count", 0) + 1

    def state_calls(self) -> int:
        return int(getattr(self._traffic, "count", 0))

    def bind(self, mandate: Any, execution_ref: str) -> BoundTurn:
        turn = BoundTurn(
            str(mandate.tenant_id),
            str(mandate.relationship_id),
            str(mandate.agent_instance_id),
            str(mandate.skill_id),
            str(mandate.skill_version),
            bool(mandate.stopped),
            str(mandate.relationship_lifecycle),
            str(mandate.engagement_mode),
            str(mandate.constitutional_decision_ref),
            str(mandate.constitutional_evidence_ref),
            execution_ref,
            str(getattr(mandate, "actor_id", "")),
            str(getattr(mandate, "actor_role", "")),
            str(getattr(mandate, "mandate_id", "")),
            str(getattr(mandate, "mandate_digest", "")),
            profiling_engagement(mandate) or "",
            str(getattr(mandate, "professional_type", "")),
            str(getattr(mandate, "professional_version", "")),
        )
        self._bound[turn.relationship_id] = turn
        return turn

    def turn(self, relationship_id: str) -> BoundTurn:
        try:
            return self._bound[relationship_id]
        except KeyError as error:
            raise PlannerStateUnavailable("RELATIONSHIP_NOT_BOUND") from error

    def tenant_for(self, relationship_id: str) -> UUID:
        return UUID(self.turn(relationship_id).tenant_id)

    def stopped(self, relationship_id: str) -> bool:
        return self.turn(relationship_id).stopped

    def tool_context(self, relationship_id: str, environment: str) -> ToolContext:
        turn = self.turn(relationship_id)
        return ToolContext(
            environment=environment,
            tenant_ref=turn.tenant_id,
            relationship_id=relationship_id,
            agent_instance_id=turn.agent_instance_id,
            skill_id=turn.skill_id,
            skill_version=turn.skill_version,
            operation="INDUCTION_TURN",
            invocation_id=turn.execution_ref,
            step_number=0,
            ce_decision_ref=turn.ce_decision_ref,
            evidence_context_ref=turn.ce_evidence_ref,
            correlation_id=turn.execution_ref,
            mode="TRIAL",
        )


class BpPlannerClient:
    """The planner's calls to Business Platform: state, trajectory, kill switch, nudge cancel and ledger context, each signed for one relationship."""

    def __init__(
        self,
        bridge: AsyncBridge,
        scope: TenantScope,
        *,
        state: SignedBusinessPlatformPost,
        cancel: SignedBusinessPlatformPost,
        ledger: SignedBusinessPlatformPost,
        knowledge: SignedBusinessPlatformPost | None = None,
    ) -> None:
        self._bridge, self._scope = bridge, scope
        self._state, self._cancel, self._ledger, self._knowledge = state, cancel, ledger, knowledge

    def _key(self, kind: str, payload: Mapping[str, Any]) -> str:
        canonical = json.dumps(payload, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
        return str(uuid5(NAMESPACE_URL, f"waooaw:{kind}:{canonical}"))

    def _call(self, post: SignedBusinessPlatformPost, kind: str, relationship_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        tenant = str(self._scope.tenant_for(relationship_id))
        try:
            return self._bridge.call(
                post.post(payload, self._key(kind, payload), tenant_id=tenant, relationship_id=relationship_id)
            )
        except BusinessPlatformCallError as error:
            raise PlannerStateUnavailable(error.code) from error
        except Exception as error:
            raise PlannerStateUnavailable("PLANNER_STATE_UNAVAILABLE") from error

    def state(self, op: str, relationship_id: str, **fields: Any) -> dict[str, Any]:
        tenant = str(self._scope.tenant_for(relationship_id))
        payload = {"schemaVersion": "1.0", "tenantId": tenant, "relationshipId": relationship_id, "op": op, **fields}
        note = getattr(self._scope, "note_state_call", None)
        if note is not None:
            note()
        return self._call(self._state, "trial-planner", relationship_id, payload)

    def cancel_nudges(self, relationship_id: str) -> int:
        tenant = str(self._scope.tenant_for(relationship_id))
        payload = {"schemaVersion": "1.0", "tenantId": tenant, "relationshipId": relationship_id}
        body = self._call(self._cancel, "cancel-nudges", relationship_id, payload)
        return int(body.get("cancelled", 0))

    def ledger_context(self, relationship_id: str, skill: str) -> dict[str, Any]:
        # The ledger route's body is closed: it carries the relationship and the skill only; the tenant travels in the signed envelope.
        return self._call(self._ledger, "ledger-context", relationship_id, {"relationshipId": relationship_id, "skill": skill})

    def write_knowledge(self, relationship_id: str, body: dict[str, Any]) -> dict[str, Any]:
        """One verified industry claim to the Business Platform write boundary. The body is closed and carries no tenant or relationship: both travel in
        the signed envelope. With no knowledge route held, nothing is written."""
        if self._knowledge is None:
            raise PlannerStateUnavailable("KNOWLEDGE_ROUTE_NOT_HELD")
        return self._call(self._knowledge, "industry-knowledge", relationship_id, body)


class BpKnowledgeSink:
    """KnowledgeSink of the acquisition over the signed route. The claim key is the idempotency key; a refusal of the platform is a refusal, never a retry."""

    def __init__(self, client: BpPlannerClient, relationship_id: str) -> None:
        self._client, self._relationship_id = client, relationship_id

    def store(self, fact: Mapping[str, object], idempotency_key: str) -> bool:
        evidence = fact.get("evidence")
        if not isinstance(evidence, Mapping):
            return False
        body: dict[str, Any] = {
            "key": idempotency_key,
            "text": fact.get("value"),
            "quote": evidence.get("quote"),
            "sourceUrl": evidence.get("sourceUrl"),
            "retrievedOn": evidence.get("retrievedOn"),
            "claimKind": evidence.get("claimKind"),
            "risk": evidence.get("risk"),
            "verificationLevel": evidence.get("verificationLevel"),
            "support": evidence.get("support"),
            "knowledgeClass": evidence.get("knowledgeClass"),
        }
        corroborated = evidence.get("corroboratedBy")
        if corroborated:
            body["corroboratedBy"] = list(corroborated)
        try:
            return self._client.write_knowledge(self._relationship_id, body).get("status") in ("RECORDED", "ALREADY_RECORDED")
        except PlannerStateUnavailable as error:
            logger.warning("Industry knowledge not stored: %s", error)
            return False


class BpFactsPort:
    """FactsPort over the planner state table. A key outside the table's closed shape is refused at the writer, never stored."""

    def __init__(self, client: BpPlannerClient) -> None:
        self._client = client

    def get(self, relationship_id: str, key: str) -> Any | None:
        body = self._client.state("FACT_GET", relationship_id, key=key)
        return body.get("value") if body.get("found") is True else None

    def put(self, relationship_id: str, key: str, value: Any) -> None:
        if self._client.state("FACT_PUT", relationship_id, key=key, value=value).get("ok") is not True:
            raise PlannerStateUnavailable("FACT_NOT_STORED")


class BpTrajectoryStore:
    """TrajectoryStore over the append-only turn table: unique on (run, step), so a replayed turn writes nothing new. The planner asks for a turn by
    run and step without naming the relationship, so the worker thread that runs a wake first says which relationship it is for."""

    def __init__(self, client: BpPlannerClient) -> None:
        self._client = client
        self._local = threading.local()

    def for_relationship(self, relationship_id: str) -> None:
        self._local.relationship_id = relationship_id

    def get(self, run_id: str, step_index: int) -> Mapping[str, Any] | None:
        relationship_id = getattr(self._local, "relationship_id", None)
        if relationship_id is None:
            raise PlannerStateUnavailable("RUN_NOT_BOUND")
        body = self._client.state("TURN_GET", relationship_id, runId=run_id, stepIndex=step_index)
        return body.get("record") if body.get("found") is True else None

    def append(self, record: Mapping[str, Any], *, day: str) -> bool:
        body = self._client.state(
            "TURN_APPEND",
            str(record["relationshipId"]),
            runId=str(record["runId"]),
            stepIndex=int(record["stepIndex"]),
            day=day,
            record=dict(record),
        )
        return body.get("appended") is True

    def large_moments_on(self, relationship_id: str, day: str) -> int:
        return int(self._client.state("LARGE_COUNT", relationship_id, day=day).get("count", 0))


RelationshipTrajectoryStore = BpTrajectoryStore


class BpTimelinePort:
    """TimelinePort for `planner.turn`: the trajectory table is the planner's timeline, so a record already stored is a no-op here."""

    def __init__(self, store: BpTrajectoryStore) -> None:
        self._store = store

    def record(self, relationship_id: str, event_type: str, data: Mapping[str, Any]) -> None:
        if event_type == "planner.turn":
            self._store.append(data, day=str(data.get("day") or _day_of(data)))


def _day_of(record: Mapping[str, Any]) -> str:
    return str(record.get("occurredAt", ""))[:10]


def live_effective_stop(client: BpPlannerClient, relationship_id: str) -> bool:
    """The relationship's current effective stop state, read live from Business Platform (never from a turn's bound snapshot). An answer that is
    missing or not a boolean raises, and every caller turns that into a stop."""
    stopped = client.state("STOP_STATE", relationship_id).get("stopped")
    if not isinstance(stopped, bool):
        raise PlannerStateUnavailable("STOP_STATE_UNKNOWN")
    return stopped


class BpStopPort:
    """StopPort over the platform's own answers: the mandate's stop flag and the adapter barrier for the Emergency Stop, the signed kill switch
    read for the skills, and the Founder switch. Anything unreadable raises, and the stop checks turn that into a stop."""

    def __init__(
        self,
        client: BpPlannerClient,
        scope: TenantScope,
        switches: object,
        environ: Mapping[str, str],
        gateway: Any | None = None,
    ) -> None:
        self._client, self._scope, self._switches, self._environ, self._gateway = client, scope, switches, environ, gateway

    def emergency_stop(self, relationship_id: str) -> bool:
        turn = self._scope.turn(relationship_id)
        if turn.lifecycle != "TRIAL_ACTIVE" and turn.engagement != "HIRE":
            return True
        # The bound turn is a snapshot taken when the turn began; a stop made through Business Platform during the turn, or a release after it, is read
        # live from the current effective stop state, which decides. An adapter barrier that outlived a release is removed.
        live = live_effective_stop(self._client, relationship_id)
        if self._gateway is not None and not live and self._gateway.is_relationship_stopped(turn.tenant_id, relationship_id):
            self._gateway.release_relationship(turn.tenant_id, relationship_id)
        return live or turn.stopped

    def skill_held(self, skill_id: str, relationship_id: str) -> bool:
        held = self._client.state("SKILL_HELD", relationship_id, skills=[skill_id]).get("held")
        if not isinstance(held, bool):
            raise PlannerStateUnavailable("KILL_SWITCH_UNKNOWN")
        return held

    def planner_enabled(self) -> bool:
        return switch_is_on(self._switches, "trial_planner_enabled", self._environ)


class BpChasePort:
    """ChasePort over the delivered alert declaration (the NUDGE signal, whose class, channels, quiet hours, mute and snooze are the policy's) and
    the cancel route that closes the relationship's unread nudges."""

    def __init__(
        self, declarer: OwnerNotificationClient, client: BpPlannerClient, scope: TenantScope, bridge: AsyncBridge
    ) -> None:
        self._declarer, self._client, self._scope, self._bridge = declarer, client, scope, bridge

    def declare_ask_digest(self, relationship_id: str, period: str, ask_ids: Sequence[str]) -> bool:
        tenant = self._scope.tenant_for(relationship_id)
        result = self._bridge.call(
            self._declarer.declare(
                tenant_id=tenant, relationship_id=UUID(relationship_id), signal=NUDGE, severity="MEDIUM", period=period
            )
        )
        return not result.deduplicated

    def cancel_queued(self, relationship_id: str) -> int:
        return self._client.cancel_nudges(relationship_id)


class BpTurnLease:
    """WC236-R020: the durable per-relationship turn lease, over the planner-state route (TURN_LEASE). The holder is the execution, so a retry, a restart or a
    second worker of the SAME execution takes it again, and another execution waits (bounded) until it is released or its lifetime passes. The turn binding
    (before_turn, TURN_GET) stays the idempotency of what the turn wrote; this is what keeps two turns from running at once across workers."""

    GRANTED, WAITED, BUSY = "GRANTED", "WAITED", "BUSY"

    def __init__(
        self,
        client: BpPlannerClient,
        *,
        lifetime_seconds: int = 120,
        wait_seconds: float = 25.0,
        poll_seconds: float = 0.5,
        grace_seconds: int = 120,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client, self._lifetime, self._wait, self._poll = client, lifetime_seconds, wait_seconds, poll_seconds
        # Founder-reserved threshold (safe default): how long a message waits for an earlier one that shows no sign of life before that one is recorded as abandoned.
        self._grace = grace_seconds
        self._sleep, self._clock = sleep, clock

    @staticmethod
    def holder_for(execution_ref: str) -> str:
        # The state route's key pattern starts with a letter.
        return "x:" + str(execution_ref).lower()

    def acquire(self, relationship_id: str, execution_ref: str, sequence: int | None = None, previous: int | None = None) -> str:
        """GRANTED at once, WAITED after an earlier message's turn (or another execution's) ended, BUSY when it did not end in time. The order key is the
        message's acceptance sequence and the one accepted before it, so a later message never starts before an earlier one is DONE or ABANDONED, whichever
        worker picked it up first. A route that cannot be read raises."""
        holder, started, waited = self.holder_for(execution_ref), self._clock(), False
        fields: dict[str, Any] = {"holder": holder, "leaseSeconds": self._lifetime, "graceSeconds": self._grace}
        if sequence is not None:
            fields["sequence"] = int(sequence)
        if previous is not None:
            fields["previousSequence"] = int(previous)
        while True:
            answer = self._client.state("TURN_LEASE", relationship_id, **fields)
            if answer.get("granted") is True:
                return self.WAITED if waited else self.GRANTED
            if self._clock() - started >= self._wait:
                return self.BUSY
            waited = True
            self._sleep(self._poll)

    def release(self, relationship_id: str, execution_ref: str, terminal: bool = True) -> None:
        """Gives the turn up. A finished turn (terminal) is recorded DONE and lets the next message start; a failed one keeps its place for its own retry."""
        fields: dict[str, Any] = {"holder": self.holder_for(execution_ref), "release": True}
        if not terminal:
            fields["terminal"] = False
        self._client.state("TURN_LEASE", relationship_id, **fields)


class BpLedgerRead:
    """LedgerReadPort over the delivered ledger context. A ledger lesson names its kind in `hypothesis`; the same kind written again is the same
    lesson seen again, so its count is how often it was written. A row with no kind is not a lesson this agent can apply and is left out."""

    def __init__(self, client: BpPlannerClient, skills: Sequence[str]) -> None:
        self._client, self._skills = client, tuple(skills)

    def lessons(self, relationship_id: str) -> Sequence[Mapping[str, Any]]:
        counts: dict[str, dict[str, Any]] = {}
        for skill in self._skills:
            for row in self._client.ledger_context(relationship_id, skill).get("lessons", [])[:20]:
                kind = row.get("hypothesis") if isinstance(row, Mapping) else None
                if not isinstance(kind, str) or not kind.isupper():
                    continue
                held = counts.setdefault(
                    kind,
                    {
                        "lessonId": f"ls_{kind.lower()}",
                        "kind": kind,
                        "detail": {},
                        "evidenceRef": "ledger",
                        "count": 0,
                        "text": str(row.get("text", ""))[:120],
                    },
                )
                held["count"] += 1
        return list(counts.values())[:MAXIMUM_LESSONS]


class TrialEvents:
    """The timeline events the tranche rule reads, kept in the planner state: the trial start, the notice, the owner's responses and the picture."""

    def __init__(self, facts: BpFactsPort) -> None:
        self._facts = facts

    def read(self, relationship_id: str) -> list[dict[str, Any]]:
        value = self._facts.get(relationship_id, EVENTS_KEY)
        return [event for event in value if isinstance(event, dict)] if isinstance(value, list) else []

    def add(self, relationship_id: str, kind: str, at: datetime) -> bool:
        events = self.read(relationship_id)
        if kind in ONCE_ONLY_EVENTS and any(event.get("kind") == kind for event in events):
            return False
        stamp = at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self._facts.put(relationship_id, EVENTS_KEY, [*events, {"kind": kind, "occurredAt": stamp}][-MAXIMUM_EVENTS:])
        return True


def first_observe_capability(declaration: PlannerDeclaration) -> str | None:
    """The declared capability that observes a registered source and needs nothing else first (the same one the agent offers its targets under)."""
    return next(
        (
            capability.capability_id
            for capability in declaration.capabilities.values()
            if "OBSERVE" in capability.actions and not capability.requires
        ),
        None,
    )


class StateContextPort:
    """ContextPort from the context the agent's last turn declared (`plannerContext`) and the facts that follow it. With none, the planner has
    nothing to choose from and waits."""

    def __init__(self, facts: BpFactsPort, first_capability: str | None = None) -> None:
        self._facts = facts
        # WC236-R022: the declared capability that reads a registered source; with it, a first wake (nothing stored yet) is offered what the owner
        # registered, so even the first reply can be informed by an observation. Absent, a first wake waits as before.
        self._first_capability = first_capability

    def snapshot(self, relationship_id: str, now: datetime) -> PlannerContext:
        stored = self._facts.get(relationship_id, CONTEXT_KEY)
        if not isinstance(stored, Mapping):
            return self._registered_only(relationship_id)
        asks = tuple(
            AskCandidate(
                str(ask["askId"]),
                bool(ask.get("mandatory")),
                bool(ask.get("observable")),
                float(ask.get("narrowing", 0)),
                max(1, int(ask.get("effort", 1))),
                ask.get("requirementRef"),
                label=str(ask.get("label", "")),
            )
            for ask in stored.get("asks", ())
            if isinstance(ask, Mapping) and isinstance(ask.get("askId"), str)
        )
        targets = tuple(
            ObserveTarget(
                str(t["targetRef"]),
                str(t.get("purpose", "customer_profiling")),
                str(t["capabilityId"]),
                float(t.get("value", 1)),
                bool(t.get("competitor")),
            )
            for t in stored.get("observeTargets", ())
            if isinstance(t, Mapping) and isinstance(t.get("targetRef"), str) and isinstance(t.get("capabilityId"), str)
        )
        flavours = stored.get("domainFlavours")
        moment = stored.get("moment")
        return PlannerContext(
            asks=asks,
            observe_targets=targets,
            satisfied=frozenset(str(item) for item in stored.get("satisfied", ())),
            moment=MomentCandidate(str(moment["kind"]), tuple(moment["evidenceRefs"])) if isinstance(moment, Mapping) else None,
            domain=stored.get("domain") if isinstance(stored.get("domain"), str) else None,
            domain_flavours=flavours if isinstance(flavours, Mapping) else {},
        )

    def _registered_only(self, relationship_id: str) -> PlannerContext:
        if self._first_capability is None:
            return PlannerContext()
        refs = self._facts.get(relationship_id, "observation_refs")
        targets = (
            tuple(
                ObserveTarget(ref, "customer_profiling", self._first_capability)
                for _, ref in sorted(refs.items())
                if isinstance(ref, str) and ref.startswith("https://")
            )
            if isinstance(refs, Mapping)
            else ()
        )
        return PlannerContext(observe_targets=targets)


class GatedObservation:
    """The observation port, live-gated by trial_observation_enabled. With the switch off, or no observation handler built, nothing is read."""

    def __init__(self, inner: Any | None, switches: object, environ: Mapping[str, str]) -> None:
        self._inner, self._switches, self._environ = inner, switches, environ

    def observe(self, url_or_ref: str, purpose: str, *, relationship_id: str, turn_id: str) -> ObservationResult:
        if self._inner is None or not switch_is_on(self._switches, "trial_observation_enabled", self._environ):
            return ObservationResult(refused="BLOCKED")
        observed: ObservationResult = self._inner.observe(url_or_ref, purpose, relationship_id=relationship_id, turn_id=turn_id)
        return observed


class GatedSpend:
    """The spend port, live-gated by trial_spend_enabled. With the switch off, or no spend client built, no estimate exists, no reservation is made
    and no tranche is open, so every costed step fails closed."""

    def __init__(self, inner: Any | None, switches: object, environ: Mapping[str, str]) -> None:
        self._inner, self._switches, self._environ = inner, switches, environ

    def _live(self) -> Any | None:
        return (
            self._inner
            if self._inner is not None and switch_is_on(self._switches, "trial_spend_enabled", self._environ)
            else None
        )

    def estimate(self, step: Any) -> int:
        inner = self._live()
        if inner is None:
            raise PlannerStateUnavailable("TRIAL_SPEND_OFF")
        return int(inner.estimate(step))

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> Reservation | CapReached:
        inner = self._live()
        if inner is None:
            return CapReached(0, "DISABLED")
        reserved: Reservation | CapReached = inner.reserve(relationship_id, turn_id, paise)
        return reserved

    def release(self, reservation: Reservation, actual_paise: int) -> None:
        if self._inner is not None:
            self._inner.release(reservation, actual_paise)

    def remaining(self, relationship_id: str) -> int:
        inner = self._live()
        return int(inner.remaining(relationship_id)) if inner is not None else 0

    def tranche_open(self, relationship_id: str) -> bool:
        inner = self._live()
        return bool(inner.tranche_open(relationship_id)) if inner is not None else False


class _TappedSpend:
    """The spend port as a stage sees it, noting why a reservation was refused."""

    def __init__(self, inner: Any, tap: threading.local) -> None:
        self._inner, self._tap = inner, tap

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> Any:
        outcome = self._inner.reserve(relationship_id, turn_id, paise)
        if not hasattr(outcome, "reservation_id"):
            self._tap.cause = cause_for_refusal(getattr(outcome, "reason", None))
        return outcome


class _TappedPasses:
    """The pass source as a stage sees it, noting why no pass was issued."""

    def __init__(self, inner: Any, tap: threading.local) -> None:
        self._inner, self._tap = inner, tap

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def grant_for(self, *args: Any, **kwargs: Any) -> Any:
        grant = self._inner.grant_for(*args, **kwargs)
        if grant is None:
            why = getattr(self._inner, "last_refusal", None)
            if isinstance(why, BaseException):
                self._tap.cause = classify(why)
            elif isinstance(why, str):
                self._tap.cause = cause_for_refusal(why) if why in ("DISABLED",) else classify(RuntimeError(why))
        return grant


class _TappedHandler:
    """The governed model call as a stage sees it, noting why it did not complete."""

    def __init__(self, inner: Any, tap: threading.local) -> None:
        self._inner, self._tap = inner, tap

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def handle(self, context: Any, request: Any) -> Any:
        outcome = self._inner.handle(context, request)
        status = getattr(outcome, "status", "FAILED")
        if status != "OK":
            self._tap.cause = cause_for_tool(status, getattr(outcome, "error_code", None))
        return outcome


class ToolHandlerModel:
    """ModelPort over the trial-safe `llm.complete` tool handler. The call is the delivered governed inference: AI Runtime reserves, generates and
    settles it against the trial lot; the planner reserves the declared amount first, so the cap holds even if the handler misbehaves. A closed
    schema comes back or nothing does; a timeout is a TimeoutError and the planner records a wait."""

    def __init__(
        self,
        handler: Any,
        spend: Any,
        scope: TenantScope,
        environment: str,
        *,
        layer: str,
        tier: str,
        reserve_paise: int,
        passes: Any | None = None,
    ) -> None:
        self._handler, self._spend, self._scope, self._environment = handler, spend, scope, environment
        self._layer, self._tier, self._reserve = layer, tier, reserve_paise
        # With a pass source the model is reached only under a one-turn pass Business Platform issued for this reservation (TRIAL_MODEL_PASS_ENABLED);
        # without a pass the call is not made and the planner chooses with its code scorer.
        self._passes = passes
        # WC236-R020: what this stage's reservation, pass and governed call answered, read at the seams (never inside the settlement), so a stage that
        # gave nothing can say why: dependency outage, entitlement exhausted, authority refused or uncertainty.
        self._tap = threading.local()
        self._spend = _TappedSpend(spend, self._tap)
        self._handler = _TappedHandler(handler, self._tap)
        self._passes = _TappedPasses(passes, self._tap) if passes is not None else None

    def last_cause(self) -> str:
        """The cause of the last model call of this stage on this thread that gave nothing (UNCERTAINTY when every seam answered and the answer was unusable)."""
        return getattr(self._tap, "cause", None) or UNCERTAINTY

    def propose(self, context: Mapping[str, Any]) -> Mapping[str, Any] | None:
        return self._ask(context, [])

    def repair(self, context: Mapping[str, Any], reasons: Sequence[str]) -> Mapping[str, Any] | None:
        return self._ask(context, list(reasons))

    def _ask(self, context: Mapping[str, Any], reasons: list[str]) -> Mapping[str, Any] | None:
        relationship_id = str(context.get("relationshipId", ""))
        step_index = int(context.get("stepIndex", 0))
        turn_id = f"model:{context.get('runId', '')}:{step_index}:{len(reasons)}"
        text = json.dumps({"context": context, "refused": reasons}, sort_keys=True)
        self._tap.cause = None
        return self._complete(relationship_id, turn_id, step_index, len(reasons), text)

    def read_words(
        self, relationship_id: str, turn_id: str, text: str, language: str = "en", step_index: int = 0
    ) -> Mapping[str, Any] | None:
        """One governed model call over free text under this model's own layer, reservation and pass: the JSON object it answered, or None (the
        switch is off, no allowance, no pass, a timeout, or an answer that is not a JSON object). The caller then uses its rules."""
        try:
            self._tap.cause = None
            return self._complete(relationship_id, turn_id, step_index, 0, text, language)
        except TimeoutError:
            self._tap.cause = DEPENDENCY_OUTAGE
            return None

    def _complete(
        self, relationship_id: str, turn_id: str, step_index: int, repairs: int, text: str, language: str = "en"
    ) -> Mapping[str, Any] | None:
        if self._passes is not None and not self._passes.enabled():
            logger.warning("Trial model call skipped: the pass switch is off")
            return None
        reservation: Reservation | None = None
        if self._reserve > 0:
            outcome = self._spend.reserve(relationship_id, turn_id, self._reserve)
            if not hasattr(outcome, "reservation_id"):
                logger.warning("Trial model call skipped: no allowance (%s)", type(outcome).__name__)
                return None
            reservation = outcome
        grant = None
        if self._passes is not None:
            grant = self._passes.grant_for(
                relationship_id,
                turn_id,
                step_index,
                repairs,
                reservation.reservation_id if reservation is not None else "",
                self._reserve,
            )
            if grant is None:
                logger.warning("Trial model call skipped: Business Platform issued no pass")
                # No pass: nothing was dispatched, so the whole hold goes back and the code scorer chooses.
                if reservation is not None:
                    self._spend.release(reservation, 0)
                return None
        # Until the call reports what it cost, the hold itself is what it cost: a measured amount only ever lowers the charge.
        actual, measured, outcome_word = self._reserve, False, "UNKNOWN"
        keep_hold = False
        started = time.monotonic()
        tokens: Mapping[str, Any] = {}
        try:
            request = {
                "id": grant.tool_request_id if grant is not None else "tr_planner",
                "tool": "llm.complete",
                "args": {
                    "promptLayers": {"L4": self._layer},
                    "tier": self._tier,
                    "input": {"text": text, "language": language},
                },
                "costClass": "model_" + self._tier,
            }
            with use_grant(grant):
                outcome_tool = self._handler.handle(self._scope.tool_context(relationship_id, self._environment), request)
            if getattr(outcome_tool, "status", "FAILED") != "OK":
                logger.warning(
                    "Trial model call did not complete: status=%s code=%s",
                    getattr(outcome_tool, "status", "FAILED"),
                    getattr(outcome_tool, "error_code", None),
                )
                if getattr(outcome_tool, "status", "FAILED") == "REFUSED":
                    # A refusal dispatched nothing.
                    actual, measured, outcome_word = 0, True, "REFUSED"
                    if getattr(outcome_tool, "error_code", None) == "binding_conflict":
                        # This call dispatched nothing, but the key already belongs to an earlier execution, and a replay shares that
                        # execution's reservation (one per relationship and turn). Releasing it at zero could free a hold whose original
                        # call used the model, so the hold is neither released nor settled. It stays until reconciled: the wallet ledger
                        # expires only unspent lot value and counts RESERVED and UNKNOWN holds in the balance, and nothing marks or
                        # sweeps a trial wallet reservation, so this is a held exposure with a logged, queryable reference, not recovery.
                        keep_hold, measured, outcome_word = True, False, "REFUSED_HOLD_KEPT"
                        logger.warning(
                            "Reservation %s kept held after a conflicting replay: reconcile it against the original execution. "
                            "No automatic recovery releases a trial wallet hold (RESERVED and UNKNOWN both reduce the balance).",
                            reservation.reservation_id if reservation is not None else "",
                        )
                if getattr(outcome_tool, "error_code", None) in ("model_unavailable", "outcome_unknown"):
                    # The provider may have answered: the outcome is unknown, so the hold is exposure with a reconciliation obligation, not a charge.
                    keep_hold, measured, outcome_word = True, False, "OUTCOME_UNKNOWN_HOLD_KEPT"
                    raise TimeoutError
                return None
            data = getattr(outcome_tool, "data", {})
            tokens = data.get("tokens", {}) if isinstance(data, Mapping) and isinstance(data.get("tokens"), Mapping) else {}
            cost = float(getattr(outcome_tool, "cost_rupees", 0.0) or 0.0)
            reported_in, reported_out = tokens.get("input"), tokens.get("output")
            if cost > 0:
                actual, measured = min(self._reserve, paise_from_rupees(cost)), True
            elif self._tier == "local":
                actual, measured = 0, True
            elif isinstance(reported_in, int) and isinstance(reported_out, int) and not isinstance(reported_in, bool):
                # The governed call reports the tokens it used and no rupees: the hold goes back down to what those tokens cost at the approved rate.
                try:
                    actual, measured = min(self._reserve, paise_from_tokens(reported_in, reported_out)), True
                except RateUnavailable:
                    # No approved rate: the cost cannot be priced and is never guessed at an upper bound. The hold stays as exposure to be reconciled.
                    logger.error(
                        "Trial model call cannot be priced: no approved model rate is configured; reservation held for reconciliation"
                    )
                    keep_hold, measured = True, False
            else:
                # Content without a reported usage is not final consumption: the hold stays for reconciliation rather than becoming the charge.
                keep_hold, measured = True, False
            outcome_word = "OK"
            parsed = parse_json_object(data["text"]) if isinstance(data, Mapping) and isinstance(data.get("text"), str) else None
            if parsed is None:
                logger.warning(
                    "Trial model answered but not with a JSON object (characters=%s)",
                    len(str(data.get("text", ""))) if isinstance(data, Mapping) else 0,
                )
            return parsed
        except (ValueError, TypeError):
            logger.warning("Trial model call raised a value or type error", exc_info=True)
            keep_hold = keep_hold or outcome_word == "UNKNOWN"
            return None
        finally:
            MEASURES.record(
                KIND_MODEL,
                relationship_id,
                self._layer,
                paise=0 if keep_hold and not measured else actual,
                reserved_paise=self._reserve,
                input_tokens=int(tokens.get("input") or 0),
                output_tokens=int(tokens.get("output") or 0),
                latency_ms=int((time.monotonic() - started) * 1000),
                measured=measured,
                outcome=outcome_word,
                reservation_id=reservation.reservation_id if reservation is not None else "",
            )
            if reservation is not None and not keep_hold:
                self._spend.release(reservation, actual)


class GatedPlannerHook:
    """The hook the router calls. The delivered turn runs unchanged unless trial_planner_enabled is exactly "true"; a switch turned off after the
    planner ran for a relationship ends the run for it within one turn, cancels its chase and tells the owner in one plain line."""

    def __init__(
        self,
        hook: InductionPlannerHook,
        switches: object,
        environ: Mapping[str, str],
        declaration: PlannerDeclaration,
        observation_handler: Any | None = None,
        reader: ToolHandlerModel | None = None,
        data_directory: Path | None = None,
        composer: ToolHandlerModel | None = None,
    ) -> None:
        self._hook, self._switches, self._environ, self._declaration = hook, switches, environ, declaration
        self.observation_handler = observation_handler
        self._reader = reader
        self._composer = composer
        self._data_directory = data_directory
        self._active: set[str] = set()
        # WC-225: the employed loop's runtime when the AIR adapter and the mint route exist; the dispatch asks it, and it asks its own switch.
        self.employed_loop: Any | None = None

    def read_words(
        self,
        relationship_id: str,
        owner_text: str | None,
        *,
        execution_ref: str,
        pointed_piece_id: str | None = None,
        piece_states: Mapping[str, Any] | None = None,
        language: str = "en",
        business_type: str | None = None,
    ) -> Mapping[str, Any] | None:
        """The model's reading of the owner's free text as an UnderstandingResult, for the agent to check and place; None means the agent reads the
        words with its rules. Only after before_turn bound this turn (the planner is on), and only inside the trial's allowance and under a
        Business Platform pass. It never raises into the conversation path."""
        if self._reader is None or relationship_id not in self._active or not (owner_text and owner_text.strip()):
            return None
        reader, turn_id = self._reader, f"reader:{execution_ref}"
        language_code = (language or "en").split("-")[0].lower() or "en"
        timeout = reader_timeout(self._environ)
        deadline = time.monotonic() + timeout
        pieces = piece_catalogue(self._data_directory, business_type)
        known_pieces = frozenset(piece["pieceId"] for piece in pieces) | frozenset(
            str(piece_id) for piece_id in (piece_states or {})
        )
        try:
            text, question = reader_input(owner_text, language_code, pointed_piece_id, piece_states, pieces)

            box: dict[str, str] = {}

            def ask() -> Mapping[str, Any] | None:
                # A call that waited in the queue past its deadline is never made: the owner's reply has gone on without it.
                if time.monotonic() >= deadline:
                    box["cause"] = DEPENDENCY_OUTAGE
                    return None
                answer_now = reader.read_words(relationship_id, turn_id, text, language_code)
                if answer_now is None:
                    box["cause"] = reader.last_cause()  # read on the pool thread the call ran on
                return answer_now

            answer = _READER_POOL.submit(ask).result(timeout)
        except TimeoutError:
            logger.warning("Trial reader too slow (%.0fs): the agent reads the words with its rules", timeout)
            self._degraded(relationship_id, "reader", cause=DEPENDENCY_OUTAGE)
            return None
        except Exception as error:
            logger.warning("Trial reader not used: the agent reads the words with its rules", exc_info=True)
            self._degraded(relationship_id, "reader", error)
            return None
        if answer is None:
            logger.warning("Trial reader returned nothing: the agent reads the words with its rules")
            self._degraded(relationship_id, "reader", cause=box.get("cause", UNCERTAINTY))
            return None
        reading = sanitise_reading(answer, question, known_pieces, len(owner_text.split()) > TRUST_EMPTY_VERDICT_WORDS)
        if reading is None:
            self._degraded(relationship_id, "reader", cause=UNCERTAINTY)
            logger.warning(
                "Trial reader answer is not an understanding result (keys=%s, facts=%s): the agent reads the words with its rules",
                sorted(answer),
                [(f.get("pieceId"), f.get("status")) for f in answer.get("facts", []) if isinstance(f, Mapping)][:8]
                if isinstance(answer.get("facts"), list)
                else type(answer.get("facts")).__name__,
            )
        else:
            measure_logger.info("trial.reader used keys=%s next=%s", sorted(reading), reading.get("nextPieceId"))
        return reading

    def compose_reply(
        self,
        relationship_id: str,
        owner_text: str | None,
        draft: str,
        *,
        execution_ref: str,
        piece_states: Mapping[str, Any] | None = None,
        language: str = "en",
    ) -> str | None:
        """WC235-R005: the model writes the reply from the agent's own draft, the owner's words and the confirmed facts, inside the trial's allowance
        and under a Business Platform pass. None (no composer, no allowance, no pass, too slow, or an answer the checks refuse) means the agent's
        declared wording goes out unchanged. It never raises into the conversation path."""
        if (
            self._composer is None
            or relationship_id not in self._active
            or not (owner_text and owner_text.strip())
            or not draft.strip()
        ):
            return None
        composer, turn_id = self._composer, f"composer:{execution_ref}"
        language_code = (language or "en").split("-")[0].lower() or "en"
        timeout = reader_timeout(self._environ)
        deadline = time.monotonic() + timeout
        known = {
            str(piece_id): str(state.get("state") if isinstance(state, Mapping) else state)
            for piece_id, state in (piece_states or {}).items()
        }
        payload = json.dumps(
            {
                "ownerMessage": owner_text.strip()[:1200],
                "draftReply": draft.strip()[:1500],
                "pieceStates": known,
                "language": language_code,
            },
            ensure_ascii=False,
        )
        box: dict[str, str] = {}
        try:

            def ask() -> Mapping[str, Any] | None:
                if time.monotonic() >= deadline:
                    box["cause"] = DEPENDENCY_OUTAGE
                    return None
                answer_now = composer.read_words(relationship_id, turn_id, payload, language_code, step_index=COMPOSER_STEP_INDEX)
                if answer_now is None:
                    box["cause"] = composer.last_cause()  # read on the pool thread the call ran on
                return answer_now

            answer = _READER_POOL.submit(ask).result(timeout)
        except TimeoutError:
            logger.warning("Trial composer too slow (%.0fs): the declared wording goes out", timeout)
            self._degraded(relationship_id, "composer", cause=DEPENDENCY_OUTAGE)
            return None
        except Exception as error:
            logger.warning("Trial composer not used: the declared wording goes out", exc_info=True)
            self._degraded(relationship_id, "composer", error)
            return None
        reply = checked_composed_reply(answer, draft)
        if reply is not None and violates_declared_guards(reply, self._declaration.section("guards")):
            logger.warning("Trial composer reply refused by the declared guards: the declared wording goes out")
            self._degraded(relationship_id, "composer", cause=UNCERTAINTY)
            return None
        if reply is None:
            # An answer that was there but unusable is uncertainty; no answer says which seam gave nothing.
            self._degraded(relationship_id, "composer", cause=box.get("cause", UNCERTAINTY) if answer is None else UNCERTAINTY)
        return reply

    def _degraded(
        self, relationship_id: str, stage: str, error: BaseException | None = None, *, cause: str | None = None
    ) -> None:
        """WC236-R020: a stage that gave nothing is recorded by stage and cause (dependency outage, entitlement exhausted, authority refused or
        uncertainty) on the turn's own record; the turn goes on without the stage. Never raises."""
        noted = getattr(getattr(self._hook, "degradations", None), "note", None)
        if noted is not None:
            try:
                noted(relationship_id, stage, error, cause=cause)
            except Exception:
                logger.warning("Stage degradation not recorded", exc_info=True)

    def stored_piece_states(self, relationship_id: str) -> dict[str, str]:
        """The piece states the last finished turn of the relationship left, for a turn that was queued behind it."""
        reader = getattr(self._hook, "stored_piece_states", None)
        return reader(relationship_id) if reader is not None and relationship_id in self._active else {}

    def begin_turn(
        self, relationship_id: str, mandate: Any, execution_ref: str, sequence: int | None = None, previous: int | None = None
    ) -> str:
        """WC236-R020: the durable turn, taken in message order before anything of this turn runs. "UNLEASED" when the planner is off or no lease route is wired."""
        if not switch_is_on(self._switches, "trial_planner_enabled", self._environ):
            return "UNLEASED"
        begin = getattr(self._hook, "begin_turn", None)
        return begin(relationship_id, mandate, execution_ref, sequence, previous) if begin is not None else "UNLEASED"

    def end_turn(self, relationship_id: str, execution_ref: str, terminal: bool = True) -> None:
        end = getattr(self._hook, "end_turn", None)
        if end is not None:
            end(relationship_id, execution_ref, terminal)

    def before_turn(self, relationship_id: str, owner_text: str | None, language: str = "en-IN", **turn: Any) -> HookGate:
        if not switch_is_on(self._switches, "trial_planner_enabled", self._environ):
            if relationship_id in self._active:
                self._active.discard(relationship_id)
                cancelled = self._hook.cancel_chases(relationship_id, turn.get("mandate"), turn.get("execution_ref"))
                return HookGate(True, self._declaration.text("stop.line", language), "PLANNER_SWITCH_OFF", None, cancelled)
            return HookGate(False)
        gate = self._hook.before_turn(relationship_id, owner_text, language, **turn)
        self._active.add(relationship_id)
        return gate

    def first_turn(
        self, relationship_id: str, gate: HookGate, answered_turns: int, registration_locale: str | None = None
    ) -> Any | None:
        if relationship_id not in self._active:
            return None
        return self._hook.first_turn(relationship_id, gate, answered_turns, registration_locale)

    def after_turn(
        self, relationship_id: str, execution_ref: str, turn: Mapping[str, Any], now: datetime, language: str = "en-IN"
    ) -> bool:
        if relationship_id not in self._active:
            return False
        return self._hook.after_turn(relationship_id, execution_ref, turn, now, language)


def load_agent_data(directory: Path) -> tuple[PlannerDeclaration, TrialToolSet]:
    """The agent's planner declaration and trial tool data, checked against its tool declarations. A file that is missing or breaks a rule stops the
    build, so the planner is never half configured."""
    documents = {name: json.loads((directory / name).read_text(encoding="utf-8")) for name in DATA_FILES}
    tools = TrialToolSet.from_document(documents["trial-tools.v1.json"])
    document = documents["planner-declaration.v1.json"]
    overlay = directory / EMPLOYED_CAPABILITIES_FILE
    if document.get("intelligence", {}).get("employedCapabilities") == "on" and overlay.is_file():
        # Capabilities that serve an employed relationship join only when the declaration switches them on; absent, the declaration is unchanged.
        extra = json.loads(overlay.read_text(encoding="utf-8")).get("capabilities", [])
        document = {**document, "capabilities": [*document.get("capabilities", []), *extra]}
    declaration = PlannerDeclaration.from_document(document, DocumentDeclarations(documents["tool-declarations.v1.json"]), tools)
    return declaration, tools


RATE_FILE = "trial-spend-rates.v1.json"
RATE_BASES = frozenset({"ASSUMED_PENDING_MEASUREMENT", "PUBLIC_LIST_PRICE", "MEASURED"})


def _whole(rate: Any) -> bool:
    return isinstance(rate, int) and not isinstance(rate, bool) and rate >= 0


def file_rates(directory: Path | None) -> dict[str, int]:
    """The rates of the agent's data file. A component counts only with a whole non-negative paise value and a basis: a list price or a
    measurement needs its source and date, an assumption is labelled as one (WC220-R039). Anything else is dropped, so that component is unrated and
    refused. A file that is missing or malformed gives no rates."""
    if directory is None:
        return {}
    try:
        components = json.loads((directory / RATE_FILE).read_text(encoding="utf-8")).get("components", {})
    except (OSError, ValueError, AttributeError):
        return {}
    if not isinstance(components, dict):
        return {}
    kept: dict[str, int] = {}
    for name, row in components.items():
        if not isinstance(row, dict) or not _whole(row.get("paisePerUnit")) or row.get("basis") not in RATE_BASES:
            continue
        if row["basis"] != "ASSUMED_PENDING_MEASUREMENT" and not (row.get("source") and row.get("date")):
            continue
        kept[str(name)] = row["paisePerUnit"]
    return kept


def spend_rates(environ: Mapping[str, str], directory: Path | None = None) -> dict[str, int]:
    """The rates in paise per unit by component (WC220-R039): the agent's data file, with TRIAL_SPEND_RATES overriding a component. No rate data
    means every costed step is unrated and refused; a malformed value is the same as none."""
    rates = file_rates(directory)
    try:
        raw = json.loads(environ.get("TRIAL_SPEND_RATES", "") or "{}")
    except ValueError:
        return rates
    if not isinstance(raw, dict):
        return rates
    return {**rates, **{str(name): rate for name, rate in raw.items() if _whole(rate)}}


def _bp_post(
    base_url: str,
    client: httpx.AsyncClient,
    credentials: Path | None,
    route: tuple[str, str, str],
    holder: CredentialHolder | None = None,
) -> SignedBusinessPlatformPost:
    """The signed post of one route: from the credentials folder when there is one, otherwise from the Key Vault credential holder, whose
    current snapshot is read at every call (so a rotated credential needs no restart)."""
    path, operation, purpose = route
    if credentials is None:
        if holder is None:
            raise ValueError("no workload credentials")
        return SignedBusinessPlatformPost(
            base_url=base_url,
            client=client,
            route=path,
            operation=operation,
            purpose=purpose,
            identity=lambda: signing_identity(holder, BUSINESS_PLATFORM),
        )
    manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
    caller, target = manifest["workloads"]["professional-runtime"], manifest["workloads"]["business-platform"]
    key = load_pem_private_key(
        (credentials / "workloads" / "professional-runtime" / "delegation-key.pem").read_bytes(), password=None
    )
    if not isinstance(key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
        raise ValueError("PR delegation key must be ECDSA or Ed25519")
    return SignedBusinessPlatformPost(
        base_url=base_url,
        client=client,
        issuer_uri=caller["identity_uri"],
        key_id=caller["delegation_key_id"],
        audience=target["audience"],
        private_key=key,
        route=path,
        operation=operation,
        purpose=purpose,
    )


def build_trial_planner_hook(
    *,
    loop: asyncio.AbstractEventLoop,
    environ: Mapping[str, str],
    switches: object,
    bp_base_url: str | None,
    billing_base_url: str | None,
    credentials: Path | None,
    data_directory: Path,
    environment: str,
    gateway: Any | None = None,
    observation_handler: Any | None = None,
    llm_handler: Any | None = None,
    air_gateway: Any | None = None,
    holder: CredentialHolder | None = None,
    proposal_gateway: Any | None = None,
    adapter_gateway: Any | None = None,
) -> GatedPlannerHook | None:
    """Builds the planner hook with its real adapters, or None when something it cannot do without is missing (Business Platform, the workload
    credentials or the agent's data). The hook it returns does nothing until the Founder switches are exactly "true".

    The workload credentials are the folder when there is one, otherwise the Key Vault credential holder (WC222-R001): each signed call, the
    billing call and the AI Runtime call then read the holder's current verified snapshot, so a rotated credential is used without a restart."""
    if not bp_base_url or (credentials is None and holder is None):
        logger.info("Trial planner not built: Business Platform or the workload credentials are not configured")
        return None
    try:
        declaration, tools = load_agent_data(data_directory)
    except (OSError, ValueError, KeyError) as error:
        logger.error("Trial planner not built: the agent data is missing or invalid (%s)", type(error).__name__)
        return None
    tls: HotReloadClientTls | None = None
    if credentials is not None:
        http = httpx.AsyncClient(
            verify=str(credentials / "trust" / "ca-bundle.pem"),
            cert=(
                str(credentials / "workloads" / "professional-runtime" / "tls-cert.pem"),
                str(credentials / "workloads" / "professional-runtime" / "tls-key.pem"),
            ),
            timeout=15.0,
        )
    elif holder is not None:
        try:
            tls = HotReloadClientTls(holder)
        except (
            Exception
        ) as error:  # fail closed: whatever the holder cannot give, there is no planner and the delivered turn runs
            logger.error("Trial planner not built: the client certificate cannot be held (%s)", type(error).__name__)
            return None
        http = holder_async_client(tls)
    else:
        return None
    bridge, scope = AsyncBridge(loop), TenantScope()
    client = BpPlannerClient(
        bridge,
        scope,
        state=_bp_post(bp_base_url, http, credentials, STATE_ROUTE, holder),
        cancel=_bp_post(bp_base_url, http, credentials, CANCEL_ROUTE, holder),
        ledger=_bp_post(bp_base_url, http, credentials, LEDGER_ROUTE, holder),
        knowledge=_bp_post(bp_base_url, http, credentials, KNOWLEDGE_ROUTE, holder),
    )
    facts = BpFactsPort(client)
    events = TrialEvents(facts)
    store = RelationshipTrajectoryStore(client)
    timeline = BpTimelinePort(store)
    stop = BpStopPort(client, scope, switches, environ, gateway)
    chase = BpChasePort(
        OwnerNotificationClient(alert_transport_for(bp_base_url, http, credentials, holder)), client, scope, bridge
    )
    spend = GatedSpend(
        _real_spend(billing_base_url, credentials, environ, scope, events, data_directory, holder=holder, tls=tls),
        switches,
        environ,
    )
    routes = _observation_routes(bp_base_url, http, credentials, bridge, scope, holder)
    if observation_handler is None:
        observation_handler = _trial_observation_handler(facts, environ, environment, switches, routes)
    observation = GatedObservation(_real_observation(observation_handler, facts, scope, stop, environment), switches, environ)
    passes = _pass_source(declaration, bp_base_url, http, credentials, bridge, scope, switches, environ, holder=holder)
    if llm_handler is None and air_gateway is not None:
        # The delivered llm.complete handler, over a generation port that sends the planner's input to AI Runtime under the trial pass in force.
        from tool_handlers.inference import InferenceToolHandler

        llm_handler = InferenceToolHandler(
            TrialPassGeneration(air_gateway, bridge, scope.turn), ReservedEstimate(), lambda context, refs: [], enabled=True
        )
    model = _model(declaration, llm_handler, spend, scope, environment, passes)
    reader = _reader(
        declaration, environ, llm_handler, spend, scope, environment, bp_base_url, http, credentials, bridge, switches, holder
    )
    composer = _composer(
        declaration, environ, llm_handler, spend, scope, environment, bp_base_url, http, credentials, bridge, switches, holder
    )
    skills = sorted({capability.skill_id for capability in declaration.capabilities.values()})
    planner = TurnPlanner(
        declaration,
        tools,
        observation=observation,
        spend=spend,
        timeline=timeline,
        facts=facts,
        stop=stop,
        chase=chase,
        contexts=StateContextPort(facts, first_observe_capability(declaration)),
        store=store,
        model=model,
        suppress_noop=True,
    )

    def run(wake: Wake) -> Any:
        store.for_relationship(wake.relationship_id)
        return asyncio.run(planner.run(wake))

    hook = InductionPlannerHook(
        declaration,
        StopChecks(stop, skills),
        chase,
        facts,
        timeline,
        store,
        runner=run,
        scope=scope,
        ledger=BpLedgerRead(client, skills),
        events=events,
        lease=BpTurnLease(client, grace_seconds=_turn_order_grace(environ)),
    )
    gated = GatedPlannerHook(
        hook,
        switches,
        environ,
        declaration,
        observation_handler=observation_handler,
        reader=reader,
        data_directory=data_directory,
        composer=composer,
    )
    if air_gateway is not None:
        gated.employed_loop = _employed_loop(
            declaration,
            bp_base_url,
            http,
            credentials,
            bridge,
            scope,
            client,
            facts=facts,
            timeline=timeline,
            store=store,
            chase=chase,
            observation=observation,
            contexts=StateContextPort(facts),
            generation=TrialPassGeneration(air_gateway, bridge, scope.turn),
            switches=switches,
            environ=environ,
            data_directory=data_directory,
            environment=environment,
            gateway=gateway,
            holder=holder,
            proposal_gateway=proposal_gateway,
            adapter_gateway=adapter_gateway,
            billing_base_url=billing_base_url,
            tls=tls,
        )
    return gated


def _employed_loop(
    declaration: PlannerDeclaration,
    bp_base_url: str,
    http: httpx.AsyncClient,
    credentials: Path | None,
    bridge: AsyncBridge,
    scope: TenantScope,
    client: BpPlannerClient,
    *,
    facts: BpFactsPort,
    timeline: BpTimelinePort,
    store: BpTrajectoryStore,
    chase: BpChasePort,
    observation: Any,
    contexts: StateContextPort,
    generation: Any,
    switches: object,
    environ: Mapping[str, str],
    data_directory: Path,
    environment: str,
    gateway: Any | None,
    holder: CredentialHolder | None,
    proposal_gateway: Any | None = None,
    adapter_gateway: Any | None = None,
    billing_base_url: str | None = None,
    tls: Any | None = None,
) -> Any | None:
    """The employed loop's runtime over the same signed routes, bridge and AIR adapter as the Trial, or None when its mint route cannot be built.
    It does nothing until dma_professional_loop_enabled is exactly "true" and the envelope carries a reservation. Without a policy route the text
    gate has no policy check and fails closed.

    Execution has one path only: the planner's executor registers proposals through the delivered proposal applier (owner approval, then the
    Constitutional Engine's step gate and the sandbox executor, all outside the loop), and the verifier is the declared verifying capability called
    through the adapter gateway. Without the adapter gateway there is no verifier and no executor: a step is never completed."""
    from intelligence.employed_runtime import BpPolicyPort, EmployedLoopRuntime, LayerPins
    from intelligence.skill_readiness import skill_catalogue_from
    from intelligence.wiring import (
        EMPLOYED_OPERATION,
        RuntimeKillSwitch,
        SnapshotContextPort,
        activation_from_mandate,
        admitted_from_descriptor,
        admitted_from_mandate,
        context_reader,
        executor_factory,
        verify_factory,
    )
    from proposal_applier import ProposalApplier
    from scheduler.gateway import POLICY_CHECK_OPERATION, POLICY_CHECK_PURPOSE, POLICY_CHECK_ROUTE
    from offering_usage_client import estimate_enabled
    from trial_spend import default_components

    try:
        mint = _signed_call(_bp_post(bp_base_url, http, credentials, MINT_ROUTE, holder), bridge, scope, True)
    except Exception as error:
        logger.error("Employed loop not built: the mint route is unavailable (%s)", type(error).__name__)
        return None
    policy_port: BpPolicyPort | None
    try:
        policy_post = _bp_post(
            bp_base_url, http, credentials, (POLICY_CHECK_ROUTE, POLICY_CHECK_OPERATION, POLICY_CHECK_PURPOSE), holder
        )
        policy_port = BpPolicyPort(_signed_call(policy_post, bridge, scope, False))
    except Exception as error:
        logger.error("Employed loop text gate has no policy route: it fails closed (%s)", type(error).__name__)
        policy_port = None
    rate = spend_rates(environ, data_directory).get(f"model.{declaration.section('model').get('tier', 'local')}")

    def estimator(_text: str) -> int:
        if rate is None or rate <= 0:
            raise ValueError("no rated model call")
        return rate

    def context_for(relationship_id: str) -> ToolContext:
        return replace(scope.tool_context(relationship_id, environment), operation=EMPLOYED_OPERATION, mode="LIVE")

    admitted: Any = admitted_from_mandate
    verify_for = executor_for = None
    gateway = adapter_gateway if adapter_gateway is not None else gateway
    credit_hook: Any = None
    if estimate_enabled(environ) and billing_base_url:
        credit_hook = _credit_guard(billing_base_url, credentials, holder, tls, scope)
    if gateway is not None and hasattr(gateway, "resolve_and_verify"):
        runtime_version = environ.get("PR_RUNTIME_VERSION", "")

        def activation_for(mandate: Any) -> Any:
            return activation_from_mandate(mandate, runtime_version)

        admitted = admitted_from_descriptor(gateway, environment, activation_for)
        verify_for = verify_factory(declaration, gateway, environment, activation_for)
        if proposal_gateway is not None:
            executor_for = executor_factory(
                declaration, gateway, environment, activation_for, ProposalApplier(proposal_gateway), data_directory
            )

    return EmployedLoopRuntime(
        declaration=declaration,
        scope=scope,
        client=client,
        facts=facts,
        timeline=timeline,
        store=store,
        chase=chase,
        observation=observation,
        contexts=contexts,
        mint=mint,
        generation=generation,
        policy_port=policy_port,
        estimator=estimator,
        enabled=lambda: switch_is_on(switches, "dma_professional_loop_enabled", environ),
        environment=environment,
        gateway=gateway,
        guards_directory=data_directory / "domain-guards",
        admitted=admitted,
        # The context is the snapshot the dispatch envelope carries; without one the runtime says it is not available.
        context_entries=context_reader(SnapshotContextPort(None), context_for, enabled=True),
        kill_switch=RuntimeKillSwitch(scope.turn, gateway, lambda relationship_id: live_effective_stop(client, relationship_id)),
        verify_for=verify_for,
        executor_for=executor_for,
        step_rates=spend_rates(environ, data_directory),
        step_components=default_components,
        credit_guard=credit_hook,
        employed_hold=True,
        skill_catalogue=skill_catalogue_from(data_directory),
        layer_pins=LayerPins.from_environment(environ),
        turn_knowledge=_turn_knowledge(environ, environment, data_directory, client, scope),
        expertise=_expertise(data_directory),
        work_checks=_work_checks(data_directory),
    )


def _work_checks(data_directory: Path) -> Any:
    """The professional's declared checks on structured proposals (see intelligence.work_product_checks); None when the file is absent or not of the schema."""
    from intelligence.work_product_checks import WorkProductChecks

    return WorkProductChecks.from_file(data_directory / "work-product-checks.v1.json")


def _expertise(data_directory: Path) -> Any:
    """The professional's admitted skill expertise: its index and the layer files it points at, both from the declared data directory. None when there is
    no index, so a professional without expertise assets is unchanged (consulting also needs its declaration to switch it on and name the allowed statuses)."""
    from intelligence.skill_expertise import ExpertiseIndex

    index = ExpertiseIndex.from_directory(data_directory / "skill-expertise.v1.json", data_directory / "skill-layers")
    for item in index.rejected:
        logger.warning("Skill expertise asset not served: %s (%s)", item["skillId"], item["why"])
    return index if index.assets else None


class WorkerPageReader:
    """PageReader over the safe fetch worker's text mode for one relationship."""

    def __init__(self, client: Any, tenant: str, relationship: str) -> None:
        self._client, self._tenant, self._relationship = client, tenant, relationship

    def read(self, url: str) -> Mapping[str, Any]:
        return cast(Mapping[str, Any], self._client.read_text(url, self._tenant, self._relationship))


def _turn_knowledge(
    environ: Mapping[str, str], environment: str, data_directory: Path, client: BpPlannerClient, scope: TenantScope
) -> Any | None:
    """The dynamic knowledge step of a customer-initiated turn, composed from the professional's knowledge policy, the worker's text mode and the signed
    knowledge route; None when the policy, the worker or the pin is absent, so nothing runs."""
    from intelligence.domain_knowledge import Policy
    from intelligence.employed_runtime import LayerPins
    from intelligence.turn_knowledge import TurnKnowledge
    from trial_observation_chain import fetch_client

    pin = LayerPins.from_environment(environ).knowledge
    try:
        policy = Policy.from_document(json.loads((data_directory / "knowledge-policy.v1.json").read_text(encoding="utf-8")))
        worker = fetch_client(environ, environment)
    except (OSError, ValueError):
        return None
    if pin is None or worker is None:
        return None
    scope_keys = {str(name) for kind in policy.claim_kinds.values() for name in kind.get("scopeRequired", [])}  # type: ignore[attr-defined]

    def business_of(facts: Sequence[Mapping[str, Any]]) -> dict[str, str]:
        found: dict[str, str] = {}
        for fact in facts:
            value = fact.get("value")
            text = value.get("text") if isinstance(value, Mapping) else value
            if fact.get("key") in scope_keys and isinstance(text, str):
                found[str(fact["key"])] = text
        return found

    return TurnKnowledge(
        policy=policy,
        reader_for=lambda relationship: WorkerPageReader(worker, str(scope.tenant_for(relationship)), relationship),
        sink_for=lambda relationship: BpKnowledgeSink(client, relationship),
        business_of=business_of,
        pin=pin,
    )


def skill_lines_from(data_directory: Path) -> dict[str, str]:
    """One plain line per skill from the professional's own skill manifest: what it does and when to use it. Empty when the manifest is absent."""
    from intelligence.skill_readiness import skill_catalogue_from

    return {skill: info.line for skill, info in skill_catalogue_from(data_directory).items()}


def _credit_guard(
    billing_base_url: str, credentials: Path | None, holder: CredentialHolder | None, tls: Any | None, scope: TenantScope
) -> Any | None:
    """The delivered credit estimate as the employed spend port's guard, over the billing grants the registry holds; None when it cannot be built."""
    from offering_usage_client import OfferingUsageClient, credit_guard

    try:
        if credentials is not None:
            http = httpx.Client(
                verify=str(credentials / "trust" / "ca-bundle.pem"),
                cert=(
                    str(credentials / "workloads" / "professional-runtime" / "tls-cert.pem"),
                    str(credentials / "workloads" / "professional-runtime" / "tls-key.pem"),
                ),
                timeout=15.0,
            )
            client = OfferingUsageClient.from_credentials(billing_base_url, http, credentials)
        elif holder is not None:
            client = OfferingUsageClient.from_holder(
                billing_base_url, holder_sync_client(tls or HotReloadClientTls(holder)), holder
            )
        else:
            return None
    except Exception as error:
        logger.error("Employed credit estimate not built (%s)", type(error).__name__)
        return None
    return credit_guard(client, scope.tenant_for, scope.turn)


def _signed_call(post: SignedBusinessPlatformPost, bridge: AsyncBridge, scope: TenantScope, with_tenant: bool) -> Any:
    """(relationship id, body) -> the closed answer of one signed route. Every failure is a BusinessPlatformCallError, so the caller reads it as 'no'."""

    def call(relationship_id: str, payload: dict[str, Any]) -> Mapping[str, Any]:
        try:
            tenant = str(scope.tenant_for(relationship_id))
            body = {**payload, "tenantId": tenant} if with_tenant else payload
            return bridge.call(post.post(body, request_key(body), tenant_id=tenant, relationship_id=relationship_id))
        except BusinessPlatformCallError:
            raise
        except Exception as error:
            raise BusinessPlatformCallError("business_platform_unreachable") from error

    return call


def _observation_routes(
    bp_base_url: str,
    http: httpx.AsyncClient,
    credentials: Path | None,
    bridge: AsyncBridge,
    scope: TenantScope,
    holder: CredentialHolder | None = None,
) -> BpObservationRoutes | None:
    """The owner's own Google page, a public place and a public channel, read in Business Platform over one signed route. Built only when the
    route's signing material is there; the route itself answers as if it did not exist until the Founder switches are on."""
    try:
        post = _bp_post(bp_base_url, http, credentials, OBSERVATION_ROUTE, holder)
        return BpObservationRoutes(_signed_call(post, bridge, scope, True))
    except Exception as error:
        logger.error("Trial observation route not built (%s)", type(error).__name__)
        return None


def _pass_source(
    declaration: PlannerDeclaration,
    bp_base_url: str,
    http: httpx.AsyncClient,
    credentials: Path | None,
    bridge: AsyncBridge,
    scope: TenantScope,
    switches: object,
    environ: Mapping[str, str],
    holder: CredentialHolder | None = None,
    layer: str | None = None,
) -> TrialPassSource | None:
    """The one-turn pass source over the mint route, for the planner's own prompt layer or the `layer` given (the reader's)."""
    own_layer = layer is None
    layer = layer or declaration.section("model").get("promptLayer")
    if not isinstance(layer, str):
        return None
    try:
        post = _bp_post(bp_base_url, http, credentials, MINT_ROUTE, holder)
    except Exception as error:
        logger.error("Trial pass route not built (%s)", type(error).__name__)
        return None
    return TrialPassSource(
        _signed_call(post, bridge, scope, True),
        scope.turn,
        switches,
        environ,
        layer=layer,
        operation="TRIAL_PLANNER" if own_layer else "TRIAL_READER",
    )


def _trial_observation_handler(
    facts: BpFactsPort, environ: Mapping[str, str], environment: str, switches: object, routes: BpObservationRoutes | None = None
) -> Any | None:
    """The delivered observation handler assembled for a trial: the trial's source rows, per-day and per-source read limits and a cache held in the
    planner state, the polite host gate, the signed fetch worker client and the Business Platform observation route. With neither the fetch worker
    nor the route configured there is nothing to read through, so there is no handler."""
    from trial_observation import FactsCompetitorBook, SourceRules
    from trial_observation_chain import build_observation_handler

    def own_targets(relationship_id: str) -> list[dict[str, str]]:
        refs = facts.get(relationship_id, REFS_KEY)
        owned: list[dict[str, str]] = []
        for ref in refs.values() if isinstance(refs, dict) else ():
            if isinstance(ref, str) and ref.startswith("https://"):
                owned.append({"url": ref})
            elif isinstance(ref, str) and ref.startswith("place:") and len(ref) > 6:
                owned.append({"placeId": ref[6:]})
            elif isinstance(ref, str) and ref.startswith("youtube:") and len(ref) > 8:
                owned.append({"channel": ref[8:]})
        return owned

    try:
        return build_observation_handler(
            facts=facts,
            environ=environ,
            environment=environment,
            switches=switches,
            book=FactsCompetitorBook(facts),
            rules=SourceRules.load(),
            own_targets=own_targets,
            routes=routes,
        )
    except Exception as error:
        logger.error("Trial observation not built (%s): no page is read", type(error).__name__)
        return None


def alert_transport_for(
    base_url: str, http: httpx.AsyncClient, credentials: Path | None, holder: CredentialHolder | None = None
) -> SignedBusinessPlatformPost:
    if credentials is None:
        if holder is None:
            raise ValueError("no workload credentials")
        return SignedBusinessPlatformPost(
            base_url=base_url,
            client=http,
            route=ALERT_ROUTE,
            operation=ALERT_OPERATION,
            purpose=ALERT_PURPOSE,
            identity=lambda: signing_identity(holder, BUSINESS_PLATFORM),
        )
    manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
    caller, target = manifest["workloads"]["professional-runtime"], manifest["workloads"]["business-platform"]
    key = load_pem_private_key(
        (credentials / "workloads" / "professional-runtime" / "delegation-key.pem").read_bytes(), password=None
    )
    if not isinstance(key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
        raise ValueError("PR delegation key must be ECDSA or Ed25519")
    return alert_transport(
        base_url=base_url,
        client=http,
        issuer_uri=caller["identity_uri"],
        key_id=caller["delegation_key_id"],
        audience=target["audience"],
        private_key=key,
    )


def _real_spend(
    billing_base_url: str | None,
    credentials: Path | None,
    environ: Mapping[str, str],
    scope: TenantScope,
    events: TrialEvents,
    directory: Path | None = None,
    *,
    holder: CredentialHolder | None = None,
    tls: HotReloadClientTls | None = None,
) -> Any | None:
    """TrialSpendPort over the billing trial-spend routes, with the Founder's rates. No billing address means no spend port: nothing is reserved.
    With no credentials folder the billing client signs from the holder's current snapshot and presents its hot-reloaded client certificate."""
    if not billing_base_url:
        return None
    from trial_spend import (
        EngagementSpendPort,
        HireSetupGrantSpend,
        HireSpendPort,
        TrialSpend,
        TrialSpendClient,
        TrialSpendPort,
        open_tranche,
    )

    if credentials is not None:
        client = TrialSpendClient.from_credentials(billing_base_url, credentials)
    elif holder is not None:
        client = TrialSpendClient.from_holder(billing_base_url, holder_sync_client(tls or HotReloadClientTls(holder)), holder)
    else:
        return None
    rates = spend_rates(environ, directory)
    trial = TrialSpendPort(
        TrialSpend(client, rates, enabled=True),
        scope.tenant_for,
        lambda relationship_id: open_tranche(events.read(relationship_id)),
    )

    def agent_for(relationship_id: str) -> tuple[str, str]:
        turn = scope.turn(relationship_id)
        return turn.professional_type, turn.professional_version

    # WC236-R002: a hire's profiling turn holds from the per-hire setup grant; a trial's from its tranche. One port, routed by the bound turn's engagement.
    hire = HireSpendPort(HireSetupGrantSpend(client, rates, enabled=True), scope.tenant_for, agent_for)
    return EngagementSpendPort(trial, hire, lambda relationship_id: scope.turn(relationship_id).engagement)


def _real_observation(
    handler: Any | None, facts: BpFactsPort, scope: TenantScope, stop: BpStopPort, environment: str
) -> Any | None:
    """TrialObservation over the delivered observation handler (registry, budget, cache and fetch worker). With no handler built nothing is read."""
    if handler is None:
        return None
    from trial_observation import FactsCompetitorBook, FactsNotices, SourceRules, TrialObservation

    def stop_reason(relationship_id: str) -> str | None:
        try:
            return "EMERGENCY_STOP" if stop.emergency_stop(relationship_id) else None
        except Exception:
            return "STOP_UNKNOWN"

    return TrialObservation(
        handler,
        FactsNotices(facts),
        FactsCompetitorBook(facts),
        SourceRules.load(),
        lambda relationship_id: scope.tool_context(relationship_id, environment),
        enabled=True,
        stop_reason=stop_reason,
    )


def _model(
    declaration: PlannerDeclaration,
    handler: Any | None,
    spend: Any,
    scope: TenantScope,
    environment: str,
    passes: Any | None = None,
) -> ToolHandlerModel | None:
    section = declaration.section("model")
    layer = section.get("promptLayer")
    if handler is None or not isinstance(layer, str):
        return None
    return ToolHandlerModel(
        handler,
        spend,
        scope,
        environment,
        layer=layer,
        tier=str(section.get("tier", "local")),
        reserve_paise=int(section.get("reservePaise", 0)),
        passes=passes,
    )


# The reader's own prompt layer: the only other layer the Business Platform pass is minted for. It stays behind the Founder switches.
DEFAULT_READER_LAYER = "skill_trial_reader@2"
# How long the owner's reply waits for the model; after it the agent's rules read the words and the late call settles on its own.
DEFAULT_READER_TIMEOUT_SECONDS = 8.0
_READER_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="trial-reader")


def _turn_order_grace(environ: Mapping[str, str]) -> int:
    """TURN_ORDER_GRACE_SECONDS (Founder-reserved threshold; safe default 120, kept between 10 and 900): how long a message waits for an earlier one that shows no
    sign of life before that one is recorded as abandoned."""
    try:
        seconds = int(float(environ.get("TURN_ORDER_GRACE_SECONDS") or 120))
    except (TypeError, ValueError):
        seconds = 120
    return min(max(seconds, 10), 900)


def reader_timeout(environ: Mapping[str, str]) -> float:
    """TRIAL_READER_TIMEOUT_SECONDS, kept between one and twenty seconds; the default when it is absent or not a number."""
    try:
        seconds = float(environ.get("TRIAL_READER_TIMEOUT_SECONDS") or DEFAULT_READER_TIMEOUT_SECONDS)
    except (TypeError, ValueError):
        seconds = DEFAULT_READER_TIMEOUT_SECONDS
    if seconds != seconds:  # "nan" parses as a float but is no duration
        seconds = DEFAULT_READER_TIMEOUT_SECONDS
    return min(max(seconds, 1.0), 20.0)


def reader_settings(declaration: PlannerDeclaration, environ: Mapping[str, str]) -> tuple[str, str, int] | None:
    """(prompt layer, tier, reserved paise) of the free-text reader, or None when no paise are reserved. The layer is the reader's own
    (`skill_trial_reader@2`) unless TRIAL_READER_PROMPT_LAYER or the declaration's optional `reader` section names another; the tier and the reserve
    default to the planner's own. The call itself still needs the Founder switches, a spend reservation and a Business Platform pass."""
    section, model = declaration.section("reader"), declaration.section("model")
    layer = environ.get("TRIAL_READER_PROMPT_LAYER") or section.get("promptLayer") or DEFAULT_READER_LAYER
    if not isinstance(layer, str) or not layer.strip():
        return None
    tier = str(environ.get("TRIAL_READER_TIER") or section.get("tier") or model.get("tier", "local"))
    try:
        reserve = int(environ.get("TRIAL_READER_RESERVE_PAISE") or section.get("reservePaise") or model.get("reservePaise", 0))
    except (TypeError, ValueError):
        return None
    return (layer.strip(), tier, reserve) if reserve > 0 else None


def _reader(
    declaration: PlannerDeclaration,
    environ: Mapping[str, str],
    handler: Any | None,
    spend: Any,
    scope: TenantScope,
    environment: str,
    bp_base_url: str,
    http: httpx.AsyncClient,
    credentials: Path | None,
    bridge: AsyncBridge,
    switches: object,
    holder: CredentialHolder | None,
) -> ToolHandlerModel | None:
    """The model that reads the owner's free text: the same governed `llm.complete`, spend reservation and Business Platform pass as the planner,
    under the reader's own prompt layer. No layer, no handler or no pass route means no reader, and the rules read the words."""
    settings = reader_settings(declaration, environ)
    if settings is None or handler is None:
        return None
    layer, tier, reserve = settings
    passes = _pass_source(
        declaration, bp_base_url, http, credentials, bridge, scope, switches, environ, holder=holder, layer=layer
    )
    if passes is None:
        return None
    return ToolHandlerModel(handler, spend, scope, environment, layer=layer, tier=tier, reserve_paise=reserve, passes=passes)


# WC235-R005: the composer's own prompt layer. It is off unless the declaration's `composer` section (or TRIAL_COMPOSER_*) names a reserve.
DEFAULT_COMPOSER_LAYER = "skill_trial_composer@1"
# The pass's idempotency key is built from the invocation, the step and the tool request, and the reader shares the first two in a turn. The composer takes its
# own step, so AI Runtime never sees one key bound to two different requests (it refuses that with 409).
COMPOSER_STEP_INDEX = 8


def composer_settings(declaration: PlannerDeclaration, environ: Mapping[str, str]) -> tuple[str, str, int] | None:
    """(prompt layer, tier, reserved paise) of the reply composer, or None when no paise are reserved (the composer is then off)."""
    section, model = declaration.section("composer"), declaration.section("model")
    layer = environ.get("TRIAL_COMPOSER_PROMPT_LAYER") or section.get("promptLayer") or DEFAULT_COMPOSER_LAYER
    if not isinstance(layer, str) or not layer.strip():
        return None
    tier = str(environ.get("TRIAL_COMPOSER_TIER") or section.get("tier") or model.get("tier", "local"))
    try:
        reserve = int(environ.get("TRIAL_COMPOSER_RESERVE_PAISE") or section.get("reservePaise") or 0)
    except (TypeError, ValueError):
        return None
    return (layer.strip(), tier, reserve) if reserve > 0 else None


def checked_composed_reply(answer: Mapping[str, Any] | None, draft: str) -> str | None:
    """The closed checks of the one expression stage (`conversation_layer.expression`) applied to a model's trial reply."""
    return checked_model_reply(answer, draft)


def violates_declared_guards(reply: str, guards: Mapping[str, Any]) -> bool:
    """WC235-F3: the declared layer-1 text gate of the one expression stage, applied to a composed trial reply with no further model call."""
    return violates_guards(reply, guards)


def _composer(
    declaration: PlannerDeclaration,
    environ: Mapping[str, str],
    handler: Any | None,
    spend: Any,
    scope: TenantScope,
    environment: str,
    bp_base_url: str,
    http: httpx.AsyncClient,
    credentials: Path | None,
    bridge: AsyncBridge,
    switches: object,
    holder: CredentialHolder | None,
) -> ToolHandlerModel | None:
    """The model that writes the owner's reply: the same governed `llm.complete`, reservation and Business Platform pass as the reader, under the
    composer's own layer. No reserve, no handler or no pass route means no composer, and the declared wording goes out."""
    settings = composer_settings(declaration, environ)
    if settings is None or handler is None:
        return None
    layer, tier, reserve = settings
    passes = _pass_source(
        declaration, bp_base_url, http, credentials, bridge, scope, switches, environ, holder=holder, layer=layer
    )
    if passes is None:
        return None
    return ToolHandlerModel(handler, spend, scope, environment, layer=layer, tier=tier, reserve_paise=reserve, passes=passes)


__all__ = [
    "AsyncBridge",
    "BoundTurn",
    "BpChasePort",
    "BpFactsPort",
    "BpLedgerRead",
    "BpPlannerClient",
    "BpStopPort",
    "BpTimelinePort",
    "BpTrajectoryStore",
    "GatedObservation",
    "GatedPlannerHook",
    "GatedSpend",
    "PlannerStateUnavailable",
    "RelationshipTrajectoryStore",
    "StateContextPort",
    "TenantScope",
    "ToolHandlerModel",
    "TrialEvents",
    "build_trial_planner_hook",
    "checked_composed_reply",
    "composer_settings",
    "load_agent_data",
    "plausible_reading",
    "reader_settings",
    "reader_timeout",
    "spend_rates",
    "violates_declared_guards",
]
