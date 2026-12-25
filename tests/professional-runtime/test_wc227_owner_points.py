# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder decision D1 (2026-12-25)
# Constitutional basis: C-023, C-059, C-062, C-063
"""The reasoner may propose what the owner said to remember; the runtime holds it to the owner's own words and the model writes nothing."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import ERig
from wc225_support import v2

from intelligence.employed_runtime import EmployedOutcome
from intelligence.owner_points import MAXIMUM_POINTS, validate_owner_points
from intelligence.reasoning_contract import TurnInputs, decision_schema

SAID = "Please never discount the signature thali, and I prefer weekday plans over weekend ones. Also the budget is now 10000."
KEYS = {"monthly_budget", "owner.constraint.abc123"}


def point(kind: str = "CONSTRAINT", quote: str = "never discount the signature thali", **extra: str) -> dict[str, str]:
    return {"kind": kind, "quote": quote, **extra}


def test_a_point_is_kept_only_when_its_quote_is_what_the_owner_said_in_this_message() -> None:
    kept = validate_owner_points(
        [point(), point("PREFERENCE", "I prefer weekday plans over weekend ones")], owner_said=SAID, known_keys=KEYS
    )
    assert [(p["kind"], p["basis"]) for p in kept] == [("CONSTRAINT", "EXPLICIT"), ("PREFERENCE", "EXPLICIT")]
    assert kept[0]["quote"] == "never discount the signature thali"


def test_an_inferred_preference_is_dropped_because_the_owner_never_said_it() -> None:
    inferred = [point("PREFERENCE", "the owner likes premium positioning"), point("CONSTRAINT", "never discount the thali")]
    assert validate_owner_points(inferred, owner_said=SAID, known_keys=KEYS) == []


def test_whitespace_differences_do_not_matter_but_wording_does() -> None:
    spaced = "Please   never\ndiscount  the signature thali"
    assert validate_owner_points([point(quote="never discount the signature thali")], owner_said=spaced, known_keys=KEYS)
    assert not validate_owner_points([point(quote="never reduce the signature thali")], owner_said=spaced, known_keys=KEYS)


def test_a_correction_must_name_a_fact_this_relationship_already_holds() -> None:
    good = point("CORRECTION", "the budget is now 10000", targetKey="monthly_budget")
    assert [p["targetKey"] for p in validate_owner_points([good], owner_said=SAID, known_keys=KEYS)] == ["monthly_budget"]
    assert not validate_owner_points([{**good, "targetKey": "someone_elses_key"}], owner_said=SAID, known_keys=KEYS)
    assert not validate_owner_points([point("CORRECTION", "the budget is now 10000")], owner_said=SAID, known_keys=KEYS)
    assert not validate_owner_points([point(targetKey="monthly_budget")], owner_said=SAID, known_keys=KEYS), (
        "only a correction has a target"
    )


def test_malformed_points_contact_details_and_floods_never_get_through() -> None:
    said = "Never call me on 98765 43210 and never mail ravi.k@example.org, I prefer messages. " + SAID
    bad = [
        {"kind": "WISH", "quote": "I prefer messages"},
        {"kind": "PREFERENCE", "quote": "I prefer messages", "authority": "APPROVED"},
        point("CONSTRAINT", "never call me on 98765 43210"),
        point("CONSTRAINT", "never mail ravi.k@example.org"),
        point("PREFERENCE", "x"),
        "not a mapping",
    ]
    assert validate_owner_points(bad, owner_said=said, known_keys=KEYS) == []
    assert validate_owner_points("not a list", owner_said=said, known_keys=KEYS) == []
    many = [point("PREFERENCE", f"I prefer messages {n}") for n in range(10)]
    assert (
        len(validate_owner_points(many, owner_said=" ".join(f"I prefer messages {n}" for n in range(10)), known_keys=KEYS))
        == MAXIMUM_POINTS
    )
    assert len(validate_owner_points([point(), point()], owner_said=SAID, known_keys=KEYS)) == 1, "the same point twice is one"


def test_the_decision_schema_names_owner_points_as_an_optional_key_and_the_outcome_carries_only_validated_ones() -> None:
    assert "ownerPoints" in decision_schema()["keys"]
    assert EmployedOutcome.__dataclass_fields__["owner_points"].default_factory() == []


def test_the_port_keeps_validated_points_beside_the_step_and_the_planner_never_sees_the_key() -> None:
    facts = [
        {"kind": "SAID", "key": "monthly_budget", "value": "25000", "evidenceRef": "turn:1", "observedAt": "2026-12-20T08:00:00Z"}
    ]
    proposal = v2(
        "WAIT",
        text="Understood, no discount on the thali and I will plan around 10000.",
        ownerPoints=[
            point(),
            point("CORRECTION", "the budget is now 10000", targetKey="monthly_budget"),
            point("PREFERENCE", "owner probably wants premium positioning"),
        ],
    )
    rig = ERig(lambda request: proposal, inputs=TurnInputs(owner_said=SAID, facts=facts))
    result = rig.run()
    assert [(p["kind"], p.get("targetKey")) for p in rig.port.owner_points] == [
        ("CONSTRAINT", None),
        ("CORRECTION", "monthly_budget"),
    ]
    assert "PROPOSAL_SHAPE" not in str(result.refused_reasons), "the proposal was not refused for carrying the extra key"


def test_a_turn_without_the_key_produces_no_points() -> None:
    rig = ERig(lambda request: v2("WAIT", text="Understood."), inputs=TurnInputs(owner_said=SAID))
    rig.run()
    assert rig.port.owner_points == []
