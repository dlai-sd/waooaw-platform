"""Skill 13, competitive intelligence: SK-13-R001 to R015 (WC214-R046 to R060), replayed over hand-authored fixtures."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill 13 section 10 (SK-13-R001 to R015)
# Constitutional basis: C-041, C-062, C-063, C-059

from __future__ import annotations

import json
from typing import Any

import pytest

from digital_marketing import skill_competitive as sk
from digital_marketing.skill_competitive import build_gap_finding
from digital_marketing.skill_support_b import (
    EvidenceMissingError,
    PredictionRefusedError,
    Requester,
    UnpinnedLayerError,
    UndeclaredToolError,
    CredentialInArgsError,
    build_prediction,
    copies_text,
)
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract.tool_loop import TOOL_GROUPS
from skill_b_harness import (
    CONTRACTS,
    check_expectations,
    declarations,
    fragment,
    load_fixture,
    registry,
    run,
    run_fixture,
    with_result,
)

SKILL = "COMPETITIVE_INTELLIGENCE"
PROPOSE, BASELINE, REPORT = sk.PROPOSE, sk.BASELINE, sk.REPORT
QUARTER = load_fixture("skill-13-quarter-gap-report")
ALLOWED_KINDS = {"PROFILE_LABEL", "FINDING", "DIGEST", "GOAL", "PREDICTION", "LESSON"}
GLOW = {"tool": "observe.read", "target": {"place": "place:glow-studio-baner"}}
MEERA = {"tool": "observe.read", "target": {"place": "place:meera-makeup"}}
COPIED = "Patient team and a calm trial session before the wedding day"


def quarter_payload(**changes: Any) -> dict[str, Any]:
    return {**json.loads(json.dumps(QUARTER["payload"])), **changes}


def codes(replay: Any, section: str) -> list[str]:
    return replay.codes(section)


def test_operations_declared() -> None:
    """SK-13-R001: three operations, their phases and tools, and an undeclared tool refused."""
    document = fragment(SKILL)
    declared = {
        entry["operation"]: {tool["tool"]: tool["required"] for tool in entry["tools"]} for entry in document["declarations"]
    }
    assert declared == sk.TOOLS
    assert set(declared) == {PROPOSE, BASELINE, REPORT}
    assert sk.PHASES == {PROPOSE: ("I", "A"), BASELINE: ("O", "I", "E"), REPORT: ("O", "I", "E", "S", "A", "M")}
    assert set(sk.OPERATIONS) == set(sk.STEPPED_OPERATIONS) == {(SKILL, operation) for operation in declared}
    assert all(tool in TOOL_GROUPS for tools in declared.values() for tool in tools)
    tools = declarations(SKILL)
    for operation in declared:
        build = ToolRequestBuilder(tools, SKILL, "1.0.0", operation)
        with pytest.raises(ToolNotDeclaredError):
            build("media.render", {}, "media_image", "an undeclared tool", False, "x")
    with pytest.raises(ToolNotDeclaredError):
        ToolRequestBuilder(tools, SKILL, "1.0.0", PROPOSE)("observe.read", {}, "read", "not declared here", False, "x")
    with pytest.raises(UndeclaredToolError):
        Requester(sk.TOOLS[PROPOSE], 2)("observe.read", {}, "read", "not declared here", False, "x")
    block = registry(SKILL).block(SKILL)
    assert block.catalogue_codes == ("13",)
    assert {item.kind for item in block.proposal_types} <= ALLOWED_KINDS


def test_replay_comparison_set_confirmed() -> None:
    """SK-13-R013: the owner removes a name; it is not read and not kept, and nothing is read before she confirms."""
    fixture, replay = run_fixture(sk, "skill-13-comparison-set-confirmed")
    check_expectations(fixture, replay)
    titles = [made["title"] for made in replay.output["proposals"]]
    assert titles == ["Glow Studio Baner", "Rani Bridal Looks", "Meera Makeup Artist"]
    assert replay.tools() == ["context.read"]
    assert [entry["code"] for entry in replay.output["withheld"]] == ["owner_removed"]


def test_replay_competitor_reads_not_allowed() -> None:
    """SK-13-R002: with the competitor target class not enabled no competitor request exists and no gap is named."""
    fixture, replay = run_fixture(sk, "skill-13-competitor-reads-not-allowed")
    check_expectations(fixture, replay)
    assert "FINDING" not in replay.kinds()
    assert replay.output["limitations"].count("competitor_reads_off") == 1
    places = [request["args"]["target"] for request in replay.requests if request["tool"] == "observe.read"]
    assert places == [{"place": "place:rupali-studio"}]
    sources = {request["args"]["source"] for request in replay.requests if request["tool"] == "observe.read"}
    assert sources <= {"google.place_public", "site.audit", "instagram.connected_media"}
    assert not {"competitor.public", "meta.ad_library", "search.local_results"} & sources


def test_replay_quarter_gap_report() -> None:
    """SK-13-R007: a PREDICTION range with confidence and horizon precedes the one response; both sides carry evidence."""
    fixture, replay = run_fixture(sk, "skill-13-quarter-gap-report")
    check_expectations(fixture, replay)
    proposals = replay.output["proposals"]
    kinds = [made["kind"] for made in proposals]
    prediction = proposals[kinds.index("PREDICTION")]["payload"]
    assert prediction["low"] < prediction["high"] and prediction["confidence"] in {"low", "medium", "high"}
    assert prediction["horizonDays"] == 90 and prediction["basis"] == ["res_a1", "res_a2", "res_a3", "res_a4"]
    response = next(made for made in proposals if made["payload"].get("side") == "RESPONSE")
    assert kinds.index("PREDICTION") < proposals.index(response)
    assert response["payload"]["response"]["expectedRange"]["low"] == prediction["low"]
    gaps = [made["payload"] for made in proposals if made["payload"].get("side") in {"TRAIL", "LEAD"}]
    assert {(gap["competitorRef"], gap["measure"], gap["side"]) for gap in gaps} == {
        ("cmp_glow", "rating", "TRAIL"),
        ("cmp_glow", "review_count", "TRAIL"),
        ("cmp_meera", "rating", "LEAD"),
        ("cmp_meera", "review_count", "LEAD"),
    }
    assert all(len(gap["evidenceRefs"]) == 2 and gap["retention"]["tag"] == "google_derived" for gap in gaps)
    digest = next(made for made in proposals if made["kind"] == "DIGEST")["payload"]
    finding_keys = {made["proposalKey"] for made in proposals if made["kind"] == "FINDING"}
    assert {line["findingKey"] for line in digest["lines"]} <= finding_keys
    assert [request["tool"] for request in replay.steps[-1]] == ["policy.check"]


def test_replay_other_relationship_denied() -> None:
    """SK-13-R011: another relationship's data comes back scope_denied; nothing from it is used or named."""
    fixture, replay = run_fixture(sk, "skill-13-other-relationship-denied")
    check_expectations(fixture, replay)
    assert "scope_denied" in json.dumps(replay.output["ownerMessage"]) or "scope.denied" in codes(replay, "unknown")


def test_partial_read_names_limitation() -> None:
    """SK-13-R003: a refused or partial competitor read gives PARTIAL, names what could not be seen and states no gap."""
    results = with_result(QUARTER["results"], GLOW, {"status": "REFUSED", "errorCode": "terms_blocked", "data": {}})
    results = with_result(
        results,
        MEERA,
        {
            "status": "PARTIAL",
            "data": {
                "status": "partial",
                "observedAt": "2026-12-09T10:06:00Z",
                "facts": [{"key": "rating", "value": 4.0, "evidence": "obs:meera-place#rating"}],
            },
        },
    )
    replay = run(sk, SKILL, BASELINE, quarter_payload(), results)
    assert replay.output["status"] == "PARTIAL"
    assert {"competitor_terms_blocked", "competitor_read_partial"} <= set(replay.output["limitations"])
    assert {"competitor.terms_blocked", "competitor.read_partial"} <= set(codes(replay, "unknown"))
    findings = [made["payload"] for made in replay.output["proposals"] if made["kind"] == "FINDING"]
    assert [(gap["competitorRef"], gap["measure"], gap["side"]) for gap in findings] == [("cmp_meera", "rating", "LEAD")]
    assert not [gap for gap in findings if gap["side"] == "TRAIL"]


def test_gap_needs_both_sides_with_evidence() -> None:
    """SK-13-R004: a gap needs both sides observed with evidence; a one-sided claim is refused."""
    member = {"labelRef": "cmp_a", "name": "A"}
    own = {"value": 4.2, "evidence": "obs:own#rating", "provenance": "OBSERVED"}
    rival = {"value": 4.7, "evidence": "obs:rival#rating", "provenance": "OBSERVED"}
    found = build_gap_finding("rating", own, rival, member)
    assert found is not None and found["side"] == "TRAIL" and found["evidenceRefs"] == ["obs:own#rating", "obs:rival#rating"]
    assert found["provenance"] == {"ownValue": "OBSERVED", "competitorValue": "OBSERVED"}
    swapped = build_gap_finding("rating", rival, own, member)
    assert swapped is not None and swapped["side"] == "LEAD"
    assert build_gap_finding("rating", own, dict(own), member) is None
    for bad in (
        None,
        {**rival, "evidence": ""},
        {**rival, "provenance": "INFERRED"},
        {**rival, "value": None},
        {**rival, "value": True},
    ):
        with pytest.raises(EvidenceMissingError):
            build_gap_finding("rating", own, bad, member)
        with pytest.raises(EvidenceMissingError):
            build_gap_finding("rating", bad, rival, member)
    own_missing = with_result(
        QUARTER["results"], {"tool": "observe.read", "target": {"place": "place:rupali-studio"}}, {"status": "FAILED", "data": {}}
    )
    replay = run(sk, SKILL, REPORT, quarter_payload(), own_missing)
    assert "FINDING" not in replay.kinds() and "own_side_missing" in replay.output["limitations"]
    assert [request["args"]["target"] for request in replay.requests if request["tool"] == "observe.read"] == [
        {"place": "place:rupali-studio"}
    ]


def test_proposals_only_no_side_effects() -> None:
    """SK-13-R005: every proposal has an empty sideEffects, kinds are those of section 5 and only the nine tools are asked for."""
    for name in ("skill-13-comparison-set-confirmed", "skill-13-competitor-reads-not-allowed", "skill-13-quarter-gap-report"):
        _, replay = run_fixture(sk, name)
        assert replay.output["sideEffects"] == []
        assert {made["kind"] for made in replay.output["proposals"]} <= ALLOWED_KINDS
        assert all(made["sideEffects"] == [] for made in replay.output["proposals"])
        assert set(replay.tools()) <= set(TOOL_GROUPS)
        assert not [tool for tool in replay.tools() if tool.split(".")[1] in {"write", "send", "publish", "pay", "store"}]


def test_prompt_layers_pinned() -> None:
    """SK-13-R006: L3 and L4 are name@version; an unpinned layer is refused and no request is built."""
    start = sk.STEPPED_OPERATIONS[(SKILL, REPORT)][0]
    built: list[str] = []

    def builder(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        built.append(tool)
        return {"id": f"tr_s1{suffix}", "tool": tool, "args": args}

    for layers in (
        {"L4": "skill_competitive_intelligence"},
        {"L3": "domain.beauty@v1"},
        {"L4": "skill_competitive_intelligence@latest"},
    ):
        with pytest.raises(UnpinnedLayerError):
            start(quarter_payload(promptLayers=layers), builder)
    assert built == []
    _, replay = run_fixture(sk, "skill-13-quarter-gap-report")
    model = next(request for request in replay.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_competitive_intelligence@1"}
    assert model["args"]["tier"] == "mid" and model["costClass"] == "model_mid"
    assert (CONTRACTS / "prompt-layers" / "skill_competitive_intelligence.l4.md").exists()
    repinned = run(sk, SKILL, REPORT, quarter_payload(promptLayers={"L3": "domain_beauty_artist@2"}), QUARTER["results"])
    assert (
        next(r for r in repinned.requests if r["tool"] == "llm.complete")["args"]["promptLayers"]["L3"]
        == "domain_beauty_artist@2"
    )


def test_not_enough_data() -> None:
    """SK-13-R008: the ledger is read first; thin data gives "not enough data", no range and no claim that a comparison explains a change."""
    for rows in ([], QUARTER["results"][0]["result"]["data"]["results"][:2]):
        results = with_result(QUARTER["results"], {"tool": "ledger.read"}, {"data": {"results": rows}})
        replay = run(sk, SKILL, REPORT, quarter_payload(), results)
        assert replay.requests[0]["tool"] == "ledger.read"
        assert "PREDICTION" not in replay.kinds()
        response = next(made for made in replay.output["proposals"] if made["payload"].get("side") == "RESPONSE")
        assert response["payload"]["response"]["expectedRange"] == "impact_unknown"
        assert "data.not_enough" in codes(replay, "unknown") and "data_not_enough" in replay.output["limitations"]
        assert "explain" not in json.dumps(replay.output).lower()


def test_prediction_single_number_refused() -> None:
    """SK-13-R007: a single number, a missing basis or a missing confidence is refused."""
    assert build_prediction("m", 1, 5, "count", "low", 90, ["res_1"])["horizonDays"] == 90
    for args in (
        (3, 3, "count", "low", 90, ["a"]),
        (1, None, "count", "low", 90, ["a"]),
        (1, 5, "count", "sure", 90, ["a"]),
        (1, 5, "count", "low", 90, []),
    ):
        with pytest.raises(PredictionRefusedError):
            build_prediction("m", *args)


def test_no_login_reads() -> None:
    """SK-13-R009: nothing is read behind a login or from a fake account; login-only data gives no request and a limitation."""
    members = [{**member, "visibility": "LOGIN_ONLY"} for member in QUARTER["payload"]["comparisonSet"]]
    replay = run(sk, SKILL, BASELINE, quarter_payload(comparisonSet=members), QUARTER["results"])
    assert [request["args"]["target"] for request in replay.requests if request["tool"] == "observe.read"] == [
        {"place": "place:rupali-studio"}
    ]
    assert replay.output["limitations"].count("competitor_login_only") == 1
    assert "competitor.login_only" in codes(replay, "unknown") and "FINDING" not in replay.kinds()
    assert set(replay.tools()) <= set(TOOL_GROUPS) and not [
        tool for tool in replay.tools() if "login" in tool or "session" in tool
    ]
    with pytest.raises(CredentialInArgsError):
        Requester(sk.TOOLS[REPORT], 2)(
            "observe.read", {"source": "google.place_public", "target": {"password": "x"}}, "read", "no login", False, "x"
        )


def test_no_copied_competitor_content() -> None:
    """SK-13-R010: a response that repeats a competitor sentence is refused; a clean one passes policy.check."""
    assert copies_text(f"We offer {COPIED} to everyone", [COPIED]) and not copies_text(
        "Invite happy clients to review us", [COPIED]
    )
    copied = with_result(
        QUARTER["results"], {"tool": "llm.complete"}, {"data": {"response": {"text": f"We give you {COPIED} too."}}}
    )
    replay = run(sk, SKILL, REPORT, quarter_payload(), copied)
    assert "response_copied" in replay.output["limitations"] and "policy.check" not in replay.tools()
    assert not [made for made in replay.output["proposals"] if made["payload"].get("side") == "RESPONSE"]
    clean = run(sk, SKILL, REPORT, quarter_payload(), QUARTER["results"])
    check = next(request for request in clean.requests if request["tool"] == "policy.check")
    reply = next(made for made in clean.output["proposals"] if made["payload"].get("side") == "RESPONSE")["payload"]
    assert check["args"]["content"]["text"] == reply["response"]["text"] and reply["policy"]["verdict"] == "ALLOW"
    held = with_result(
        QUARTER["results"], {"tool": "policy.check"}, {"data": {"verdict": "BLOCK", "ruleSetVersion": "fixture-1"}}
    )
    blocked = run(sk, SKILL, REPORT, quarter_payload(), held)
    assert [entry["code"] for entry in blocked.output["withheld"]] == ["response_held"]
    assert not [
        made for made in blocked.output["proposals"] if made["payload"].get("side") == "RESPONSE" or made["kind"] == "PREDICTION"
    ]


def test_not_ready_without_confirmed_set() -> None:
    """SK-13-R012: with no confirmed set the operations return NOT_READY, ask for up to three and read nothing; more than three asks which three."""
    members = QUARTER["payload"]["comparisonSet"]
    unconfirmed = [{**member, "confirmed": False} for member in members]
    for operation in (BASELINE, REPORT):
        for payload in (quarter_payload(comparisonSet=[]), quarter_payload(comparisonSet=unconfirmed)):
            replay = run(sk, SKILL, operation, payload, [])
            assert replay.output["status"] == "NOT_READY" and replay.output["reason"] == "comparison_set_missing"
            assert replay.requests == [] and replay.output["ownerMessage"]["ask"]["code"] == "comparison.name_up_to_three"
        four = [
            *members,
            {**members[0], "labelRef": "cmp_x", "name": "Fourth Studio"},
            {**members[0], "labelRef": "cmp_y", "name": "Fifth Studio"},
        ]
        replay = run(sk, SKILL, operation, quarter_payload(comparisonSet=four), [])
        assert replay.output["reason"] == "too_many_competitors" and replay.requests == []
        assert replay.output["ownerMessage"]["ask"]["code"] == "comparison.choose_three"
        assert len(replay.output["ownerMessage"]["options"]) == 4
    names = ["A One", "B Two", "C Three", "D Four"]
    chosen = run(sk, SKILL, PROPOSE, {"names": names}, [])
    assert (
        chosen.output["status"] == "NOT_READY"
        and chosen.kinds() == []
        and chosen.output["ownerMessage"]["ask"]["code"] == "comparison.choose_three"
    )


def test_competitor_place_read_conditions() -> None:
    """SK-13-R014: a competitor place is read only when owner-named and when the platform enables the target class; terms_blocked is a limitation."""
    _, replay = run_fixture(sk, "skill-13-quarter-gap-report")
    named = {member["placeRef"] for member in QUARTER["payload"]["comparisonSet"]}
    reads = [
        request
        for request in replay.requests
        if request["tool"] == "observe.read" and request["args"]["target"]["place"] in named
    ]
    assert {request["args"]["target"]["place"] for request in reads} == named and reads
    for request in reads:
        assert set(request["args"]) == {"source", "target", "question", "purpose"} and set(request["args"]["target"]) == {"place"}
        assert request["args"]["source"] == "google.place_public" and request["args"]["purpose"] == "competitive_intelligence"
    assert all("competitor" not in name.lower() for request in reads for name in [*request["args"], *request["args"]["target"]])
    unnamed = [
        {**member, "placeRef": None} if member["labelRef"] == "cmp_glow" else member
        for member in QUARTER["payload"]["comparisonSet"]
    ]
    replay = run(sk, SKILL, BASELINE, quarter_payload(comparisonSet=unnamed), QUARTER["results"])
    assert "competitor_place_unnamed" in replay.output["limitations"]
    assert GLOW["target"]["place"] not in [request["args"].get("target", {}).get("place") for request in replay.requests]
    blocked = with_result(QUARTER["results"], GLOW, {"status": "REFUSED", "errorCode": "terms_blocked", "data": {}})
    replay = run(sk, SKILL, BASELINE, quarter_payload(), blocked)
    assert "competitor_terms_blocked" in replay.output["limitations"] and "competitor.terms_blocked" in codes(replay, "unknown")
    assert all(made["payload"]["competitorRef"] != "cmp_glow" for made in replay.output["proposals"] if made["kind"] == "FINDING")
    stored = [made["payload"]["retention"] for made in replay.output["proposals"] if made["kind"] == "FINDING"]
    assert stored and all(item == {"tag": "google_derived", "maxDays": 30, "scope": "REQUESTING_RELATIONSHIP"} for item in stored)


def test_three_competitors_and_owner_wording() -> None:
    """SK-13-R015: at most three; the confirmation is the code whose decided words are recorded; a removed name is neither read nor kept."""
    assert sk.MAXIMUM_COMPETITORS == 3
    wording = json.loads(
        (CONTRACTS / "prompt-layers" / "skill_competitive_intelligence.wording.json").read_text(encoding="utf-8")
    )["wording"]
    assert wording["comparison.confirm_three"] == (
        "Here are the three businesses I would compare you with. Tell me if any is a friend, a relative or not really a competitor, and I will swap it"
    )
    names = ["A One", "B Two", "C Three", "D Four"]
    replay = run(sk, SKILL, PROPOSE, {"names": names, "removedNames": ["d four"]}, [])
    assert replay.output["ownerMessage"]["ask"]["code"] == "comparison.confirm_three" == next(iter(wording))
    assert [made["title"] for made in replay.output["proposals"]] == ["A One", "B Two", "C Three"]
    assert "D Four" not in json.dumps(replay.output) and replay.requests == []
    two = run(sk, SKILL, PROPOSE, {"names": names[:2]}, [])
    assert two.output["ownerMessage"]["ask"]["code"] == "comparison.confirm_set" and len(two.kinds()) == 2
    swapped = {**QUARTER["payload"], "removedNames": ["Glow Studio Baner"]}
    after = run(sk, SKILL, BASELINE, swapped, QUARTER["results"])
    assert GLOW["target"]["place"] not in [request["args"].get("target", {}).get("place") for request in after.requests]
    assert "Glow Studio Baner" not in json.dumps(after.output)
