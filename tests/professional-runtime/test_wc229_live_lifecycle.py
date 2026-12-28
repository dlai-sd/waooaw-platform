"""WC-229 live lifecycle, Professional Runtime half: reads the record Business Platform actually served from a real PostgreSQL (written by
tests/business-platform.Tests/Wc229LiveFigureLifecycleTests.cs when WC229_SERVED_SNAPSHOT_OUT is set) through the runtime's own context reader, reasoning request
builder and restriction checks, and requires the runtime to reach the same verdict the platform's own check reached. Skipped unless WC229_SERVED_SNAPSHOT names
that file. No model is called: the figure point the reasoner would emit is a recorded reply (the platform half already stored it)."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from intelligence.continuity import read_continuity
from intelligence.owner_points import validate_owner_points
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs
from intelligence.work_product_checks import WorkProductChecks

SNAPSHOT = os.getenv("WC229_SERVED_SNAPSHOT")
pytestmark = pytest.mark.skipif(not SNAPSHOT, reason="WC229_SERVED_SNAPSHOT is required")

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
CHECKS = WorkProductChecks.from_file(CONTRACTS / "work-product-checks.v1.json")
NOW = datetime.now(timezone.utc)


def served() -> dict[str, Any]:
    assert SNAPSHOT is not None
    return json.loads(Path(SNAPSHOT).read_text(encoding="utf-8"))


def facts() -> list[dict[str, Any]]:
    record = served()
    entry = {**record["entry"], "relationshipId": record["relationshipId"]}
    return list(
        read_continuity(
            {"facts": [entry], "goals": [], "approved_offers": []}, now=NOW, relationship_id=record["relationshipId"]
        ).facts
    )


def test_the_recorded_reply_would_have_been_accepted_by_the_runtime_for_the_words_the_owner_said() -> None:
    assert CHECKS is not None
    reply = [{"kind": "FIGURE", "quote": "costs me about 120 rupees", "figureKey": "variable_cost", "value": 120, "unit": "INR"}]
    points = validate_owner_points(reply, owner_said=served()["ownerSaid"], known_keys=[], figures=CHECKS.figures)
    assert len(points) == 1 and points[0]["unit"] == "INR"


def test_the_runtime_reads_the_served_figure_as_a_current_said_figure_and_shows_the_reasoner_one_line() -> None:
    held = [f for f in facts() if f["key"] == "figure.variable_cost"]
    assert held and held[0]["kind"] == "SAID" and held[0]["freshness"] == "CURRENT" and held[0]["value"]["value"] == 120
    request = ReasoningRequestBuilder("T", "1").build(
        inputs=TurnInputs(owner_said="an offer please", facts=facts()),
        relationship_ref="r",
        turn_ref="t",
        run_id="x",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-28T10:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=3,
        allowance_left_paise=100,
    )
    assert any(f.get("value") == "120 INR" for f in request["facts"])  # type: ignore[union-attr]


def test_the_runtime_reaches_the_verdict_the_platform_reached_on_the_same_served_record() -> None:
    assert CHECKS is not None
    record = served()
    offer = {
        "kind": "OFFER",
        "payload": {
            "type": "OFFER_STRUCTURE",
            "heldForOwner": False,
            "ready": True,
            "limitations": [],
            "priceRef": {"ref": "p", "value": record["heldOffer"]["priceRef"]["value"]},
        },
    }
    kept, _ = CHECKS.review(offer, facts())
    assert record["heldOffer"]["verdict"] == "HOLD_FOR_OWNER"
    assert (
        kept is not None
        and kept["payload"]["heldForOwner"] is True
        and "contribution_not_positive" in kept["payload"]["limitations"]
    )
