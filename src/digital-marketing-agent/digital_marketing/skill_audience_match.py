"""Skill 11B, customer match and audiences: eligibility from platform consent entries, an audience plan by segment reference, and the results read-back."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 Skill 11b (SK-11B-R001 to SK-11B-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R248 to WC218-R261
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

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
    evidence_of,
    finding_proposal,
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
    build_index,
    checked_message,
    fact_keys,
    gate_result,
    guard_payload,
    prediction_for,
    review_result,
    stepped_checked,
    tool_ids,
)
from .skill_wave5h_common import (
    fact_value,
    refuse_identifiers,
    scrub_identifiers,
    wait_for,
    with_counsel,
    without_ask,
)
from .skills import SkillInputDenied

SKILL_ID = "FIRST_PARTY_AUDIENCE_ACTIVATION"
L4_LAYER = "skill_customer_match@1"
HORIZON_DAYS = 28
METRICS = ("match_rate", "enquiries")
PURPOSE = "customer_match"
FALLBACK = ("interest", "location")
STANDING_UNKNOWN = (
    "nei.customer_list", "nei.consent_evidence", "nei.match_results", "nei.cold_audience_cost", "nei.platform_minimum",
    "nei.platform_terms",
)  # fmt: skip
_KEEP = ("toolResults",)
_REF = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
Plan = tuple[list[dict[str, Any]], dict[str, str]]


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        refuse_identifiers(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_AUDIENCE_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        return clean

    return validate


def _no_texts(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    return {}


def _no_finalize(payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    raise AssertionError("this operation has no second step")


def _ref(value: Any) -> str | None:
    return value if isinstance(value, str) and _REF.fullmatch(value) else None


# ------------------------------------------------------------------------------------------------ what the platform shows
def audience_state(res: Results) -> dict[str, Any]:
    """The consent entries the platform recorded, the owner's declarations, the segments, deletion requests and the ad account.

    Only a platform entry (provenance OBSERVED, for this purpose) is proof of consent. A declaration is kept as the owner's
    words (OWNER_SAID) and is never counted. A fact without an id, a provenance and a date is not read at all.
    """
    context = res.get("context")
    state: dict[str, Any] = {
        "consent": {}, "declared": [], "segments": [], "deleted": {}, "account": None, "accountEvidence": None,
        "keys": fact_keys(context),
    }  # fmt: skip
    for entry in entries(context, "facts"):
        evidence, key = evidence_of(entry), entry.get("key")
        if evidence is None:
            continue
        if key in {"consent_entry", "consent_declaration"}:
            if key == "consent_entry" and entry.get("purpose") == PURPOSE and evidence["provenance"] == "OBSERVED":
                state["consent"][evidence["id"]] = evidence
            else:
                state["declared"].append({**evidence, "provenance": "OWNER_SAID"})
        elif key == "segment":
            ids = entry.get("consentEntryIds")
            reference = _ref(entry.get("segmentRef"))
            if reference is not None and isinstance(ids, list):
                state["segments"].append(
                    {
                        "ref": reference,
                        "audienceRef": _ref(entry.get("audienceRef")),
                        "consentIds": [value for value in ids if isinstance(value, str)],
                        "evidence": evidence,
                    }
                )
        elif key == "deletion_request" and _ref(entry.get("audienceRef")):
            state["deleted"][entry["audienceRef"]] = evidence
        elif key == "ad_account" and state["account"] is None:
            state["account"], state["accountEvidence"] = str(entry.get("status", "")).upper(), evidence
    for connection in entries(context, "connections"):
        evidence = evidence_of(connection)
        if state["account"] is None and evidence and connection.get("connector") == "META_ADS":
            state["account"] = "READY" if connection.get("status") == "CONNECTED" else str(connection.get("status", "")).upper()
            state["accountEvidence"] = evidence
    return state


def missing_items(state: Mapping[str, Any]) -> list[str]:
    """What stops eligibility, in the order she is helped: consent proof first, then the ad account (skill 11's gate)."""
    missing: list[str] = []
    if not state["consent"]:
        missing.append("consent_proof_missing")
    if state["account"] is None:
        missing.append("ad_account_missing")
    elif state["account"] != "READY":
        missing.append("ad_account_unknown")
    return missing


def eligible_segments(state: Mapping[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    """Segments whose every consent entry is a platform entry and that no deletion request names; and whether one was deleted."""
    deleted = set(state["deleted"])
    kept: list[dict[str, Any]] = []
    was_deleted = False
    for segment in state["segments"]:
        if not segment["consentIds"] or not all(ident in state["consent"] for ident in segment["consentIds"]):
            continue
        if segment["audienceRef"] in deleted or segment["ref"] in deleted:
            was_deleted = True
        else:
            kept.append(segment)
    return kept, was_deleted


def _deletions(state: Mapping[str, Any]) -> list[dict[str, Any]]:
    """A deletion request is an AUDIENCE_DELETE proposal at once; no plan afterwards uses that audience (SK-11B-R011)."""
    return [
        finding_proposal(
            "AUDIENCE_DELETE",
            "Delete this audience",
            "The owner asked for this audience to be deleted.",
            "DELETE_REQUESTED",
            reference,
            audienceRef=reference,
            evidence=[evidence],
            limitations=[wait_for("audience upload")],
            needsExecutor="audience upload",
        )
        for reference, evidence in sorted(state["deleted"].items())
    ]


def _finish(result: dict[str, Any], state: Mapping[str, Any]) -> dict[str, Any]:
    """Every result: the counsel marker on its owner-facing proposals, the deletion requests the owner made, and the sources
    the skill can never see (the list, the consent evidence, match results, the cold-audience cost) said as NEI."""
    proposals = with_counsel([*result["proposals"], *_deletions(state)])
    message = dict(result["ownerMessage"])
    said = {entry["code"] for entry in message["unknown"]}
    message["unknown"] = [*message["unknown"], *(item(code) for code in STANDING_UNKNOWN[:4] if code not in said)][:8]
    return {**result, "proposals": proposals, "ownerMessage": message}


def _standing_unknown(dropped: int) -> list[dict[str, Any]]:
    return [*(item(code) for code in STANDING_UNKNOWN), *([item("limit.identifier_dropped")] if dropped else [])]


def _declaration(state: Mapping[str, Any]) -> dict[str, Any] | None:
    if not state["declared"]:
        return None
    return {"provenance": "OWNER_SAID", "countedAsProof": False, "evidenceIds": [entry["id"] for entry in state["declared"]]}


def _ask_for(missing: list[str]) -> dict[str, Any] | None:
    if "consent_proof_missing" in missing:
        return item("ask.consent_record")
    return item("ask.ad_account_link") if missing else None


# ------------------------------------------------------------------------------------------------ ASSESS_AUDIENCE_ELIGIBILITY
def _plan_assess(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [context_request(request, ["facts", "profile", "connections"]), ledger_request(request, SKILL_ID, False)]
    return requests, tool_ids(requests)


def _assemble_assess(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    res, dropped = scrub_identifiers(res)
    state = audience_state(res)
    missing = missing_items(state)
    eligible = not missing
    proofs = list(state["consent"].values())
    evidence = [*proofs, *([state["accountEvidence"]] if state["accountEvidence"] else [])]
    status = "ELIGIBLE" if eligible else "NOT_ELIGIBLE"
    proposals = [
        finding_proposal(
            "AUDIENCE_ELIGIBILITY",
            "Audience eligibility",
            "What the platform holds as proof of consent.",
            "ELIGIBILITY",
            status,
            status=status,
            missing=missing,
            declaration=_declaration(state),
            fallback=list(FALLBACK),
            platformMinimum="unknown",
            platformTerms="unknown",
            evidence=evidence,
            limitations=["list_not_visible", wait_for("audience upload")],
        )
    ]
    observed: list[dict[str, Any]] = []
    if proofs:
        observed.append(item("consent.platform_entries", {"count": len(proofs)}, [entry["id"] for entry in proofs][:6]))
    if state["declared"]:
        observed.append(item("consent.declaration_not_proof", {}, [entry["id"] for entry in state["declared"]][:3]))
    if state["accountEvidence"] and state["account"] == "READY":
        observed.append(item("facts.ad_account_ready", {}, [state["accountEvidence"]["id"]]))
    if state["deleted"]:
        observed.append(
            item(
                "audience.deletion_requested", {"count": len(state["deleted"])}, [e["id"] for e in state["deleted"].values()][:3]
            )
        )
    refs = [ident for entry in observed for ident in entry.get("evidenceRefs", [])]
    message = checked_message(
        state["keys"],
        observed=observed,
        unknown=_standing_unknown(dropped),
        ask=_ask_for(missing),
        next_step=item("audience.consent_then_ask_again") if missing else item("audience.plan_when_asked"),
        options=[item("option.start_consent"), item("option.fallback_interest_location"), item("option.not_now")]
        if missing
        else [item("option.not_now")],
        evidence_refs=refs,
    )
    limits = ["list_not_visible", "counsel_not_reviewed", *missing]
    result = result_body("AUDIENCE_ELIGIBILITY_REVIEW", "COMPLETE" if eligible else "NOT_READY", proposals, limits, message)
    return _finish(result, state)


# ------------------------------------------------------------------------------------------------ PLAN_AUDIENCE_TEST
def _plan_plan(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [
        context_request(request, ["facts", "profile", "connections"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=PLAN_AUDIENCE_TEST"),
    ]
    return requests, tool_ids(requests)


def _assemble_plan(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "AUDIENCE_TEST_PLAN"
    res, dropped = scrub_identifiers(res)
    state = audience_state(res)
    missing = missing_items(state)
    if missing:
        return _finish(gate_result(kind, missing[0], _ask_for(missing) or item("ask.consent_record"), state["keys"]), state)
    segments, was_deleted = eligible_segments(state)
    if not segments:
        reason = "audience_deleted" if was_deleted else "segment_missing"
        gated = gate_result(kind, reason, item("ask.segment_confirmation"), state["keys"])
        return _finish({**gated, "withheld": [{"code": reason}]}, state)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return _finish(cost_not_cleared(kind, decision, ["counsel_not_reviewed"]), state)
    parsed = model_json(res.get("model"))
    if parsed is None:
        return _finish(model_unavailable(kind, res.get("model"), ["counsel_not_reviewed"]), state)
    index = build_index(res, ("facts",))
    chosen = next((segment for segment in segments if segment["ref"] == parsed.get("segmentRef")), None)
    evidence = cite(index, parsed.get("evidenceIds"))
    withheld: list[dict[str, str]] = []
    unknown = [item(code) for code in ("nei.match_results", "nei.platform_minimum", "nei.platform_terms")]
    if chosen is None or evidence is None:
        withheld.append({"code": "segment_unknown" if chosen is None else "evidence_missing"})
        message = checked_message(
            state["keys"], unknown=[item("nei.not_enough_information"), *unknown], next_step=item("audience.add_evidence")
        )
        result = result_body(kind, "PARTIAL", [], ["counsel_not_reviewed", "not_enough_info"], message, withheld)
        return _finish(result, state)
    prediction, why = prediction_for(
        parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, "PLAN_AUDIENCE_TEST", ledger_ready(res.get("ledger")),
        chosen["ref"],
    )  # fmt: skip
    if why == "prediction_refused":
        withheld.append({"code": why})
    if prediction is None:
        unknown.append(item("nei.prediction", {"reason": why}))
    share = _share(res)
    used = list(dict.fromkeys([*chosen["consentIds"], chosen["evidence"]["id"], *[entry["id"] for entry in evidence]]))
    cited = [index[ident] for ident in used if ident in index]
    expected = (
        {name: prediction["payload"][name] for name in ("low", "high", "unit", "basis")} if prediction is not None else None
    )
    plan = finding_proposal(
        "AUDIENCE_PLAN", "Audience test", "One audience test described by a segment reference.", "PLAN", chosen["ref"],
        segmentRef=chosen["ref"],
        audienceBasis={"provenance": "INFERRED", "evidenceIds": [entry["id"] for entry in evidence]},
        capShare=share, expectedRange=expected, evidence=cited,
        limitations=["list_not_visible", wait_for("audience upload"), *([] if share is not None else ["cap_share_unknown"])],
        needsExecutor="audience upload", **_model_fields(model_info(res.get("model"))),
    )  # fmt: skip
    proposals = [*([prediction] if prediction else []), plan]
    refs = [entry["id"] for entry in cited]
    message = checked_message(
        state["keys"],
        observed=[item("segments.confirmed", {"segment": chosen["ref"]}, refs[:6])],
        unknown=[
            *unknown,
            *([item("nei.cold_audience_cost")] if not ledger_ready(res.get("ledger")) else []),
            *_dropped(dropped),
        ],
        next_step=item("audience.approve_test"),
        options=[item("option.approve"), item("option.skip")],
        evidence_refs=refs,
    )
    limits = ["list_not_visible", "counsel_not_reviewed", "executor_not_built"]
    return _finish(result_body(kind, "PARTIAL" if withheld else "COMPLETE", proposals, limits, message, withheld), state)


def _dropped(count: int) -> list[dict[str, Any]]:
    return [item("limit.identifier_dropped")] if count else []


def _share(res: Results) -> float | None:
    """The share of the approved cap, only as the owner's own fact: a share outside 0 to 1 is refused, never rounded into range."""
    value, evidence = fact_value(res.get("context"), "approved_cap_share")
    if evidence and isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= 1:
        return float(value)
    return None


def _model_fields(info: dict[str, str]) -> dict[str, str]:
    return {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}


# ------------------------------------------------------------------------------------------------ REVIEW_AUDIENCE_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["facts", "profile", "connections"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_AUDIENCE_RESULTS"),
    ]
    return requests, tool_ids(requests)


def _assemble_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    res, _ = scrub_identifiers(res)
    state = audience_state(res)
    result = review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind="AUDIENCE_RESULTS_REVIEW",
        finding_type="AUDIENCE_FINDING",
        known=state["keys"],
        ask_key="match_note",
        nei=["nei.match_results", "nei.cold_audience_cost", "nei.customer_list", "nei.consent_evidence"],
    )
    return _finish(without_ask(result), state)


_ASSESS, _ASSESS_STEPS = stepped_checked(
    "ASSESS_AUDIENCE_ELIGIBILITY",
    _validate("ASSESS_AUDIENCE_ELIGIBILITY"),
    _plan_assess,
    _assemble_assess,
    _no_texts,
    _no_finalize,
)
_PLAN, _PLAN_STEPS = stepped_checked(
    "PLAN_AUDIENCE_TEST", _validate("PLAN_AUDIENCE_TEST"), _plan_plan, _assemble_plan, _no_texts, _no_finalize
)
_REVIEW, _REVIEW_STEPS = stepped_checked(
    "REVIEW_AUDIENCE_RESULTS", _validate("REVIEW_AUDIENCE_RESULTS"), _plan_review, _assemble_review, _no_texts, _no_finalize
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "ASSESS_AUDIENCE_ELIGIBILITY"): _ASSESS,
    (SKILL_ID, "PLAN_AUDIENCE_TEST"): _PLAN,
    (SKILL_ID, "REVIEW_AUDIENCE_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "ASSESS_AUDIENCE_ELIGIBILITY"): _ASSESS_STEPS,
    (SKILL_ID, "PLAN_AUDIENCE_TEST"): _PLAN_STEPS,
    (SKILL_ID, "REVIEW_AUDIENCE_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "ASSESS_AUDIENCE_ELIGIBILITY"): {"FINDING": "AUDIENCE_ELIGIBILITY"},
    (SKILL_ID, "PLAN_AUDIENCE_TEST"): {"FINDING": "AUDIENCE_PLAN", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "REVIEW_AUDIENCE_RESULTS"): {"FINDING": "AUDIENCE_FINDING", "LESSON": "LEDGER_LESSON"},
}
