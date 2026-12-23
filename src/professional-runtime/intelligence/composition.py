"""Composition: a workstream is a graph of PLAN_NODE proposals whose edges are the declaration's `requires`. No composition engine."""

# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13 (R037)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-19
# Constitutional basis: C-059 (Implementation Traceability)
#
# Edges: a node requires another when the node's capability `requires` names the other node's capability id. Any other `requires` word is a state
# the planner already checks against the context. Several capabilities may run in order within one run (the declaration's default or hard step
# count, never more); the turn record lists every contributing skill version. A replan is an ordinary PLAN proposal that must carry a reason and
# what is expected; it expires unanswered, changes nothing, and is not made again once declined (the `ask_declined:` pattern, `replan_declined:`).

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from planner_declaration import PlannerDeclaration

REPLAN_DECLINED_PREFIX = "replan_declined:"
REPLAN_TTL = timedelta(hours=72)
WORKSTREAM_CYCLE = "WORKSTREAM_CYCLE"
WORKSTREAM_NODE_UNDECLARED = "WORKSTREAM_NODE_UNDECLARED"
REPLAN_DECLINED = "REPLAN_DECLINED"
REPLAN_REASON_REQUIRED = "REPLAN_REASON_REQUIRED"
REPLAN_EXPECTED_REQUIRED = "REPLAN_EXPECTED_REQUIRED"


class WorkstreamInvalid(ValueError):  # noqa: N818 - a domain condition: the plan graph cannot be run
    """The proposals do not form a runnable workstream."""


@dataclass(frozen=True)
class Workstream:
    ref: str
    order: tuple[str, ...]
    edges: tuple[tuple[str, str], ...]


def step_limit(declaration: PlannerDeclaration, requested: int | None = None) -> int:
    """Steps allowed in one run: the declaration's default, or the requested number up to its hard limit."""
    return declaration.default_steps if requested is None else max(1, min(requested, declaration.hard_steps))


def build_workstream(declaration: PlannerDeclaration, ref: str, nodes: Sequence[Mapping[str, Any]]) -> Workstream:
    """The graph of PLAN_NODE proposals of one workstream, ordered so that a capability follows the ones it requires."""
    ids: list[str] = []
    for node in nodes:
        capability_id = node.get("capabilityId")
        if not isinstance(capability_id, str) or capability_id not in declaration.capabilities:
            raise WorkstreamInvalid(WORKSTREAM_NODE_UNDECLARED)
        if capability_id not in ids:
            ids.append(capability_id)
    edges = tuple(
        (required, capability_id)
        for capability_id in ids
        for required in declaration.capabilities[capability_id].requires
        if required in ids
    )
    order: list[str] = []
    waiting = list(ids)
    while waiting:
        ready = [item for item in waiting if all(source in order for source, target in edges if target == item)]
        if not ready:
            raise WorkstreamInvalid(WORKSTREAM_CYCLE)
        order.append(ready[0])
        waiting.remove(ready[0])
    return Workstream(ref, tuple(order), edges)


def fits_in_run(declaration: PlannerDeclaration, workstream: Workstream, requested: int | None = None) -> bool:
    """Whether the workstream's capabilities can all run in order in one run."""
    return len(workstream.order) <= step_limit(declaration, requested)


def contributing_skill_versions(declaration: PlannerDeclaration, capability_ids: Sequence[str]) -> list[str]:
    """`<skill id>@<version>` of every capability that took part, once each, in order of first use."""
    found: list[str] = []
    for capability_id in capability_ids:
        capability = declaration.capabilities.get(capability_id)
        if capability is not None:
            label = f"{capability.skill_id}@{capability.skill_version}"
            if label not in found:
                found.append(label)
    return found


def cumulative_skill_versions(declaration: PlannerDeclaration, records: Sequence[Mapping[str, Any]]) -> list[list[str]]:
    """For each planner record of a run, the skill versions of every capability up to and including that step."""
    used: list[str] = []
    out: list[list[str]] = []
    for record in records:
        capability = record.get("capability")
        if isinstance(capability, Mapping) and isinstance(capability.get("capabilityId"), str):
            used.append(str(capability["capabilityId"]))
        out.append(contributing_skill_versions(declaration, used))
    return out


def replan_key(step: Any) -> str:
    """What a declined replan is remembered under: its workstream, or its capability when it names none."""
    return str(getattr(step, "workstream_ref", None) or getattr(step, "capability_id", None) or "plan")


def replan_check(
    facts: Any, relationship_id: str, known: Callable[[], Collection[str]] | None = None
) -> Callable[[Any], list[str]]:
    """A step check for the employed policy. A PLAN that names an existing workstream (any, when `known` is not given) is a replan: it must carry
    its reason and what is expected. A declined one is not made again."""

    def check(step: Any) -> list[str]:
        ref = getattr(step, "workstream_ref", None)
        if getattr(step, "action", None) != "PLAN" or ref is None:
            return []
        reasons: list[str] = []
        if known is None or ref in known():
            if not (getattr(step, "reason", None) or "").strip():
                reasons.append(REPLAN_REASON_REQUIRED)
            if not (getattr(step, "expected", None) or "").strip():
                reasons.append(REPLAN_EXPECTED_REQUIRED)
        if facts.get(relationship_id, REPLAN_DECLINED_PREFIX + replan_key(step)):
            reasons.append(REPLAN_DECLINED)
        return reasons

    return check


def replan_proposal(proposal: Mapping[str, Any], step: Any, now: datetime, ttl: timedelta = REPLAN_TTL) -> dict[str, Any]:
    """The PLAN_NODE proposal with the replan's reason, expected result and the moment it lapses."""
    return {
        **proposal,
        "replan": True,
        "expected": getattr(step, "expected", None),
        "expiresAt": (now + ttl).isoformat(),
    }


def replan_open(proposal: Mapping[str, Any], now: datetime) -> bool:
    """An unanswered replan lapses: past its time it changes nothing."""
    expires = proposal.get("expiresAt")
    return isinstance(expires, str) and now < datetime.fromisoformat(expires)


__all__ = [
    "REPLAN_DECLINED",
    "REPLAN_DECLINED_PREFIX",
    "REPLAN_EXPECTED_REQUIRED",
    "REPLAN_REASON_REQUIRED",
    "WORKSTREAM_CYCLE",
    "WORKSTREAM_NODE_UNDECLARED",
    "Workstream",
    "WorkstreamInvalid",
    "build_workstream",
    "contributing_skill_versions",
    "cumulative_skill_versions",
    "fits_in_run",
    "replan_check",
    "replan_key",
    "replan_open",
    "replan_proposal",
    "step_limit",
]
