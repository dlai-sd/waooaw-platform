# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (D-027: the reasoner is told which sources it may observe)
# Constitutional basis: C-059 (Implementation Traceability)
"""The request names the sources the planner offers to read, so an OBSERVE can name a real one; a competitor source nobody confirmed is never offered."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from test_wc225_dispatch_loop import NOW, reservation, runtime, runtime_body
from wc225_support import v2

from intelligence.reasoning_contract import MAXIMUM_OBSERVABLE_TARGETS, ReasoningRequestBuilder, TurnInputs
from intelligence.semantic_classifier import GUARD_SCHEMA
from trial_ports import ObserveTarget, PlannerContext
from trial_replay import StaticContexts


def _request(targets: list[dict[str, str]]) -> dict[str, object]:
    return ReasoningRequestBuilder("TYPE_ALPHA", "1.0.0").build(
        inputs=TurnInputs(owner_said="hello", observe_targets=targets),
        relationship_ref="rel",
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T09:00:00Z",
        actions=["OBSERVE", "WAIT"],
        eligible=["ALPHA_READ"],
        steps_left=1,
        allowance_left_paise=100,
    )


def test_a_request_without_offered_sources_says_so_with_an_empty_member() -> None:
    assert _request([])["observableTargets"] == []


def test_offered_sources_are_listed_scrubbed_and_bounded() -> None:
    targets = [
        {"target": f"source_{n}", "capabilityId": "ALPHA_READ", "purpose": "read it, then call 98765 43210"} for n in range(30)
    ]
    listed = _request(targets)["observableTargets"]
    assert len(listed) == MAXIMUM_OBSERVABLE_TARGETS and listed[0]["target"] == "source_0"
    assert "98765" not in json.dumps(listed)
    assert _request([{"target": "", "capabilityId": "x", "purpose": "y"}, {"nope": "z"}])["observableTargets"] == []  # type: ignore[list-item]


def test_the_runtime_offers_what_the_planner_offers_and_never_an_unconfirmed_competitor() -> None:
    built, generation, _mint, _policy = runtime(proposals=[v2("WAIT")])
    own = ObserveTarget("own_website", "ALPHA_DRAFT", "read the owner's own site")
    rival = ObserveTarget("rival_page", "ALPHA_DRAFT", "read a rival", competitor=True)
    built._contexts = StaticContexts(PlannerContext(observe_targets=(own, rival)))
    built.run(runtime_body("What should I look at?"), reservation(), uuid.uuid4(), NOW)
    requests = [json.loads(body) for body in generation.bodies if json.loads(body).get("schema") != GUARD_SCHEMA]
    assert [item["target"] for item in requests[0]["observableTargets"]] == ["own_website"]

    confirmed = StaticContexts(
        PlannerContext(observe_targets=(own, rival), competitor_targets_confirmed=frozenset({"rival_page"}))
    )
    built, generation, _mint, _policy = runtime(proposals=[v2("WAIT")])
    built._contexts = confirmed
    built.run(runtime_body("What should I look at?"), reservation(), uuid.uuid4(), NOW)
    requests = [json.loads(body) for body in generation.bodies if json.loads(body).get("schema") != GUARD_SCHEMA]
    assert [item["target"] for item in requests[0]["observableTargets"]] == ["own_website", "rival_page"]
