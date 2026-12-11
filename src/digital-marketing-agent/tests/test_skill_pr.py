"""WC218 skill PR (print and offline collateral): the four operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §6 of Skill PR (SK-PR-R001 to SK-PR-R016)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R172 to WC218-R187
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave6f_replay import (
    Wave6F,
    build_wave6f,
    codes,
    kinds,
    load,
    load_fragment,
    print_presets,
    schema_path,
    strings,
    types,
    walk,
)

from digital_marketing import skill_print_collateral
from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_print_collateral import OPERATIONS, SKILL_ID
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

PLAN = "skill-pr-pr-plan-card-and-flyer.json"
NO_KIT = "skill-pr-pr-no-kit.json"
HANDOVER = "skill-pr-pr-handover-not-print-ready.json"
HELD = "skill-pr-pr-extra-discount-held.json"
MONTH_1 = "skill-pr-pr-month-1-owner-count-only.json"
OPERATION_NAMES = {"PROPOSE_PRINT_PLAN", "DESIGN_PRINT_PIECE", "PREPARE_PRINT_HANDOVER", "REVIEW_PRINT_RESULTS"}
PHASES = {
    "PROPOSE_PRINT_PLAN": ["O", "I", "E", "S", "A"],
    "DESIGN_PRINT_PIECE": ["I", "E", "A"],
    "PREPARE_PRINT_HANDOVER": ["E", "A"],
    "REVIEW_PRINT_RESULTS": ["O", "I", "E", "M"],
}
BLOCKERS = ("label_failed", "quarantined", "scan_blocked", "safety_unavailable")
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_pr_1", "provenance": "OBSERVED", "observedAt": "2026-12-05", "metric": "traced_enquiries", "value": 4}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_pr_1", "provenance": "OBSERVED", "observedAt": "2026-12-08"}],
    },
}
BRIEF_ID = "11111111-1111-4111-8111-111111111111"
SKETCH_ID = "22222222-2222-4222-8222-222222222222"
PREVIEW_ID = "33333333-3333-4333-8333-333333333333"
APPROVED = {
    "brief": {"artifactId": BRIEF_ID, "digest": "a1" * 32},
    "sketch": {"artifactId": SKETCH_ID, "digest": "b2" * 32},
    "preview": {"artifactId": PREVIEW_ID, "digest": "c3" * 32},
}
PIECE = {
    "pieceRef": "flyer_bride",
    "type": "flyer",
    "copy": "Free eyebrow shaping with a bridal trial",
    "codeWord": "BRIDE",
}


@pytest.fixture
def wave6f(monkeypatch: pytest.MonkeyPatch) -> Wave6F:
    return build_wave6f(monkeypatch)


def model_of(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def with_model(fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    model_of(changed).update(changes)
    return changed


def plan_fixture() -> dict[str, Any]:
    """The day 1 replay with a ledger that has a baseline and a prediction, so the prediction row has something to range over."""
    fixture = load(PLAN)
    fixture["toolResults"]["ledger.read"] = LEDGER_READY
    model_of(fixture)["prediction"] = {
        "metric": "traced_enquiries",
        "low": 3,
        "high": 9,
        "unit": "enquiries",
        "confidence": "low",
        "horizonDays": 30,
        "basisIds": ["ledger_pr_1"],
    }
    return fixture


def design_fixture(rung: str = "sketch", **piece: Any) -> dict[str, Any]:
    """One piece at one rung with the size confirmed with the printer; the preview and final carry the platform's render result."""
    fixture: dict[str, Any] = {
        "skillId": SKILL_ID,
        "operation": "DESIGN_PRINT_PIECE",
        "payload": {
            "language": "en-IN",
            "domain": "beauty artist",
            "asOf": "2026-12-11",
            "rung": rung,
            "printPresets": print_presets(),
            "sizeConfirmed": {"sizeId": "A5", "confirmedWithPrinter": True},
            "piece": {**PIECE, **piece},
            "approved": copy.deepcopy(APPROVED),
        },
        "toolResults": {
            "context.read": {
                "status": "OK",
                "data": {
                    "brand": [
                        {
                            "id": "brand_palette",
                            "key": "palette",
                            "value": "warm gold and cream",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-02",
                        },
                        {
                            "id": "brand_style",
                            "key": "style",
                            "value": "style_anchor_v2",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-02",
                        },
                    ],
                    "approved_offers": [
                        {
                            "id": "offer_1",
                            "key": "offer",
                            "text": PIECE["copy"],
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-03",
                        }
                    ],
                },
            },
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "llm.complete": {
                "status": "OK",
                "data": {"modelUsed": "mid-1", "json": {"layout": ["logo_top", "offer_centre", "code_word_bottom"]}},
            },
            "media.estimate": {"status": "OK", "data": {"estimateId": "est_print_1"}},
            "policy.check": {"status": "OK", "data": {"verdict": "ALLOW", "ruleSetVersion": "offer_terms@1"}},
            "media.render": {
                "status": "OK",
                "data": {
                    "state": "READY",
                    "jobId": "job_print_1",
                    "retriesUsed": 0,
                    "assets": [
                        {"assetId": "asset_flyer_1", "digest": "d4" * 32, "width": 1080, "height": 1528, "labelState": "applied"}
                    ],
                },
            },
        },
    }
    return fixture


def with_results(fixture: dict[str, Any], **answers: Any) -> dict[str, Any]:
    changed = copy.deepcopy(fixture)
    changed["toolResults"].update({name.replace("__", ":").replace("_", "."): value for name, value in answers.items()})
    return changed


def held_fixture() -> dict[str, Any]:
    """The held-copy replay with the platform's presets and the owner's size confirmation, which the hand-authored fixture leaves out."""
    fixture = load(HELD)
    fixture["payload"].update({"printPresets": print_presets(), "sizeConfirmed": {"sizeId": "A5", "confirmedWithPrinter": True}})
    return fixture


def everything() -> list[dict[str, Any]]:
    return [
        plan_fixture(), load(NO_KIT), design_fixture(), design_fixture("preview"), design_fixture("final"), load(HANDOVER), held_fixture(),
        load(MONTH_1),
    ]  # fmt: skip


def denied(wave6f: Wave6F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave6f.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def test_operations_declared_image_only(wave6f: Wave6F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    declared = {entry["operation"]: entry for entry in load_fragment(SKILL_ID)["declarations"]}
    assert set(declared) == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        assert declared[operation]["phases"] == PHASES[operation]
        tools = set(wave6f.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert "observe.read" not in tools and "contact.read" not in tools
        assert ("media.render" in tools) == (operation == "DESIGN_PRINT_PIECE")
        builder = ToolRequestBuilder(wave6f.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    builder = ToolRequestBuilder(wave6f.declarations, SKILL_ID, "1.0.0", "REVIEW_PRINT_RESULTS")
    with pytest.raises(ToolNotDeclaredError):
        builder("media.render", {}, "media_image", "not declared", False, "x")
    block = load_fragment(SKILL_ID)["block"]
    assert block["catalogueCodes"] == ["PR"]
    assert {("CONTENT", "PRINT_PLAN"), ("CONTENT", "PRINT_DESIGN"), ("CONTENT", "PRINT_HANDOVER")} <= {
        (entry["kind"], entry["payloadType"]) for entry in block["proposalTypes"]
    }
    # The one render the skill builds is an image, with no person's likeness.
    wave6f.run(design_fixture("final"))
    render = wave6f.of("media.render")[0]["args"]
    assert render["kind"] == "image" and render["rights"] == {"usesPersonLikeness": False, "likenessConsentId": None}


def test_unavailable_sources_say_nei_and_evidence(wave6f: Wave6F) -> None:
    named = ["google.place_public", "printer.prices", "local.print_shops"]
    for fixture in (plan_fixture(), load(HANDOVER), load(MONTH_1)):
        wave6f.run(fixture, observations=named)
        assert "observe.read" not in wave6f.tools()
    output = wave6f.run(plan_fixture(), observations=named)
    assert {"nei.places_where_print_works", "nei.printer_prices"} <= set(codes(output, "unknown"))
    assert codes(output, "unknown").count("source.not_observable_yet") == len(named)
    review = wave6f.run(load(MONTH_1), observations=named)
    assert "source_not_observable" in review["limitations"]
    plan = output["proposals"][-1]["payload"]
    assert plan["evidence"] and all(entry["provenance"] and entry["observedAt"] for entry in plan["evidence"])
    cited = {entry["id"] for entry in plan["evidence"]}
    assert cited <= {"offer_1", "fact_qty1", "brand_palette", "brand_style"}
    uncited = wave6f.run(with_model(plan_fixture(), evidenceIds=["fact_unknown"]))
    assert uncited["proposals"] == [] and "no_piece" not in uncited["limitations"] and "plan_withheld" in uncited["limitations"]


def test_plan_shape_and_owner_quantities(wave6f: Wave6F) -> None:
    output = wave6f.run(plan_fixture())
    assert types(output) == ["PREDICTION_RANGE", "PRINT_PLAN"] and output["sideEffects"] == []
    plan = output["proposals"][1]["payload"]
    assert [piece["codeWord"] for piece in plan["pieces"]] == ["GLOW", "BRIDE"]
    assert [piece["type"] for piece in plan["pieces"]] == ["visiting_card", "flyer"]
    card, flyer = plan["pieces"]
    assert card["quantityRef"] == "fact_qty1" and card["quantityProvenance"] == "OWNER_SAID"
    assert "quantityRef" not in flyer and "quantityProvenance" not in flyer
    assert plan["offerRef"] == "offer_1" and plan["policyVerdict"] == "ALLOW" and plan["heldForOwner"] is False
    assert plan["counselStatus"] == "NOT_REVIEWED" and plan["counselDefault"] == "STRICT"
    assert plan["presetsVersion"] is None and "presets_missing" in plan["limitations"]
    assert {"no_order_path", "no_qr_image"} <= set(plan["limitations"])
    # A quantity the owner did not say is dropped, never kept; a number written in the plan is never a quantity.
    for ref in ("fact_made_up", "200", 200):
        made_up = plan_fixture()
        model_of(made_up)["pieces"][0]["quantityRef"] = ref
        refused = wave6f.run(made_up)
        assert "quantityRef" not in refused["proposals"][1]["payload"]["pieces"][0]
        assert {"code": "quantity_not_owner"} in refused["withheld"]
    inferred = plan_fixture()
    inferred["toolResults"]["context.read"]["data"]["facts"][0]["provenance"] = "INFERRED"
    assert "quantityRef" not in wave6f.run(inferred)["proposals"][1]["payload"]["pieces"][0]
    # Incomplete pieces and a repeated code word are withheld; at most four pieces are kept.
    messy = plan_fixture()
    model_of(messy)["pieces"] = [
        {"type": "poster", "placement": "wall", "codeWord": "AAA"},
        {"type": "flyer", "placement": "wall", "codeWord": "x"},
        {"type": "flyer", "placement": "wall", "codeWord": "BRIDE"},
        {"type": "banner", "placement": "shop_front", "codeWord": "bride"},
        {"type": "flyer", "placement": "wall", "codeWord": "LATE"},
    ]
    kept = wave6f.run(messy)
    assert [piece["codeWord"] for piece in kept["proposals"][1]["payload"]["pieces"]] == ["BRIDE"]
    assert {"code": "piece_incomplete"} in kept["withheld"] and {"code": "code_word_repeated"} in kept["withheld"]
    many = plan_fixture()
    model_of(many)["pieces"] = [{"type": "flyer", "placement": "wall", "codeWord": f"CODE{n}"} for n in range(6)]
    assert len(wave6f.run(many)["proposals"][1]["payload"]["pieces"]) == 4
    for names in ("pieces", "evidence"):
        empty = plan_fixture()
        model_of(empty)["pieces" if names == "pieces" else "evidenceIds"] = []
        withheld = wave6f.run(empty)
        assert withheld["proposals"] == [] and withheld["status"] == "PARTIAL" and "plan_withheld" in withheld["limitations"]


def test_plan_with_presets_lists_size_options_from_the_rule_set(wave6f: Wave6F) -> None:
    output = wave6f.run(plan_fixture(), printPresets=print_presets())
    plan = output["proposals"][1]["payload"]
    products = print_presets()["products"]
    assert plan["presetsVersion"] == print_presets()["version"] and "presets_missing" not in plan["limitations"]
    for piece in plan["pieces"]:
        assert piece["sizeOptions"] == sorted(products[piece["type"]]["sizes"])
    # A policy answer that holds the offer terms holds the plan for the owner and the plan says its claims are unchecked.
    held = with_results(plan_fixture(), policy_check={"status": "OK", "data": {"verdict": "HOLD_FOR_OWNER"}})
    output = wave6f.run(held)
    plan = output["proposals"][1]["payload"]
    assert plan["heldForOwner"] is True and plan["policyVerdict"] is None and "claims_unchecked" in output["limitations"]
    assert codes(output, "unknown")[0] == "limit.claims_unchecked"
    # No offer, no policy call: the plan is not held.
    no_offer = plan_fixture()
    model_of(no_offer)["offerRef"] = "offer_unknown"
    wave6f.run(no_offer)
    assert "policy.check" not in wave6f.tools()


def test_prompt_layers_pinned(wave6f: Wave6F) -> None:
    for fixture in everything():
        wave6f.run(fixture)
        for request in wave6f.of("llm.complete"):
            layers = request["args"]["promptLayers"]
            assert layers == {"L3": "domain_beauty_artist@1", "L4": "skill_print_collateral@1"}
            assert "L1" not in layers and "L2" not in layers
            assert re.fullmatch(r"operation=[A-Z_]+(; [A-Za-z]+=[A-Za-z0-9_.:-]+)*", request["args"]["input"]["text"])
    fixture = plan_fixture()
    assert denied(wave6f, fixture, promptLayers={"L4": "skill_print_collateral"}) == "prompt_version_unknown"
    assert denied(wave6f, fixture, promptLayers={"L3": "domain"}) == "prompt_version_unknown"
    assert denied(wave6f, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave6f, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    wave6f.run(fixture, promptLayers={"L4": "skill_print_collateral@2"})
    assert wave6f.of("llm.complete")[0]["args"]["promptLayers"]["L4"] == "skill_print_collateral@2"


def test_prediction_before_plan(wave6f: Wave6F) -> None:
    output = wave6f.run(plan_fixture())
    assert types(output) == ["PREDICTION_RANGE", "PRINT_PLAN"]
    prediction = output["proposals"][0]["payload"]
    assert (prediction["low"], prediction["high"], prediction["unit"], prediction["horizonDays"]) == (3, 9, "enquiries", 30)
    assert (
        prediction["metric"] == "traced_enquiries"
        and prediction["confidence"] == "low"
        and prediction["basis"] == ["ledger_pr_1"]
    )
    assert prediction["skillId"] == SKILL_ID and prediction["operation"] == "PROPOSE_PRINT_PLAN"
    single = plan_fixture()
    model_of(single)["prediction"] = {
        "metric": "traced_enquiries",
        "low": 5,
        "unit": "enquiries",
        "confidence": "low",
        "basisIds": ["ledger_pr_1"],
    }
    refused = wave6f.run(single)
    assert types(refused) == ["PRINT_PLAN"] and {"code": "prediction_refused"} in refused["withheld"]
    no_basis = plan_fixture()
    model_of(no_basis)["prediction"]["basisIds"] = ["ledger_unknown"]
    assert types(wave6f.run(no_basis)) == ["PRINT_PLAN"]
    thin = with_results(plan_fixture(), ledger_read={"status": "OK", "data": {"status": "not_enough_data"}})
    output = wave6f.run(thin)
    assert (
        types(output) == ["PRINT_PLAN"]
        and "nei.prediction" in codes(output, "unknown")
        and "prediction_nei" in output["limitations"]
    )


def test_month_1_owner_count_replay(wave6f: Wave6F) -> None:
    output = wave6f.run(load(MONTH_1))
    assert wave6f.first_step_tools()[0] == "ledger.read"
    assert "LESSON" not in kinds(output) and kinds(output) == ["FINDING", "FINDING"]
    assert [proposal["payload"]["state"] for proposal in output["proposals"]] == ["NOT_ENOUGH_DATA", "OWNER_COUNT"]
    owned = output["proposals"][1]["payload"]
    assert owned["count"] == 7 and owned["source"] == "OWNER_SAID" and owned["evidence"][0]["id"] == "fact_redeemed"
    assert codes(output, "observed") == ["owner.count_told"] and output["ownerMessage"]["observed"][0]["evidenceRefs"] == [
        "fact_redeemed"
    ]
    assert {"nei.not_enough_data", "nei.which_piece_brought_them", "nei.code_reader"} <= set(codes(output, "unknown"))
    ready = copy.deepcopy(load(MONTH_1))
    ready["toolResults"]["ledger.read"] = LEDGER_READY
    model_of(ready).update(
        {
            "lessons": [
                {
                    "text": "Keep the card at the counter",
                    "hypothesis": "cards at the counter help",
                    "outcome": "more codes",
                    "reconciliationId": "recon_pr_1",
                }
            ]
        }
    )
    assert "LESSON" in kinds(wave6f.run(ready))
    sourced = wave6f.run(load(MONTH_1), observations=["print.shop_data"])
    assert "source_not_observable" in sourced["limitations"] and "observe.read" not in wave6f.tools()


def test_handover_not_print_ready_replay(wave6f: Wave6F) -> None:
    output = wave6f.run(load(HANDOVER), printPresets=print_presets(), printerName="Local press")
    assert kinds(output) == ["CONTENT"] and types(output) == ["PRINT_HANDOVER"] and output["sideEffects"] == []
    handover = output["proposals"][0]["payload"]
    assert handover["recipient"] == "owner" and handover["nothingOrdered"] is True and handover["printerContacted"] is False
    assert [design["assetId"] for design in handover["designs"]] == ["asset_card_1", "asset_banner_1"]
    assert {"printer_price", "trim_size", "file_format", "print_readiness", "printer_margin"} <= set(handover["notKnown"])
    card, banner = handover["printerBrief"]
    assert card["quantity"] == 200 and card["quantityProvenance"] == "OWNER_SAID" and "quantity" not in banner
    assert card["printerNamed"] == "Local press"
    assert set(handover) >= {"designs", "printerBrief", "notKnown"} and not [
        key for key, _ in walk(handover) if re.search(r"url|uri|href|path|order(?!ed)", key, re.I)
    ]
    assert not [text for text in strings(output) if re.search(r"https?://|/|\\", text)]
    assert wave6f.tools() == ["context.read", "credit.estimate", "llm.complete"] or set(wave6f.tools()) <= {
        "context.read",
        "credit.estimate",
        "llm.complete",
    }
    assert {"nei.printer_price", "nei.print_readiness"} <= set(codes(output, "unknown"))
    # A handle that holds a URL, a path or an amount is refused; nothing else is passed on.
    for field, value in (("url", "https://example.invalid/a"), ("path", "/files/a"), ("cost", 5)):
        refused = load(HANDOVER)
        refused["payload"]["approvedDesigns"][0][field] = value
        result = wave6f.run(refused)
        assert [design["assetId"] for design in result["proposals"][0]["payload"]["designs"]] == ["asset_banner_1"]
        assert result["status"] == "PARTIAL" and {"code": "handle_refused"} in result["withheld"]
    empty = wave6f.run(load(HANDOVER), approvedDesigns=[])
    assert empty["status"] == "NOT_READY" and empty["proposals"] == [] and wave6f.requests == []
    only_bad = load(HANDOVER)
    only_bad["payload"]["approvedDesigns"] = [{**only_bad["payload"]["approvedDesigns"][0], "url": "https://example.invalid/a"}]
    assert wave6f.run(only_bad)["withheld"] == [{"code": "handle_refused"}]
    assert denied(wave6f, load(HANDOVER), approvedDesigns=[{}] * 7) == "DMA_PR_DESIGNS_INVALID"
    assert denied(wave6f, load(HANDOVER), approvedDesigns="x") == "DMA_PR_DESIGNS_INVALID"


def test_handover_note_is_screened(wave6f: Wave6F) -> None:
    ok = wave6f.run(load(HANDOVER))
    assert ok["proposals"][0]["payload"]["note"] == "Ask your printer to confirm the size first."
    for note in ("Real customers say it is great", "Pay Rs 500 to the printer", "Guaranteed best price"):
        fixture = with_model(load(HANDOVER), note=note)
        assert wave6f.run(fixture)["proposals"][0]["payload"]["note"] is None, note
    unavailable = with_results(load(HANDOVER), credit_estimate={"status": "OK", "data": {"decision": "DENY"}})
    assert wave6f.run(unavailable)["proposals"][0]["payload"]["note"] is None
    no_kit = with_results(load(HANDOVER), context_read={"status": "OK", "data": {"brand": [], "facts": []}})
    assert wave6f.run(no_kit)["status"] == "NOT_READY"


def test_never_claims_print_ready(wave6f: Wave6F) -> None:
    claim = re.compile(
        r"print[- ]?ready|ready (?:to|for) print|print resolution|\b300\s*dpi|\bdpi\b|\bcmyk\b|\bbleed (?:is|of)\b", re.I
    )
    for fixture in everything():
        output = wave6f.run(fixture, printPresets=print_presets())
        assert not claim.search(json.dumps(output["proposals"])) and not claim.search(json.dumps(output["ownerMessage"])), (
            fixture["operation"]
        )
        assert all("print_ready" not in text for text in strings(output["proposals"]))
    final = wave6f.run(design_fixture("final"))
    design = final["proposals"][0]["payload"]
    assert design["limitations"] == ["printer_fit_unknown"] and design["format"] == {
        "kind": "image",
        "width": 1080,
        "height": 1528,
    }
    assert "nei.file_suits_printer" in codes(final, "unknown")
    handover = wave6f.run(load(HANDOVER))
    assert "print_readiness" in handover["proposals"][0]["payload"]["notKnown"]
    # The format limits come from the render result: the skill adds no size, resolution or colour of its own.
    keys = {key for key, _ in walk(final["proposals"])}
    assert not keys & {"dpi", "ppi", "colour", "color", "resolution", "printReady"}


def test_one_approval_per_piece(wave6f: Wave6F) -> None:
    first = wave6f.run(design_fixture("sketch"))["proposals"][0]
    other = wave6f.run(design_fixture("sketch", pieceRef="flyer_glow", codeWord="GLOW"))["proposals"][0]
    changed_copy = wave6f.run(design_fixture("sketch", copy="Free eyebrow shaping with a bridal trial today"))["proposals"][0]
    final = wave6f.run(design_fixture("final"))["proposals"][0]
    keys = {proposal["proposalKey"] for proposal in (first, other, changed_copy, final)}
    digests = {proposal["payload"]["contentDigest"] for proposal in (first, other, changed_copy, final)}
    assert len(keys) == 4 and len(digests) == 4
    assert first["payload"]["pieceRef"] == "flyer_bride" and other["payload"]["pieceRef"] == "flyer_glow"
    assert first["payload"]["codeWord"] == "BRIDE" and other["payload"]["codeWord"] == "GLOW"
    # One proposal per call: a design operation never carries a second piece.
    for rung in ("sketch", "preview", "final"):
        output = wave6f.run(design_fixture(rung))
        assert types(output) == ["PRINT_DESIGN"] and len(output["proposals"]) == 1 and output["sideEffects"] == []
    for design in wave6f.run(load(HANDOVER))["proposals"][0]["payload"]["designs"]:
        assert design["digest"] and design["pieceRef"]
    assert len({design["digest"] for design in wave6f.run(load(HANDOVER))["proposals"][0]["payload"]["designs"]}) == 2


def test_label_and_scan_failures_release_nothing(wave6f: Wave6F) -> None:
    for blocker in BLOCKERS:
        as_error = with_results(design_fixture("final"), media_render={"status": "ERROR", "errorCode": blocker, "data": {}})
        as_label = design_fixture("final")
        as_label["toolResults"]["media.render"]["data"]["assets"][0]["labelState"] = blocker
        for fixture in (as_error, as_label):
            output = wave6f.run(fixture)
            assert output["proposals"] == [] and output["limitations"] == [blocker]
            assert codes(output, "unknown") == [f"limit.media.{blocker}"]
    unlabelled = design_fixture("final")
    unlabelled["toolResults"]["media.render"]["data"]["assets"][0]["labelState"] = "pending"
    assert wave6f.run(unlabelled)["proposals"][0]["payload"]["labelState"] == "pending"
    # A URL in the render result refuses the whole result.
    leaked = design_fixture("final")
    leaked["toolResults"]["media.render"]["data"]["assets"][0]["url"] = "https://example.invalid/file"
    assert wave6f.run(leaked)["limitations"] == ["result_refused"]
    mutations: list[dict[str, Any]] = [{"jobId": "a b"}, {"retriesUsed": 99}, {"assets": []}]
    for mutation in mutations:
        fixture = design_fixture("final")
        fixture["toolResults"]["media.render"]["data"].update(mutation)
        assert wave6f.run(fixture)["limitations"] == ["result_refused"]
    for answer in ({"status": "OK", "data": {"state": "FAILED"}}, {"status": "ERROR", "data": {}}):
        assert wave6f.run(with_results(design_fixture("final"), media_render=answer))["limitations"] == ["vendor_failed"]


def test_estimate_first_and_ladder(wave6f: Wave6F) -> None:
    wave6f.run(design_fixture("final"))
    assert wave6f.tools().index("credit.estimate") < wave6f.tools().index("media.estimate") < wave6f.tools().index("media.render")
    assert wave6f.of("media.render")[0]["args"]["approvedPreviewArtifactId"] == PREVIEW_ID
    for decision in ("DENY", "NEEDS_OWNER_YES"):
        output = wave6f.run(
            with_results(design_fixture("final"), credit_estimate={"status": "OK", "data": {"decision": decision}})
        )
        assert output["proposals"] == [] and "media.render" not in wave6f.tools()
    denied_ladder = wave6f.run(
        with_results(
            design_fixture("final"),
            credit_estimate={"status": "OK", "data": {"decision": "DENY", "reason": "ladder_not_satisfied"}},
        )
    )
    assert denied_ladder["limitations"] == ["ladder_not_satisfied"] and "media.render" not in wave6f.tools()
    estimate_error = wave6f.run(
        with_results(design_fixture("final"), media_estimate={"status": "ERROR", "errorCode": "vendor_not_enabled", "data": {}})
    )
    assert estimate_error["limitations"] == ["vendor_not_enabled"] and "media.render" not in wave6f.tools()
    no_estimate = wave6f.run(with_results(design_fixture("final"), media_estimate={"status": "ERROR", "data": {}}))
    assert no_estimate["limitations"] == ["no_estimate"]
    # No final without an approved preview and no preview without an approved sketch (unless the platform marks the item simple).
    final = design_fixture("final")
    del final["payload"]["approved"]["preview"]
    output = wave6f.run(final)
    assert output["status"] == "NOT_READY" and wave6f.requests == [] and codes(output, "ask") == ["ask.approve_preview_first"]
    preview = design_fixture("preview")
    del preview["payload"]["approved"]["sketch"]
    output = wave6f.run(preview)
    assert output["status"] == "NOT_READY" and codes(output, "ask") == ["ask.approve_sketch_first"]
    simple = wave6f.run(preview, simple=True)
    assert types(simple) == ["PRINT_DESIGN"] and wave6f.of("media.render")
    no_brief = design_fixture("preview")
    no_brief["payload"]["approved"].pop("brief")
    no_brief["payload"]["approved"].pop("sketch")
    assert wave6f.run(no_brief, simple=True)["limitations"] == ["brief_missing"]
    assert denied(wave6f, design_fixture(), rung="video") == "DMA_PR_RUNG_INVALID"


def test_extra_discount_held_replay(wave6f: Wave6F) -> None:
    output = wave6f.run(held_fixture())
    assert kinds(output) == ["FINDING"] and types(output) == ["PRINT_FINDING"] and output["status"] == "PARTIAL"
    assert output["proposals"][0]["payload"]["state"] == "HELD_FOR_OWNER" and output["withheld"] == [{"code": "HOLD_FOR_OWNER"}]
    assert "PRINT_DESIGN" not in types(output) and codes(output, "unknown") == ["limit.held_for_owner"]
    assert "media.render" not in wave6f.tools() and not re.search(r"\bready\b", json.dumps(output["ownerMessage"]))
    # An unavailable or failing policy check is a hold and never a pass.
    for answer in (
        {"status": "ERROR", "data": {}},
        {"status": "OK", "data": {"verdict": "BLOCK"}},
        {"status": "OK", "data": {"verdict": "ALLOW_WITH_CHANGES"}},
    ):
        held = wave6f.run(with_results(design_fixture(), policy_check=answer))
        assert types(held) == ["PRINT_FINDING"] and "PRINT_DESIGN" not in types(held)
    # A figure the offer does not hold is a discount beyond it and holds the design before any policy call is believed.
    extra = design_fixture("sketch", copy="Free eyebrow shaping and 30% off for brides")
    held = wave6f.run(extra)
    assert held["limitations"] == ["discount_beyond_offer"] and types(held) == ["PRINT_FINDING"]
    fabricated = wave6f.run(design_fixture("sketch", copy="Real customers love our flyer testimonials"))
    assert fabricated["limitations"] == ["claim_fabricated"]
    same = wave6f.run(design_fixture("sketch"))
    assert types(same) == ["PRINT_DESIGN"]


def test_no_print_cost_stated(wave6f: Wave6F) -> None:
    for fixture in everything():
        output = wave6f.run(fixture, printPresets=print_presets())
        text = json.dumps([output["proposals"], output["ownerMessage"]])
        assert not re.search(r"₹|\brs\.? ?\d|\binr\b|rupee|\bper (?:piece|print|copy)\b", text, re.I), fixture["operation"]
        keys = [key for key, _ in walk(output["proposals"])]
        assert not [key for key in keys if re.search(r"cost|price|rupee|paise|amount|fee|charge|quote", key, re.I)]
    handover = wave6f.run(load(HANDOVER))
    assert "printer_price" in handover["proposals"][0]["payload"]["notKnown"]
    assert codes(handover, "ask") == ["ask.printer_quote"] and handover["ownerMessage"]["ask"]["code"] == "ask.printer_quote"
    # The printer's quote is only ever the owner's word: once she gave it the skill asks for the printer's name, never a price.
    told = load(HANDOVER)
    told["toolResults"]["context.read"]["data"]["facts"].append(
        {"id": "fact_quote", "key": "printer_quote", "value": "given", "provenance": "OWNER_SAID", "observedAt": "2026-12-05"}
    )
    asked = wave6f.run(told)
    assert codes(asked, "ask") == ["ask.printer_name"]
    assert codes(wave6f.run(told, printerName="Local press"), "ask") == []


def test_code_word_only_no_qr(wave6f: Wave6F) -> None:
    for fixture in (plan_fixture(), design_fixture(), design_fixture("final"), load(HANDOVER)):
        output = wave6f.run(fixture)
        text = json.dumps(output).lower()
        assert not re.search(r"\bqr\b|qr_code|barcode|landing", text.replace("no_qr_image", ""))
    plan = wave6f.run(plan_fixture())["proposals"][1]["payload"]
    assert (
        all(re.fullmatch(r"[A-Z0-9]{3,12}", piece["codeWord"]) for piece in plan["pieces"])
        and "no_qr_image" in plan["limitations"]
    )
    # A model that omits or malforms the code word gets no piece; the code word is upper-cased and never invented.
    lower = plan_fixture()
    model_of(lower)["pieces"] = [{"type": "flyer", "placement": "wall", "codeWord": "glow"}]
    assert wave6f.run(lower)["proposals"][1]["payload"]["pieces"][0]["codeWord"] == "GLOW"
    for word in (None, "", "no", "a code word that is far too long"):
        broken = plan_fixture()
        model_of(broken)["pieces"] = [{"type": "flyer", "placement": "wall", "codeWord": word}]
        assert wave6f.run(broken)["proposals"] == []
    # A design for a piece without its code word from the approved plan is not a piece.
    without = design_fixture()
    del without["payload"]["piece"]["codeWord"]
    assert wave6f.run(without)["status"] == "NOT_READY"
    for payload_key in ("piece",):
        bad = design_fixture()
        bad["payload"][payload_key] = {**PIECE, "codeWord": "lower case"}
        assert wave6f.run(bad)["limitations"] == ["piece_missing"]
    # Redemption is read only from the owner's count.
    review = wave6f.run(load(MONTH_1))
    assert review["proposals"][1]["payload"]["source"] == "OWNER_SAID"


def test_no_kit_replay(wave6f: Wave6F) -> None:
    for fixture in (load(NO_KIT), with_results(design_fixture(), context_read={"status": "OK", "data": {"brand": []}})):
        output = wave6f.run(fixture)
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and "kit_missing" in output["limitations"]
        assert codes(output, "ask") == ["ask.brand_kit_first"] and len(codes(output, "ask")) == 1
        assert codes(output, "nextStep") == ["gate.brand_kit_first"]
    review = with_results(load(MONTH_1), context_read={"status": "OK", "data": {"brand": [], "goals": [], "facts": []}})
    output = wave6f.run(review)
    assert output["status"] == "NOT_READY" and output["proposals"] == []
    # The gate is on what the platform returned: a brand entry without a date or a provenance is not a kit.
    undated = load(NO_KIT)
    undated["toolResults"]["context.read"]["data"]["brand"] = [{"id": "brand_palette", "key": "palette", "value": "warm gold"}]
    assert wave6f.run(undated)["status"] == "NOT_READY"
    for fixture in (load(HANDOVER), design_fixture()):
        output = wave6f.run(with_results(fixture, context_read={"status": "OK", "data": {"brand": [], "facts": []}}))
        assert output["status"] == "NOT_READY" and output["proposals"] == [] and "kit_missing" in output["limitations"]


def test_day_1_plan_replay(wave6f: Wave6F) -> None:
    output = wave6f.run(load(PLAN))
    assert types(output) == ["PRINT_PLAN"] and wave6f.first_step_tools()[:2] == ["context.read", "ledger.read"]
    plan = output["proposals"][0]["payload"]
    assert [piece["codeWord"] for piece in plan["pieces"]] == ["GLOW", "BRIDE"] and plan["offerRef"] == "offer_1"
    assert plan["kitRef"] in {"brand_palette", "brand_style"} and plan["policyVerdict"] == "ALLOW"
    assert (
        codes(output, "nextStep") == ["print.pick_pieces"]
        and "kit.used" in codes(output, "observed")
        and "offer.approved" in codes(output, "observed")
    )
    assert "nei.prediction" in codes(output, "unknown") and "nei.print_run_results" in codes(output, "unknown")
    assert (
        wave6f.of("policy.check")[0]["args"]["kind"] == "OFFER_TERMS"
        and wave6f.of("policy.check")[0]["args"]["context"]["checks"] == "offer.terms,claims.domain"
    )


def test_owner_message_closed_structure(wave6f: Wave6F) -> None:
    for fixture in [*everything(), design_fixture("sketch", copy="Free eyebrow shaping and 30% off for brides")]:
        output = wave6f.run(fixture)
        message = validate_owner_message(output["ownerMessage"])
        assert set(message) == {"observed", "unknown", "ask", "nextStep", "options", "evidenceRefs"}
        assert message["nextStep"] is not None and (message["ask"] is None or message["ask"]["code"].startswith("ask."))
        assert find_owner_prose(output) == [] and output["sideEffects"] == []
        assert not re.search(r"₹|\brs\.? ?\d|\binr\b|rupee", str(output["ownerMessage"]), re.I)
        for entry in message["observed"]:
            assert entry["evidenceRefs"]
    with pytest.raises(AdapterContractError):
        wave6f.run(plan_fixture(), domain="")


def test_no_ai_label_compliance_claim_for_print(wave6f: Wave6F) -> None:
    claim = re.compile(
        r"complies|compliant|exempt|meets (?:the )?(?:label|rule)|label (?:rules? )?(?:met|satisfied)|no label (?:is )?(?:needed|required)",
        re.I,
    )
    final = wave6f.run(design_fixture("final"))
    design = final["proposals"][0]["payload"]
    assert design["aiGenerated"] is True and design["labelState"] == "applied"
    assert [entry["code"] for entry in final["ownerMessage"]["observed"]] == ["design.ready", "design.ai_generated"]
    assert final["ownerMessage"]["observed"][1]["params"] == {"labelState": "applied"}
    for fixture in everything():
        output = wave6f.run(fixture)
        assert not claim.search(json.dumps(output)), fixture["operation"]
    # The label state is the platform's word: a state it did not return is never filled in.
    pending = design_fixture("final")
    pending["toolResults"]["media.render"]["data"]["assets"][0]["labelState"] = "not_required"
    output = wave6f.run(pending)
    assert (
        output["proposals"][0]["payload"]["labelState"] == "not_required"
        and output["proposals"][0]["payload"]["aiGenerated"] is True
    )
    source = Path(skill_print_collateral.__file__).read_text(encoding="utf-8")
    assert not re.search(r"labelState\"?\s*[:=]\s*\"applied\"", source)


def test_sizes_from_rule_set_and_owner_confirms(wave6f: Wave6F) -> None:
    presets = print_presets()
    flyer = presets["products"]["flyer"]
    output = wave6f.run(design_fixture("sketch"))
    size = output["proposals"][0]["payload"]["size"]
    assert size == {
        "sizeId": "A5",
        "unit": "mm",
        "dimensions": flyer["sizes"]["A5"],
        "ruleSetVersion": presets["version"],
        "bleedMm": flyer["bleedMm"],
    }
    # The owner confirms the size with her printer before any design is made: no confirmation, no design and one question.
    for confirmed in (
        None,
        {"sizeId": "A5"},
        {"sizeId": "A5", "confirmedWithPrinter": False},
        {"sizeId": "A3", "confirmedWithPrinter": True},
    ):
        fixture = design_fixture()
        fixture["payload"]["sizeConfirmed"] = confirmed
        refused = wave6f.run(fixture)
        assert refused["status"] == "NOT_READY" and refused["proposals"] == [] and wave6f.requests == []
        assert codes(refused, "ask") == ["ask.confirm_size_with_printer"] and refused["limitations"] == ["size_unconfirmed"]
    missing = design_fixture()
    del missing["payload"]["printPresets"]
    assert wave6f.run(missing)["limitations"] == ["presets_missing"]
    no_piece = design_fixture()
    del no_piece["payload"]["piece"]
    assert wave6f.run(no_piece)["limitations"] == ["piece_missing"] and codes(wave6f.run(no_piece), "ask") == [
        "ask.approved_plan_first"
    ]
    # A banner carries no bleed value and the hand-over lists the printer's own margin as not known.
    banner = design_fixture("sketch", pieceRef="banner_bride", type="banner")
    banner["payload"]["sizeConfirmed"] = {"sizeId": "4x3", "confirmedWithPrinter": True}
    banner_size = wave6f.run(banner)["proposals"][0]["payload"]["size"]
    assert (
        banner_size["unit"] == "ft"
        and banner_size["dimensions"] == presets["products"]["banner"]["sizes"]["4x3"]
        and "bleedMm" not in banner_size
    )
    handover = wave6f.run(load(HANDOVER), printPresets=presets)["proposals"][0]["payload"]
    banner_line = next(line for line in handover["printerBrief"] if line["pieceRef"] == "banner_bride")
    assert "printer_margin" in handover["notKnown"] and "size" not in banner_line
    # No size, bleed or dimension is typed in the skill, a prompt layer or a fixture.
    source = Path(skill_print_collateral.__file__).read_text(encoding="utf-8")
    layer = (
        Path(skill_print_collateral.__file__).parents[1] / "contracts" / "prompt-layers" / "skill_print_collateral.l4.md"
    ).read_text(encoding="utf-8")
    for name in ("88.9", "A5", "A4", 'bleedMm": 3'):
        assert name not in source and name not in layer
    # A preset without a version or products is no preset at all; a size the rule set does not list is never invented.
    for broken in ({"version": 1, "products": {}}, {"version": "1", "products": []}, "x", None):
        assert wave6f.run(design_fixture(), printPresets=broken)["limitations"] == ["presets_missing"]
    odd = copy.deepcopy(presets)
    odd["products"]["flyer"]["sizes"]["bad size!"] = [1, 2]
    odd["products"]["flyer"]["sizes"]["wrong"] = [1]
    odd["products"]["poster"] = {"unit": "mm", "sizes": {"A2": [420, 594]}}
    odd["products"]["flyer"]["default"] = "A5"
    plan = wave6f.run(plan_fixture(), printPresets=odd)["proposals"][1]["payload"]
    assert plan["pieces"][1]["sizeOptions"] == sorted(flyer["sizes"])


def test_payloads_validate_against_schemas(wave6f: Wave6F) -> None:
    ready = copy.deepcopy(load(MONTH_1))
    ready["toolResults"]["ledger.read"] = LEDGER_READY
    model_of(ready).update(
        {
            "finding": {
                "title": "Cards at the counter",
                "body": "Codes came back from the counter cards.",
                "evidenceIds": ["ledger_pr_1"],
            },
            "lessons": [
                {
                    "text": "Keep the card at the counter",
                    "hypothesis": "cards help",
                    "outcome": "more codes",
                    "reconciliationId": "recon_pr_1",
                }
            ],
        }
    )
    outputs = [wave6f.run(fixture, printPresets=print_presets()) for fixture in everything()]
    outputs += [wave6f.run(ready), wave6f.run(held_fixture())]
    seen: set[str] = set()
    for output in outputs:
        for proposal in output["proposals"]:
            payload_type = proposal["payload"]["type"]
            seen.add(payload_type)
            schema = json.loads(schema_path(payload_type).read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            errors = list(Draft202012Validator(schema).iter_errors(proposal["payload"]))
            assert not errors, (payload_type, [error.message for error in errors])
    assert {"PRINT_PLAN", "PRINT_DESIGN", "PRINT_HANDOVER", "PRINT_FINDING", "PREDICTION_RANGE", "LEDGER_LESSON"} <= seen
