"""WC217 skill P4 (listings and citations): the audit of the master record and the corrections the owner applies by hand."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §10 (SK-P4-R001 to R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R117 to WC217-R129
# Constitutional basis: C-023, C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

from typing import Any

import pytest
from skill_replay_e import WaveE, build_wave, load, load_fragment

from digital_marketing.operation import _key
from digital_marketing.skill_listings import (
    DECLARED,
    OPERATIONS,
    SKILL_ID,
    STEPPED_OPERATIONS,
    UNREADABLE_DIRECTORIES,
)
from digital_marketing.skill_support_b import refuse_credentials
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

WEEK1 = "wave2/skill-p4-week-1-audit.json"
WEEK2 = "wave2/skill-p4-week-2-corrections.json"
AUDIT, PREPARE = "AUDIT_LISTINGS", "PREPARE_LISTING_CORRECTIONS"
PLACE_READ = "google.place_public:place_rupali"
SITE_READ = "site.audit:https://rupali.example"
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}
DOWN = {"status": "FAILED", "errorCode": "source_unavailable", "data": {}}
PHONE_ROW = _key("google", "phone")[:12]


@pytest.fixture
def wave(monkeypatch: pytest.MonkeyPatch) -> WaveE:
    return build_wave(monkeypatch)


def codes(output: dict[str, Any], group: str) -> list[str]:
    return [entry["code"] for entry in output["ownerMessage"][group]]


def kinds(output: dict[str, Any]) -> list[str]:
    return [proposal["kind"] for proposal in output["proposals"]]


def payload_of(output: dict[str, Any], payload_type: str) -> dict[str, Any]:
    return next(proposal["payload"] for proposal in output["proposals"] if proposal["payload"]["type"] == payload_type)


def denied(wave: WaveE, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    document: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return document


def master_fact(fixture: dict[str, Any], fact_id: str) -> dict[str, Any]:
    facts: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return next(fact for fact in facts if fact["id"] == fact_id)


def with_rows(fixture: dict[str, Any], *rows: dict[str, str | None]) -> dict[str, Any]:
    fixture["payload"]["auditRows"] = [*fixture["payload"]["auditRows"], *rows]
    return fixture


def test_operations_declared(wave: WaveE) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == {AUDIT, PREPARE}
    assert {operation for skill, operation in STEPPED_OPERATIONS if skill == SKILL_ID} == {AUDIT, PREPARE}
    expected = {
        AUDIT: {"context.read", "ledger.read", "observe.read", "llm.complete", "credit.estimate"},
        PREPARE: {"context.read", "ledger.read", "llm.complete", "policy.check", "credit.estimate"},
    }
    phases = {AUDIT: ["O", "I", "E", "S", "M"], PREPARE: ["I", "E", "A"]}
    for entry in load_fragment(SKILL_ID)["declarations"]:
        operation = entry["operation"]
        assert {tool["tool"] for tool in entry["tools"]} == expected[operation] and entry["phases"] == phases[operation]
        assert {tool["tool"]: tool["required"] for tool in entry["tools"]} == DECLARED[operation]
        assert set(wave.declarations.tools_for(SKILL_ID, "1.0.0", operation)) == expected[operation]
    for operation in expected:
        builder = ToolRequestBuilder(wave.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("media.estimate", "media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")
    with pytest.raises(ToolNotDeclaredError):
        ToolRequestBuilder(wave.declarations, SKILL_ID, "1.0.0", PREPARE)("observe.read", {}, "read", "not declared", False, "o")


def test_only_buildable_sources_requested(wave: WaveE) -> None:
    wave.run(load(WEEK1))
    assert wave.sources() == ["google.place_public", "site.audit"]
    reads = [request for request in wave.requests if request["tool"] == "observe.read"]
    assert [request["args"]["purpose"] for request in reads] == ["google_profile_skill"] * 2
    wave.run(load(WEEK1), siteRef=None)
    assert wave.sources() == ["google.place_public"]
    wave.run(load(WEEK2))
    assert wave.sources() == []


def test_unreadable_directories_not_enough_information(wave: WaveE) -> None:
    output = wave.run(load(WEEK1))
    finding = payload_of(output, "LISTING_AUDIT")
    directories = {entry["name"]: entry for entry in finding["directories"]}
    assert set(directories) == set(UNREADABLE_DIRECTORIES)
    assert directories["Justdial"]["status"] == "OWNER_SAID" and directories["Justdial"]["verified"] is False
    assert all(
        entry["status"] == "NOT_OBSERVABLE_YET" and entry["scored"] is False
        for name, entry in directories.items()
        if name != "Justdial"
    )
    assert finding["coverage"] == {"sourcesRead": 2, "sourcesKnown": 8}
    assert finding["consistency"]["scope"] == "SOURCES_READ" and finding["consistency"]["wholeWeb"] is False
    assert {"nei.directories_not_observable", "nei.coverage"} <= set(codes(output, "unknown"))
    fixture = load(WEEK1)
    fixture["toolResults"]["observe.read"][SITE_READ] = DOWN
    partial = wave.run(fixture)
    assert payload_of(partial, "LISTING_AUDIT")["coverage"]["sourcesRead"] == 1
    assert "limit.source_unavailable" in codes(partial, "unknown") and "source_unavailable_site" in partial["limitations"]
    fixture["toolResults"]["observe.read"][PLACE_READ] = DOWN
    nothing = wave.run(fixture)
    empty = payload_of(nothing, "LISTING_AUDIT")
    assert empty["state"] == "NOT_ENOUGH_INFORMATION" and empty["consistency"]["share"] is None and empty["rows"] == []
    assert nothing["status"] == "PARTIAL" and "llm.complete" not in wave.tools()


def test_evidence_rule(wave: WaveE) -> None:
    output = wave.run(load(WEEK1))
    finding = payload_of(output, "LISTING_AUDIT")
    assert len(finding["rows"]) == 6 and finding["consistency"]["checkable"] == 6 and finding["consistency"]["matching"] == 5
    for row in finding["rows"]:
        assert row["listing"] in {"google", "site"} and row["observationId"] and row["observedAt"]
    mismatch = [row for row in finding["rows"] if row["status"] == "MISMATCH"]
    assert [(row["listing"], row["field"]) for row in mismatch] == [("google", "phone")]
    assert mismatch[0]["observationId"] == "places:place_rupali#phone" and mismatch[0]["rowId"] == PHONE_ROW
    justdial = next(entry for entry in finding["directories"] if entry["name"] == "Justdial")
    assert justdial["provenance"] == "OWNER_SAID" and justdial["factId"] == "fact_dir_justdial" and justdial["scored"] is False
    # A value with no observation id is not evidence, so it is not checkable and no row cites it.
    fixture = load(WEEK1)
    for fact in fixture["toolResults"]["observe.read"][PLACE_READ]["data"]["facts"]:
        if fact["key"] == "phone":
            del fact["evidence"]
    missing = payload_of(wave.run(fixture), "LISTING_AUDIT")
    assert len(missing["rows"]) == 5 and {"listing": "google", "field": "phone"} in missing["notChecked"]


def test_proposals_have_empty_side_effects(wave: WaveE) -> None:
    for name in (WEEK1, WEEK2):
        output = wave.run(load(name))
        assert output["sideEffects"] == [] and all(proposal.get("sideEffects", []) == [] for proposal in output["proposals"])
        for proposal in output["proposals"]:
            if proposal["payload"]["type"] in {"LISTING_CORRECTION", "LISTING_CHECKLIST"}:
                assert proposal["payload"]["submission"] == "NONE"
    output["sideEffects"] = ["submit"]
    with pytest.raises(AdapterContractError) as error:
        wave.guard(wave.envelope(SKILL_ID), output)
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"
    output["sideEffects"] = []
    output["proposals"][0]["sideEffects"] = ["submit"]
    with pytest.raises(AdapterContractError) as proposal_error:
        wave.guard(wave.envelope(SKILL_ID), output)
    assert proposal_error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_prompt_layers_pinned(wave: WaveE) -> None:
    fixture = load(WEEK1)
    wave.run(fixture)
    model_call = next(request for request in wave.requests if request["tool"] == "llm.complete")
    assert model_call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_listings_and_citations@1"}
    assert denied(wave, fixture, promptLayers={"L4": "skill_listings_and_citations"}) == "prompt_version_unknown"
    assert (
        denied(wave, fixture, promptLayers={"L2": "base@1", "L4": "skill_listings_and_citations@1"})
        == "prompt_layer_not_skill_owned"
    )
    assert denied(wave, load(WEEK2), domain=None) == "prompt_version_unknown"


def test_prediction_before_acting_no_local_pack(wave: WaveE) -> None:
    fixture = load(WEEK1)
    fixture["toolResults"]["ledger.read"] = {
        "status": "OK",
        "data": {
            "status": "ok",
            "results": [
                {
                    "id": "led_a",
                    "metric": "listing_consistency",
                    "value": 70,
                    "provenance": "OBSERVED",
                    "observedAt": "2026-11-10",
                }
            ],
            "reconciliations": [],
        },
    }
    prediction = {
        "metric": "listing_consistency", "low": 85, "high": 95, "unit": "percent", "confidence": "low", "horizonDays": 28,
        "basisIds": ["led_a", "places:place_rupali#phone"],
    }  # fmt: skip
    model_json(fixture)["prediction"] = prediction
    output = wave.run(fixture)
    assert kinds(output) == ["PREDICTION", "FINDING"]
    recorded = output["proposals"][0]["payload"]
    assert recorded["metric"] == "listing_consistency" and recorded["horizonDays"] == 28 and recorded["low"] < recorded["high"]
    assert recorded["basis"] == ["led_a", "places:place_rupali#phone"] and recorded["unit"] == "percent"
    for broken in ({"metric": "local_pack_appearances"}, {"low": 90, "high": 90}, {"basisIds": []}):
        model_json(fixture)["prediction"] = {**prediction, **broken}
        refused = wave.run(fixture)
        assert kinds(refused) == ["FINDING"] and "nei.not_enough_data" in codes(refused, "unknown")


def test_thin_ledger_says_not_enough_data(wave: WaveE) -> None:
    fixture = load(WEEK1)
    model_json(fixture)["prediction"] = {
        "metric": "listing_consistency", "low": 85, "high": 95, "unit": "percent", "confidence": "low", "horizonDays": 28,
        "basisIds": ["places:place_rupali#phone"],
    }  # fmt: skip
    output = wave.run(fixture)
    assert wave.tools()[0] == "ledger.read" and kinds(output) == ["FINDING"]
    assert "nei.not_enough_data" in codes(output, "unknown")
    wave.run(load(WEEK2))
    assert wave.tools()[0] == "ledger.read"


def test_one_master_record_no_legal_edits(wave: WaveE) -> None:
    fixture = with_rows(
        load(WEEK2),
        {
            "rowId": "row_legal",
            "listing": "google",
            "field": "legal_name",
            "found": "Rupali Beauty",
            "observationId": "places:place_rupali#legal",
        },
        {
            "rowId": "row_category",
            "listing": "google",
            "field": "category",
            "found": "Spa",
            "observationId": "places:place_rupali#category",
        },
    )
    model_json(fixture)["corrections"][0]["value"] = "9999999999"
    output = wave.run(fixture)
    corrections = [proposal["payload"] for proposal in output["proposals"] if proposal["kind"] == "CONTENT"]
    assert [correction["field"] for correction in corrections] == ["phone"]
    assert corrections[0]["value"] == "+91 98765 43210" and corrections[0]["masterFactId"] == "fact_phone"
    assert "9999999999" not in str(output["proposals"])
    assert {"code": "legal_field_refused"} in output["withheld"] and {"code": "master_value_missing"} in output["withheld"]


def test_no_fake_listings(wave: WaveE) -> None:
    fixture = with_rows(
        load(WEEK2),
        {
            "rowId": "row_sulekha",
            "listing": "Sulekha",
            "field": "phone",
            "found": "1234567890",
            "observationId": "dir:sulekha#phone",
        },
    )
    model_json(fixture)["checklist"] = [{"listing": "Sulekha"}, {"listing": "Justdial"}]
    output = wave.run(fixture)
    assert [proposal["payload"]["listing"] for proposal in output["proposals"] if proposal["kind"] == "CONTENT"] == ["google"]
    assert output["withheld"].count({"code": "listing_unconfirmed"}) == 2
    checklist = payload_of(output, "LISTING_CHECKLIST")
    assert {entry["listing"] for entry in checklist["items"]} == {"Justdial", "google"}


def test_owner_owns_every_account(wave: WaveE) -> None:
    output = wave.run(load(WEEK2))
    checklist = payload_of(output, "LISTING_CHECKLIST")
    assert checklist["ownerOwnsEveryAccount"] is True and checklist["salesCallWarning"]["code"] == "warning.directory_sales_calls"
    assert checklist["items"] and all(
        entry["accountOwner"] == "OWNER" and entry["interface"] == "NONE" for entry in checklist["items"]
    )
    assert all("owner_signs_in_themselves" in entry["steps"] for entry in checklist["items"])
    for proposal in output["proposals"]:
        refuse_credentials(proposal)
    for text, code in (
        ("Sign in with password: hunter22 and save the change.", "credential_refused"),
        ("Create an account on Justdial for the owner and add the number.", "account_creation_refused"),
    ):
        fixture = load(WEEK2)
        model_json(fixture)["corrections"][0]["text"] = text
        refused = wave.run(fixture)
        assert "CONTENT" not in kinds(refused) and {"code": code} in refused["withheld"]
        assert refused["proposals"][0]["payload"]["type"] == "LISTING_CHECKLIST"


@pytest.mark.parametrize("name", [WEEK1, WEEK2])
def test_gate_refusal_master_record_unconfirmed(wave: WaveE, name: str) -> None:
    fixture = load(name)
    master_fact(fixture, "fact_phone")["state"] = "PROPOSED"
    output = wave.run(fixture)
    assert output["status"] == "NOT_READY" and output["proposals"] == []
    assert codes(output, "unknown") == ["not_ready.reason"]
    assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "master_record_unconfirmed"}
    assert output["ownerMessage"]["ask"]["code"] == "ask.confirm_master_record"
    assert output["ownerMessage"]["observed"] == [] and output["ownerMessage"]["options"] == []
    absent = load(name)
    absent["toolResults"]["context.read"]["data"]["facts"].remove(master_fact(absent, "fact_address"))
    assert wave.run(absent)["status"] == "NOT_READY"


def test_replay_week_1_audit(wave: WaveE) -> None:
    output = wave.run(load(WEEK1))
    assert kinds(output) == ["FINDING"] and output["status"] == "COMPLETE"
    finding = payload_of(output, "LISTING_AUDIT")
    table = {(row["listing"], row["field"]): row["status"] for row in finding["rows"]}
    assert table == {
        ("google", "phone"): "MISMATCH", ("google", "name"): "MATCH", ("google", "address"): "MATCH",
        ("site", "phone"): "MATCH", ("site", "name"): "MATCH", ("site", "address"): "MATCH",
    }  # fmt: skip
    assert (
        finding["rows"][0]["status"] == "MISMATCH" and finding["rankedBy"] == "RULE" and finding["consistency"]["share"] == 0.8333
    )
    assert finding["coverage"] == {"sourcesRead": 2, "sourcesKnown": 8} and finding["state"] == "AUDIT"
    fixture = load(WEEK1)
    model_json(fixture)["rank"] = [PHONE_ROW, "unknown_row"]
    assert payload_of(wave.run(fixture), "LISTING_AUDIT")["rankedBy"] == "MODEL"


def test_replay_week_2_corrections(wave: WaveE) -> None:
    output = wave.run(load(WEEK2))
    assert kinds(output) == ["CONTENT", "FINDING"] and wave.tools()[-1] == "policy.check"
    correction = output["proposals"][0]["payload"]
    assert (correction["before"], correction["value"], correction["rowId"]) == (
        "+91 90000 11111",
        "+91 98765 43210",
        "row_google_phone",
    )
    assert correction["policy"]["verdict"] == "ALLOW" and correction["interface"] == "NONE" and correction["instruction"]
    assert payload_of(output, "LISTING_CHECKLIST")["salesCallWarning"]["text"]
    blocked = load(WEEK2)
    blocked["toolResults"]["policy.check"]["data"]["verdict"] = "BLOCK"
    held = wave.run(blocked)
    assert kinds(held) == ["FINDING"] and {"code": "policy_blocked"} in held["withheld"]
    assert held["ownerMessage"]["nextStep"]["code"] == "corrections.review"
