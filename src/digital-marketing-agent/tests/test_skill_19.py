"""WC217 skill 19 (multi-location management): per-location facts, scorecard and read-back; one location per statement."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §10 (SK-19-R001 to R015)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R130 to WC217-R144
# Constitutional basis: C-034, C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import json
from typing import Any

import pytest
from skill_replay_e import WaveE, build_wave, load, load_fragment

from digital_marketing.operating_scale import LocationBinding
from digital_marketing.skill_multi_location import (
    DECLARED,
    GOOGLE_RESULTS,
    OPERATIONS,
    SKILL_ID,
    STEPPED_OPERATIONS,
    location_consistency,
    overall_consistency,
)
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

CHECK_FACTS = "skill-19-week-1-confirm-facts.json"
CARD = "skill-19-scorecard-three-locations.json"
REFUSED = "skill-19-cross-location-edit-refused.json"
SINGLE = "skill-19-single-location.json"
CHECK, SCORECARD, REVIEW = "CHECK_LOCATION_FACTS", "BUILD_LOCATION_SCORECARD", "REVIEW_LOCATION_RESULTS"
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}


@pytest.fixture
def wave(monkeypatch: pytest.MonkeyPatch) -> WaveE:
    return build_wave(monkeypatch)


def codes(output: dict[str, Any], group: str) -> list[str]:
    return [entry["code"] for entry in output["ownerMessage"][group]]


def kinds(output: dict[str, Any]) -> list[str]:
    return [proposal["kind"] for proposal in output["proposals"]]


def findings(output: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The scorecard findings by location."""
    return {
        proposal["locationRef"]: proposal["payload"]
        for proposal in output["proposals"]
        if proposal["payload"]["type"] == "LOCATION_SCORECARD_ROW"
    }


def digest(output: dict[str, Any]) -> dict[str, Any]:
    return next(proposal["payload"] for proposal in output["proposals"] if proposal["kind"] == "DIGEST")


def denied(wave: WaveE, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    facts: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return facts


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    document: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return document


def ledger_ready(*results: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "OK",
        "data": {
            "status": "ok",
            "results": list(results),
            "reconciliations": [{"id": "ledger_rec1", "provenance": "OBSERVED", "observedAt": "2026-12-10"}],
        },
    }


def result(identifier: str, location: str, value: int, observed_at: str) -> dict[str, Any]:
    return {
        "id": identifier,
        "metric": "location_consistency",
        "locationRef": location,
        "value": value,
        "provenance": "OBSERVED",
        "observedAt": observed_at,
    }


def review_fixture() -> dict[str, Any]:
    """The read-back over two scorecards of the same relationship."""
    fixture = load(CARD)
    fixture["operation"] = REVIEW
    fixture["toolResults"]["ledger.read"] = ledger_ready(
        result("led_1", "loc_b", 60, "2026-11-10"),
        result("led_2", "loc_b", 75, "2026-12-10"),
        result("led_3", "loc_a", 100, "2026-11-10"),
        result("led_4", "loc_a", 100, "2026-12-10"),
    )
    fixture["toolResults"]["llm.complete"] = {
        "status": "OK",
        "data": {
            "modelUsed": "mid",
            "json": {
                "finding": {
                    "title": "Second location improving",
                    "body": "The second location moved up since the last scorecard.",
                    "evidenceIds": ["led_1", "led_2"],
                },
                "lessons": [
                    {
                        "text": "Fixing the phone number lifted the second location.",
                        "hypothesis": "A correct phone number lifts consistency",
                        "outcome": "Consistency rose",
                        "reconciliationId": "ledger_rec1",
                        "locationRef": "loc_b",
                    }
                ],
            },
        },
    }
    return fixture


def test_operations_declared(wave: WaveE) -> None:
    names = {operation for skill, operation in OPERATIONS if skill == SKILL_ID}
    assert names == {CHECK, SCORECARD, REVIEW} == {operation for skill, operation in STEPPED_OPERATIONS if skill == SKILL_ID}
    expected = {
        CHECK: {"context.read", "ledger.read", "llm.complete", "credit.estimate"},
        SCORECARD: {"context.read", "ledger.read", "observe.read", "llm.complete", "credit.estimate"},
        REVIEW: {"context.read", "ledger.read", "llm.complete", "credit.estimate"},
    }
    phases = {CHECK: ["O", "E", "A"], SCORECARD: ["O", "I", "E", "S", "A"], REVIEW: ["O", "I", "E", "M"]}
    for entry in load_fragment(SKILL_ID)["declarations"]:
        operation = entry["operation"]
        assert {tool["tool"] for tool in entry["tools"]} == expected[operation] and entry["phases"] == phases[operation]
        assert {tool["tool"]: tool["required"] for tool in entry["tools"]} == DECLARED[operation]
        assert set(wave.declarations.tools_for(SKILL_ID, "1.0.0", operation)) == expected[operation]
    for operation in (CHECK, REVIEW):
        builder = ToolRequestBuilder(wave.declarations, SKILL_ID, "1.0.0", operation)
        with pytest.raises(ToolNotDeclaredError):
            builder("observe.read", {}, "read", "only the scorecard reads", False, "o")
    for operation in expected:
        builder = ToolRequestBuilder(wave.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("media.estimate", "media.render", "contact.read", "policy.check"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")


def test_unavailable_sources_say_nei(wave: WaveE) -> None:
    output = wave.run(load(CARD))
    assert wave.sources() == ["google.place_public"] * 3
    assert [request["args"]["target"] for request in wave.requests if request["tool"] == "observe.read"] == [
        {"placeId": "place_a"},
        {"placeId": "place_b"},
        {"placeId": "place_c"},
    ]
    assert "nei.location_google_results" in codes(output, "unknown")
    assert sorted(findings(output)) == ["loc_a", "loc_b"] and digest(output)["missingLocations"] == ["loc_c"]
    for proposal in output["proposals"]:
        if proposal["payload"]["type"] in {"LOCATION_SCORECARD_ROW", "LOCATION_BRAND_DIGEST"}:
            assert proposal["payload"]["googleResults"]["state"] == "NOT_OBSERVED"


def test_scorecard_rows_need_evidence(wave: WaveE) -> None:
    fixture = load(CARD)
    output = wave.run(fixture)
    for payload in findings(output).values():
        for row in payload["rows"]:
            assert row["ownerFactId"] or row["observationId"]
            if row["ownerFactId"]:
                assert row["provenance"]["owner"] == "OWNER_SAID" and row["observedAt"]
            if row["observationId"]:
                assert row["provenance"]["public"] == "OBSERVED" and row["observedAt"]
    phone = next(row for row in findings(output)["loc_b"]["rows"] if row["field"] == "phone")
    assert (phone["ownerValue"], phone["publicValue"], phone["match"]) == ("+91 98111 22222", "+91 90000 11111", False)
    assert "corrected" not in json.dumps(output["proposals"]).lower()
    # An owner fact with no date is not evidence: that side of the row is missing and the row is not a match or a mismatch.
    del next(fact for fact in facts_of(fixture) if fact["id"] == "fact_b_phone")["observedAt"]
    undated = findings(wave.run(fixture))["loc_b"]
    row = next(entry for entry in undated["rows"] if entry["field"] == "phone")
    assert row["ownerFactId"] is None and row["match"] is None and row["observationId"] == "places:place_b#phone"
    # Thin evidence gives no score at all, never a default one.
    thin = load(CARD)
    thin["toolResults"]["context.read"]["data"]["facts"] = []
    bare = wave.run(thin)
    for payload in findings(bare).values():
        assert payload["consistency"]["percent"] is None and payload["consistency"]["consistent"] is None
        assert all(entry["match"] is None for entry in payload["rows"])
    assert digest(bare)["covered"] == {} and digest(bare)["missingLocations"] == ["loc_a", "loc_b", "loc_c"]


def test_proposal_shape_and_empty_side_effects(wave: WaveE) -> None:
    for fixture in (load(CHECK_FACTS), load(CARD), review_fixture()):
        output = wave.run(fixture)
        assert set(kinds(output)) <= {"PROFILE_LABEL", "FINDING", "DIGEST", "PREDICTION", "LESSON"}
        for proposal in output["proposals"]:
            single, several = proposal.get("locationRef"), proposal.get("locationRefs")
            assert (isinstance(single, str) and several is None) or (single is None and isinstance(several, list) and several)
            assert proposal.get("sideEffects", []) == []
        assert output["sideEffects"] == []
    output["sideEffects"] = ["edit"]
    with pytest.raises(AdapterContractError) as error:
        wave.guard(wave.envelope(SKILL_ID), output)
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"
    output["sideEffects"] = []
    output["proposals"][0]["sideEffects"] = ["edit"]
    with pytest.raises(AdapterContractError) as proposal_error:
        wave.guard(wave.envelope(SKILL_ID), output)
    assert proposal_error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_prompt_layers_pinned(wave: WaveE) -> None:
    fixture = load(CARD)
    wave.run(fixture)
    model_call = next(request for request in wave.requests if request["tool"] == "llm.complete")
    assert model_call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_multi_location@1"}
    assert denied(wave, fixture, promptLayers={"L4": "skill_multi_location"}) == "prompt_version_unknown"
    assert denied(wave, fixture, promptLayers={"L1": "base@1", "L4": "skill_multi_location@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave, fixture, promptLayers={"L2": "base@1", "L4": "skill_multi_location@1"}) == "prompt_layer_not_skill_owned"


def test_prediction_only_with_baseline(wave: WaveE) -> None:
    fixture = load(CARD)
    fixture["toolResults"]["ledger.read"] = ledger_ready(result("led_p1", "loc_b", 60, "2026-11-10"))
    prediction = {
        "metric": "location_consistency", "low": 80, "high": 95, "unit": "percent", "confidence": "low", "horizonDays": 30,
        "basisIds": ["led_p1", "places:place_b#phone"],
    }  # fmt: skip
    model_json(fixture)["prediction"] = prediction
    output = wave.run(fixture)
    assert kinds(output) == ["PREDICTION", "FINDING", "FINDING", "DIGEST"] and wave.tools()[0] == "ledger.read"
    recorded = output["proposals"][0]
    assert recorded["locationRef"] == "loc_b" and recorded["payload"]["low"] < recorded["payload"]["high"]
    assert recorded["payload"]["horizonDays"] == 30 and recorded["payload"]["basis"] == ["led_p1", "places:place_b#phone"]
    assert findings(output)["loc_b"]["recommendedChange"] and findings(output)["loc_a"]["recommendedChange"] is None
    for broken in ({"low": 90, "high": 90}, {"high": None}, {"basisIds": []}, {"metric": "reach"}):
        model_json(fixture)["prediction"] = {**prediction, **broken}
        refused = wave.run(fixture)
        assert "PREDICTION" not in kinds(refused) and "nei.not_enough_data" in codes(refused, "unknown")
    model_json(fixture)["prediction"] = prediction
    fixture["toolResults"]["ledger.read"] = ledger_ready(result("led_p1", "loc_a", 100, "2026-11-10"))
    other = wave.run(fixture)
    assert "PREDICTION" not in kinds(other) and "nei.not_enough_data" in codes(other, "unknown")
    fixture["toolResults"]["ledger.read"] = THIN
    first = wave.run(fixture)
    assert "PREDICTION" not in kinds(first) and "nei.not_enough_data" in codes(first, "unknown")


def test_review_not_enough_data(wave: WaveE) -> None:
    fixture = review_fixture()
    fixture["toolResults"]["ledger.read"] = ledger_ready(
        result("led_1", "loc_b", 60, "2026-12-10"), result("led_3", "loc_a", 100, "2026-12-10")
    )
    output = wave.run(fixture)
    payload = output["proposals"][0]["payload"]
    assert kinds(output) == ["FINDING"] and payload["state"] == "NOT_ENOUGH_DATA" and payload["movement"] == []
    assert wave.tools()[0] == "ledger.read" and "llm.complete" not in wave.tools()
    assert {"nei.not_enough_data", "nei.no_earlier_picture"} <= set(codes(output, "unknown"))
    fixture["toolResults"]["ledger.read"] = THIN
    assert wave.run(fixture)["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    two = wave.run(review_fixture())
    assert kinds(two) == ["FINDING", "LESSON"] and two["proposals"][0]["payload"]["state"] == "RESULTS"
    assert {entry["locationRef"]: entry["delta"] for entry in two["proposals"][0]["payload"]["movement"]} == {
        "loc_a": 0,
        "loc_b": 15,
    }
    assert two["proposals"][1]["locationRef"] == "loc_b" and wave.tools()[0] == "ledger.read"
    unreconciled = review_fixture()
    model_json(unreconciled)["lessons"][0]["reconciliationId"] = "ledger_unknown"
    assert "LESSON" not in kinds(wave.run(unreconciled))


def test_aggregate_lists_missing_not_zero(wave: WaveE) -> None:
    total = digest(wave.run(load(CARD)))
    assert total["covered"] == {"loc_a": 100, "loc_b": 75} and total["missingLocations"] == ["loc_c"]
    assert 0 not in total["covered"].values() and total["overall"] == {"percent": 87.5, "locationsChecked": 2, "locations": 3}
    binding = LocationBinding("h1", frozenset({"a", "b", "c"}), frozenset(), {})
    assert binding.aggregate({"a": 100, "b": None}) == {"covered": {"a": 100}, "missingLocations": ["b", "c"]}
    unread = load(CARD)
    unread["toolResults"]["observe.read"]["google.place_public:place_a"] = {
        "status": "FAILED",
        "errorCode": "rate_limited",
        "data": {},
    }
    assert digest(wave.run(unread))["missingLocations"] == ["loc_a", "loc_c"]


def test_consistency_definition_override_and_coverage() -> None:
    brand = {
        "name": "Rupali Studio", "phone": "+91 98765 43210", "address": "12 Park Road, Pune", "hours": "10am to 7pm",
        "category": "Beauty salon", "services": "Facial, waxing", "website": "https://www.rupali.example/",
    }  # fmt: skip
    public = {
        "name": "rupali studio", "phone": "098765 43210", "address": "12 Park Road Pune", "hours": "10am to 7pm",
        "category": "beauty salon", "services": "facial waxing", "website": "rupali.example",
    }  # fmt: skip
    whole = location_consistency(brand, {}, public)
    assert (whole["matching"], whole["checkable"], whole["percent"], whole["consistent"]) == (7, 7, 100, True)
    different = {**public, "hours": "10am to 6pm"}
    assert (
        location_consistency(brand, {}, different)["percent"] == 86
        and location_consistency(brand, {}, different)["consistent"] is False
    )
    # A recorded override is the expected value there, so it is never counted as an inconsistency.
    overridden = location_consistency(brand, {"hours": "10am to 6pm"}, different)
    assert (overridden["matching"], overridden["checkable"], overridden["consistent"]) == (7, 7, True)
    # A fact missing on either side is not checkable; "consistent" still needs all four of name, phone, address and hours.
    sparse = location_consistency(
        brand, {}, {key: value for key, value in public.items() if key not in {"hours", "website", "services"}}
    )
    assert (sparse["matching"], sparse["checkable"], sparse["consistent"]) == (4, 4, False)
    assert location_consistency({}, {}, public)["percent"] is None and location_consistency({}, {}, public)["consistent"] is None
    overall = overall_consistency({"a": {"percent": 100}, "b": {"percent": 50}, "c": {"percent": None}}, 4)
    assert overall == {"percent": 75.0, "locationsChecked": 2, "locations": 4}
    assert overall_consistency({"a": {"percent": None}}, 3) == {"percent": None, "locationsChecked": 0, "locations": 3}


def test_location_results_own_baseline_not_observed(wave: WaveE) -> None:
    output = wave.run(load(CARD))
    for payload in [*findings(output).values(), digest(output)]:
        assert payload["googleResults"] == GOOGLE_RESULTS
        assert payload["googleResults"]["baseline"] == "OWN_LOCATION" and payload["googleResults"]["rankedAgainstOthers"] is False
    assert set(GOOGLE_RESULTS["measures"]) == {"calls", "directions", "searches"}  # the skill 6 measures
    ranked = [
        key for key in json.dumps(output["proposals"]).split('"') if key.startswith("rank") and key != "rankedAgainstOthers"
    ]
    assert ranked == [] and "nei.location_google_results" in codes(output, "unknown")
    assert "nei.location_google_results" in codes(wave.run(load(CHECK_FACTS)), "unknown")
    assert "nei.location_google_results" in codes(wave.run(review_fixture()), "unknown")


def test_replay_week_1_confirm_facts(wave: WaveE) -> None:
    fixture = load(CHECK_FACTS)
    output = wave.run(fixture)
    assert kinds(output) == ["PROFILE_LABEL"] * 3 + ["DIGEST"] and wave.tools()[0] == "ledger.read"
    labels = [proposal for proposal in output["proposals"] if proposal["kind"] == "PROFILE_LABEL"]
    assert [(label["locationRef"], label["payload"]["field"], label["payload"]["value"]) for label in labels] == [
        ("loc_a", "hours", "10am to 7pm"),
        ("loc_a", "phone", "+91 98765 43210"),
        ("loc_b", "hours", "10am to 6pm"),
    ]
    assert all(
        label["payload"]["provenance"] == "OWNER_SAID" and label["payload"]["locationRef"] == label["locationRef"]
        for label in labels
    )
    request = digest(output)
    assert request["request"] == "ANYTHING_CHANGED" and request["locationRefs"] == ["loc_a", "loc_b", "loc_c"]
    assert len(request["missingFacts"]) == 6 and request["note"]
    ask = output["ownerMessage"]["ask"]
    assert ask == {"code": "ask.location_fact", "params": {"locationRef": "loc_a", "field": "address"}}
    # A location outside the approved set gets no label.
    stray = wave.run(
        fixture, ownerFacts=[*fixture["payload"]["ownerFacts"], {"locationRef": "loc_z", "field": "hours", "value": "9am"}]
    )
    assert len([proposal for proposal in stray["proposals"] if proposal["kind"] == "PROFILE_LABEL"]) == 3
    assert {"code": "location_not_approved"} in stray["withheld"]
    # An observed public value is shown beside the fact in the scorecard and never becomes a fact.
    card = wave.run(load(CARD))
    assert "PROFILE_LABEL" not in kinds(card)
    row = next(entry for entry in findings(card)["loc_b"]["rows"] if entry["field"] == "phone")
    assert row["ownerValue"] != row["publicValue"] and row["ownerFactId"] == "fact_b_phone"


def test_replay_cross_location_edit_refused(wave: WaveE) -> None:
    output = wave.run(load(REFUSED))
    refusal = output["ownerMessage"]["unknown"][0]
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and wave.requests == []
    assert refusal == {"code": "location.refused", "params": {"reason": "location_not_approved", "locationRef": "loc_x"}}
    stopped = load(REFUSED)
    stopped["payload"]["locationBinding"]["stoppedLocations"] = ["loc_b"]
    assert wave.run(stopped, requestedLocations=["loc_b"])["ownerMessage"]["unknown"][0]["params"]["reason"] == "location_stopped"
    wrong = load(REFUSED)
    wrong["payload"]["locationBinding"]["accountByLocation"]["loc_a"] = "acct_other"
    assert wave.run(wrong, requestedLocations=["loc_a"])["ownerMessage"]["unknown"][0]["params"]["reason"] == "account_mismatch"
    # With no named location a stopped one is left out, never read, and listed as missing rather than counted.
    card = load(CARD)
    card["payload"]["locationBinding"]["stoppedLocations"] = ["loc_c"]
    skipped = wave.run(card)
    assert wave.sources() == ["google.place_public"] * 2 and digest(skipped)["missingLocations"] == ["loc_c"]
    # No fact of one location appears in a proposal of another.
    by_location = findings(wave.run(load(CARD)))
    assert "98111" not in json.dumps(by_location["loc_a"]) and "Lake View" not in json.dumps(by_location["loc_a"])
    assert "98765" not in json.dumps(by_location["loc_b"]) and "Park Road" not in json.dumps(by_location["loc_b"])


def test_replay_single_location(wave: WaveE) -> None:
    output = wave.run(load(SINGLE))
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and wave.requests == []
    assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "single_location"}
    assert output["ownerMessage"]["ask"]["code"] == "ask.location_list"
    none_listed = wave.run(load(SINGLE), locationBinding=None)
    assert (
        none_listed["ownerMessage"]["unknown"][0]["params"] == {"reason": "no_locations_list"} and none_listed["proposals"] == []
    )
    for operation in (CHECK, REVIEW):
        fixture = load(SINGLE)
        fixture["operation"] = operation
        fixture["payload"]["asOf"] = "2026-12-10"
        assert wave.run(fixture)["status"] == "NOT_READY" and wave.requests == []


def test_replay_scorecard_three_locations(wave: WaveE) -> None:
    output = wave.run(load(CARD))
    assert kinds(output) == ["FINDING", "FINDING", "DIGEST"] and output["status"] == "COMPLETE"
    assert wave.tools() == ["ledger.read", "context.read", "credit.estimate", *["observe.read"] * 3, "llm.complete"]
    by_location = findings(output)
    assert by_location["loc_a"]["consistency"] == {"matching": 4, "checkable": 4, "percent": 100, "consistent": True}
    assert by_location["loc_b"]["consistency"] == {"matching": 3, "checkable": 4, "percent": 75, "consistent": False}
    assert by_location["loc_a"]["recommendedChange"] is None and by_location["loc_b"]["recommendedChange"]
    assert "loc_c" not in by_location and digest(output)["missingLocations"] == ["loc_c"]
    assert {"nei.location_google_results", "nei.missing_locations", "nei.not_enough_data"} <= set(codes(output, "unknown"))
    assert output["sideEffects"] == [] and all(proposal.get("sideEffects", []) == [] for proposal in output["proposals"])


def test_scope_one_relationship_no_argument_names_another(wave: WaveE) -> None:
    forbidden = {"relationshipid", "relationship", "relationshipref", "tenantid", "tenant"}

    def keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            return {str(key).lower() for key in value} | {name for child in value.values() for name in keys(child)}
        if isinstance(value, list):
            return {name for child in value for name in keys(child)}
        return set()

    for fixture in (load(CHECK_FACTS), load(CARD), review_fixture()):
        wave.run(fixture)
        assert all(not keys(request["args"]) & forbidden for request in wave.requests)
    refused = load(CARD)
    refused["toolResults"]["context.read"] = {"status": "REFUSED", "errorCode": "scope_denied", "data": {}}
    output = wave.run(refused)
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and "scope_denied" in output["limitations"]
    assert "llm.complete" not in wave.tools()
