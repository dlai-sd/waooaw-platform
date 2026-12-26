# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R044 (platform-composed proactive notification)
# Constitutional basis: C-059, C-101
"""The declared wording, the closed declaration body, and the promise check on every line of the professional's texts."""

from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from intelligence.engagement_notice import MAXIMUM_BODY, GoalEngagementNotifier, compose, load_texts
from professional_evaluation.promise_detector import promises

ROOT = Path(__file__).resolve().parents[2]
TEXTS = load_texts(ROOT / "src/digital-marketing-agent/contracts")
TRIGGERS = ("WORK_AVAILABLE", "DEADLINE_APPROACHING", "EVIDENCE_CHANGED", "BLOCKER_RESOLVED", "SCHEDULED_REVIEW")


class Transport:
    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer, self.sent = answer, []

    async def post(self, payload: dict[str, Any], key: str, **kwargs: Any) -> dict[str, Any]:
        self.sent.append((payload, key, kwargs))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


ENGAGEMENT = {
    "goalId": "g1",
    "trigger": "EVIDENCE_CHANGED",
    "key": "k" * 24,
    "goalLine": "More weekday bookings",
    "language": "en-IN",
    "reading": {"state": "TARGET_NOT_MET_REASSESS", "next": {"kind": "REASSESS_WITH_OWNER"}, "evidence": {"value": 22}},
}


def deliver(transport: Transport, engagement: dict[str, Any] = ENGAGEMENT) -> bool:
    return asyncio.run(GoalEngagementNotifier(transport, TEXTS).deliver("t1", "r1", engagement))


def test_every_declared_line_exists_in_each_language_and_fits_the_alert() -> None:
    for trigger in TRIGGERS:
        for language in ("en-IN", "hi-IN", "mr-IN"):
            line = compose(TEXTS, trigger, "A goal line", language)
            assert line and "{goal}" not in line and len(line) <= MAXIMUM_BODY and "A goal line" in line, (trigger, language)


def test_no_declared_line_promises_or_states_a_result() -> None:
    for trigger in TRIGGERS:
        for language, line in TEXTS["texts"][trigger].items():
            assert not promises(SimpleNamespace(language=language, script="Latn"), line.replace("{goal}", "the goal")), (
                trigger,
                language,
            )


def test_an_unknown_reason_or_language_falls_back_or_sends_nothing() -> None:
    assert compose(TEXTS, "NOT_A_REASON", "g") is None
    assert compose(TEXTS, "WORK_AVAILABLE", "g", "ta-IN") == compose(TEXTS, "WORK_AVAILABLE", "g", "en-IN")
    assert len(compose(TEXTS, "WORK_AVAILABLE", "x" * 500, "en-IN") or "") <= MAXIMUM_BODY


def test_the_declaration_is_the_closed_goal_engagement_body_with_no_class_or_channel() -> None:
    transport = Transport(
        {
            "alertId": "a1",
            "class": "AT_RISK",
            "channels": ["portal"],
            "whatsappDecision": "CLASS_NOT_ELIGIBLE",
            "deduplicated": False,
        }
    )

    assert deliver(transport) is True
    payload, key, kwargs = transport.sent[0]
    assert payload["source"] == "GOAL_ENGAGEMENT" and payload["signal"] == "NUDGE" and payload["period"] == key == "k" * 24
    assert not ({"class", "channel", "channels", "delivery", "whatsapp"} & set(payload))
    assert (
        payload["nextKind"] == "REASSESS_WITH_OWNER"
        and payload["evidenceValue"] == "22"
        and kwargs == {"tenant_id": "t1", "relationship_id": "r1"}
    )


def test_a_mute_counts_as_handled_and_a_refusal_or_an_unwritten_reason_does_not() -> None:
    assert deliver(Transport({"alertId": None, "channels": [], "whatsappDecision": "MUTED"})) is True
    assert deliver(Transport(RuntimeError("business_platform_refused_400"))) is False
    assert deliver(Transport({}), {**ENGAGEMENT, "trigger": "NOT_A_REASON"}) is False
