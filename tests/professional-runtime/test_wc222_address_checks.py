# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R008
# Constitutional basis: C-001, C-059, C-101
"""The runtime forwards what it read about the owner's addresses to the agent, in the agent's three words, and never invents a candidate."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import pytest

from trial_induction_planner import InductionPlannerHook
from trial_planner import TurnPlanner

RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000a1"
SITE = "https://asha-cakes.example"


class _Facts:
    def __init__(self, **stored: Any) -> None:
        self.stored: dict[str, Any] = dict(stored)

    def get(self, relationship_id: str, key: str) -> Any | None:
        return self.stored.get(key)

    def put(self, relationship_id: str, key: str, value: Any) -> None:
        self.stored[key] = value


def _planner(facts: _Facts) -> TurnPlanner:
    planner = object.__new__(TurnPlanner)
    planner._facts = facts  # type: ignore[attr-defined]
    return planner


def _read(
    planner: TurnPlanner, target: str, *, refused: Any = None, reason: str | None = None, status: int | None = None
) -> None:
    facts = [] if status is None else [SimpleNamespace(key="http_status", value=status)]
    planner._note_address(
        RELATIONSHIP, SimpleNamespace(target=target), SimpleNamespace(refused=refused, reason=reason, facts=facts)
    )  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("kwargs", "status"),
    [
        ({"status": 404}, "NOT_FOUND"),
        ({"status": 410}, "NOT_FOUND"),
        ({"refused": "BLOCKED", "reason": "BLOCKED_BY_SITE"}, "NOT_READABLE"),
        ({"refused": "BLOCKED", "reason": "ROBOTS"}, "NOT_READABLE"),
        ({"refused": "BLOCKED", "reason": "TIMEOUT"}, "UNREACHABLE"),
    ],
)
def test_an_address_the_owner_gave_that_cannot_be_used_is_kept_in_the_agents_words(kwargs: dict[str, Any], status: str) -> None:
    facts = _Facts(observation_refs={"site": SITE})
    _read(_planner(facts), SITE, **kwargs)
    assert facts.stored["address_checks"] == [{"pieceId": "site", "address": SITE, "status": status}]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"refused": "BLOCKED", "reason": "WORKER_DOWN"},
        {"refused": "BLOCKED", "reason": "HOST_BUSY"},
        {"status": 200},
        {},
    ],
)
def test_a_failure_that_is_not_the_addresss_own_says_nothing_about_it(kwargs: dict[str, Any]) -> None:
    facts = _Facts(observation_refs={"site": SITE})
    _read(_planner(facts), SITE, **kwargs)
    assert "address_checks" not in facts.stored


def test_only_the_owners_own_addresses_are_checked_and_a_good_read_clears_an_earlier_check() -> None:
    facts = _Facts(observation_refs={"site": SITE})
    planner = _planner(facts)
    _read(planner, "https://rival.example", refused="BLOCKED", reason="BLOCKED_BY_SITE")
    assert "address_checks" not in facts.stored
    _read(planner, SITE, status=404)
    assert facts.stored["address_checks"]
    _read(planner, SITE, status=200)
    assert facts.stored["address_checks"] == []


def test_the_agent_receives_the_checks_and_no_candidates_are_invented() -> None:
    kept = [
        {"pieceId": "site", "address": SITE, "status": "NOT_FOUND"},
        {"pieceId": "site", "address": SITE, "status": "SOMETHING_ELSE"},
        {"pieceId": 1, "address": SITE, "status": "NOT_FOUND"},
    ]
    hook = object.__new__(InductionPlannerHook)
    hook._facts, hook._events, hook._ledger, hook._runner = _Facts(address_checks=kept), None, None, None  # type: ignore[attr-defined]
    context: dict[str, Any] = {}
    mandate = SimpleNamespace(engagement_mode="TRIAL", relationship_lifecycle="TRIAL_ACTIVE")
    hook._enrich(context, RELATIONSHIP, None, mandate, "e1", datetime(2026, 12, 20, tzinfo=timezone.utc), "en")  # type: ignore[attr-defined]
    assert context["addressChecks"] == [{"pieceId": "site", "address": SITE, "status": "NOT_FOUND"}]
    assert "candidates" not in context
