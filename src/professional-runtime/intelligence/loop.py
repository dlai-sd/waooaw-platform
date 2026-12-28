"""The employed loop: a thin factory that builds the delivered TurnPlanner with the employed engagement policy. No planner code is copied here."""

# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-10, §5.4
# Constitutional basis: C-059 (Implementation Traceability)
#
# The same loop serves every professional: the declaration, the text gate, the tools and the inputs are data and ports passed in. Nothing here names
# a professional, a domain or a skill. An envelope without `reasoningReservation` switches the loop off for the turn and the delivered journey
# planner runs as it does today.

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from intelligence.employed_model_port import EmployedModelPort, ReasoningReservation
from intelligence.engagement_policy import EMPLOYED_MODE, EmployedEngagementPolicy
from intelligence.reasoning_contract import TRIGGER_KINDS, detect_script, reply_script
from intelligence.turn_record import proposal_digest
from planner_declaration import PlannerDeclaration
from trial_planner import RunResult, TurnPlanner, Wake
from trial_ports import (
    ChasePort,
    ContextPort,
    FactsPort,
    ModelPort,
    ObservationPort,
    SpendPort,
    StopPort,
    StripPort,
    TimelinePort,
)
from trial_tools import TrialToolSet

NO_TRIAL_TOOLS = TrialToolSet(frozenset(), frozenset(), frozenset())


def reservation_of(envelope: Any) -> ReasoningReservation | None:
    """The reasoning reservation of a dispatch envelope (a mapping or an object with `reasoning_reservation`), or None: the loop is off for the turn."""
    raw = (
        envelope.get("reasoningReservation")
        if isinstance(envelope, Mapping)
        else getattr(envelope, "reasoning_reservation", None)
    )
    if raw is not None and not isinstance(raw, Mapping):
        raw = raw.model_dump(by_alias=True, mode="json") if hasattr(raw, "model_dump") else None
    return ReasoningReservation.from_envelope(raw)


def eligible_capabilities(declaration: PlannerDeclaration, policy: EmployedEngagementPolicy) -> list[str]:
    """The capabilities the model may be told about: declared, and passing the employed policy."""
    return sorted(
        capability_id
        for capability_id, capability in declaration.capabilities.items()
        if not policy.capability_reasons(capability)
    )


def employed_wake(
    ref: str,
    relationship_id: str,
    now: datetime,
    owner_said: str,
    language: str,
    requested_script: str | None = None,
    mode: str = EMPLOYED_MODE,
) -> Wake:
    """An owner turn of an active relationship, with the reply script mirrored from the owner's own message unless they asked otherwise."""
    script = reply_script(detect_script(owner_said, language), requested_script)
    return Wake("OWNER_TURN", ref, relationship_id, now, mode=mode, language=language, script=script)


def employed_event_wake(kind: str, ref: str, relationship_id: str, now: datetime, language: str = "en-IN") -> Wake:
    """A wake that is not an owner turn: a scheduled observation, an execution result, a business event or learned evidence reaches professional reasoning on its own. The kind is
    one of the closed trigger kinds and the ref names the platform record; there are no owner words, so whatever the professional concludes reaches the owner only through the
    governed channels (a proposal for approval, or a notice the platform sends under the owner's consent and mute), never as a conversational reply."""
    if kind not in TRIGGER_KINDS:
        raise ValueError("EMPLOYED_WAKE_KIND_INVALID")
    return Wake(kind, ref, relationship_id, now, mode=EMPLOYED_MODE, language=language, script="native")


def build_employed_planner(
    declaration: PlannerDeclaration,
    *,
    text_gate: Any,
    observation: ObservationPort,
    spend: SpendPort,
    timeline: TimelinePort,
    facts: FactsPort,
    stop: StopPort,
    chase: ChasePort,
    contexts: ContextPort,
    model: ModelPort | None,
    store: Any | None = None,
    executor: Any | None = None,
    strip: StripPort | None = None,
    linter: Any | None = None,
    declared_tools: Collection[str] | None = None,
    skill_eligible: Any | None = None,
    step_checks: Sequence[Any] = (),
    salvage: Any | None = None,
) -> TurnPlanner:
    """The delivered planner with the employed policy. `declared_tools` defaults to the tools the professional's own declaration names."""
    tools = (
        frozenset(declared_tools)
        if declared_tools is not None
        else frozenset(tool for capability in declaration.capabilities.values() for tool in capability.tools)
    )
    policy = EmployedEngagementPolicy(
        text_gate, declared_tools=tools, skill_eligible=skill_eligible, step_checks=step_checks, salvage=salvage
    )
    return TurnPlanner(
        declaration,
        NO_TRIAL_TOOLS,
        policy=policy,
        observation=observation,
        spend=spend,
        timeline=timeline,
        facts=facts,
        stop=stop,
        chase=chase,
        contexts=contexts,
        store=store,
        executor=executor,
        model=model,
        strip=strip,
        linter=linter,
    )


class DigestingModel:
    """Wraps a ModelPort and keeps the digest of each raw proposal by step, for the turn record. The proposal itself is not kept."""

    def __init__(self, inner: ModelPort) -> None:
        self._inner = inner
        self.proposal_digests: dict[int, str | None] = {}

    def propose(self, context: Mapping[str, Any]) -> Mapping[str, Any] | None:
        raw = self._inner.propose(context)
        self.proposal_digests[int(context["stepIndex"])] = proposal_digest(raw)
        return raw

    def repair(self, context: Mapping[str, Any], reasons: Sequence[str]) -> Mapping[str, Any] | None:
        raw = self._inner.repair(context, reasons)
        self.proposal_digests[int(context["stepIndex"])] = proposal_digest(raw)
        return raw


async def run_employed_turn(
    planner: TurnPlanner,
    wake: Wake,
    port: EmployedModelPort | None,
    tenant_id: UUID,
    relationship_id: UUID,
    max_steps: int | None = None,
) -> RunResult:
    """One employed turn. The reservation is settled or released once, however the turn ends."""
    try:
        return await planner.run(wake, max_steps)
    finally:
        if port is not None:
            port.finish(tenant_id, relationship_id)


__all__ = [
    "NO_TRIAL_TOOLS",
    "DigestingModel",
    "build_employed_planner",
    "eligible_capabilities",
    "employed_wake",
    "reservation_of",
    "run_employed_turn",
]
