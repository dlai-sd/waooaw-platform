# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R042, R043 (the runtime reads the goal links and scoped records Business Platform serves)
# Constitutional basis: C-059, C-101
"""At the runtime boundary: a served context snapshot in the wire shape Business Platform produces, through the runtime's own reader, to the goal reading the
reasoner is given. The snapshot is hand-written to the BP wire contract; BP's own tests prove BP produces it."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from intelligence.employed_runtime import EmployedLoopRuntime
from intelligence.reasoning_contract import TurnInputs
from intelligence.skill_readiness import RUNNABLE_NOW, skill_catalogue_from
from trial_planner_runtime import load_agent_data

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
CATALOGUE = skill_catalogue_from(CONTRACTS)
NOW = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)
STAMP = "2026-12-26T09:59:00Z"
RELATIONSHIP = "rel-1"
OWN = "CONTENT_STRATEGY_AND_CALENDAR"
PREREQUISITES = ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE", "ACCOUNT_SETUP_AND_HEALTH"]


def goal_entry(goal_id: str = "goal-1", **value: Any) -> dict[str, Any]:
    return {
        "id": goal_id,
        "relationshipId": RELATIONSHIP,
        "title": "More weekday bookings",
        "state": "CONFIRMED",
        "goalRef": goal_id,
        "skill": OWN,
        "value": {
            "text": "More weekday bookings",
            "skill": OWN,
            "baseline": "20 bookings a week",
            "target": "30 bookings a week",
            "measure": "weekly_bookings",
            "unit": "bookings",
            "cadence": "WEEKLY",
            "revision": "1",
            "confirmedAt": "2026-12-01T00:00:00Z",
            **value,
        },
    }


def snapshot(**extra: Any) -> dict[str, Any]:
    readiness = [{"skillId": skill, "state": "VERIFIED_OUTCOME"} for skill in PREREQUISITES]
    base = {
        "generatedAt": STAMP,
        "maxAgeSeconds": 600,
        "kinds": {"facts": [], "goals": [goal_entry()], "approved_offers": [], "workstreams": []},
        "readiness": {"generatedAt": STAMP, "skills": readiness, "verifiedSkills": []},
    }
    base.update(extra)
    return base


def runtime(goal_focus: bool = True) -> EmployedLoopRuntime:
    declaration, _ = load_agent_data(CONTRACTS)
    declaration = replace(declaration, raw={**declaration.raw, "intelligence": {"goalFocus": "on" if goal_focus else "off"}})
    return EmployedLoopRuntime(
        declaration=declaration,
        scope=SimpleScope(),
        client=None,
        facts=None,
        timeline=None,
        store=None,
        chase=None,
        observation=None,
        contexts=None,
        mint=lambda relationship_id, body: {},
        generation=None,
        policy_port=None,
        estimator=lambda text: 1,
        enabled=lambda: True,
        environment="test",
        skill_catalogue=CATALOGUE,
    )


class SimpleScope:
    def tool_context(self, relationship_id: str, environment: str) -> Any:
        from tool_handlers import ToolContext

        return ToolContext(
            environment,
            "tenant-1",
            relationship_id,
            "agent-1",
            "SKILL",
            "1.0.0",
            "OP",
            "inv-1",
            0,
            "ce-1",
            "ev-1",
            "corr-1",
            "LIVE",
        )


def reading(served: dict[str, Any], outcomes: tuple[dict[str, Any], ...] = ()) -> dict[str, Any]:
    handler = runtime()
    inputs = handler._remembered(RELATIONSHIP, NOW, "hello", served)
    inputs = replace(
        inputs,
        skills=[{"skillId": skill, "execution": RUNNABLE_NOW} for skill in CATALOGUE],
        outcomes=(*inputs.outcomes, *outcomes),
    )
    verified = {row["skillId"] for row in served["readiness"]["skills"] if row["state"] == "VERIFIED_OUTCOME"}
    focus = handler._with_goal_focus(inputs, served, verified, NOW).goal_focus
    return next(item for item in focus if item["goalId"] == "goal-1")


def test_the_goal_definition_the_platform_serves_reaches_the_reading() -> None:
    result = reading(snapshot())

    assert result["measurement"] == "NUMERIC" and result["state"] == "IN_PROGRESS"
    assert result["next"] == {"kind": "PROPOSE_SKILL", "skill": OWN}


def test_a_skill_verified_for_this_goal_shows_the_work_done_and_one_for_another_goal_does_not() -> None:
    mine = snapshot()
    mine["readiness"]["verifiedSkills"] = [{"skill": OWN, "goalRef": "goal-1", "verifiedAt": STAMP}]
    other = snapshot()
    other["readiness"]["verifiedSkills"] = [{"skill": OWN, "goalRef": "goal-9", "verifiedAt": STAMP}]

    assert reading(mine)["state"] == "WORK_DONE_AWAITING_EVIDENCE"
    assert reading(other)["state"] == "IN_PROGRESS" and reading(other)["next"]["kind"] == "PROPOSE_SKILL"


def test_a_deliverable_awaiting_the_owner_is_waited_for_only_for_its_own_goal() -> None:
    waiting = snapshot(pendingApprovals=[{"artifactId": "a1", "goalRef": "goal-1", "skill": OWN, "kind": "CONTENT"}])
    elsewhere = snapshot(pendingApprovals=[{"artifactId": "a2", "goalRef": "goal-9", "skill": OWN, "kind": "CONTENT"}])

    assert reading(waiting)["next"] == {"kind": "WAIT_FOR_APPROVAL", "skill": OWN}
    assert reading(elsewhere)["next"]["kind"] == "PROPOSE_SKILL"


def test_a_ledger_outcome_bound_to_the_goal_decides_and_a_stale_snapshot_says_nothing() -> None:
    mine = snapshot()
    mine["readiness"]["verifiedSkills"] = [{"skill": OWN, "goalRef": "goal-1", "verifiedAt": STAMP}]
    row = {
        "goalRef": "goal-1",
        "goalRevision": "1",
        "skill": OWN,
        "metric": "weekly_bookings",
        "unit": "bookings",
        "value": 31,
        "computedAt": "2026-12-25T00:00:00Z",
    }
    stale = snapshot()
    stale["generatedAt"] = "2026-12-20T00:00:00Z"
    stale["readiness"]["generatedAt"] = "2026-12-20T00:00:00Z"
    stale["readiness"]["verifiedSkills"] = [{"skill": OWN, "goalRef": "goal-1"}]

    assert reading(mine, (row,))["state"] == "TARGET_MET"
    # a stale snapshot is not trusted, so no scoped verification and no goals are read
    handler = runtime()
    assert handler._remembered(RELATIONSHIP, NOW, "hello", stale).goals == ()


def test_the_reading_is_absent_unless_the_declaration_switches_it_on() -> None:
    handler = runtime(goal_focus=False)
    inputs = handler._remembered(RELATIONSHIP, NOW, "hello", snapshot())

    assert handler._with_goal_focus(inputs, snapshot(), set(), NOW) == inputs and isinstance(inputs, TurnInputs)
