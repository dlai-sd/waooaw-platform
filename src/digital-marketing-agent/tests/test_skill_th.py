"""WC214 skill TH (campaign and theme engine): operations, evidence, the cascade rules and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §10 (SK-TH-R001 to SK-TH-R014)
# Implements: work-contracts/WC-214-first-release-skills.md WC214-R090 to WC214-R103
# Constitutional basis: C-041, C-049, C-058, C-062, C-059

from __future__ import annotations

import copy
from typing import Any

import pytest
from wave3_replay import Wave3, load

from digital_marketing.operation import build_plan_level
from digital_marketing.skill_campaign_theme import OPERATIONS, SKILL_ID
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder, to_v1_1_output
from runtime_contract import AdapterContractError

MASTER = "skill-th-three-master-themes.json"
CASCADE = "skill-th-cascade-after-pick.json"
REVIEW = "skill-th-month-2-thin-ledger.json"
NODE_FIELDS = {
    "proposalKey", "kind", "levelId", "parentProposalKey", "title", "body", "startDate", "endDate", "platformId", "payload",
}  # fmt: skip


def codes(output: dict[str, Any], group: str) -> list[str]:
    return [entry["code"] for entry in output["ownerMessage"][group]]


def denied(wave3: Wave3, fixture: dict[str, Any], **changes: Any) -> str:
    """The skill's own refusal code behind ADAPTER_DOMAIN_INPUT_DENIED."""
    with pytest.raises(AdapterContractError) as error:
        wave3.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def with_options(fixture: dict[str, Any], options: list[dict[str, Any]]) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["llm.complete"]["data"]["json"]["options"] = options
    return changed


def option(title: str, evidence: list[str], **more: Any) -> dict[str, Any]:
    return {"title": title, "reason": "A plain reason the owner can read.", "evidenceIds": evidence, **more}


def test_operations_declared(wave3: Wave3) -> None:
    operations = {"PROPOSE_MASTER_THEMES", "BUILD_THEME_CASCADE", "REVIEW_THEME_RESULTS"}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations
    expected = {
        "PROPOSE_MASTER_THEMES": {"context.read", "ledger.read", "credit.estimate", "llm.complete"},
        "BUILD_THEME_CASCADE": {"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"},
        "REVIEW_THEME_RESULTS": {"ledger.read", "context.read", "credit.estimate", "llm.complete"},
    }
    for operation, tools in expected.items():
        assert set(wave3.declarations.tools_for(SKILL_ID, "1.0.0", operation)) == tools
        builder = ToolRequestBuilder(wave3.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.estimate", "media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")
    # An operation is never named after an internal phase (O, I, E, S, A, M).
    assert all(len(operation) > 1 for _, operation in OPERATIONS)


def test_unavailable_sources_say_nei(wave3: Wave3) -> None:
    fixture = load(MASTER)
    for source in ("competitor.public", "instagram.public_profile", "facebook.page_public", "meta.page_insights"):
        observation = {"source": source, "target": {"platform": "x"}, "question": "theme_gaps"}
        assert denied(wave3, fixture, observations=[observation]) == "DMA_SKILL_SOURCE_FORBIDDEN"
    output = wave3.run(fixture)
    assert "observe.read" not in wave3.tools()
    assert {"nei.competitor_themes", "nei.theme_engagement"} <= set(codes(output, "unknown"))
    assert {"competitors_unread", "engagement_unread"} <= set(output["limitations"])


def test_option_needs_evidence(wave3: Wave3) -> None:
    fixture = with_options(
        load(MASTER),
        [
            option("No evidence at all", []),
            option("Evidence nobody returned", ["fact_invented"]),
            option(
                "Cites the season",
                ["cal_wedding_season"],
                expectedRange={"low": 4, "high": 9, "unit": "enquiries", "basisIds": []},
            ),
        ],
    )
    output = wave3.run(fixture)
    nodes = [proposal for proposal in output["proposals"] if proposal["kind"] == "PLAN_NODE"]
    assert [node["title"] for node in nodes] == ["Cites the season"]
    assert [entry["code"] for entry in output["withheld"]] == ["evidence_missing", "evidence_missing"]
    payload = nodes[0]["payload"]
    assert payload["evidence"] == [{"id": "cal_wedding_season", "provenance": "DOMAIN_LAYER", "observedAt": "2026-12-01"}]
    assert payload["expectedRange"] is None and "range_nei" in payload["limitations"]
    finding = [proposal for proposal in output["proposals"] if proposal["kind"] == "FINDING"]
    assert [entry["payload"]["state"] for entry in finding] == ["THIN_EVIDENCE"]
    assert output["status"] == "PARTIAL" and "nei.expected_range" in codes(output, "unknown")
    ranged = with_options(
        load(MASTER),
        [
            option(
                "Ranged",
                ["cal_wedding_season"],
                expectedRange={"low": 4, "high": 9, "unit": "enquiries", "basisIds": ["cal_wedding_season"]},
            )
        ],
    )
    assert wave3.run(ranged)["proposals"][0]["payload"]["expectedRange"]["basis"] == ["cal_wedding_season"]


def test_node_shape_and_empty_side_effects(wave3: Wave3) -> None:
    master = wave3.run(load(MASTER))
    cascade = wave3.run(load(CASCADE))
    assert {proposal["kind"] for proposal in master["proposals"]} == {"PLAN_NODE"}
    assert len({proposal["payload"]["alternativesKey"] for proposal in master["proposals"]}) == 1
    assert {proposal["kind"] for proposal in cascade["proposals"]} == {"PREDICTION", "PLAN_NODE"}
    for proposal in [*master["proposals"], *cascade["proposals"]]:
        assert proposal.get("sideEffects", []) == []
        if proposal["kind"] == "PLAN_NODE":
            assert NODE_FIELDS <= set(proposal)
            assert (proposal["parentProposalKey"] is None) == (proposal["levelId"] == "MASTER_THEME")
    assert master["sideEffects"] == [] and cascade["sideEffects"] == []
    converted = to_v1_1_output((SKILL_ID, "BUILD_THEME_CASCADE"), cascade)
    assert {proposal["payload"]["type"] for proposal in converted["proposals"]} == {"PREDICTION_RANGE", "THEME_LEVEL"}
    cascade["sideEffects"] = ["publish"]
    with pytest.raises(AdapterContractError) as error:
        wave3.guard(wave3.envelope(SKILL_ID), cascade)
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_cascade_needs_approved_parent(wave3: Wave3) -> None:
    fixture = load(CASCADE)
    parent = fixture["payload"]["parent"]
    assert denied(wave3, fixture, parent=None) == "DMA_PLAN_PARENT_REQUIRED"
    assert denied(wave3, fixture, parent={**parent, "approved": False}) == "DMA_PLAN_PARENT_NOT_APPROVED"
    assert denied(wave3, fixture, parent={**parent, "level": "WEEKLY_THEME"}) == "DMA_PLAN_PARENT_REQUIRED"
    output = wave3.run(fixture)
    assert not {"observe.read", "media.estimate", "media.render"} & set(wave3.tools())
    assert not {"CONTENT", "SLOT"} & {proposal["kind"] for proposal in output["proposals"]}


def test_claims_never_emitted_and_policy_not_enabled(wave3: Wave3) -> None:
    fixture = load(CASCADE)
    fixture["toolResults"]["llm.complete"]["data"]["json"]["weekly"][0]["title"] = "Guaranteed 100% bookings"
    output = wave3.run(fixture)
    assert "policy.check" in wave3.tools()
    emitted = " ".join(f"{proposal['title']} {proposal['body']}" for proposal in output["proposals"]).lower()
    assert "guaranteed" not in emitted and "100%" not in emitted
    assert {"code": "claim_banned"} in output["withheld"]
    assert "claims_unchecked" in output["limitations"] and "limit.claims_unchecked" in codes(output, "unknown")
    assert all(
        proposal["payload"].get("policyVerdict") is None for proposal in output["proposals"] if proposal["kind"] == "PLAN_NODE"
    )
    fixture["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": "FAIL"}}
    held = wave3.run(fixture)
    assert held["proposals"] == [] and "policy_held" in held["limitations"]


def test_one_story_parent_chain(wave3: Wave3) -> None:
    fixture = load(CASCADE)
    model = fixture["toolResults"]["llm.complete"]["data"]["json"]
    model["weekly"].append({**model["weekly"][0], "title": "Week 3: elsewhere", "parentKey": "some_other_master"})
    model["individual"].append({**model["individual"][0], "title": "A post under a missing week", "weekIndex": 9})
    output = wave3.run(fixture)
    assert [entry["code"] for entry in output["withheld"]] == ["chain_broken", "chain_broken"]
    nodes = {proposal["proposalKey"]: proposal for proposal in output["proposals"] if proposal["kind"] == "PLAN_NODE"}
    master_key = fixture["payload"]["parent"]["key"]
    assert len(nodes) == 4
    for node in nodes.values():
        chain, current = [], node
        while current["parentProposalKey"] in nodes:
            current = nodes[current["parentProposalKey"]]
            chain.append(current["levelId"])
        assert current["parentProposalKey"] == master_key and current["levelId"] == "WEEKLY_THEME"
        assert chain == ([] if node["levelId"] == "WEEKLY_THEME" else ["WEEKLY_THEME"])


def test_sensitive_layer_needs_owner_switch(wave3: Wave3) -> None:
    options = [
        option("A religious festival theme", ["cal_new_year"], layer="RELIGION"),
        option("A theme in another language", ["cal_new_year"], language="ta"),
        option("A season theme", ["cal_wedding_season"]),
    ]
    fixture = with_options(load(MASTER), options)
    output = wave3.run(fixture)
    assert [entry["code"] for entry in output["withheld"]] == ["layer_off", "language_mismatch"]
    assert [p["title"] for p in output["proposals"] if p["kind"] == "PLAN_NODE"] == ["A season theme"]
    switched = wave3.run(fixture, enabledLayers=["FESTIVAL", "SEASON", "RELIGION"])
    assert "A religious festival theme" in [p["title"] for p in switched["proposals"]]
    # A sensitive layer that arrives through a cited calendar entry counts the same.
    plain = with_options(load(MASTER), [option("Cites the new year", ["cal_new_year"])])
    assert "Cites the new year" in [p["title"] for p in wave3.run(plain)["proposals"]]
    calendar = copy.deepcopy(plain["payload"]["calendar"])
    calendar["entries"][2]["layer"] = "POLITICS"
    by_entry = wave3.run(plain, calendar=calendar)
    assert [entry["code"] for entry in by_entry["withheld"]] == ["layer_off"]


def test_not_ready_without_profile_score_calendar(wave3: Wave3) -> None:
    def broken(edit: Any) -> dict[str, Any]:
        fixture = copy.deepcopy(load(MASTER))
        edit(fixture)
        return wave3.run(fixture)

    unconfirmed = broken(
        lambda f: [entry.update(state="PROPOSED") for entry in f["toolResults"]["context.read"]["data"]["profile"]]
    )
    no_score = broken(lambda f: f["toolResults"]["context.read"]["data"]["profile"].pop(1))
    no_calendar = broken(lambda f: f["payload"].pop("calendar"))
    for output, reason, question in (
        (unconfirmed, "profile_unconfirmed", "ask.confirm_profile"),
        (no_score, "score_missing", "ask.maturity_score"),
        (no_calendar, "calendar_missing", "ask.festival_dates"),
    ):
        assert output["status"] == "NOT_READY" and output["proposals"] == []
        assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": reason}
        assert output["ownerMessage"]["ask"]["code"] == question


def test_node_accepted_by_build_plan_level(wave3: Wave3) -> None:
    output = wave3.run(load(MASTER))
    assert {proposal["kind"] for proposal in output["proposals"]} <= {"PLAN_NODE", "FINDING"}
    node = output["proposals"][0]
    parent = {"level": node["levelId"], "approved": True, "key": node["proposalKey"], "title": node["title"]}
    weekly = build_plan_level({"level": "WEEKLY_THEME", "month": "2027-01", "parent": parent})
    assert weekly["proposals"] and {p["parentProposalKey"] for p in weekly["proposals"]} == {node["proposalKey"]}


def test_prompt_layers_pinned(wave3: Wave3) -> None:
    fixture = load(MASTER)
    wave3.run(fixture)
    model = next(request for request in wave3.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_theme_engine@1"}
    assert model["args"]["tier"] == "frontier" and model["costClass"] == "model_frontier"
    assert denied(wave3, fixture, promptLayers={"L4": "skill_theme_engine"}) == "prompt_version_unknown"
    assert denied(wave3, fixture, promptLayers={"L3": "domain.beauty@latest"}) == "prompt_version_unknown"
    assert denied(wave3, fixture, promptLayers={"L1": "base@1"}) == "prompt_layer_not_skill_owned"


def test_replay_tier_fallback_is_recorded(wave3: Wave3) -> None:
    output = wave3.run(load("skill-th-master-theme-tier-fallback.json"))
    nodes = [proposal for proposal in output["proposals"] if proposal["kind"] == "PLAN_NODE"]
    assert len(nodes) == 3
    assert {(node["payload"]["modelUsed"], node["payload"]["fallbackFrom"]) for node in nodes} == {("mid", "frontier")}
    assert "model_fallback" in output["limitations"]


def test_replay_cascade_prediction_first(wave3: Wave3) -> None:
    fixture = load(CASCADE)
    output = wave3.run(fixture)
    first = output["proposals"][0]
    assert first["kind"] == "PREDICTION" and first["payload"]["horizonDays"] == 28
    assert first["payload"]["low"] < first["payload"]["high"] and first["payload"]["basis"] == ["fact_enquiries"]
    assert [p["levelId"] for p in output["proposals"][1:]] == ["WEEKLY_THEME"] * 2 + ["INDIVIDUAL_THEME"] * 2
    assert output["status"] == "COMPLETE" and "claims_unchecked" in output["limitations"]
    for bad in ({"low": 5, "high": 5}, {"basisIds": []}, {"confidence": "certain"}, {"low": "4"}):
        changed = copy.deepcopy(fixture)
        changed["toolResults"]["llm.complete"]["data"]["json"]["prediction"].update(bad)
        refused = wave3.run(changed)
        assert "PREDICTION" not in {proposal["kind"] for proposal in refused["proposals"]}
        assert "prediction_nei" in refused["limitations"] and "nei.prediction" in codes(refused, "unknown")


def test_replay_month_2_thin_ledger(wave3: Wave3) -> None:
    fixture = load(REVIEW)
    output = wave3.run(fixture)
    assert wave3.tools()[0] == "ledger.read"
    assert [proposal["kind"] for proposal in output["proposals"]] == ["FINDING"]
    assert output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "nei.not_enough_data" in codes(output, "unknown") and "LESSON" not in str(output["proposals"])
    ledger = {
        "status": "ok",
        "results": [{"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2027-02-01"}],
        "reconciliations": [{"id": "rec_1"}],
    }
    fixture["toolResults"]["ledger.read"]["data"] = ledger
    model = fixture["toolResults"]["llm.complete"]["data"]["json"]
    model["finding"]["evidenceIds"] = ["ledger_r1"]
    model["lessons"].append({**model["lessons"][0], "reconciliationId": "rec_1"})
    read = wave3.run(fixture)
    assert [proposal["kind"] for proposal in read["proposals"]] == ["FINDING", "LESSON"]
    assert read["proposals"][1]["payload"]["reconciliationId"] == "rec_1"
    assert {"code": "lesson_uncited"} in read["withheld"]


def test_replay_three_master_themes(wave3: Wave3) -> None:
    output = wave3.run(load(MASTER))
    nodes = [proposal for proposal in output["proposals"] if proposal["kind"] == "PLAN_NODE"]
    assert len(nodes) == 3 and output["status"] == "COMPLETE" and output["sideEffects"] == []
    assert all(node["payload"]["evidence"] and node["payload"]["expectedRange"] is None for node in nodes)
    assert all(node["startDate"] == "2027-01-01" and node["endDate"] == "2027-01-31" for node in nodes)
    assert {"nei.competitor_themes", "nei.theme_engagement", "nei.not_enough_data"} <= set(codes(output, "unknown"))
    assert codes(output, "options") == ["theme.option"] * 3 and output["ownerMessage"]["nextStep"]["code"] == "themes.pick_one"
    assert wave3.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete"]
    # The owner is asked before cost the platform has not cleared.
    costly = load(MASTER)
    costly["toolResults"]["credit.estimate"]["data"]["decision"] = "NEEDS_OWNER_YES"
    held = wave3.run(costly)
    assert held["proposals"] == [] and held["ownerMessage"]["ask"]["code"] == "ask.approve_cost"
