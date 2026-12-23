# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-19
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-19: a replan is a PLAN proposal with its reason and what is expected; it expires unanswered, changes nothing, and is not repeated once
declined (the `ask_declined:` pattern)."""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import ERig
from wc225_support import NOW, RELATIONSHIP, v2

from intelligence.composition import (
    REPLAN_DECLINED,
    REPLAN_DECLINED_PREFIX,
    REPLAN_EXPECTED_REQUIRED,
    REPLAN_REASON_REQUIRED,
    replan_check,
    replan_open,
    replan_proposal,
)
from trial_replay import InMemoryFacts


def plan(**fields: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "capabilityId": "ALPHA_LOOKUP",
        "workstreamRef": "ws-1",
        "purpose": "move the festive push to the weekend",
        "expected": "more weekend enquiries",
        "evidenceRefs": ["e1"],
    }
    return v2("PLAN", **{**base, **fields})


def test_a_replan_is_a_plan_proposal_the_owner_sees_with_its_reason() -> None:
    rig = ERig(lambda request: plan(reason="Weekday posts got no replies, so I suggest the weekend."))
    result = rig.run()
    assert result.actions == ["PLAN"] and result.records[0]["gate"]["refusals"] == []
    assert [line["kind"] for line in result.owner_lines] == ["REASON"]
    assert result.proposals[0]["kind"] == "PLAN_NODE" and result.proposals[0]["workstreamRef"] == "ws-1"
    assert result.escalations == []


def test_a_replan_without_what_is_expected_is_refused() -> None:
    rig = ERig(lambda request: {key: value for key, value in plan().items() if key != "expected"})
    result = rig.run()
    assert REPLAN_EXPECTED_REQUIRED in result.refused_reasons and result.proposals == []
    assert "PLAN" not in result.actions


def test_a_declined_replan_is_not_repeated() -> None:
    rig = ERig(lambda request: plan(), facts={REPLAN_DECLINED_PREFIX + "ws-1": True})
    result = rig.run()
    assert REPLAN_DECLINED in result.refused_reasons and result.proposals == [] and "PLAN" not in result.actions
    other = ERig(lambda request: plan(workstreamRef="ws-2"), facts={REPLAN_DECLINED_PREFIX + "ws-1": True}).run()
    assert other.actions == ["PLAN"] and other.proposals[0]["workstreamRef"] == "ws-2"


def test_the_check_reads_the_decline_of_this_relationship_only() -> None:
    facts = InMemoryFacts()
    facts.put("another-relationship", REPLAN_DECLINED_PREFIX + "ws-1", True)
    step = SimpleNamespace(action="PLAN", workstream_ref="ws-1", capability_id="ALPHA_LOOKUP", reason="why", expected="what")
    assert replan_check(facts, RELATIONSHIP)(step) == []
    facts.put(RELATIONSHIP, REPLAN_DECLINED_PREFIX + "ws-1", True)
    assert replan_check(facts, RELATIONSHIP)(step) == [REPLAN_DECLINED]
    bare = SimpleNamespace(action="PLAN", workstream_ref="ws-9", capability_id=None, reason=" ", expected=None)
    assert replan_check(facts, RELATIONSHIP)(bare) == [REPLAN_REASON_REQUIRED, REPLAN_EXPECTED_REQUIRED]
    assert replan_check(facts, RELATIONSHIP)(SimpleNamespace(action="WAIT", workstream_ref=None)) == []


def test_an_unanswered_replan_expires_and_changes_nothing() -> None:
    step = SimpleNamespace(expected="more weekend enquiries")
    proposal = replan_proposal({"kind": "PLAN_NODE", "workstreamRef": "ws-1"}, step, NOW)
    assert proposal["replan"] is True and proposal["expected"] == "more weekend enquiries"
    assert replan_open(proposal, NOW + timedelta(hours=1)) and not replan_open(proposal, NOW + timedelta(hours=73))
    assert not replan_open({"kind": "PLAN_NODE"}, NOW)
