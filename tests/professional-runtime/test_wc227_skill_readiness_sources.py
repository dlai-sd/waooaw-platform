# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder direction on S2 (2026-12-25)
# Constitutional basis: C-059 (Implementation Traceability)
"""S2: the reasoner reads skill outcome readiness from records the platform already owns and cannot declare any skill's work complete."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from intelligence.discovery import discover
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs
from intelligence.skill_readiness import skill_catalogue_from, skill_views
from intelligence.wiring import skill_readiness_from_snapshot
from planner_declaration import PlannerDeclaration
from trial_planner import parse_proposal

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
NOW = datetime(2026, 12, 25, 9, 0, tzinfo=UTC)


def served(*rows: tuple[str, str], at: datetime = NOW) -> dict[str, object]:
    return {
        "generatedAt": at.isoformat(),
        "maxAgeSeconds": 300,
        "readiness": {
            "generatedAt": at.isoformat(),
            "skills": [{"skillId": skill, "state": state, "basis": "x"} for skill, state in rows],
        },
    }


def test_readiness_is_read_from_the_snapshot_and_a_verified_outcome_outranks_an_approved_goal() -> None:
    snapshot = served(
        ("CUSTOMER_PROFILING", "VERIFIED_OUTCOME"),
        ("CUSTOMER_PROFILING", "APPROVED_GOAL"),
        ("MARKET_RESEARCH_AND_MATURITY", "APPROVED_GOAL"),
        ("SOMETHING", "NOT_A_STATE"),
    )
    verified, approved = skill_readiness_from_snapshot(snapshot, NOW)
    assert verified == {"CUSTOMER_PROFILING"} and approved == {"MARKET_RESEARCH_AND_MATURITY"}


def test_a_stale_or_absent_readiness_section_says_nothing_is_verified() -> None:
    stale = served(("CUSTOMER_PROFILING", "VERIFIED_OUTCOME"), at=NOW - timedelta(seconds=900))
    assert skill_readiness_from_snapshot(stale, NOW) == (frozenset(), frozenset())
    assert skill_readiness_from_snapshot({"kinds": {}}, NOW) == (frozenset(), frozenset())
    assert skill_readiness_from_snapshot(None, NOW) == (frozenset(), frozenset())


def test_a_prerequisite_is_verified_approved_or_not_verified_and_never_anything_else() -> None:
    declaration = PlannerDeclaration.from_document(
        json.loads((CONTRACTS / "planner-declaration.v1.json").read_text(encoding="utf-8"))
    )
    catalogue = skill_catalogue_from(CONTRACTS, ROOT / "architecture/reference/ai-native/skill-maturity-inventory.v1.json")
    skill = "CONTENT_STRATEGY_AND_CALENDAR"
    found = discover(declaration, admitted={skill: "1.0.0"}, skill_held=lambda _skill: False, satisfied=set())
    view = skill_views(
        catalogue, {skill}, declaration.capabilities, found, {"CUSTOMER_PROFILING"}, set(), {"MARKET_RESEARCH_AND_MATURITY"}
    )[0]
    states = {item["skillId"]: item["state"] for item in view["needs"]}
    assert states == {
        "CUSTOMER_PROFILING": "VERIFIED",
        "MARKET_RESEARCH_AND_MATURITY": "APPROVED",
        "CAMPAIGN_THEME_ENGINE": "NOT_VERIFIED",
    }
    request = ReasoningRequestBuilder("T", "1").build(
        inputs=TurnInputs(skills=[{**view, "needs": [{"skillId": "X_SKILL", "state": "COMPLETE"}]}]),
        relationship_ref="r",
        turn_ref="t",
        run_id="r",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-25T00:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=1,
        allowance_left_paise=1,
    )
    assert request["admittedSkills"][0]["needs"] == [{"skillId": "X_SKILL", "state": "NOT_VERIFIED"}], (
        "a state the platform does not use is not believed"
    )


def test_the_reasoner_has_no_way_to_declare_a_skill_complete_or_ready() -> None:
    for key in ("skillOutcomeReady", "readiness", "completed", "skillState"):
        step, reasons = parse_proposal({"schemaVersion": 2, "action": "WAIT", "reason": "r", key: "READY"}, schema=2)
        assert step is None and reasons == ["PROPOSAL_SHAPE"], key
