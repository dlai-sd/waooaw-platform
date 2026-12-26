# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R041 to R048 (the integrated local goal-driven journey)
# Constitutional basis: C-059, C-101
"""One employed professional, one customer, six weeks: the whole cycle on scripted Business Platform records, with no customer message after the goal is confirmed.

This is DETERMINISTIC MECHANISM validation. The reasoner and the claim extractor are scripted, so it shows the plumbing and the rules (what is read, what is
suppressed, what is stored, what is linked to which goal) and not that a live model chooses well; live behaviour and independent held-out evaluation are
separate obligations. Business Platform is simulated by `World`: the professional reads its records and changes only what the governed routes allow."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from intelligence import domain_knowledge as dk
from intelligence.goal_progress import (
    NEEDS_DEFINITION,
    TARGET_MET,
    TARGET_NOT_MET_REASSESS,
    WORK_DONE_AWAITING_EVIDENCE,
)
from intelligence.professional_cycle import CycleResult, run_cycle
from intelligence.proposal_executor import REGISTERED, ProposalExecutor
from intelligence.skill_readiness import RUNNABLE_NOW, skill_catalogue_from

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
CATALOGUE = skill_catalogue_from(CONTRACTS)
POLICY = dk.Policy.from_document(json.loads((CONTRACTS / "knowledge-policy.v1.json").read_text("utf-8")))
AVAILABLE = {skill: RUNNABLE_NOW for skill in CATALOGUE}
OWN_SKILL = "CONTENT_STRATEGY_AND_CALENDAR"
PREREQUISITES = ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE", "ACCOUNT_SETUP_AND_HEALTH"]
SOURCE = "https://nrai.org/glossary"
PAGE = "An aligner is a removable appliance used to straighten teeth."
DAY0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


class World:
    """What Business Platform holds for one relationship. Nothing here is the professional's own state."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.goals: list[dict[str, Any]] = []
        self.verified: list[Any] = list(PREREQUISITES)
        self.outcomes: list[dict[str, Any]] = []
        self.pending: list[dict[str, Any]] = []
        self.record: list[dict[str, Any]] = []
        self.knowledge: dict[str, Mapping[str, object]] = {}
        self.preferences: dict[str, Any] = {"enabled": True}
        self.messages: list[dict[str, Any]] = []

    def store(self, fact: Mapping[str, object], idempotency_key: str) -> bool:
        self.knowledge.setdefault(idempotency_key, fact)
        return True


class Reader:
    def read(self, url: str) -> Mapping[str, Any]:
        return {"text": PAGE, "properties": []}


class Model:
    def extract(self, gap: str, url: str, text: str) -> Sequence[Mapping[str, Any]]:
        return [
            {
                "text": "An aligner is removable.",
                "quote": "a removable appliance",
                "kind": "TERMINOLOGY",
                "scope": {},
                "sourceDate": "2026-01-01",
                "supported": True,
            }
        ]

    def contradicts(self, claim: Mapping[str, Any], pages: Sequence[tuple[str, str]]) -> Sequence[str]:
        return []


def reasoner(goal_id: str) -> Any:
    answer = json.dumps(
        {
            "gaps": [
                {
                    "goalId": goal_id,
                    "about": "what customers call the product",
                    "why": "wording drives the plan",
                    "sources": [SOURCE],
                }
            ]
        }
    )
    return lambda _request: answer


def wake(world: World, when: datetime, *, gaps: bool = True) -> CycleResult:
    """One scheduler wake: run the cycle over the world's records; a decision to engage becomes one recorded in-app engagement (BP records it)."""
    goal_ids = [goal["id"] for goal in world.goals]
    result = run_cycle(
        goals=world.goals,
        catalogue=CATALOGUE,
        availability=AVAILABLE,
        verified=world.verified,
        outcomes=world.outcomes,
        pending=world.pending,
        now=when,
        preferences=world.preferences,
        record=world.record,
        business={"trade": "dental"},
        known_knowledge=[str(key) for key in world.knowledge],
        knowledge=(POLICY, Reader(), Model(), world) if gaps and goal_ids else None,
        complete_json=reasoner(goal_ids[0]) if gaps and goal_ids else None,
        relationship_ref=world.name,
    )
    if result.should_engage:
        reading = next(item for item in result.readings if item["goalId"] == result.engagement["goalId"])
        world.record.append(
            {
                "goalId": reading["goalId"],
                "key": result.engagement["key"],
                "at": when.isoformat(),
                "state": reading["state"],
                "nextKind": (reading.get("next") or {}).get("kind"),
                "nextSkill": (reading.get("next") or {}).get("skill"),
                "evidenceValue": (reading.get("evidence") or {}).get("value"),
            }
        )
        world.messages.append({"channel": "IN_APP", "goalId": reading["goalId"], "trigger": result.engagement["trigger"]})
    return result


def reading_of(result: CycleResult, goal_id: str) -> dict[str, Any]:
    return next(item for item in result.readings if item["goalId"] == goal_id)


def confirmed_goal(**extra: Any) -> dict[str, Any]:
    return {
        "id": "goal-bookings",
        "line": "More weekday bookings",
        "status": "CONFIRMED",
        "skill": OWN_SKILL,
        "baseline": "20 bookings a week",
        "target": "30 bookings a week",
        "measure": "weekly_bookings",
        "unit": "bookings",
        "cadence": "WEEKLY",
        "revision": "1",
        "confirmedAt": DAY0.isoformat(),
        **extra,
    }


class Applier:
    def __init__(self, world: World) -> None:
        self.world = world

    async def apply(self, tenant_id: Any, relationship_id: Any, invocation_id: str, proposals: Sequence[Any]) -> list[Any]:
        self.world.pending.append(
            {"goalRef": "goal-bookings", "skill": OWN_SKILL, "artifactId": f"art-{len(self.world.pending) + 1}"}
        )
        return [SimpleNamespace(artifact_id=self.world.pending[-1]["artifactId"])]


class Call:
    def run(self, capability: Any, payload: dict[str, Any], reference: str) -> dict[str, Any]:
        return {
            "proposals": [{"kind": "CONTENT", "summary": "December content calendar", "content": {"text": "synthetic calendar"}}]
        }


def propose_calendar(world: World) -> Any:
    """The governed deliverable path: the existing proposal executor registers the calendar for the owner's decision; nothing is published."""
    capability = SimpleNamespace(actions=("PROPOSE",), capability_id="CONTENT_CALENDAR")
    declaration = SimpleNamespace(capabilities={"CONTENT_CALENDAR": capability})
    executor = ProposalExecutor(declaration, Call(), Applier(world), "00000000-0000-0000-0000-000000000001")  # type: ignore[arg-type]
    step = SimpleNamespace(action="PROPOSE", capability_id="CONTENT_CALENDAR", purpose="the month's plan", target=None)
    run = SimpleNamespace(ref="wake-1", relationship_id="00000000-0000-0000-0000-000000000002")
    return asyncio.run(executor.execute(step, run, None, ()))


def outcome(value: float, when: datetime) -> dict[str, Any]:
    return {
        "goalRef": "goal-bookings",
        "skill": OWN_SKILL,
        "metric": "weekly_bookings",
        "unit": "bookings",
        "value": value,
        "computedAt": when.isoformat(),
    }


def test_the_whole_cycle_from_a_confirmed_goal_to_a_reviewed_result_with_no_customer_message() -> None:
    world = World("clinic-a")

    # trial: the agent proposes a goal with no target; the customer has not yet agreed what success is, so the agent is told to ask, not to act
    world.goals = [
        {
            "id": "goal-bookings",
            "line": "More weekday bookings",
            "status": "PROPOSED_BY_AGENT",
            "skill": OWN_SKILL,
            "confirmedAt": DAY0.isoformat(),
        }
    ]
    draft = wake(world, DAY0, gaps=False)
    assert (
        reading_of(draft, "goal-bookings")["state"] == NEEDS_DEFINITION
        and reading_of(draft, "goal-bookings")["next"]["kind"] == "ASK"
    )

    # hire: the customer confirms the measurable goal; it is the same goal id (trial-to-employment continuity), now with target, measure and cadence
    world.goals = [confirmed_goal()]

    # wake 1, nobody has written: the reasoner names a gap, the page is read and the claim stored through the sink, then the agent engages on the work available
    first = wake(world, DAY0 + timedelta(days=1))
    assert first.should_engage and first.engagement["trigger"] == "WORK_AVAILABLE"
    assert (
        first.engagement["authority"] == "IN_APP_MESSAGE"
        and first.engagement["mayExecute"] is False
        and first.engagement["maySpend"] is False
    )
    assert len(world.knowledge) == 1 and next(iter(world.knowledge)).startswith("industry.terminology.")
    assert not any(b["kind"] == "KNOWLEDGE_GAP" for b in reading_of(first, "goal-bookings").get("blockers", []))
    assert reading_of(first, "goal-bookings")["options"][0]["kind"] == "PROPOSE_SKILL"

    # a second wake hours later is too soon; a third that sees nothing new has no reason to speak; nothing is sent twice
    assert wake(world, DAY0 + timedelta(days=1, hours=2)).engagement["suppressed"] == "TOO_SOON"
    assert wake(world, DAY0 + timedelta(days=3), gaps=False).engagement["suppressed"] == "NO_MEANINGFUL_REASON"

    # the deliverable: the calendar is registered for the owner's decision through the existing executor; the agent then does not chase an open approval
    registered = propose_calendar(world)
    assert [tool["outcome"] for tool in registered.tools_called] == [REGISTERED]
    assert wake(world, DAY0 + timedelta(days=5), gaps=False).engagement["suppressed"] == "PENDING_APPROVAL"

    # the owner approves: the work is done for THIS goal, and a finished deliverable is not a result
    world.pending.clear()
    world.verified.append({"skill": OWN_SKILL, "goalRef": "goal-bookings"})
    done = wake(world, DAY0 + timedelta(days=6), gaps=False)
    assert reading_of(done, "goal-bookings")["state"] == WORK_DONE_AWAITING_EVIDENCE and not done.should_engage

    # the first measured result falls short: reassess with the owner, never repeat the work; this is news, so the agent engages
    world.outcomes.append(outcome(22, DAY0 + timedelta(days=11)))
    short = wake(world, DAY0 + timedelta(days=12), gaps=False)
    assert (
        reading_of(short, "goal-bookings")["state"] == TARGET_NOT_MET_REASSESS
        and short.engagement["trigger"] == "EVIDENCE_CHANGED"
    )
    assert reading_of(short, "goal-bookings")["next"]["kind"] == "REASSESS_WITH_OWNER"

    # circumstances change: the owner adds a new, higher-priority goal; the older goal is not starved or lost, and the new one is read first
    world.goals.append(
        confirmed_goal(
            id="goal-reviews",
            line="More reviews",
            skill="REPUTATION",
            priority="HIGH",
            measure="reviews",
            unit="reviews",
            target="40",
            baseline="10",
            deadline=(DAY0 + timedelta(days=20)).isoformat(),
        )
    )
    changed = wake(world, DAY0 + timedelta(days=14), gaps=False)
    assert {item["goalId"] for item in changed.readings} == {"goal-bookings", "goal-reviews"}

    # a later measurement reaches the target on evidence bound to the goal: review it with the owner, as observed
    world.outcomes.append(outcome(31, DAY0 + timedelta(days=24)))
    met = wake(world, DAY0 + timedelta(days=25), gaps=False)
    assert (
        reading_of(met, "goal-bookings")["state"] == TARGET_MET
        and reading_of(met, "goal-bookings")["next"]["kind"] == "REVIEW_WITH_OWNER"
    )

    assert all(message["channel"] == "IN_APP" for message in world.messages) and len(world.messages) >= 3


def test_customer_controls_stop_the_agent_even_when_there_is_news() -> None:
    world = World("clinic-b")
    world.goals = [confirmed_goal()]
    for prefs, why in (
        ({"enabled": True, "paused": True}, "PAUSED"),
        ({"enabled": True, "cancelled": True}, "CANCELLED"),
        ({}, "NOT_ENABLED"),
    ):
        world.preferences = prefs
        assert wake(world, DAY0 + timedelta(days=2), gaps=False).engagement["suppressed"] == why
    assert world.messages == []


def test_two_relationships_never_see_each_others_goals_knowledge_or_messages() -> None:
    first, second = World("clinic-a"), World("clinic-c")
    first.goals = [confirmed_goal()]
    second.goals = [
        confirmed_goal(
            id="goal-other",
            line="Fewer no-shows",
            skill="CUSTOMER_PROFILING",
            measure="no_shows",
            unit="no-shows",
            target="2",
            baseline="9",
        )
    ]

    wake(first, DAY0 + timedelta(days=1))
    wake(second, DAY0 + timedelta(days=1))

    assert {message["goalId"] for message in first.messages} == {"goal-bookings"}
    assert {message["goalId"] for message in second.messages} <= {"goal-other"}
    assert (
        first.knowledge is not second.knowledge
        and first.record
        and all(item["goalId"] == "goal-bookings" for item in first.record)
    )
