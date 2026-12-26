# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R041, R043 to R047 (the professional cycle; Amendment 2)
# Constitutional basis: C-059, C-101
"""One pass of the professional cycle for one relationship, run when the scheduler wakes it (and reusable by any caller that holds the same records).

understand -> establish objectives -> assess progress -> find what blocks it -> acquire the knowledge that blocks it -> decide whether to engage and about what.

Everything it reads was served by Business Platform (goals, verified skills, outcomes, pending approvals, earlier engagements, preferences); everything it
learns is sent back through the Business Platform's own routes (the knowledge sink); it holds nothing and decides nothing that is BP's. Its output is a
proposal to start an in-app turn about one goal, with the reading and the options for the reasoner to weigh. The turn itself then runs the governed
employed loop (guard, skill-plan check, eligibility, approvals): this module grants no authority to execute work, to spend or to publish.

It names no profession and no skill; the professional supplies the catalogue, the knowledge policy and the declaration."""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from intelligence.engagement_cadence import decide_engagement
from intelligence.goal_progress import NOT_STARTED, IN_PROGRESS, RECOMMEND_ONLY, goal_focus
from intelligence.knowledge_acquisition import (
    Acquisition,
    ClaimModel,
    KnowledgeSink,
    PageReader,
    acquire,
    ask_for_gaps,
    objective_gaps,
)
from intelligence.skill_readiness import SkillInfo

GAP_STATES = (NOT_STARTED, IN_PROGRESS, RECOMMEND_ONLY)


@dataclass
class CycleResult:
    readings: list[dict[str, Any]]
    gaps: list[dict[str, Any]] = field(default_factory=list)
    acquired: list[Acquisition] = field(default_factory=list)
    engagement: dict[str, Any] = field(default_factory=dict)

    @property
    def should_engage(self) -> bool:
        return bool(self.engagement.get("engage"))


def run_cycle(
    *,
    goals: Sequence[Mapping[str, Any]],
    catalogue: Mapping[str, SkillInfo],
    availability: Mapping[str, str],
    verified: Collection[Any],
    outcomes: Sequence[Mapping[str, Any]],
    pending: Sequence[Mapping[str, Any]],
    now: datetime,
    preferences: Mapping[str, Any] | None,
    record: Sequence[Mapping[str, Any]],
    business: Mapping[str, str],
    known_knowledge: Sequence[str] = (),
    knowledge: tuple[Any, PageReader, ClaimModel, KnowledgeSink | None] | None = None,
    complete_json: Callable[[str], str | None] | None = None,
    today: date | None = None,
    relationship_ref: str | None = None,
    attended: Mapping[str, datetime] | None = None,
) -> CycleResult:
    """`knowledge` is (policy, page reader, claim model, sink) when acquisition is wired, else None and no gap is acquired. `complete_json` is the
    reasoner's one-shot call for naming what it does not know; absent, only the gaps the readings already carry are used."""
    gaps_by_goal: dict[str, list[str]] = {}
    readings = goal_focus(goals, catalogue, availability, verified, outcomes, gaps_by_goal, pending, now, attended)
    result = CycleResult(readings)
    sources: dict[tuple[str, str], list[str]] = {}
    if knowledge is not None and complete_json is not None:
        policy = knowledge[0]
        open_goals = [
            goal
            for goal in goals
            if any(item["goalId"] == str(goal.get("id")) and item.get("state") in GAP_STATES for item in readings)
        ]
        if open_goals:
            for gap in ask_for_gaps(
                complete_json, business=business, goals=open_goals, known=known_knowledge, declared=policy.dimensions
            ):
                gaps_by_goal.setdefault(gap["goalId"], []).append(gap["about"])
                sources[(gap["goalId"], gap["about"])] = gap.get("sources", [])
                result.gaps.append(gap)
    if gaps_by_goal:
        readings = goal_focus(goals, catalogue, availability, verified, outcomes, gaps_by_goal, pending, now, attended)
    if knowledge is not None:
        policy, reader, model, sink = knowledge
        for entry in objective_gaps(readings):
            urls = sources.get((entry["goalId"], entry["about"]), [])
            if not urls:
                continue
            got = acquire(
                entry["about"],
                urls,
                policy=policy,
                reader=reader,
                model=model,
                sink=sink,
                today=today or now.date(),
                business=business,
                relationship_ref=relationship_ref,
            )
            result.acquired.append(got)
            if got.stored:
                gaps_by_goal[entry["goalId"]] = [
                    about for about in gaps_by_goal.get(entry["goalId"], []) if about != entry["about"]
                ]
        readings = goal_focus(goals, catalogue, availability, verified, outcomes, gaps_by_goal, pending, now, attended)
    result.readings = readings
    result.engagement = decide_engagement(readings, goals, now=now, preferences=preferences, record=record, pending=pending)
    return result


__all__ = ["CycleResult", "run_cycle"]
