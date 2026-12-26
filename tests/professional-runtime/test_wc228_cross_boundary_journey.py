# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R041 to R048 (the cross-boundary journey on the wire shapes Business Platform produces)
# Constitutional basis: C-059, C-101
"""CROSS-BOUNDARY EVIDENCE (fixture-based). The JSON under tests/fixtures/wc228-wire was written by the real Business Platform services in
`Wc228GoalJourneyBpTests` (real PostgreSQL, real controllers and services, every switch on). Here the Professional Runtime's own code consumes exactly those
bytes: the proactive wake, the notifier's declaration, the conversation turn's goal reading and the knowledge-already-held check.

What this proves: the two sides agree on the wire shapes, and the runtime decides correctly on what the platform really serves. What it does not prove: that the
two run together over a network (the fixtures carry no transport, signatures or timing), nor that a live model behaves well (the model is not in this file).
The real-service evidence is the Business Platform test class; the live-model evidence is a separate obligation."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import test_wc228_proactive_wake as wake_support
import test_wc228_runtime_goal_boundary as boundary
from intelligence.engagement_notice import GoalEngagementNotifier, load_texts
from intelligence.turn_knowledge import holds_industry_knowledge
from scheduler.proactive import ENGAGED, SUPPRESSED, ProactiveWakeRequest

ROOT = Path(__file__).resolve().parents[2]
WIRE = ROOT / "tests/fixtures/wc228-wire"
TEXTS = load_texts(ROOT / "src/digital-marketing-agent/contracts")
EIGHT_AM = datetime(2026, 12, 10, 8, 0, tzinfo=UTC)
ALLOWED = {
    "schemaVersion",
    "tenantId",
    "relationshipId",
    "source",
    "signal",
    "severity",
    "period",
    "goalRef",
    "state",
    "nextKind",
    "nextSkill",
    "evidenceValue",
    "body",
    "destinationSurface",
}


def wire(name: str) -> dict[str, Any]:
    text = json.dumps(json.loads((WIRE / f"{name}.json").read_text("utf-8")))
    return json.loads(text.replace("<goalId>", "goal-1").replace("<artifactId>", "artifact-1"))


def _goal_id(snapshot: dict[str, Any]) -> str:
    """The goal's id as BP issued it (the fixtures carry real ids, which change when the BP test is run again)."""
    return str(snapshot["kinds"]["goals"][0]["id"])


class BpAlerts:
    """What the real BP declaration route enforces on the body (its closed key set), so a body BP would refuse fails here too."""

    def __init__(self) -> None:
        self.bodies: list[dict[str, Any]] = []

    async def post(self, payload: dict[str, Any], key: str, **kwargs: Any) -> dict[str, Any]:
        assert set(payload) <= ALLOWED and 8 <= len(payload["period"]) <= 64 and 3 <= len(payload["body"]) <= 240
        self.bodies.append(payload)
        return {
            "alertId": "a1",
            "class": "AT_RISK",
            "channels": ["portal"],
            "whatsappDecision": "CLASS_NOT_ELIGIBLE",
            "deduplicated": False,
        }


def wake(name: str, when: datetime, alerts: BpAlerts) -> Any:
    """One wake at `when`. BP serves a fresh snapshot at every read, so the fixture's own timestamps are moved to the wake time (the content is untouched)."""
    served = wire(name)
    stamp = when.isoformat()
    served["snapshot"]["generatedAt"] = stamp
    served["snapshot"]["readiness"]["generatedAt"] = stamp
    activities = wake_support.activities(wake_support.Context(served), wake_support.Notifier())
    activities._notifier = GoalEngagementNotifier(alerts, TEXTS)
    activities._clock = lambda: when
    return asyncio.run(activities.wake(ProactiveWakeRequest(wake_support.TENANT, wake_support.RELATIONSHIP)))


def test_the_wake_engages_on_what_bp_serves_and_the_declaration_is_a_body_bp_accepts() -> None:
    alerts = BpAlerts()

    outcome = wake("engagement-context-2-preferences", EIGHT_AM, alerts)

    assert outcome.state == ENGAGED and outcome.reason == "WORK_AVAILABLE"
    (body,) = alerts.bodies
    assert (
        body["source"] == "GOAL_ENGAGEMENT"
        and body["signal"] == "NUDGE"
        and body["goalRef"] == _goal_id(wire("engagement-context-2-preferences")["snapshot"])
        and body["nextKind"] == "PROPOSE_SKILL"
    )
    assert body["period"] == outcome.key


def test_bp_records_what_it_sent_and_the_runtime_then_respects_it() -> None:
    alerts = BpAlerts()

    too_soon = wake("engagement-context-5-record", EIGHT_AM, alerts)
    waiting = wake("engagement-context-5-record", datetime(2026, 12, 14, 8, 0, tzinfo=UTC), alerts)

    assert too_soon.state == SUPPRESSED and too_soon.reason == "TOO_SOON"
    assert waiting.state == SUPPRESSED and waiting.reason == "PENDING_APPROVAL"
    assert alerts.bodies == []


def test_a_retracted_preference_stops_the_agent_even_with_news_on_the_record() -> None:
    alerts = BpAlerts()

    outcome = wake("engagement-context-6-preferences-retracted", datetime(2026, 12, 20, 8, 0, tzinfo=UTC), alerts)

    assert outcome.state == SUPPRESSED and outcome.reason == "NOT_ENABLED" and alerts.bodies == []


def _reading(name: str, minutes_after: int) -> dict[str, Any]:
    served = wire(name)
    generated = datetime.fromisoformat(served["generatedAt"])
    now = generated.replace(minute=generated.minute + minutes_after)
    handler = boundary.runtime()
    inputs = handler._remembered("rel-1", now, "hello", served)
    from dataclasses import replace

    from intelligence.skill_readiness import RUNNABLE_NOW

    inputs = replace(inputs, skills=[{"skillId": skill, "execution": RUNNABLE_NOW} for skill in boundary.CATALOGUE])
    verified = {row["skillId"] for row in served["readiness"]["skills"] if row["state"] == "VERIFIED_OUTCOME"}
    reading = handler._with_goal_focus(inputs, served, verified, now).goal_focus
    return next(item for item in reading if item["goalId"] == _goal_id(served))


def test_a_conversation_turn_reads_the_goal_exactly_as_bp_serves_it() -> None:
    confirmed = _reading("snapshot-1-goal-confirmed", 1)
    approval = _reading("snapshot-4-pending-approval-and-verified-skill", 1)

    assert confirmed["measurement"] == "NUMERIC" and confirmed["next"]["kind"] == "PROPOSE_SKILL"
    assert (
        approval["next"]["kind"] in ("WAIT_FOR_APPROVAL", "REVIEW_WITH_OWNER")
        or approval["state"] == "WORK_DONE_AWAITING_EVIDENCE"
    )


def test_acquired_knowledge_comes_back_as_an_observed_fact_and_is_not_acquired_again() -> None:
    served = wire("snapshot-3-knowledge-fact")
    handler = boundary.runtime()
    now = datetime.fromisoformat(served["generatedAt"]).replace(minute=31)

    inputs = handler._remembered("rel-1", now, "hello", served)

    knowledge = [fact for fact in inputs.facts if str(fact.get("key", "")).startswith("industry.")]
    assert knowledge and holds_industry_knowledge(inputs.facts)
