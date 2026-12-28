"""Skill CMP, campaign manager: one campaign brief from the owner's own figures, a readiness check before any spend, a watch against her stop rule and a closing report."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill CMP (SK-CMP-R001 to SK-CMP-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R276 to WC218-R290
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_support_b import policy_verdict, usable_data
from .skill_s3_common import eligible_audiences
from .skill_wave3_common import (
    CHANNELS,
    Results,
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
    PENDING,
    brand_rules,
    build_index,
    checked_message,
    executor_needed,
    fact_keys,
    gate_result,
    guard_payload,
    owner_numbers,
    prediction_for,
    review_result,
    screen_text,
    stepped_checked,
    tool_ids,
)
from .skill_wave5h_common import E3_PACK, fact_value, owner_fact, sample_gate, wait_for, with_counsel, without_ask
from .skills import SkillInputDenied

SKILL_ID = "CAMPAIGN_MANAGER"
L4_LAYER = "skill_campaign_manager@1"
HORIZON_DAYS = 28
METRICS = ("enquiries",)
TEST_VARIANTS = 2
DESTINATIONS = frozenset({"whatsapp_click", "call", "booking"})
STANDING_UNKNOWN = ("nei.per_ad_results", "nei.spend", "nei.competitor_offers", "nei.reply_times", "nei.other_campaigns")
CHECKS = (
    ("destination", "destination_missing", "ask.set_destination"),
    ("tracking", "tracking_missing", "ask.confirm_tracking"),
    ("page", "page_missing", "ask.link_page"),
    ("cap", "cap_missing", "ask.approve_cap"),
    ("reply_path", "reply_path_missing", "ask.reply_by_hand"),
)
_KEEP = ("toolResults", "theme", "offerRef", "channel")
_REF = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
Plan = tuple[list[dict[str, Any]], dict[str, str]]


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_CMP_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        if clean.setdefault("channel", "facebook") not in CHANNELS:
            raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
        if clean.get("theme") is not None and not isinstance(clean["theme"], Mapping):
            raise SkillInputDenied("DMA_CMP_THEME_INVALID")
        if clean.get("offerRef") is not None and not (isinstance(clean["offerRef"], str) and _REF.fullmatch(clean["offerRef"])):
            raise SkillInputDenied("DMA_CMP_OFFER_INVALID")
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        return clean

    return validate


def _model_fields(info: dict[str, str]) -> dict[str, str]:
    return {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}


def _no_texts(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    return {}


def _no_finalize(payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    raise AssertionError("this operation has no second step")


# ------------------------------------------------------------------------------------------------ what the owner holds
def connected_channels(context: Mapping[str, Any] | None) -> dict[str, dict[str, str]]:
    """The channels she has connected, each with the connection entry that shows it."""
    found: dict[str, dict[str, str]] = {}
    for entry in entries(context, "connections"):
        evidence = evidence_of(entry)
        if evidence and entry.get("status") == "CONNECTED" and isinstance(entry.get("connector"), str):
            found.setdefault(entry["connector"].lower(), evidence)
    return found


def approved_theme(payload: Mapping[str, Any]) -> dict[str, str] | None:
    """The approved theme the platform passes in the payload; it counts only with a reference and the date of her approval."""
    theme = payload.get("theme")
    if not isinstance(theme, Mapping) or theme.get("approved") is not True:
        return None
    reference, approved_at = theme.get("nodeRef"), theme.get("approvedAt")
    if not (isinstance(reference, str) and _REF.fullmatch(reference) and isinstance(approved_at, str) and approved_at.strip()):
        return None
    return {"id": reference, "provenance": "OWNER_SAID", "observedAt": approved_at.strip()[:40]}


def readiness_checks(res: Results) -> list[dict[str, Any]]:
    """The five checks before any spend. An absent or unusable fact is "not met"; the reply path is her answering by hand."""
    context = res.get("context")
    destination, destination_ev = fact_value(context, "destination")
    tracking, tracking_ev = fact_value(context, "tracking")
    cap, cap_ev = fact_value(context, "owner_approved_cap")
    reply, reply_ev = fact_value(context, "reply_path")
    page_ev = connected_channels(context).get("facebook")
    met = {
        "destination": (destination in DESTINATIONS, destination_ev),
        "tracking": (tracking is True, tracking_ev),
        "page": (page_ev is not None, page_ev),
        "cap": (cap is True, cap_ev),
        "reply_path": (reply == "owner_by_hand", reply_ev),
    }
    return [
        {"item": name, "met": met[name][0], "code": code, "evidence": met[name][1] if met[name][0] else None}
        for name, code, _ask in CHECKS
    ]


def _fix_list(checks: list[dict[str, Any]]) -> list[str]:
    return [check["code"] for check in checks if not check["met"]]


# ------------------------------------------------------------------------------------------------ BUILD_CAMPAIGN_BRIEF
def _plan_brief(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [
        context_request(request, ["profile", "facts", "goals", "connections", "approved_offers", "brand"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=BUILD_CAMPAIGN_BRIEF"),
    ]
    return requests, tool_ids(requests)


def _figure(context: Mapping[str, Any] | None, key: str, field: str) -> dict[str, Any] | None:
    """An owner's figure with the id of the fact it came from; a figure with no fact is never written."""
    entry = owner_fact(context, key)
    value = entry.get(field) if entry else None
    if entry is None or not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        return None
    return {"value": value, "evidenceId": str(entry["id"])}


def _record(evidence: dict[str, dict[str, str]], entry: Mapping[str, Any] | None) -> None:
    found = evidence_of(entry) if entry else None
    if found:
        evidence.setdefault(found["id"], found)


def _stop_rules(context: Mapping[str, Any] | None, evidence: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    """The owner's own stop rules, each with the fact it came from; the skill sets no threshold."""
    rules: list[dict[str, Any]] = []
    for entry in entries(context, "facts"):
        if entry.get("key") != "stop_rule" or not evidence_of(entry):
            continue
        metric, comparator, threshold = entry.get("metric"), entry.get("comparator"), entry.get("threshold")
        if isinstance(metric, str) and _REF.fullmatch(metric) and comparator in {"below", "above"} and is_number(threshold):
            _record(evidence, entry)
            rules.append(
                {"ruleRef": str(entry["id"]), "metric": metric, "comparator": comparator, "threshold": threshold,
                 "evidenceId": str(entry["id"])}
            )  # fmt: skip
    return rules


def _paid_part(context: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """A paid part is a separate artifact that waits for her spend approval; the brief never carries spend authority."""
    value, _ = fact_value(context, "paid_part_requested")
    if value is not True:
        return None
    return {
        "artifact": "SEPARATE", "marker": "owner_approved_spend_required", "standingRuleEligible": False,
        "executorNeeded": executor_needed("meta.ads.boost.create", E3_PACK),
    }  # fmt: skip


def _assemble_brief(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "CAMPAIGN_BRIEF_RESULT"
    context = res.get("context")
    known = fact_keys(context)
    theme = approved_theme(payload)
    if theme is None:
        return gate_result(kind, "theme_missing", item("ask.approved_theme"), known)
    channels = connected_channels(context)
    if not channels:
        return gate_result(kind, "channel_missing", item("ask.connect_channel"), known)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, ["counsel_not_reviewed"])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), ["counsel_not_reviewed"])
    evidence: dict[str, dict[str, str]] = {theme["id"]: theme, **{ev["id"]: ev for ev in channels.values()}}
    goal_entry = next((e for e in entries(context, "goals") if evidence_of(e) and clean_text(e.get("value"), 200)), None)
    goal = {"text": str(goal_entry["value"]).strip(), "evidenceId": str(goal_entry["id"])} if goal_entry else None
    offer = next((e for e in entries(context, "approved_offers") if e["id"] == payload.get("offerRef") and evidence_of(e)), None)
    zone_entries = [
        e
        for e in entries(context, "facts")
        if e.get("key") == "audience_zone" and evidence_of(e) and clean_text(e.get("area"), 80)
    ]
    zones = [{"zone": str(e["area"]).strip(), "evidenceId": str(e["id"])} for e in zone_entries]
    budget, timeline = _figure(context, "campaign_budget", "value"), _figure(context, "campaign_timeline", "days")
    rules = _stop_rules(context, evidence)
    checks = readiness_checks(res)
    fix = _fix_list(checks)
    for entry in (
        goal_entry,
        offer,
        *zone_entries,
        owner_fact(context, "campaign_budget"),
        owner_fact(context, "campaign_timeline"),
    ):
        _record(evidence, entry)
    for check in checks:
        if check["evidence"]:
            evidence.setdefault(check["evidence"]["id"], check["evidence"])
    gate = sample_gate(context, TEST_VARIANTS)
    for entry in gate["evidence"]:
        evidence.setdefault(entry["id"], entry)
    test: dict[str, Any] = {
        "proposed": bool(gate["met"]), "variants": TEST_VARIANTS, "requiredSamplePerVariant": gate["required"],
        "forecastVolume": gate["forecast"], "reason": gate["reason"] or None,
        "reportedAs": None if gate["met"] else "directional_not_tested",
    }  # fmt: skip
    index = build_index(res, ("facts", "goals"), observed=evidence)
    days = timeline["value"] if timeline and isinstance(timeline["value"], int) and timeline["value"] <= 365 else HORIZON_DAYS
    prediction, why = prediction_for(
        parsed.get("prediction"), index, METRICS, int(days), SKILL_ID, "BUILD_CAMPAIGN_BRIEF", ledger_ready(res.get("ledger")),
        theme["id"],
    )  # fmt: skip
    withheld: list[dict[str, str]] = [{"code": why}] if why == "prediction_refused" else []
    owned = owner_numbers([*entries(context, "facts"), *entries(context, "goals"), *entries(context, "approved_offers")])
    wording = clean_text(parsed.get("wording"), 300)
    if wording is not None:
        problem = screen_text([wording], language=payload["language"], raw_language=None, rules=brand_rules(context), owned=owned)
        if problem:
            withheld.append({"code": problem})
            wording = None
    brief = {
        "type": "CAMPAIGN_BRIEF_PLAN",
        "goal": goal,
        "themeRef": {"nodeRef": theme["id"], "evidenceId": theme["id"]},
        "offerRef": {"ref": str(offer["id"]), "evidenceId": str(offer["id"])} if offer else None,
        "zones": zones,
        "channels": [{"channel": name, "evidenceId": ev["id"]} for name, ev in sorted(channels.items())],
        "budgetFromOwner": budget,
        "timeline": {"days": timeline["value"], "evidenceId": timeline["evidenceId"]} if timeline else None,
        "stopRules": rules,
        "test": test,
        "paidPart": _paid_part(context),
        "readiness": {
            "state": "PASS" if not fix else "FIX",
            "checks": [{"item": c["item"], "met": c["met"], "evidenceId": c["evidence"]["id"] if c["evidence"] else None} for c in checks],
            "fixList": fix,
        },
        "markedReady": not fix,
        "evidence": list(evidence.values()),
        "limitations": ["competitor_offers_unread", "spend_unread", "other_campaigns_unread", wait_for("owner action")],
        "executorNeeded": executor_needed("none", "none"),
        **_model_fields(model_info(res.get("model"))),
    }  # fmt: skip
    pending = {
        "brief": brief, "prediction": prediction, "why": why, "withheld": withheld, "wording": wording,
        "known": sorted(known), "fix": fix, "themeId": theme["id"],
    }  # fmt: skip
    return {PENDING: pending}


def _texts_brief(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    return {payload["channel"]: pending["wording"]} if pending["wording"] else {}


def _finalize_brief(
    payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]
) -> dict[str, Any]:
    kind = "CAMPAIGN_BRIEF_RESULT"
    brief, withheld = dict(pending["brief"]), list(pending["withheld"])
    known = set(pending["known"])
    body = "Campaign brief."
    unknown = [item(code) for code in STANDING_UNKNOWN]
    limits = ["executor_not_built", "counsel_not_reviewed"]
    if pending["wording"]:
        result = checked.get(payload["channel"])
        verdict, rule_set = policy_verdict(result)
        if verdict == "ALLOW":
            body = pending["wording"]
            brief["policyVerdict"] = {"verdict": verdict, "ruleSetVersion": rule_set}
        elif verdict == "BLOCK":
            withheld.append({"code": "policy_blocked"})
        elif usable_data(result) is None or verdict == "HOLD_FOR_OWNER":
            # not_enabled or unavailable: the platform did not check the wording, which is never a pass.
            withheld.append({"code": "claims_unchecked"})
            unknown.append(item("limit.claims_unchecked"))
        else:
            withheld.append({"code": "policy_changes"})
    proposals: list[dict[str, Any]] = [pending["prediction"]] if pending["prediction"] else []
    proposals.append(
        {
            "proposalKey": _key("campaign_brief", pending["themeId"], str((brief["offerRef"] or {}).get("ref", ""))),
            "kind": "CAMPAIGN_BRIEF",
            "title": "Campaign brief",
            "body": body,
            "payload": brief,
        }
    )
    if pending["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": pending["why"]}))
    if brief["test"]["reportedAs"]:
        unknown.append(item("limit.directional_not_tested"))
    refs = [entry["id"] for entry in brief["evidence"]]
    absent = (
        ("campaign_budget", brief["budgetFromOwner"] is None),
        ("destination", "destination_missing" in pending["fix"]),
        ("stop_rule", not brief["stopRules"]),
    )
    ask = next((item(f"ask.{key}") for key, is_absent in absent if is_absent and key not in known), None)
    message = checked_message(
        known,
        observed=[
            item("theme.approved", {}, [pending["themeId"]]),
            item("channels.connected", {"count": len(brief["channels"])}, [c["evidenceId"] for c in brief["channels"]][:6]),
        ],
        unknown=unknown,
        ask=ask,
        next_step=item("brief.approve"),
        options=[item("option.approve"), item("option.edit"), item("option.not_now")],
        evidence_refs=refs,
    )
    status = "COMPLETE" if not withheld else "PARTIAL"
    return result_body(kind, status, with_counsel(proposals), limits, message, withheld)


# ------------------------------------------------------------------------------------------------ CHECK_CAMPAIGN_READINESS
def _plan_readiness(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [context_request(request, ["connections", "facts"]), ledger_request(request, SKILL_ID, False)]
    return requests, tool_ids(requests)


def _assemble_readiness(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    checks = readiness_checks(res)
    fix = _fix_list(checks)
    known = fact_keys(res.get("context"))
    evidence = [check["evidence"] for check in checks if check["evidence"]]
    proposal = finding_proposal(
        "CAMPAIGN_FINDING", "Readiness before spend", "The five checks before any spend.", "READINESS", "PASS" if not fix else "FIX",
        result="PASS" if not fix else "FIX",
        checks=[{"item": c["item"], "met": c["met"], "evidenceId": c["evidence"]["id"] if c["evidence"] else None} for c in checks],
        fixList=fix, evidence=evidence, limitations=["tracking_unverified", "reply_path_by_hand"],
    )  # fmt: skip
    first = next((ask for check, (_, _, ask) in zip(checks, CHECKS, strict=True) if not check["met"]), None)
    unknown = [item(code) for code in STANDING_UNKNOWN]
    audiences = eligible_audiences(res.get("context"))[:4]
    message = checked_message(
        known,
        observed=[
            *[item("readiness.item_met", {"item": c["item"]}, [c["evidence"]["id"]]) for c in checks if c["evidence"]],
            *[item("audience.eligible", {"channel": a["channel"], "count": a["count"]}, [a["evidence"]["id"]]) for a in audiences],
        ],
        unknown=unknown,
        ask=item(first) if first else None,
        next_step=item("readiness.fix_first_item") if fix else item("readiness.brief_can_be_approved"),
        options=[item("option.done"), item("option.help"), item("option.later")] if fix else [],
        evidence_refs=[*[entry["id"] for entry in evidence], *[a["evidence"]["id"] for a in audiences]],
    )
    limits = ["counsel_not_reviewed", *fix]
    return result_body("CAMPAIGN_READINESS", "NOT_READY" if fix else "COMPLETE", with_counsel([proposal]), limits, message)


# ------------------------------------------------------------------------------------------------ REVIEW_CAMPAIGN_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["facts", "goals"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_CAMPAIGN_RESULTS"),
    ]
    return requests, tool_ids(requests)


def latest_results(res: Results) -> dict[str, tuple[Any, dict[str, str]]]:
    """The latest value of each metric the platform recorded or the owner counted, with the entry that shows it."""
    found: dict[str, tuple[Any, dict[str, str]]] = {}
    recorded = entries(res.get("ledger"), "results") if ledger_ready(res.get("ledger")) else []
    counted = [entry for entry in entries(res.get("context"), "facts") if entry.get("key") == "owner_count"]
    for entry in [*recorded, *counted]:
        evidence, metric, value = evidence_of(entry), entry.get("metric"), entry.get("value")
        if evidence and isinstance(metric, str) and is_number(value):
            previous = found.get(metric)
            if previous is None or evidence["observedAt"] >= previous[1]["observedAt"]:
                found[metric] = (value, evidence)
    return found


def rule_recommendation(res: Results) -> dict[str, Any] | None:
    """A stop (or scale) recommendation only against a threshold the owner set; the skill has no figure of its own and never pauses."""
    results = latest_results(res)
    for key, payload_type, title in (
        ("stop_rule", "STOP_RECOMMENDATION", "Stop rule reached"),
        ("scale_rule", "SCALE_RECOMMENDATION", "Scale rule reached"),
    ):
        for entry in entries(res.get("context"), "facts"):
            rule_evidence = evidence_of(entry)
            metric, comparator, threshold = entry.get("metric"), entry.get("comparator"), entry.get("threshold")
            seen = results.get(metric) if isinstance(metric, str) else None
            if entry.get("key") != key or not rule_evidence or seen is None or not is_number(threshold):
                continue
            value, observed_evidence = seen
            if (comparator == "below" and value < threshold) or (comparator == "above" and value > threshold):
                return finding_proposal(
                    payload_type, title, "The owner's own rule was reached; she decides.", "RECOMMENDED", str(entry["id"]),
                    rule={"ruleRef": str(entry["id"]), "metric": metric, "comparator": comparator, "threshold": threshold},
                    observed={"value": value, "evidenceId": observed_evidence["id"]},
                    evidence=[rule_evidence, observed_evidence], ownerDecision="PENDING",
                    limitations=[wait_for("ads executor"), "spend_unread"],
                )  # fmt: skip
    return None


def _assemble_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    known = fact_keys(res.get("context"))
    result = review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind="CAMPAIGN_RESULTS_REVIEW",
        finding_type="CAMPAIGN_FINDING",
        known=known,
        ask_key="owner_count",
        nei=list(STANDING_UNKNOWN),
    )
    recommendation = rule_recommendation(res)
    if recommendation is not None and "cost_not_cleared" not in result["limitations"]:
        previous = result["ownerMessage"]
        refs = [entry["id"] for entry in recommendation["payload"]["evidence"]]
        message = checked_message(
            known,
            observed=[*previous["observed"], item("rule.reached", {"rule": recommendation["payload"]["rule"]["ruleRef"]}, refs)],
            unknown=previous["unknown"],
            ask=previous["ask"],
            next_step=item("results.decide_recommendation"),
            options=[item("option.stop"), item("option.continue"), item("option.change")],
            evidence_refs=[*previous["evidenceRefs"], *refs],
        )
        result = {**result, "ownerMessage": message, "proposals": [*result["proposals"], recommendation]}
    return {
        **result,
        "proposals": with_counsel(result["proposals"]),
        "limitations": [*result["limitations"], "counsel_not_reviewed"],
    }


# ------------------------------------------------------------------------------------------------ CLOSE_CAMPAIGN
def _plan_close(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["facts", "goals"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=CLOSE_CAMPAIGN"),
    ]
    return requests, tool_ids(requests)


def _closing_digest(res: Results) -> dict[str, Any] | None:
    """The closing report from what the ledger recorded: each result, and each earlier prediction beside what happened."""
    rows: list[dict[str, Any]] = []
    evidence: dict[str, dict[str, str]] = {}
    for entry in entries(res.get("ledger"), "results")[:8]:
        found = evidence_of(entry)
        if found and isinstance(entry.get("metric"), str) and is_number(entry.get("value")):
            rows.append({"metric": entry["metric"], "value": entry["value"], "evidenceId": found["id"]})
            evidence[found["id"]] = found
    if not rows:
        return None
    actual = {row["metric"]: row["value"] for row in rows}
    checks: list[dict[str, Any]] = []
    for entry in entries(res.get("ledger"), "predictions")[:8]:
        found = evidence_of(entry)
        metric, low, high = entry.get("metric"), entry.get("low"), entry.get("high")
        if found and metric in actual and is_number(low) and is_number(high):
            evidence[found["id"]] = found
            checks.append(
                {"predictionId": found["id"], "metric": metric, "low": low, "high": high, "actual": actual[metric],
                 "inside": low <= actual[metric] <= high}
            )  # fmt: skip
    goals = [str(entry["id"]) for entry in entries(res.get("context"), "goals") if evidence_of(entry)]
    payload = {
        "type": "CAMPAIGN_CLOSING_DIGEST", "state": "CLOSING", "rows": rows, "predictionChecks": checks, "goalRefs": goals,
        "nextCampaign": "BUILD_CAMPAIGN_BRIEF", "evidence": list(evidence.values()), "limitations": ["spend_unread", "per_ad_unread"],
    }  # fmt: skip
    return {
        "proposalKey": _key("digest", "campaign_closing", *sorted(evidence)),
        "kind": "DIGEST",
        "title": "Campaign closing report",
        "body": "Results against the goal and the earlier predictions.",
        "payload": payload,
    }


def _assemble_close(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    known = fact_keys(res.get("context"))
    result = without_ask(
        review_result(
            payload,
            res,
            skill_id=SKILL_ID,
            kind="CAMPAIGN_CLOSING_REVIEW",
            finding_type="CAMPAIGN_FINDING",
            known=known,
            ask_key="owner_count",
            nei=list(STANDING_UNKNOWN),
        )
    )
    digest = _closing_digest(res) if ledger_ready(res.get("ledger")) and "cost_not_cleared" not in result["limitations"] else None
    proposals = [*([digest] if digest else []), *result["proposals"]]
    return {**result, "proposals": with_counsel(proposals), "limitations": [*result["limitations"], "counsel_not_reviewed"]}


_BRIEF, _BRIEF_STEPS = stepped_checked(
    "BUILD_CAMPAIGN_BRIEF", _validate("BUILD_CAMPAIGN_BRIEF"), _plan_brief, _assemble_brief, _texts_brief, _finalize_brief
)
_READINESS, _READINESS_STEPS = stepped_checked(
    "CHECK_CAMPAIGN_READINESS",
    _validate("CHECK_CAMPAIGN_READINESS"),
    _plan_readiness,
    _assemble_readiness,
    _no_texts,
    _no_finalize,
)
_REVIEW, _REVIEW_STEPS = stepped_checked(
    "REVIEW_CAMPAIGN_RESULTS", _validate("REVIEW_CAMPAIGN_RESULTS"), _plan_review, _assemble_review, _no_texts, _no_finalize
)
_CLOSE, _CLOSE_STEPS = stepped_checked(
    "CLOSE_CAMPAIGN", _validate("CLOSE_CAMPAIGN"), _plan_close, _assemble_close, _no_texts, _no_finalize
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "BUILD_CAMPAIGN_BRIEF"): _BRIEF,
    (SKILL_ID, "CHECK_CAMPAIGN_READINESS"): _READINESS,
    (SKILL_ID, "REVIEW_CAMPAIGN_RESULTS"): _REVIEW,
    (SKILL_ID, "CLOSE_CAMPAIGN"): _CLOSE,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "BUILD_CAMPAIGN_BRIEF"): _BRIEF_STEPS,
    (SKILL_ID, "CHECK_CAMPAIGN_READINESS"): _READINESS_STEPS,
    (SKILL_ID, "REVIEW_CAMPAIGN_RESULTS"): _REVIEW_STEPS,
    (SKILL_ID, "CLOSE_CAMPAIGN"): _CLOSE_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "BUILD_CAMPAIGN_BRIEF"): {"CAMPAIGN_BRIEF": "CAMPAIGN_BRIEF_PLAN", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "CHECK_CAMPAIGN_READINESS"): {"FINDING": "CAMPAIGN_FINDING"},
    (SKILL_ID, "REVIEW_CAMPAIGN_RESULTS"): {"FINDING": "CAMPAIGN_FINDING", "LESSON": "LEDGER_LESSON"},
    (SKILL_ID, "CLOSE_CAMPAIGN"): {"DIGEST": "CAMPAIGN_CLOSING_DIGEST", "FINDING": "CAMPAIGN_FINDING", "LESSON": "LEDGER_LESSON"},
}
