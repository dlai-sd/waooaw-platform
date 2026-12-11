"""Skill PR, print and offline collateral: a plan of pieces with a code word each, designs on the ladder, a hand-over to the owner and the read-back of results."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §6 Skill PR (SK-PR-R001 to SK-PR-R016)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R172 to WC218-R187
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from typing import Any

from .owner_message import item
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    finding_proposal,
    is_number,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    payload_language,
    pinned_layers,
    result_body,
)
from .skill_wave4f_common import (
    BEFORE_AFTER,
    ask_unless_known,
    brand_rules,
    build_index,
    fact_keys,
    guard_payload,
    owner_numbers,
    prediction_for,
    requested_sources,
    review_result,
    screen_text,
    standing_gaps,
)
from .skill_wave6f_common import (
    FABRICATED,
    HANDLE,
    IMAGE,
    MEDIA_ERRORS,
    RELEASE_BLOCKERS,
    RUNGS,
    Next,
    artifacts_of,
    as_list,
    checked,
    content_proposal,
    decision_of,
    estimate_code,
    handle_of,
    item_is_simple,
    kit_view,
    ladder_args,
    ladder_gap,
    media_credit_request,
    media_estimate_request,
    media_limit,
    not_ready,
    only_allow,
    owner_count,
    owner_entries,
    payload_channel,
    plain_token,
    policy_call,
    read_render,
    refusal,
    render_request,
    rule_set_of,
    staged,
    whole,
)
from .skills import SkillInputDenied

SKILL_ID = "PRINT_AND_OFFLINE_COLLATERAL"
L4_LAYER = "skill_print_collateral@1"
HORIZON_DAYS = 30
METRICS = ("traced_enquiries",)
PIECE_TYPES = ("visiting_card", "flyer", "banner")
MAX_PIECES = 4
MAX_DESIGNS = 6
# The code word is the tracking: no QR image and no landing page exist, so nothing else is ever produced or promised (GPR-3).
CODE_WORD = re.compile(r"[A-Z0-9]{3,12}")
SIZE_ID = re.compile(r"[A-Za-z0-9.x]{1,16}")
NOT_KNOWN = ("printer_price", "trim_size", "file_format", "print_readiness")
POLICY_CHECKS = "offer.terms,claims.domain"
_KEEP = ("toolResults",)
KIND_PLAN = "PRINT_PLAN_PROPOSALS"
KIND_DESIGN = "PRINT_DESIGN_PROPOSALS"
KIND_HANDOVER = "PRINT_HANDOVER_PROPOSALS"
KIND_REVIEW = "PRINT_RESULTS_REVIEW"
_STANDING_NEI = ("nei.places_where_print_works", "nei.printer_prices")


# ------------------------------------------------------------------------------------------------ input
def _presets(raw: Any) -> dict[str, Any] | None:
    """The print presets as the platform passes its versioned rule set; every size and bleed in this skill comes from here."""
    if not isinstance(raw, Mapping) or not isinstance(raw.get("version"), str) or not isinstance(raw.get("products"), Mapping):
        return None
    products: dict[str, Any] = {}
    for name, entry in raw["products"].items():
        if name not in PIECE_TYPES or not isinstance(entry, Mapping) or not isinstance(entry.get("sizes"), Mapping):
            continue
        sizes = {
            str(size_id): list(dims)
            for size_id, dims in entry["sizes"].items()
            if SIZE_ID.fullmatch(str(size_id))
            and isinstance(dims, list)
            and len(dims) == 2
            and all(is_number(value) for value in dims)
        }
        bleed = entry.get("bleedMm")
        products[name] = {
            "unit": plain_token(entry.get("unit")),
            "default": entry.get("default") if entry.get("default") in sizes else None,
            "bleedMm": bleed if is_number(bleed) else None,
            "sizes": sizes,
        }
    return {"version": str(raw["version"])[:40], "products": products}


def _size(presets: Mapping[str, Any] | None, piece_type: str, size_id: Any) -> dict[str, Any] | None:
    """One size of one product copied from the presets; a banner carries no bleed value (its margin is the printer's)."""
    product = presets["products"].get(piece_type) if presets else None
    if product is None or not isinstance(size_id, str) or size_id not in product["sizes"]:
        return None
    size: dict[str, Any] = {
        "sizeId": size_id,
        "unit": product["unit"],
        "dimensions": product["sizes"][size_id],
        "ruleSetVersion": presets["version"] if presets else "",
    }
    if product["bleedMm"] is not None:
        size["bleedMm"] = product["bleedMm"]
    return size


def _piece(raw: Any) -> dict[str, Any] | None:
    """The piece the owner approved in the plan: its reference, type, copy and code word; anything less is not a piece."""
    if not isinstance(raw, Mapping):
        return None
    ref, kind = raw.get("pieceRef"), raw.get("type")
    copy, code = clean_text(raw.get("copy"), 400), raw.get("codeWord")
    if not isinstance(ref, str) or not HANDLE.fullmatch(ref) or kind not in PIECE_TYPES or copy is None:
        return None
    if not isinstance(code, str) or not CODE_WORD.fullmatch(code):
        return None
    quantity = raw.get("quantityRef")
    return {
        "pieceRef": ref, "type": kind, "copy": copy, "codeWord": code,
        "quantityRef": quantity if isinstance(quantity, str) and HANDLE.fullmatch(quantity) else None,
    }  # fmt: skip


def _design_entry(raw: Any) -> dict[str, Any] | None:
    """One approved design for the hand-over: a handle, its piece and its words; a URL, a path or an order in it refuses it."""
    handle = handle_of(raw) if isinstance(raw, Mapping) else None
    piece = _piece(raw)
    if handle is None or piece is None or not isinstance(raw, Mapping):
        return None
    size = raw.get("sizeId")
    return {**piece, "handle": handle, "sizeId": size if isinstance(size, str) and SIZE_ID.fullmatch(size) else None}


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_PR_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["channel"] = payload_channel(payload, "facebook")
        clean["observations"] = requested_sources(payload)
        clean["presets"] = _presets(payload.get("printPresets"))
        clean["rung"] = payload.get("rung", "sketch")
        if clean["rung"] not in RUNGS:
            raise SkillInputDenied("DMA_PR_RUNG_INVALID")
        clean["artifacts"] = artifacts_of(payload)
        clean["simple"] = item_is_simple(payload)
        clean["piece"] = _piece(payload.get("piece"))
        confirmed = payload.get("sizeConfirmed")
        clean["sizeConfirmed"] = (
            confirmed.get("sizeId") if isinstance(confirmed, Mapping) and confirmed.get("confirmedWithPrinter") is True else None
        )
        raw_designs = payload.get("approvedDesigns", [])
        if not isinstance(raw_designs, list) or len(raw_designs) > MAX_DESIGNS:
            raise SkillInputDenied("DMA_PR_DESIGNS_INVALID")
        parsed = [_design_entry(entry) for entry in raw_designs]
        clean["designs"] = [entry for entry in parsed if entry is not None]
        clean["refusedDesigns"] = len(parsed) - len(clean["designs"])
        printer = payload.get("printerName")
        clean["printerName"] = clean_text(printer, 80) if printer is not None else None
        clean["asOf"] = clean_text(payload.get("asOf"), 40)
        clean["retryNumber"] = whole(payload.get("retryNumber", 0), 0, 10) or 0
        return clean

    return validate


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _standing(payload: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """No source is requested: where print works and printer prices are said as not known, and so is any other named source."""
    limits, unknown = standing_gaps(list(payload["observations"]))
    return [*[item(code) for code in _STANDING_NEI], *unknown], limits


def _digest(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=True).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------------------------------ PROPOSE_PRINT_PLAN
def _plan_plan(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["brand", "approved_offers", "facts"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=PROPOSE_PRINT_PLAN"),
    ]
    return requests, _ids(requests, "context", "ledger", "credit", "model")


def _owner_quantity(raw: Any, context: Mapping[str, Any] | None) -> str | None:
    """A quantity only as a reference to a number the owner gave; the skill never writes one."""
    given = {str(entry["id"]) for entry in owner_entries(context, "facts") if entry.get("key") == "print_quantity"}
    return raw if isinstance(raw, str) and raw in given else None


def _plan_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    kit = kit_view(context)
    if not kit["present"]:
        return not_ready(KIND_PLAN, "kit_missing", "ask.brand_kit_first", known, "gate.brand_kit_first")
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_PLAN, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_PLAN, res.get("model"), [])
    index = build_index(res, ("facts", "brand", "approved_offers"))
    offers = {str(entry["id"]): entry for entry in entries(context, "approved_offers")}
    offer_ref = parsed.get("offerRef") if parsed.get("offerRef") in offers else None
    evidence = cite(index, parsed.get("evidenceIds"))
    withheld: list[dict[str, str]] = []
    pieces: list[dict[str, Any]] = []
    raw_pieces = as_list(parsed.get("pieces"))
    for raw in raw_pieces[:MAX_PIECES]:
        kind = raw.get("type") if isinstance(raw, Mapping) else None
        code = str(raw["codeWord"]).upper() if isinstance(raw, Mapping) and isinstance(raw.get("codeWord"), str) else ""
        placement = plain_token(raw.get("placement")) if isinstance(raw, Mapping) else ""
        if kind not in PIECE_TYPES or not CODE_WORD.fullmatch(code) or not placement:
            withheld.append({"code": "piece_incomplete"})
            continue
        if any(entry["codeWord"] == code for entry in pieces):
            withheld.append({"code": "code_word_repeated"})
            continue
        quantity = _owner_quantity(raw.get("quantityRef"), context)
        if raw.get("quantityRef") is not None and quantity is None:
            withheld.append({"code": "quantity_not_owner"})
        product = payload["presets"]["products"].get(kind) if payload["presets"] else None
        entry: dict[str, Any] = {
            "pieceRef": f"{kind}_{code.lower()}", "type": kind, "placement": placement, "codeWord": code,
            "sizeOptions": sorted(product["sizes"]) if product else [],
        }  # fmt: skip
        if quantity is not None:
            entry["quantityRef"], entry["quantityProvenance"] = quantity, "OWNER_SAID"
        pieces.append(entry)
    if not pieces or evidence is None:
        withheld.append({"code": "evidence_missing" if pieces else "no_piece"})
        message = checked(
            known,
            unknown=[item("nei.plan_withheld")],
            ask=ask_unless_known(known, "print_today"),
            next_step=item("plan.add_evidence"),
        )
        return result_body(KIND_PLAN, "PARTIAL", [], ["plan_withheld"], message, withheld)
    limits = ["no_order_path", "no_qr_image"]
    if payload["presets"] is None:
        limits.append("presets_missing")
    plan = content_proposal(
        "PRINT_PLAN", "Print plan", "The pieces, a code word each, and where to place them.", *[entry["codeWord"] for entry in pieces],
        pieces=pieces, offerRef=offer_ref, kitRef=kit["refs"][0], presetsVersion=payload["presets"]["version"] if payload["presets"] else None,
        evidence=evidence, limitations=limits, provenance="INFERRED", modelUsed=model_info(res.get("model")),
        policyVerdict=None, heldForOwner=True, counselStatus="NOT_REVIEWED", counselDefault="STRICT",
    )  # fmt: skip
    prediction, why = prediction_for(
        parsed.get("prediction"),
        index,
        METRICS,
        HORIZON_DAYS,
        SKILL_ID,
        "PROPOSE_PRINT_PLAN",
        ledger_ready(res.get("ledger")),
        "plan",
    )
    if why == "prediction_refused":
        withheld.append({"code": why})
    offer_text = _offer_text(offers.get(str(offer_ref))) if offer_ref else None
    pending = {
        "plan": plan, "prediction": prediction, "why": why, "withheld": withheld, "known": sorted(known), "limits": limits,
        "refs": [entry["id"] for entry in evidence], "kit": kit["refs"][:3], "offer": offer_ref,
    }  # fmt: skip
    if offer_text is None:
        return _plan_done(payload, pending, None)
    check = policy_call(request, payload["channel"], payload["language"], offer_text, POLICY_CHECKS, "p1", kind="OFFER_TERMS")
    return Next([check], {"policy": check["id"]}, pending)


def _offer_text(entry: Mapping[str, Any] | None) -> str | None:
    if entry is None:
        return None
    for name in ("text", "value", "terms"):
        text = clean_text(entry.get(name), 600) if entry.get(name) is not None else None
        if text is not None:
            return text
    return None


def _plan_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    return _plan_done(payload, data, res.get("policy"))


def _plan_done(payload: Mapping[str, Any], pending: dict[str, Any], policy: Any) -> dict[str, Any]:
    known, plan = set(pending["known"]), pending["plan"]
    limits = list(pending["limits"])
    unknown = [*_standing(payload)[0], item("nei.print_run_results")]
    if policy is not None:
        held = only_allow(policy)
        plan["payload"].update({"policyVerdict": "ALLOW" if held is None else None, "heldForOwner": held is not None})
        if held is None:
            plan["payload"]["ruleSetVersion"] = rule_set_of(policy)
        else:
            limits.append("claims_unchecked")
            unknown.insert(0, item("limit.claims_unchecked"))
    else:
        plan["payload"]["heldForOwner"] = False
    if pending["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": pending["why"]}))
        limits.append("prediction_nei")
    observed = [item("kit.used", {}, pending["kit"])]
    if pending["offer"]:
        observed.append(item("offer.approved", {}, [pending["offer"]]))
    message = checked(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=ask_unless_known(known, "print_today"),
        next_step=item("print.pick_pieces"),
        options=[item("option.piece_set"), item("option.change_quantity")],
        evidence_refs=[*pending["refs"], *pending["kit"], *([pending["offer"]] if pending["offer"] else [])],
    )
    proposals = [*([pending["prediction"]] if pending["prediction"] else []), plan]
    return result_body(
        KIND_PLAN, "PARTIAL" if pending["withheld"] else "COMPLETE", proposals, limits, message, pending["withheld"]
    )


# ------------------------------------------------------------------------------------------------ DESIGN_PRINT_PIECE
def _design_gap(payload: Mapping[str, Any]) -> tuple[str, str, str] | None:
    """What must be approved or confirmed before any rung: the plan's piece, the size with her printer, the earlier rungs."""
    piece, rung = payload["piece"], payload["rung"]
    if piece is None:
        return "piece_missing", "ask.approved_plan_first", "gate.plan_first"
    if payload["presets"] is None:
        return "presets_missing", "ask.confirm_size_with_printer", "size.confirm_with_printer"
    if _size(payload["presets"], piece["type"], payload["sizeConfirmed"]) is None:
        return "size_unconfirmed", "ask.confirm_size_with_printer", "size.confirm_with_printer"
    if rung != "sketch":
        gap = ladder_gap(rung, payload["artifacts"], payload["simple"])
        if gap:
            return (
                gap,
                "ask.approve_sketch_first" if gap == "sketch_missing" else "ask.approve_preview_first",
                "gate.storyboard_first",
            )
        if payload["artifacts"]["brief"] is None and payload["artifacts"]["sketch"] is None:
            return "brief_missing", "ask.approve_brief_first", "gate.brief_first"
    return None


def _plan_design(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _design_gap(payload) is not None:
        return [], {}
    piece, rung = payload["piece"], payload["rung"]
    requests = [context_request(request, ["brand", "approved_offers"])]
    names = ["context"]
    if rung == "sketch":
        requests += [
            credit_request(request, "mid"),
            model_request(request, payload, "mid", f"operation=DESIGN_PRINT_PIECE; rung=sketch; type={piece['type']}"),
        ]
        names += ["credit", "model"]
    else:
        ladder = ladder_args(rung, payload["artifacts"], payload["simple"], payload["retryNumber"])
        brief = payload["artifacts"]["brief"] or payload["artifacts"]["sketch"]
        requests += [
            media_credit_request(request, 1, ladder),
            media_estimate_request(request, IMAGE, 1, rung, brief["artifactId"]),
        ]
        names += ["credit", "estimate"]
    requests.append(
        policy_call(request, payload["channel"], payload["language"], piece["copy"], POLICY_CHECKS, "p", kind="OFFER_TERMS")
    )
    names.append("policy")
    return requests, _ids(requests, *names)


def _copy_hold(payload: Mapping[str, Any], context: Mapping[str, Any] | None) -> str:
    """The copy must equal the approved offer: a figure the offer does not hold, a banned or invented claim holds the design."""
    copy = payload["piece"]["copy"]
    offered = owner_numbers(entries(context, "approved_offers")) | owner_numbers(owner_entries(context, "facts"))
    reason = screen_text([copy], language=payload["language"], raw_language=None, rules=brand_rules(context), owned=offered)
    if reason == "figure_not_owner":
        return "discount_beyond_offer"
    if not reason and (FABRICATED.search(copy) or BEFORE_AFTER.search(copy)):
        return "claim_fabricated"
    return reason


def _held(payload: Mapping[str, Any], known: set[str], reason: str) -> dict[str, Any]:
    """A design that is not shown as ready: one finding for the owner and no design proposal."""
    piece = payload["piece"]
    finding = finding_proposal(
        "PRINT_FINDING", "Held for the owner", "This design is not shown as ready until the owner decides.", "HELD_FOR_OWNER",
        piece["pieceRef"], pieceRef=piece["pieceRef"], reason=reason, limitations=[reason],
    )  # fmt: skip
    message = checked(
        known, unknown=[item("limit.held_for_owner", {"reason": reason})], next_step=item("design.owner_reads_summary")
    )
    return result_body(KIND_DESIGN, "PARTIAL", [finding], [reason], message, [{"code": "HOLD_FOR_OWNER"}])


def _design_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    gap = _design_gap(payload)
    if gap is not None:
        return not_ready(KIND_DESIGN, gap[0], gap[1], known, gap[2])
    if not kit_view(context)["present"]:
        return not_ready(KIND_DESIGN, "kit_missing", "ask.brand_kit_first", known, "gate.brand_kit_first")
    rung, piece = payload["rung"], payload["piece"]
    held = _copy_hold(payload, context) or only_allow(res.get("policy"))
    if held:
        return _held(payload, known, held)
    decision, reason = decision_of(res.get("credit"))
    if decision == "DENY":
        limit, line = media_limit(reason if reason in MEDIA_ERRORS else "cost_not_cleared")
        return refusal(
            KIND_DESIGN,
            "PARTIAL",
            limit,
            [line],
            "gate.storyboard_first" if limit == "ladder_not_satisfied" else "media.review_limits",
            known,
        )
    if decision != "PROCEED":
        return cost_not_cleared(KIND_DESIGN, credit_decision(res.get("credit")), [])
    size = _size(payload["presets"], piece["type"], payload["sizeConfirmed"])
    pending = {"known": sorted(known), "size": size, "rung": rung}
    if rung == "sketch":
        parsed = model_json(res.get("model"))
        if parsed is None:
            return model_unavailable(KIND_DESIGN, res.get("model"), [])
        layout = [plain_token(value) for value in as_list(parsed.get("layout"))[:6]]
        return _design_sketch(payload, pending, [value for value in layout if value])
    code = estimate_code(res.get("estimate"))
    if code:
        limit, line = media_limit(code)
        return refusal(KIND_DESIGN, "PARTIAL", limit, [line], "media.review_limits", known)
    brief = payload["artifacts"]["brief"] or payload["artifacts"]["sketch"]
    kit = kit_view(context)
    render = render_request(request, rung, 1, brief, payload["artifacts"], theme=None, style=kit["style"], aspect=None)
    return Next([render], {"render": render["id"]}, pending)


def _design_sketch(payload: Mapping[str, Any], pending: dict[str, Any], layout: list[str]) -> dict[str, Any]:
    piece, known = payload["piece"], set(pending["known"])
    digest = _digest(piece["pieceRef"], "sketch", piece["copy"], piece["codeWord"], pending["size"]["sizeId"])
    proposal = _design_proposal(piece, "sketch", pending["size"], digest, layout=layout, limitations=["layout_only"])
    message = checked(
        known,
        observed=[item("design.layout_ready", {"piece": piece["pieceRef"]}, [digest])],
        unknown=[item("nei.file_suits_printer")],
        ask=item("ask.go_next_rung"),
        next_step=item("design.approve"),
        options=[item("option.approve"), item("option.one_change"), item("option.stop")],
        evidence_refs=[digest],
    )
    return result_body(KIND_DESIGN, "COMPLETE", [proposal], ["layout_only"], message)


def _design_proposal(
    piece: Mapping[str, Any], rung: str, size: Mapping[str, Any], content_digest: str, **fields: Any
) -> dict[str, Any]:
    """One piece and one rung, with a digest of its own: one approval covers neither another piece nor a changed copy."""
    return content_proposal(
        "PRINT_DESIGN", "Print design", "One piece at one step, for the owner to approve.", piece["pieceRef"], rung, content_digest,
        pieceRef=piece["pieceRef"], rung=rung, copy=piece["copy"], codeWord=piece["codeWord"], size=dict(size), contentDigest=content_digest,
        provenance="INFERRED", **fields,
    )  # fmt: skip


def _design_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known, piece = set(data["known"]), payload["piece"]
    outcome = read_render(res.get("render"))
    code = outcome["code"] or next(
        (asset["labelState"] for asset in outcome["assets"] if asset["labelState"] in RELEASE_BLOCKERS), ""
    )
    if code:
        limit, line = media_limit(code)
        message = checked(known, unknown=[line], next_step=item("media.review_limits"))
        return result_body(KIND_DESIGN, "PARTIAL", [], [limit], message)
    asset = outcome["assets"][0]
    digest = _digest(piece["pieceRef"], data["rung"], piece["copy"], piece["codeWord"], data["size"]["sizeId"], asset["digest"])
    as_of, ident = payload["asOf"], res.get("render", {}).get("id") if isinstance(res.get("render"), Mapping) else None
    evidence = (
        [{"id": ident, "provenance": "OBSERVED", "observedAt": as_of}] if isinstance(ident, str) and ident and as_of else []
    )
    proposal = _design_proposal(
        piece, data["rung"], data["size"], digest, assetId=asset["assetId"], digest=asset["digest"], labelState=asset["labelState"],
        aiGenerated=True, format={"kind": IMAGE, "width": asset["width"], "height": asset["height"]}, evidence=evidence,
        limitations=["printer_fit_unknown"],
    )  # fmt: skip
    message = checked(
        known,
        observed=[
            item("design.ready", {"rung": data["rung"], "piece": piece["pieceRef"]}, [asset["digest"]]),
            item("design.ai_generated", {"labelState": asset["labelState"]}, [asset["digest"]]),
        ],
        unknown=[item("nei.file_suits_printer")],
        ask=item("ask.go_next_rung") if data["rung"] == "preview" else None,
        next_step=item("design.approve"),
        options=[item("option.approve"), item("option.one_change"), item("option.stop")],
        evidence_refs=[asset["digest"]],
    )
    return result_body(KIND_DESIGN, "COMPLETE", [proposal], ["printer_fit_unknown"], message)


# ------------------------------------------------------------------------------------------------ PREPARE_PRINT_HANDOVER
def _plan_handover(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if not payload["designs"]:
        return [], {}
    requests = [
        context_request(request, ["brand", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=PREPARE_PRINT_HANDOVER"),
    ]
    return requests, _ids(requests, "context", "credit", "model")


def _handover(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    known = fact_keys(context)
    if not payload["designs"]:
        withheld = [{"code": "handle_refused"}] * min(payload["refusedDesigns"], 1)
        result = not_ready(KIND_HANDOVER, "designs_missing", "ask.approved_designs_first", known, "gate.designs_first")
        result["withheld"] = withheld
        return result
    if not kit_view(context)["present"]:
        return not_ready(KIND_HANDOVER, "kit_missing", "ask.brand_kit_first", known, "gate.brand_kit_first")
    withheld = [{"code": "handle_refused"} for _ in range(payload["refusedDesigns"])]
    quantities = {str(entry["id"]): entry for entry in owner_entries(context, "facts") if entry.get("key") == "print_quantity"}
    brief: list[dict[str, Any]] = []
    handles: list[dict[str, Any]] = []
    not_known = list(NOT_KNOWN)
    for entry in payload["designs"]:
        quantity = quantities.get(str(entry["quantityRef"])) if entry["quantityRef"] else None
        size = _size(payload["presets"], entry["type"], entry["sizeId"])
        line: dict[str, Any] = {
            "pieceRef": entry["pieceRef"],
            "copy": entry["copy"],
            "codeWord": entry["codeWord"],
            "printerNamed": payload["printerName"],
        }
        if quantity is not None and is_number(quantity.get("value")):
            line["quantity"], line["quantityProvenance"] = quantity["value"], "OWNER_SAID"
        if size is not None:
            line["size"] = size
        if entry["type"] == "banner" and "printer_margin" not in not_known:
            not_known.append("printer_margin")
        brief.append(line)
        handles.append({**entry["handle"], "pieceRef": entry["pieceRef"]})
    note = None
    parsed = model_json(res.get("model")) if credit_decision(res.get("credit")) == "PROCEED" else None
    if parsed is not None and parsed.get("note") is not None:
        text = clean_text(parsed.get("note"), 200)
        reason = screen_text(
            [text or ""],
            language=payload["language"],
            raw_language=None,
            rules=brand_rules(context),
            owned=owner_numbers(entries(context, "facts")),
        )
        note = text if text and not reason and not FABRICATED.search(text) else None
    proposal = content_proposal(
        "PRINT_HANDOVER", "Hand-over to the owner", "The approved files and a printer brief, for the owner to take to a printer.",
        *[handle["digest"] for handle in handles], recipient="owner", designs=handles, printerBrief=brief, notKnown=not_known,
        nothingOrdered=True, printerContacted=False, note=note, limitations=["owner_takes_files", "no_order_path"],
        provenance="OWNER_SAID", modelUsed=model_info(res.get("model")),
    )  # fmt: skip
    refs = [handle["digest"] for handle in handles]
    ask = ask_unless_known(known, "printer_quote") or (
        None if payload["printerName"] else ask_unless_known(known, "printer_name")
    )
    message = checked(
        known,
        observed=[item("handover.designs", {"count": len(handles)}, refs[:6])],
        unknown=[item("nei.printer_price"), item("nei.file_suits_printer"), item("nei.print_readiness")],
        ask=ask,
        next_step=item("handover.take_to_printer"),
        options=[item("option.confirm"), item("option.add_note")],
        evidence_refs=refs,
    )
    return result_body(
        KIND_HANDOVER,
        "PARTIAL" if withheld else "COMPLETE",
        [proposal],
        ["owner_takes_files", "no_order_path"],
        message,
        withheld,
    )


# ------------------------------------------------------------------------------------------------ REVIEW_PRINT_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["brand", "goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_PRINT_RESULTS"),
    ]
    return requests, _ids(requests, "ledger", "context", "credit", "model")


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    known = fact_keys(context)
    if not kit_view(context)["present"]:
        return not_ready(KIND_REVIEW, "kit_missing", "ask.brand_kit_first", known, "gate.brand_kit_first")
    counted = owner_count(context, "redemption_count")
    observed = [item("owner.count_told", {"count": counted["count"]}, [counted["ref"]])] if counted else []
    output = review_result(
        payload, res, skill_id=SKILL_ID, kind=KIND_REVIEW, finding_type="PRINT_FINDING", known=known, ask_key="redemption_count",
        nei=["nei.which_piece_brought_them", "nei.code_reader"], thin_nei=["nei.print_effect"], observed=observed,
    )  # fmt: skip
    if counted:
        output["proposals"].append(
            finding_proposal(
                "PRINT_FINDING", "Your own count", "The count the owner gave, labelled as hers.", "OWNER_COUNT", "redemption_count",
                count=counted["count"], source="OWNER_SAID", evidence=[counted["evidence"]], limitations=["owner_said"],
            )
        )  # fmt: skip
    standing_limits = _standing(payload)[1]
    if standing_limits:
        output["limitations"] = list(dict.fromkeys([*output["limitations"], *standing_limits]))
    return output


# ------------------------------------------------------------------------------------------------ the operations
_PLAN, _PLAN_STEPS = staged("PROPOSE_PRINT_PLAN", _validate("PROPOSE_PRINT_PLAN"), _plan_plan, [_plan_assemble, _plan_finish])
_DESIGN, _DESIGN_STEPS = staged(
    "DESIGN_PRINT_PIECE", _validate("DESIGN_PRINT_PIECE"), _plan_design, [_design_assemble, _design_finish]
)
_HANDOVER, _HANDOVER_STEPS = staged("PREPARE_PRINT_HANDOVER", _validate("PREPARE_PRINT_HANDOVER"), _plan_handover, [_handover])
_REVIEW, _REVIEW_STEPS = staged("REVIEW_PRINT_RESULTS", _validate("REVIEW_PRINT_RESULTS"), _plan_review, [_review])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PROPOSE_PRINT_PLAN"): _PLAN,
    (SKILL_ID, "DESIGN_PRINT_PIECE"): _DESIGN,
    (SKILL_ID, "PREPARE_PRINT_HANDOVER"): _HANDOVER,
    (SKILL_ID, "REVIEW_PRINT_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PROPOSE_PRINT_PLAN"): _PLAN_STEPS,
    (SKILL_ID, "DESIGN_PRINT_PIECE"): _DESIGN_STEPS,
    (SKILL_ID, "PREPARE_PRINT_HANDOVER"): _HANDOVER_STEPS,
    (SKILL_ID, "REVIEW_PRINT_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PROPOSE_PRINT_PLAN"): {"CONTENT": "PRINT_PLAN", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "DESIGN_PRINT_PIECE"): {"CONTENT": "PRINT_DESIGN", "FINDING": "PRINT_FINDING"},
    (SKILL_ID, "PREPARE_PRINT_HANDOVER"): {"CONTENT": "PRINT_HANDOVER"},
    (SKILL_ID, "REVIEW_PRINT_RESULTS"): {"FINDING": "PRINT_FINDING", "LESSON": "LEDGER_LESSON"},
}
