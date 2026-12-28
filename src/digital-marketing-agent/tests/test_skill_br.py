"""WC218 skill BR (brand identity kit): operations, evidence, guard rails, the ladder for samples and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §10 Skill BR (SK-BR-R001 to SK-BR-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R113 to WC218-R126
# Constitutional basis: C-041, C-049, C-058, C-062, C-059

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from studio_replay_e import Studio, build_studio, codes, kinds, load, schema_path, tool_result, walk

from digital_marketing import skill_brand_kit
from digital_marketing.owner_message import find_owner_prose
from digital_marketing.skill_brand_kit import OPERATIONS, SKILL_ID
from digital_marketing.skills import SkillInputDenied
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

OPTIONS = "skill-br-three-options-from-owner-words.json"
NO_FACTS = "skill-br-no-owner-facts.json"
AI_LOGO = "skill-br-ai-logo-requested.json"
TEMPLATES = "skill-br-templates-after-approval.json"
MONTH_1 = "skill-br-month-1-no-independent-result.json"
INDEPENDENT_LEDGER: dict[str, Any] = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [{"id": "res_1", "provenance": "OBSERVED", "observedAt": "2026-12-20", "derivation": "INDEPENDENT"}],
        "lessons": [],
        "reconciliations": [{"id": "rec_1", "provenance": "OBSERVED", "observedAt": "2026-12-21"}],
    },
}
EMPTY_CONTEXT = {"status": "OK", "data": {"facts": [], "profile": [], "brand": [], "approved_offers": []}}


@pytest.fixture
def studio(monkeypatch: pytest.MonkeyPatch) -> Studio:
    return build_studio(monkeypatch)


def denied(studio: Studio, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        studio.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def options_with(fixture: dict[str, Any], index: int, **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"]["llm.complete"]["data"]["json"]["options"][index].update(changes)
    return changed


def valid_payloads(output: dict[str, Any]) -> None:
    for proposal in output["proposals"]:
        schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(proposal["payload"])


def options_of(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [proposal for proposal in output["proposals"] if proposal["payload"]["type"] == "BRAND_KIT_OPTION"]


def test_operations_declared_no_observe(studio: Studio) -> None:
    operations = {"PROPOSE_BRAND_KIT_OPTIONS", "BUILD_BRAND_TEMPLATES", "CHECK_BRAND_CONSISTENCY"}
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == operations
    expected = {
        "PROPOSE_BRAND_KIT_OPTIONS": {"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"},
        "BUILD_BRAND_TEMPLATES": {
            "context.read",
            "credit.estimate",
            "llm.complete",
            "media.estimate",
            "media.render",
            "policy.check",
        },
        "CHECK_BRAND_CONSISTENCY": {"ledger.read", "context.read", "credit.estimate", "llm.complete"},
    }
    for operation, tools in expected.items():
        assert set(studio.declarations.tools_for(SKILL_ID, "1.0.0", operation)) == tools
        builder = ToolRequestBuilder(studio.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "o")
    # `media.render` is declared for BUILD only and the skill builds it at the preview rung only: no `final` rung exists in it.
    for operation in ("PROPOSE_BRAND_KIT_OPTIONS", "CHECK_BRAND_CONSISTENCY"):
        with pytest.raises(ToolNotDeclaredError):
            ToolRequestBuilder(studio.declarations, SKILL_ID, "1.0.0", operation)(
                "media.render", {}, "media_image", "no", False, "r"
            )
    assert '"final"' not in Path(skill_brand_kit.__file__).read_text(encoding="utf-8")
    studio.run(load(TEMPLATES))
    assert [request["args"]["rung"] for request in studio.requests if request["tool"] in {"media.render", "media.estimate"}] == [
        "preview"
    ] * 2
    assert studio.request("credit.estimate")["args"]["ladder"]["rung"] == "preview"


def test_unavailable_sources_say_nei_and_evidence(studio: Studio) -> None:
    fixture = load(OPTIONS)
    for source in ("site.audit", "competitor.public", "instagram.public_profile", "facebook.page_public", "meta.page_insights"):
        observation = {"source": source, "target": {"platform": "x"}, "question": "current_look"}
        assert denied(studio, fixture, observations=[observation]) == "DMA_SKILL_SOURCE_FORBIDDEN"
    output = studio.run(fixture)
    assert not {"observe.read", "contact.read"} & set(studio.tools())
    assert {"nei.current_look", "nei.competitor_styles", "nei.look_engagement", "nei.logo_file"} <= set(codes(output, "unknown"))
    assert {"look_unread", "competitor_styles_unread", "engagement_unread", "logo_file_off"} <= set(output["limitations"])
    owner_ids = {"fact_name", "fact_colours", "fact_tone", "fact_font", "fact_logo"}
    for proposal in options_of(output):
        payload = proposal["payload"]
        for part in (*payload["paletteNames"], *payload["toneRules"], *payload["exampleLines"]):
            if part["source"] == "OWNER_SAID":
                assert part["evidenceRefs"] and set(part["evidenceRefs"]) <= owner_ids
            else:
                assert part["source"] == "PROPOSED" and part["evidenceRefs"] == []
        assert all(entry["provenance"] == "OWNER_SAID" and entry["observedAt"] for entry in payload["evidence"])
    invented = options_with(
        fixture,
        0,
        paletteNames=[{"name": "Teal", "evidenceIds": ["fact_invented"]}, {"name": "Gold", "evidenceIds": ["fact_colours"]}],
    )
    teal = options_of(studio.run(invented))[0]["payload"]["paletteNames"][0]
    assert teal == {"name": "Teal", "source": "PROPOSED", "evidenceRefs": []}


def test_option_shape_and_empty_side_effects(studio: Studio) -> None:
    output = studio.run(load(OPTIONS))
    options = options_of(output)
    assert len(options) == 3 and {proposal["kind"] for proposal in options} == {"CONTENT"}
    assert len({proposal["payload"]["alternativesKey"] for proposal in options}) == 1
    fields = {
        "type", "title", "mode", "paletteNames", "typeRoles", "toneRules", "logoRule", "exampleLines", "whatChanged", "evidence",
        "limitations", "alternativesKey", "policyVerdict", "modelUsed",
    }  # fmt: skip
    for proposal in options:
        assert fields <= set(proposal["payload"]) and not proposal.get("sideEffects")
    assert output["sideEffects"] == [] and output["status"] == "COMPLETE"
    valid_payloads(output)
    first = options[0]["payload"]
    assert first["paletteNames"][0] == {
        "name": "Deep maroon",
        "hex": "#7B1E3A",
        "source": "OWNER_SAID",
        "evidenceRefs": ["fact_colours"],
    }
    assert "hex" not in first["paletteNames"][1] and first["paletteNames"][2]["source"] == "PROPOSED"
    refresh = studio.run(load(OPTIONS), mode="REFRESH")
    assert {proposal["payload"]["mode"] for proposal in options_of(refresh)} == {"REFRESH"}
    assert denied(studio, load(OPTIONS), mode="MIXED") == "DMA_BR_MODE_INVALID"
    # Fewer than three options with evidence: the rest is a finding, never invented.
    thin = options_with(load(OPTIONS), 2, title="Soft rose")
    repeated = studio.run(thin)
    assert (
        len(options_of(repeated)) == 2 and {"code": "option_repeated"} in repeated["withheld"] and repeated["status"] == "PARTIAL"
    )
    assert kinds(repeated)[-1] == "FINDING" and repeated["proposals"][-1]["payload"]["state"] == "THIN_EVIDENCE"
    bare = options_with(
        load(OPTIONS),
        0,
        paletteNames=[{"name": "Gold"}, {"name": "Cream"}],
        toneRules=[{"text": "Plain"}],
        exampleLines=[{"text": "Plain words"}],
        logoRule={"source": "NONE"},
    )
    assert {"code": "evidence_missing"} in studio.run(bare)["withheld"]
    short = options_with(load(OPTIONS), 0, paletteNames=[{"name": "Gold", "evidenceIds": ["fact_colours"]}])
    assert {"code": "option_invalid"} in studio.run(short)["withheld"]


def test_prompt_layers_pinned(studio: Studio) -> None:
    fixture = load(OPTIONS)
    studio.run(fixture)
    assert studio.request("llm.complete")["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_brand_kit@1"}
    assert (
        denied(studio, fixture, promptLayers={"L3": "domain_beauty_artist", "L4": "skill_brand_kit@1"})
        == "prompt_version_unknown"
    )
    assert denied(studio, fixture, promptLayers={"L4": "skill_brand_kit"}) == "prompt_version_unknown"
    assert denied(studio, fixture, promptLayers={"L2": "x@1", "L4": "skill_brand_kit@1"}) == "prompt_layer_not_skill_owned"


def test_prediction_before_options(studio: Studio) -> None:
    fixture = load(OPTIONS)
    ranged = {
        "metric": "on_brand_share",
        "low": 60,
        "high": 80,
        "unit": "percent",
        "confidence": "low",
        "horizonDays": 30,
        "basisIds": ["fact_tone"],
    }
    with_range = copy.deepcopy(fixture)
    with_range["toolResults"]["llm.complete"]["data"]["json"]["prediction"] = ranged
    output = studio.run(with_range)
    assert kinds(output)[0] == "PREDICTION" and kinds(output)[1:] == ["CONTENT"] * 3
    payload = output["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["horizonDays"], payload["basis"]) == (60, 80, 30, ["fact_tone"])
    for raw, reason in (
        ({**ranged, "low": 70, "high": 70}, "prediction_refused"),
        (
            {"metric": "on_brand_share", "value": 70, "unit": "percent", "confidence": "low", "basisIds": ["fact_tone"]},
            "prediction_refused",
        ),
        ({**ranged, "basisIds": []}, "no_baseline"),
    ):
        changed = copy.deepcopy(fixture)
        changed["toolResults"]["llm.complete"]["data"]["json"]["prediction"] = raw
        refused = studio.run(changed)
        assert "PREDICTION" not in kinds(refused) and reason in refused["limitations"]
    none = studio.run(fixture)
    assert (
        "PREDICTION" not in kinds(none) and "prediction_nei" in none["limitations"] and "nei.prediction" in codes(none, "unknown")
    )


def test_month_1_no_independent_result(studio: Studio) -> None:
    fixture = load(MONTH_1)
    output = studio.run(fixture)
    assert studio.tools() == ["ledger.read", "context.read", "credit.estimate"]
    states = [(proposal["kind"], proposal["payload"]["state"]) for proposal in output["proposals"]]
    assert states == [("FINDING", "NOT_ENOUGH_DATA"), ("FINDING", "DRIFT")]
    drift = output["proposals"][1]["payload"]
    assert drift["proposalId"] == "prop_1" and drift["rules"] == ["colour_off_kit"] and drift["basis"] == "TEXT_ONLY"
    assert drift["evidence"] == [{"id": "prop_1", "provenance": "OBSERVED", "observedAt": "2026-12-20"}]
    assert "LESSON" not in kinds(output) and {"nei.brand_score", "nei.post_look"} <= set(codes(output, "unknown"))
    assert not [key for key, _ in walk(output) if key in {"score", "result", "results"}]
    valid_payloads(output)
    ready = studio.run(fixture, answers={"ledger.read": INDEPENDENT_LEDGER})
    assert studio.tools()[-1] == "llm.complete" and "nei.brand_score" not in codes(ready, "unknown")
    assert [p["payload"]["state"] for p in ready["proposals"]] == ["DRIFT"]
    assert "LESSON" not in kinds(ready)  # the lesson cites a reconciliation the ledger did not return


def test_templates_need_approved_kit(studio: Studio) -> None:
    fixture = load(TEMPLATES)
    for kit in (None, {**fixture["payload"]["kit"], "approved": False}, {"approved": True}):
        output = studio.run(fixture, kit=kit)
        assert studio.steps == [] and output["status"] == "NOT_READY" and output["proposals"] == []
        assert output["ownerMessage"]["ask"] == {"code": "ask.approve_kit"}
    check = load(MONTH_1)
    assert studio.run(check, kit=None)["status"] == "NOT_READY" and studio.steps == []
    assert "TEMPLATE_DRAFT" not in str(studio.run(fixture, kit=None))


def test_no_third_party_logo_or_unnamed_font(studio: Studio) -> None:
    fixture = load(OPTIONS)
    third_party = options_with(
        fixture, 0, logoRule={"source": "THIRD_PARTY", "text": "A famous mark", "evidenceIds": ["fact_logo"]}
    )
    output = studio.run(third_party)
    assert {"code": "logo_not_allowed"} in output["withheld"] and len(options_of(output)) == 2
    ai_made = options_with(fixture, 0, logoRule={"source": "AI_MADE"})
    assert {"code": "logo_not_allowed"} in studio.run(ai_made)["withheld"]
    undescribed = options_with(fixture, 0, logoRule={"source": "OWNER_DESCRIBED", "evidenceIds": ["fact_invented"]})
    assert {"code": "logo_not_allowed"} in studio.run(undescribed)["withheld"]
    roles = options_of(studio.run(fixture))[0]["payload"]["typeRoles"]
    assert roles == [
        {"role": "heading", "fontRef": {"factId": "fact_font", "name": "Lora", "licenceStatus": "not checked"}},
        {"role": "body", "fontRef": None},
    ]
    assert {"code": "font_not_named"} in studio.run(fixture)["withheld"]
    inferred = copy.deepcopy(fixture)
    inferred["toolResults"]["context.read"]["data"]["facts"][3]["provenance"] = "INFERRED"
    assert options_of(studio.run(inferred))[0]["payload"]["typeRoles"][0]["fontRef"] is None
    assert "Arial" not in json.dumps(studio.run(options_with(fixture, 0, typeRoles=[{"role": "heading", "fontFactId": "Arial"}])))


def test_verified_details_never_edited(studio: Studio) -> None:
    fixture = load(OPTIONS)
    for change in ({"factId": "fact_name", "newValue": "Another Name"}, {"factId": "fact_unknown"}):
        output = studio.run(options_with(fixture, 1, factChanges=[change]))
        assert {"code": "verified_fact_edit"} in output["withheld"] and len(options_of(output)) == 2
        assert "Another Name" not in json.dumps(output)
    plain = studio.run(options_with(fixture, 1, factChanges=[{"factId": "fact_tone"}]))
    assert len(options_of(plain)) == 3 and "factChanges" not in json.dumps(plain)


def test_ai_logo_request_is_not_available(studio: Studio) -> None:
    for name, operation in ((AI_LOGO, None), (TEMPLATES, "BUILD_BRAND_TEMPLATES")):
        fixture = load(name)
        output = studio.run(fixture, logoRequest="AI_MADE")
        assert (
            studio.steps == [] and kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_AVAILABLE"
        )
        assert "ai_logo_off" in output["limitations"] and "limit.ai_logo_not_available" in codes(output, "unknown")
        assert operation is None or fixture["operation"] == operation
        valid_payloads(output)


def test_templates_after_approval(studio: Studio) -> None:
    fixture = load(TEMPLATES)
    output = studio.run(fixture)
    assert studio.tools() == [
        "context.read", "credit.estimate", "media.estimate", "llm.complete", "media.render", "policy.check",
    ]  # fmt: skip
    credit, render = studio.request("credit.estimate")["args"], studio.request("media.render")["args"]
    assert credit["items"] == [{"componentId": "model.mid", "units": 1}, {"componentId": "media.image", "units": 5}]
    assert credit["ladder"] == {
        "rung": "preview",
        "approvedSketchArtifactId": fixture["payload"]["kit"]["artifactId"],
        "retryNumber": 0,
    }
    assert (render["rung"], render["kind"], render["count"]) == ("preview", "image", 5)
    assert render["rights"] == {"usesPersonLikeness": False, "likenessConsentId": None}
    assert all(request["args"].get("rung") != "final" for request in studio.requests)
    templates = [proposal["payload"] for proposal in output["proposals"]]
    assert [entry["templateType"] for entry in templates] == ["post", "story", "reel_cover", "card", "flyer"]
    assert all(entry["kitRef"] == "kit_maroon_gold" and entry["policyVerdict"] == "PASS" for entry in templates)
    assert [entry["previewHandles"] for entry in templates] == [
        [{"assetId": f"ast_{n}", "digest": f"sha256:d{n}"}] for n in range(1, 6)
    ]
    dump = json.dumps(output)
    assert "costRupees" not in dump and "vendor" not in dump and "width" not in dump and output["status"] == "COMPLETE"
    valid_payloads(output)
    # A media error word becomes a plain limitation; the templates still stand.
    for answer, word in (
        ({"status": "REFUSED", "data": {}, "errorCode": "safety_unavailable"}, "safety_unavailable"),
        ({"status": "OK", "data": {"state": "FAILED", "errorCode": "label_failed"}}, "label_failed"),
        ({"status": "REFUSED", "data": {}, "errorCode": "The vendor says: quota 7 reached"}, "media_error"),
        ({"status": "OK", "data": {"state": "READY", "assets": []}}, "media_empty"),
    ):
        failed = studio.run(fixture, answers={"media.render": answer})
        assert (
            word in failed["limitations"] and len(failed["proposals"]) == 5 and "previewHandles" not in str(failed["proposals"])
        )
        assert {"code": word} in [
            item["params"] for item in failed["ownerMessage"]["unknown"] if item["code"] == "limit.sample_not_made"
        ]
    # No sample without an estimate, none without the kit artifact, nothing when the credit guard says stop.
    unpriced = studio.run(
        fixture, answers={"media.estimate": {"status": "REFUSED", "data": {}, "errorCode": "ladder_not_satisfied"}}
    )
    assert (
        "media.render" not in studio.tools() and "estimate_missing" in unpriced["limitations"] and len(unpriced["proposals"]) == 5
    )
    no_artifact = copy.deepcopy(fixture["payload"]["kit"])
    del no_artifact["artifactId"]
    bare = studio.run(fixture, kit=no_artifact)
    assert not {"media.estimate", "media.render"} & set(studio.tools()) and "kit_artifact_missing" in bare["limitations"]
    for decision in ("DENY", "NEEDS_OWNER_YES"):
        stopped = studio.run(fixture, answers={"credit.estimate": {"status": "OK", "data": {"decision": decision}}})
        assert (
            stopped["proposals"] == [] and "llm.complete" not in studio.tools() and "cost_not_cleared" in stopped["limitations"]
        )
    no_samples = studio.run(fixture, samples=0)
    assert (
        not {"media.estimate", "media.render"} & set(studio.tools()) and "kit_artifact_missing" not in no_samples["limitations"]
    )


def test_templates_checks_refuse_what_is_not_the_kit(studio: Studio) -> None:
    fixture = load(TEMPLATES)
    model = fixture["toolResults"]["llm.complete"]["data"]["json"]["templates"]
    model[0]["layoutText"] = "A teal band with a gold logo"
    model[1]["layoutText"] = "Guaranteed bookings in a cream frame"
    model[2]["templateType"] = "poster"
    model.append(dict(model[3]))
    model[3]["safeAreas"] = []
    output = studio.run(fixture, templates=["post", "story", "reel_cover", "card", "flyer"])
    assert [entry["code"] for entry in output["withheld"]] == ["colour_not_kit", "claim_banned", "template_invalid"]
    held = studio.run(fixture, answers={"policy.check": {"status": "OK", "data": {"verdict": "BLOCK"}}})
    assert held["proposals"] == [] and "policy_held" in held["limitations"]
    unchecked = studio.run(fixture, answers={"policy.check": {"status": "REFUSED", "data": {}, "errorCode": "not_enabled"}})
    assert "claims_unchecked" in unchecked["limitations"] and all(
        p["payload"]["policyVerdict"] is None for p in unchecked["proposals"]
    )
    assert denied(studio, load(TEMPLATES), samples=9) == "DMA_BR_SAMPLES_INVALID"
    narrowed = studio.run(load(TEMPLATES), templates=["post", "story"], samples=0)
    assert [p["payload"]["templateType"] for p in narrowed["proposals"]] == ["post", "story"]


def test_consistency_check_is_text_only(studio: Studio) -> None:
    fixture = load(MONTH_1)
    items = fixture["payload"]["items"]
    items[1]["briefColours"] = ["Deep maroon", "Teal"]
    items.append({"id": "prop_3", "text": "A cheap offer for brides", "observedAt": "2026-12-20"})
    items.append({"id": "prop_4", "text": "Undated proposal in teal"})
    output = studio.run(fixture)
    drift = {p["payload"]["proposalId"]: p["payload"]["rules"] for p in output["proposals"] if p["payload"]["state"] == "DRIFT"}
    assert drift == {"prop_1": ["colour_off_kit"], "prop_2": ["colour_off_kit"], "prop_3": ["word_avoided"]}
    assert all(p["payload"]["basis"] == "TEXT_ONLY" for p in output["proposals"] if p["payload"]["state"] == "DRIFT")
    assert "nei.post_look" in codes(output, "unknown") and codes(output, "options") == ["option.fix", "option.ignore"]
    assert "image" not in json.dumps(output["proposals"]).lower()
    clean = copy.deepcopy(load(MONTH_1))
    clean["payload"]["items"] = clean["payload"]["items"][1:]
    ok = studio.run(clean)
    assert [p["payload"]["state"] for p in ok["proposals"]] == ["NOT_ENOUGH_DATA"] and ok["ownerMessage"]["nextStep"] == {
        "code": "drift.none_found"
    }
    assert codes(ok, "options") == []


def test_three_options_from_owner_words_and_structure(studio: Studio) -> None:
    output = studio.run(load(OPTIONS))
    assert studio.tools() == ["context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"]
    assert len(options_of(output)) == 3 and kinds(output) == ["CONTENT"] * 3
    assert {"nei.current_look", "nei.competitor_styles"} <= set(codes(output, "unknown")) and output["ownerMessage"][
        "ask"
    ] is None
    # Every operation without owner facts: NOT_READY, one question, no proposal; the message stays the closed structure.
    gated = [
        studio.run(load(NO_FACTS)),
        studio.run(load(TEMPLATES), answers={"context.read": EMPTY_CONTEXT}),
        studio.run(load(MONTH_1), answers={"context.read": EMPTY_CONTEXT}),
    ]
    for result in [*gated, output]:
        message = result["ownerMessage"]
        assert set(message) == {"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"}
        assert message["ask"] is None or isinstance(message["ask"], dict)
        assert find_owner_prose(result) == []
        assert (
            "costRupees" not in json.dumps(result) and "₹" not in json.dumps(result) and "rupee" not in json.dumps(result).lower()
        )
    for result in gated:
        assert result["status"] == "NOT_READY" and result["proposals"] == []
        assert result["ownerMessage"]["ask"] == {"code": "ask.business_facts"}
    asked = studio.run(
        load(OPTIONS),
        answers={
            "context.read": {
                "status": "OK",
                "data": {
                    "facts": [
                        {
                            "id": "fact_tone",
                            "key": "tone",
                            "value": "warm",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-03",
                        }
                    ],
                    "profile": [],
                    "brand": [],
                    "approved_offers": [],
                },
            }
        },
    )
    assert asked["ownerMessage"]["ask"] == {"code": "ask.colours_or_logo"}


def test_claims_and_unchecked_text_in_options(studio: Studio) -> None:
    fixture = load(OPTIONS)
    claim = options_with(fixture, 0, exampleLines=[{"text": "The best bridal look, guaranteed", "evidenceIds": ["fact_tone"]}])
    assert {"code": "claim_banned"} in studio.run(claim)["withheld"]
    held = studio.run(fixture, answers={"policy.check": {"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER"}}})
    assert held["proposals"] == [] and "policy_held" in held["limitations"]
    unchecked = studio.run(fixture, answers={"policy.check": {"status": "REFUSED", "data": {}, "errorCode": "not_enabled"}})
    assert all("claims_unchecked" in p["payload"]["limitations"] for p in options_of(unchecked))
    assert "limit.claims_unchecked" in codes(unchecked, "unknown")
    down = studio.run(fixture, answers={"llm.complete": {"status": "ERROR", "data": {}, "errorCode": "model_unavailable"}})
    assert down["proposals"] == [] and down["limitations"] == ["model_unavailable"]
    none = copy.deepcopy(fixture)
    none["toolResults"]["llm.complete"]["data"]["json"]["options"] = ["not an option"]
    empty = studio.run(none)
    assert options_of(empty) == [] and "policy.check" not in studio.tools() and empty["status"] == "PARTIAL"
    for decision in ("DENY", "NEEDS_OWNER_YES"):
        stopped = studio.run(fixture, answers={"credit.estimate": {"status": "OK", "data": {"decision": decision}}})
        assert stopped["proposals"] == [] and "llm.complete" not in studio.tools()


def test_on_brand_answer_is_owner_said_and_applied_by_hand(studio: Studio) -> None:
    fixture = load(MONTH_1)
    asked = studio.run(fixture)
    assert asked["ownerMessage"]["ask"] == {"code": "ask.on_brand"} and "limit.apply_by_hand" in codes(asked, "unknown")
    answer = {"id": "ans_1", "answer": "partly", "observedAt": "2026-12-21"}
    output = studio.run(fixture, onBrandAnswer=answer)
    recorded = next(p["payload"] for p in output["proposals"] if p["payload"]["state"] == "OWNER_ANSWER")
    assert (recorded["provenance"], recorded["independent"], recorded["reconcilesPrediction"], recorded["answer"]) == (
        "OWNER_SAID",
        False,
        False,
        "partly",
    )
    assert recorded["evidence"] == [{"id": "ans_1", "provenance": "OWNER_SAID", "observedAt": "2026-12-21"}]
    assert output["ownerMessage"]["ask"] is None and "owner.on_brand_answer" in codes(output, "observed")
    assert "LESSON" not in kinds(output) and "PREDICTION" not in kinds(output)
    valid_payloads(output)
    assert "INDEPENDENT" not in json.dumps(output)
    ready = studio.run(fixture, onBrandAnswer=answer, answers={"ledger.read": INDEPENDENT_LEDGER})
    assert "LESSON" not in kinds(ready) and any(p["payload"]["state"] == "OWNER_ANSWER" for p in ready["proposals"])
    ignored = studio.run(fixture, onBrandAnswer={"id": "ans_2", "answer": "maybe", "observedAt": "2026-12-21"})
    assert ignored["ownerMessage"]["ask"] == {"code": "ask.on_brand"}
    for name in (OPTIONS, TEMPLATES):
        assert "limit.apply_by_hand" in codes(studio.run(load(name)), "unknown")


def test_check_stops_when_the_read_back_cannot_run(studio: Studio) -> None:
    fixture = load(MONTH_1)
    down = studio.run(
        fixture,
        answers={
            "ledger.read": INDEPENDENT_LEDGER,
            "llm.complete": {"status": "ERROR", "data": {}, "errorCode": "model_unavailable"},
        },
    )
    assert "limit.read_back_stopped" in codes(down, "unknown") and "model_unavailable" in down["limitations"]
    denied_credit = studio.run(
        fixture,
        answers={
            "ledger.read": INDEPENDENT_LEDGER,
            "credit.estimate": {"status": "REFUSED", "data": {"decision": "DENY"}, "errorCode": "x"},
        },
    )
    assert denied_credit["proposals"] == [] and "cost_not_cleared" in denied_credit["limitations"]


def test_direct_form_and_credentials() -> None:
    fixture = load(OPTIONS)
    names = {
        "context.read": "context",
        "ledger.read": "ledger",
        "credit.estimate": "credit",
        "llm.complete": "model",
        "policy.check": "policy",
    }
    supplied = {name: tool_result({"id": tool}, fixture["toolResults"][tool]) for tool, name in names.items()}
    output = OPERATIONS[(SKILL_ID, "PROPOSE_BRAND_KIT_OPTIONS")]({**fixture["payload"], "toolResults": supplied})
    assert len(options_of(output)) == 3
    secret = "api" + "_key: " + "y" * 20
    with pytest.raises(SkillInputDenied, match="DMA_CREDENTIAL_REFUSED"):
        OPERATIONS[(SKILL_ID, "PROPOSE_BRAND_KIT_OPTIONS")]({**fixture["payload"], "note": secret})
    with pytest.raises(SkillInputDenied, match="DMA_BR_CHANNEL_INVALID"):
        OPERATIONS[(SKILL_ID, "PROPOSE_BRAND_KIT_OPTIONS")]({**fixture["payload"], "channel": "sms"})


def _with_fact(fixture: dict[str, Any], fact_id: str, **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    facts = changed["toolResults"]["context.read"]["data"]["facts"]
    next(fact for fact in facts if fact["id"] == fact_id).update(changes)
    return changed


def _claim_line(fixture: dict[str, Any], text: str, **extra: Any) -> dict[str, Any]:
    return options_with(fixture, 0, exampleLines=[{"text": text, "evidenceIds": ["fact_tone"]}], **extra)


def test_wc229_p16_a_certification_the_option_states_is_declared_with_only_the_support_the_owner_facts_give(
    studio: Studio,
) -> None:
    fixture = _with_fact(load(OPTIONS), "fact_tone", value="We are ISO certified and proud of it")
    output = studio.run(_claim_line(fixture, "Proudly ISO certified bridal care"))
    valid_payloads(output)
    first = options_of(output)[0]["payload"]
    assert first["claims"] == [
        {
            "kind": "CERTIFICATION",
            "text": "Proudly ISO certified bridal care",
            "evidence": [{"ref": "fact_tone", "basis": "OWNER_SAID"}],
        }
    ]
    # The other two options state none, so they carry no claims at all.
    assert all("claims" not in proposal["payload"] for proposal in options_of(output)[1:])


def test_wc229_p16_a_verified_document_fact_is_a_document_and_the_model_cannot_upgrade_the_basis(studio: Studio) -> None:
    fixture = _with_fact(load(OPTIONS), "fact_tone", value="ISO 9001 certificate on file", key="certificate", state="VERIFIED")
    output = studio.run(
        _claim_line(
            fixture,
            "ISO certified care",
            claims=[
                {
                    "kind": "CERTIFICATION",
                    "text": "ISO certified",
                    "evidenceIds": ["fact_tone", "fact_unknown"],
                    "basis": "DOCUMENT",
                }
            ],
        )
    )
    first = options_of(output)[0]["payload"]
    assert first["claims"] == [
        {"kind": "CERTIFICATION", "text": "ISO certified", "evidence": [{"ref": "fact_tone", "basis": "DOCUMENT"}]}
    ]
    unverified = _with_fact(load(OPTIONS), "fact_tone", value="ISO 9001 certificate on file", key="certificate", state="STATED")
    assert (
        options_of(studio.run(_claim_line(unverified, "ISO certified care")))[0]["payload"]["claims"][0]["evidence"][0]["basis"]
        == "OWNER_SAID"
    )


def test_wc229_p16_a_claim_with_no_facts_behind_it_is_declared_without_evidence_and_a_malformed_declaration_withholds_the_option(
    studio: Studio,
) -> None:
    output = studio.run(_claim_line(load(OPTIONS), "Authorised service partner for bridal care"))
    assert options_of(output)[0]["payload"]["claims"] == [
        {"kind": "CERTIFICATION", "text": "Authorised service partner for bridal care", "evidence": []}
    ]
    broken = studio.run(_claim_line(load(OPTIONS), "Gentle care", claims=[{"kind": "MAGIC", "text": "x", "evidenceIds": []}]))
    assert {"code": "claim_invalid"} in broken["withheld"] and len(options_of(broken)) == 2
