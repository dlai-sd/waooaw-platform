"""The production readers of the employed loop: what was admitted, what the relationship remembers, what the ledger learned."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-21, SD-31
# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13
# Constitutional basis: C-059 (Implementation Traceability)
#
# Nothing here adds a route, a grant or a Business Platform call. The admitted pair is the one the Business Platform pinned in the mandate; context
# and ledger are read through the delivered `context.read` and `ledger.read` handlers under their own scope check and switch states, over the signed
# routes the runtime already holds. A reader that is off, refused or failing answers nothing, and the caller says it is not available: no entry is
# ever invented and nothing raises into the customer turn.

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any

from intelligence.continuity import ledger_answer_from, snapshot_from
from intelligence.fact_classes import moment
from intelligence.turn_record import ADMISSION_ONLY, BINDING_ELEMENTS, FULL, build_binding
from tool_handlers import ToolContext
from tool_handlers.context import ContextPort, ContextToolHandler, LedgerPort, LedgerToolHandler
from tool_loop import KillSwitchUnknownError

EMPLOYED_OPERATION = "EMPLOYED_TURN"
BINDING_SCHEMA = "waooaw.version-binding/v1"
ContextFor = Callable[[str], ToolContext]


def admitted_from_mandate(mandate: Any) -> dict[str, str]:
    """The (skill id, version) the mandate pins. Admission resolved it from Business Platform; nothing else is admitted."""
    skill, version = getattr(mandate, "skill_id", None), getattr(mandate, "skill_version", None)
    return {str(skill): str(version)} if skill and version else {}


def admitted_from_descriptor(
    gateway: Any, environment: str, activation_for: Callable[[Any], Any]
) -> Callable[[Any], dict[str, str]]:
    """The admitted skill set of the pinned professional admission, read once per turn from the descriptor of the adapter the admission binds.

    `resolve_and_verify` has already matched the descriptor's professional, version, artifact digest and admission content digest to the pinned
    activation, so the skills it lists are the admission's own. The mandate's own pin is always part of the set; nothing else is added. A
    resolution that fails, or a descriptor that does not carry the mandate's pinned skill, admits nothing (every capability reads NOT_ADMITTED)."""

    def admitted(mandate: Any) -> dict[str, str]:
        pinned = admitted_from_mandate(mandate)
        try:
            resolved = gateway.resolve_and_verify(environment, activation_for(mandate))
            listed = resolved.client.describe().skill_versions
        except Exception:
            return {}
        if not isinstance(listed, Mapping) or any(listed.get(skill) != version for skill, version in pinned.items()):
            return {}
        return {**{str(skill): str(version) for skill, version in listed.items()}, **pinned}

    return admitted


def _pins(raw: Any, fields: tuple[str, ...]) -> list[dict[str, str]] | None:
    if not isinstance(raw, list):
        return None
    pins: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, Mapping) or not all(isinstance(item.get(name), str) and item.get(name) for name in fields):
            return None
        pins.append({name: str(item[name]) for name in fields})
    return pins


def _text(raw: Any) -> str | None:
    return raw if isinstance(raw, str) and raw else None


def binding_from_envelope(raw: Any, mandate: Any, admission_only: Mapping[str, Any]) -> dict[str, Any]:
    """The eleven elements of the version binding the envelope carries. FULL only when every element is present and the record is the one the mandate
    names; an absent, malformed or foreign record leaves the admission-only binding the caller built. An element that is not well formed is null."""
    if not isinstance(raw, Mapping) or raw.get("schema", BINDING_SCHEMA) != BINDING_SCHEMA:
        return dict(admission_only)
    model = raw.get("modelProfile")
    elements: dict[str, Any] = {
        "professionalTypeId": _text(raw.get("professionalTypeId")),
        "professionalVersion": _text(raw.get("professionalVersion")),
        "admissionContentDigest": _text(raw.get("admissionContentDigest")),
        "artifactDigest": _text(raw.get("artifactDigest")),
        "policyVersion": _text(raw.get("policyVersion")),
        "promptLayerPins": _pins(raw.get("promptLayerPins"), ("name", "version", "digest")),
        "domainBlockPins": _pins(raw.get("domainBlockPins"), ("blockId", "version", "digest")),
        "contextSchemaVersion": _text(raw.get("contextSchemaVersion")),
        "toolRegistryDigest": _text(raw.get("toolRegistryDigest")),
        "modelProfile": (
            {"id": str(model["id"]), "digest": str(model["digest"])}
            if isinstance(model, Mapping) and _text(model.get("id")) and _text(model.get("digest"))
            else None
        ),
        "costPolicyVersion": _text(raw.get("costPolicyVersion")),
    }
    named = {
        "professionalVersion": getattr(mandate, "professional_version", None),
        "admissionContentDigest": getattr(mandate, "admission_content_digest", None),
        "artifactDigest": getattr(mandate, "artifact_digest", None),
    }
    if any(value is not None and elements[name] is not None and elements[name] != value for name, value in named.items()):
        return dict(admission_only)
    assert set(elements) == set(BINDING_ELEMENTS)
    complete = all(value is not None for value in elements.values())
    return build_binding(**elements, bindingCompleteness=FULL if complete else ADMISSION_ONLY)


DEFAULT_MAX_AGE_SECONDS = 300


def is_fresh(generated_at: Any, max_age_seconds: Any, now: datetime) -> bool:
    """False when `generated_at` is present but older than the age allowed (default: the reservation lifetime) or is not a moment. An absent
    moment cannot be measured and is not refused here. The age is measured against `now`, the caller's own clock."""
    if generated_at is None:
        return True
    limit = max_age_seconds if type(max_age_seconds) is int and max_age_seconds > 0 else DEFAULT_MAX_AGE_SECONDS
    stamp = moment(generated_at)
    if stamp is None:
        return False
    return (now - stamp).total_seconds() <= limit


def observation_record_from_snapshot(snapshot: Mapping[str, Any] | None, now: datetime) -> dict[str, dict[str, Any]] | None:
    """The platform's observation record the dispatch served (`contextSnapshot.observationRecord`: evidence id to subject, measure, value, unit, observedAt, sourceKind), only while the
    snapshot is fresh and only entries that are whole. None when none was served or it is stale: the caller then judges nothing against a record (it never invents one)."""
    if not isinstance(snapshot, Mapping):
        return None
    raw = snapshot.get("observationRecord")
    if not isinstance(raw, Mapping) or not is_fresh(snapshot.get("generatedAt"), snapshot.get("maxAgeSeconds"), now):
        return None
    whole = ("subject", "measure", "value", "unit", "observedAt", "sourceKind")
    record = {
        str(ref): dict(entry) for ref, entry in raw.items() if isinstance(entry, Mapping) and all(name in entry for name in whole)
    }
    return record or None


def ledger_from_snapshot(snapshot: Mapping[str, Any] | None, now: datetime) -> Callable[[str, str], Mapping[str, Any]]:
    """`ledger_answer` of the loop from `contextSnapshot.ledger.lessons`: only lessons the platform derived INDEPENDENT, and only while the snapshot is
    fresh. Anything else is an empty answer, which the loop reports as not available."""
    ledger = snapshot.get("ledger") if isinstance(snapshot, Mapping) else None
    rows = ledger.get("lessons") if isinstance(ledger, Mapping) else None
    fresh = isinstance(ledger, Mapping) and is_fresh(
        ledger.get("generatedAt", snapshot.get("generatedAt") if snapshot else None),
        snapshot.get("maxAgeSeconds") if snapshot else None,
        now,
    )
    lessons: list[dict[str, Any]] = []
    for row in rows if fresh and isinstance(rows, list) else ():
        if not isinstance(row, Mapping) or row.get("derivation") != "INDEPENDENT":
            continue
        reference = str(row.get("evidenceRef") or "")
        lessons.append(
            {
                "lessonId": row.get("lessonId"),
                "text": row.get("line"),
                "skillId": row.get("skill"),
                "derivation": "INDEPENDENT",
                **({"createdFromReconciliationId": reference.removeprefix("ledger:")} if reference.startswith("ledger:") else {}),
                **({"identity": dict(row["identity"])} if isinstance(row.get("identity"), Mapping) else {}),
                **({"kind": row["kind"]} if isinstance(row.get("kind"), str) else {}),
                # what the platform recorded about the lesson beyond its text (WC229-R046); each only when served, so an absent one stays absent and is never defaulted
                **{
                    name: row[name]
                    for name in ("validUntil", "causalBasis", "supersededBy")
                    if isinstance(row.get(name), str) and row[name]
                },
                **({"claimsCause": True} if row.get("claimsCause") is True else {}),
                **(
                    {"contradictedBy": [item for item in row["contradictedBy"] if isinstance(item, str)]}
                    if isinstance(row.get("contradictedBy"), list)
                    else {}
                ),
                **(
                    {"independentEvidenceCount": row["independentEvidenceCount"]}
                    if isinstance(row.get("independentEvidenceCount"), int)
                    else {}
                ),
                **(
                    {"applications": [dict(item) for item in row["applications"] if isinstance(item, Mapping)]}
                    if isinstance(row.get("applications"), list)
                    else {}
                ),
            }
        )

    def read(relationship_id: str, skill: str) -> Mapping[str, Any]:
        return {"lessons": lessons} if fresh else {}

    return read


class SnapshotContextPort:
    """ContextPort over the `contextSnapshot` the dispatch envelope carries: the entries Business Platform served for this relationship at dispatch.
    A kind the snapshot does not carry fails the read, so the caller says it is not available; no entry is ever invented."""

    def __init__(self, snapshot: Mapping[str, Any] | None) -> None:
        raw = snapshot.get("kinds") if isinstance(snapshot, Mapping) else None
        self._kinds: Mapping[str, Any] | None = raw if isinstance(raw, Mapping) else None

    def read(self, context: ToolContext, kinds: list[str]) -> dict[str, list[dict[str, Any]]]:
        if self._kinds is None or any(not isinstance(self._kinds.get(kind), list) for kind in kinds):
            raise RuntimeError("CONTEXT_NOT_IN_ENVELOPE")
        return {kind: [dict(row) for row in self._kinds[kind] if isinstance(row, Mapping)] for kind in kinds}


class RuntimeKillSwitch:
    """The kill switch of an employed turn, read from the Professional Runtime's own state: the mandate's stop flag the turn was bound with and the
    adapter gateway's emergency-stop barrier (what `routers/emergency_stop.py` sets; with no gateway there is no barrier to read). `turn_of` answers
    the bound turn of a relationship and raises for one that was never bound. Anything unreadable is an unknown switch (`KillSwitchUnknownError`),
    which the loop reads as a stop. A per-skill hold set by the Founder lives in Business Platform and is not read here (see the escalation)."""

    def __init__(
        self, turn_of: Callable[[str], Any], gateway: Any | None, live_stop: Callable[[str], bool] | None = None
    ) -> None:
        self._turn_of, self._gateway, self._live_stop = turn_of, gateway, live_stop

    def held(self, skill_id: str, relationship_id: str) -> bool:
        try:
            turn = self._turn_of(relationship_id)
            barrier = self._gateway is not None and self._gateway.is_relationship_stopped(turn.tenant_id, relationship_id)
            if self._live_stop is not None:
                # The current effective stop state, read live, decides. A barrier that outlived a release is removed; a stop the snapshot does
                # not know is seen.
                live = bool(self._live_stop(relationship_id))
                if barrier and not live and self._gateway is not None:
                    self._gateway.release_relationship(turn.tenant_id, relationship_id)
                return live
            return bool(turn.stopped or barrier)
        except Exception as error:
            raise KillSwitchUnknownError from error


class UnservedContextPort:
    """The context port when no signed context route is held: every read fails, so the handler answers `context_unavailable`."""

    def read(self, context: ToolContext, kinds: list[str]) -> dict[str, list[dict[str, Any]]]:
        raise RuntimeError("CONTEXT_ROUTE_NOT_HELD")


class LedgerClientPort:
    """LedgerPort over the signed ledger-context route the planner client already holds (`ledger_context(relationship id, skill)`)."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def read(self, context: ToolContext, skill: str, days: int | None) -> dict[str, Any]:
        answer = self._client.ledger_context(context.relationship_id, skill)
        return dict(answer) if isinstance(answer, Mapping) else {}


def context_reader(
    port: ContextPort, context_for: ContextFor, *, enabled: bool
) -> Callable[[str, Any], Mapping[str, Sequence[Mapping[str, Any]]]]:
    """`context_entries` of the loop over the delivered `context.read` handler. A kind that is not served is left out of the snapshot."""
    handler = ContextToolHandler(port, enabled=enabled)

    def read(relationship_id: str, now: Any) -> Mapping[str, Sequence[Mapping[str, Any]]]:
        try:
            context = context_for(relationship_id)
        except Exception:
            return {}
        return snapshot_from(lambda kinds: handler.handle(context, {"args": {"kinds": kinds}}))

    return read


def ledger_reader(port: LedgerPort, context_for: ContextFor, *, enabled: bool) -> Callable[[str, str], Mapping[str, Any]]:
    """`ledger_answer` of the loop over the delivered `ledger.read` handler: the answer, or an empty one when it refused."""
    handler = LedgerToolHandler(port, enabled=enabled)

    def read(relationship_id: str, skill: str) -> Mapping[str, Any]:
        try:
            context = context_for(relationship_id)
            return ledger_answer_from(handler.handle(context, {"args": {"skill": skill, "days": None}}))
        except Exception:
            return {}

    return read


def activation_from_mandate(mandate: Any, runtime_version: str) -> Any:
    """The admission activation the mandate pins, in the form the adapter gateway verifies (the mandate is only issued for an ACTIVE admission)."""
    from admission_guard import AdmissionActivationBinding

    return AdmissionActivationBinding(
        professional_type_id=str(mandate.professional_type),
        professional_version=str(mandate.professional_version),
        admission_state="ACTIVE",
        admission_content_digest=str(mandate.admission_content_digest),
        artifact_digest=str(mandate.artifact_digest),
        runtime_version=runtime_version,
        customer_contract_digest=str(mandate.customer_contract_digest),
    )


def verify_factory(
    declaration: Any, gateway: Any, environment: str, activation_for: Callable[[Any], Any]
) -> Callable[[Any, Any], Any]:
    """`verify` per turn: the declared verifying capability, called through the adapter gateway under the turn's pinned mandate."""
    from intelligence.adapter_call import AdapterCall, AdapterVerify

    def build(mandate: Any, execution_id: Any) -> Any:
        return AdapterVerify(declaration, AdapterCall(gateway, environment, mandate, activation_for(mandate)))

    return build


def executor_factory(
    declaration: Any,
    gateway: Any,
    environment: str,
    activation_for: Callable[[Any], Any],
    applier: Any,
    manifest_directory: Any = None,
) -> Callable[[Any, Any], Any]:
    """The planner's executor per turn: the capability through the adapter gateway, its proposals to the approval path through the delivered applier."""
    from intelligence.adapter_call import AdapterCall
    from intelligence.proposal_executor import ProposalExecutor

    def build(mandate: Any, execution_id: Any) -> Any:
        call = AdapterCall(gateway, environment, mandate, activation_for(mandate))
        executor = ProposalExecutor(declaration, call, applier, str(mandate.tenant_id))
        if manifest_directory is not None:
            from intelligence.proposal_provenance import ProposalProvenance

            executor.use_provenance(
                ProposalProvenance(manifest_directory, getattr(mandate, "professional_version", None)).for_proposal
            )
        return executor

    return build


def skill_readiness_from_snapshot(snapshot: Mapping[str, Any] | None, now: datetime) -> tuple[frozenset[str], frozenset[str]]:
    """The skills whose outcome the platform has verified, and those the owner has approved a goal for but no verified outcome exists yet, from
    `contextSnapshot.readiness`. Both come from records that already exist (the improvement ledger's reconciliations and the owner's approved goal
    items); the runtime only reads them and records nothing. A stale or absent section says nothing is verified, never that something is."""
    if not isinstance(snapshot, Mapping):
        return frozenset(), frozenset()
    section = snapshot.get("readiness")
    rows = section.get("skills") if isinstance(section, Mapping) else None
    if (
        not isinstance(section, Mapping)
        or not isinstance(rows, list)
        or not is_fresh(section.get("generatedAt", snapshot.get("generatedAt")), snapshot.get("maxAgeSeconds"), now)
    ):
        return frozenset(), frozenset()
    verified = {
        str(row["skillId"])
        for row in rows
        if isinstance(row, Mapping) and row.get("state") == "VERIFIED_OUTCOME" and row.get("skillId")
    }
    approved = {
        str(row["skillId"])
        for row in rows
        if isinstance(row, Mapping) and row.get("state") == "APPROVED_GOAL" and row.get("skillId")
    }
    return frozenset(verified), frozenset(approved - verified)


def scoped_verified_from_snapshot(snapshot: Mapping[str, Any] | None, now: datetime) -> list[dict[str, str]]:
    """The verified skills with the goal and workstream each was verified for, from `contextSnapshot.readiness.verifiedSkills` as Business Platform
    served it. Only a goal's own scoped record can show its skill done; a stale or absent section says nothing."""
    section = snapshot.get("readiness") if isinstance(snapshot, Mapping) else None
    rows = section.get("verifiedSkills") if isinstance(section, Mapping) else None
    if (
        not isinstance(rows, list)
        or not isinstance(snapshot, Mapping)
        or not isinstance(section, Mapping)
        or not is_fresh(section.get("generatedAt", snapshot.get("generatedAt")), snapshot.get("maxAgeSeconds"), now)
    ):
        return []
    found = []
    for row in rows:
        if isinstance(row, Mapping) and row.get("skill") and (row.get("goalRef") or row.get("workstreamRef")):
            found.append({key: str(row[key]) for key in ("skill", "goalRef", "workstreamRef") if row.get(key)})
    return found


def pending_from_snapshot(snapshot: Mapping[str, Any] | None, now: datetime) -> list[dict[str, str]]:
    """Deliverables awaiting the owner's decision with the goal, workstream and skill they belong to, from `contextSnapshot.pendingApprovals`."""
    rows = snapshot.get("pendingApprovals") if isinstance(snapshot, Mapping) else None
    if not isinstance(rows, list) or not is_fresh(snapshot.get("generatedAt"), snapshot.get("maxAgeSeconds"), now):  # type: ignore[union-attr]
        return []
    return [
        {key: str(row[key]) for key in ("artifactId", "goalRef", "workstreamRef", "skill") if row.get(key)}
        for row in rows
        if isinstance(row, Mapping)
    ]


ACTIVE_GOAL_STATES = frozenset({"CONFIRMED", "APPROVED"})


def active_goal_served(snapshot: Mapping[str, Any] | None, now: datetime, relationship_id: str | None = None) -> bool:
    """Whether the context Business Platform served says this relationship has at least one active, owner-confirmed goal: the state CONFIRMED, or APPROVED
    with the `confirmedAt` the platform serves only for an approved version. A proposed goal, a goal pending confirmation (including a pending revision of
    a confirmed goal: the owner has not yet confirmed it), a rejected or hidden goal, a goal naming another relationship, a stale snapshot or an absent section
    is not active. The platform's mint check applies the same rule to its own records, so the two cannot disagree."""
    if not isinstance(snapshot, Mapping) or not is_fresh(snapshot.get("generatedAt"), snapshot.get("maxAgeSeconds"), now):
        return False
    kinds = snapshot.get("kinds")
    goals = kinds.get("goals") if isinstance(kinds, Mapping) else None
    if not isinstance(goals, list):
        return False

    def active(entry: Any) -> bool:
        if not isinstance(entry, Mapping):
            return False
        state = str(entry.get("state", "")).upper()
        value = entry.get("value")
        confirmed = state == "CONFIRMED" or (
            state == "APPROVED" and isinstance(value, Mapping) and bool(value.get("confirmedAt"))
        )
        return confirmed and (relationship_id is None or str(entry.get("relationshipId", relationship_id)) == relationship_id)

    return any(active(entry) for entry in goals)


__all__ = [
    "ACTIVE_GOAL_STATES",
    "BINDING_SCHEMA",
    "DEFAULT_MAX_AGE_SECONDS",
    "LedgerClientPort",
    "RuntimeKillSwitch",
    "SnapshotContextPort",
    "UnservedContextPort",
    "activation_from_mandate",
    "active_goal_served",
    "admitted_from_descriptor",
    "admitted_from_mandate",
    "binding_from_envelope",
    "context_reader",
    "executor_factory",
    "is_fresh",
    "ledger_from_snapshot",
    "ledger_reader",
    "pending_from_snapshot",
    "scoped_verified_from_snapshot",
    "skill_readiness_from_snapshot",
    "verify_factory",
]
