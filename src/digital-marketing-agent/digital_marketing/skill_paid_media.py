"""Skill 11, paid advertising: the boost plan and the results read-back. The skill plans and recommends; it never creates, changes, pauses or pays for an ad."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 Skill 11 (SK-11-R001 to SK-11-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R233 to WC218-R247
# Constitutional basis: C-041, C-049, C-056, C-058, C-062, C-063, C-059

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_wave3_common import (
    Results,
    clean_text,
    cost_not_cleared,
    credit_decision,
    entries,
    evidence_of,
    finding_proposal,
    is_number,
    ledger_ready,
    model_info,
    model_json,
    model_unavailable,
    range_of,
    result_body,
)
from .skill_wave4f_common import (
    ask_unless_known,
    brand_rules,
    build_index,
    checked_message,
    evidence_for,
    fact_keys,
    owner_numbers,
    prediction_for,
    read_observation,
    review_result,
    screen_text,
)
from .skill_wave5g_common import (
    MONEY,
    OWNER_PROVENANCE,
    Next,
    after_policy,
    base_validate,
    batch,
    counsel,
    digest_of,
    model_fields,
    not_ready_result,
    policy_batch,
    read_connection,
    screen_claims,
    skipped_sources,
    held_results,
    slim,
    spec_context,
    spec_credit,
    spec_ledger,
    spec_model,
    spec_observe,
    staged,
    standing_unknown,
)

SKILL_ID = "PAID_MEDIA_MANAGEMENT"
L4_LAYER = "skill_paid_advertising@1"
SOURCE = "instagram.connected_media"
READ_SCOPE = "instagram_basic"
HORIZON_DAYS = 28
METRICS = ("enquiries_for_boost",)
# Sources the skill never builds; each is said as "not observable yet" with its gate named.
NEVER_BUILT = ("meta.ad_library", "meta.page_insights", "competitor.public")
KINDS = ("profile", "facts", "goals", "connections", "brand", "approved_offers")
# The facts the platform holds before any plan; an absent or unknown one is not met, never assumed.
READINESS = (
    ("ad_account", "ad_account_missing"),
    ("tracking", "tracking_missing"),
    ("destination", "destination_missing"),
    ("boost_enabled", "boost_disabled"),
)
MET = frozenset({"READY", "ENABLED", "VERIFIED", "CONFIRMED", "TRUE"})
CALLS_TO_ACTION = frozenset({"MESSAGE_US", "CALL_NOW", "LEARN_MORE", "BOOK_NOW", "GET_OFFER"})
STOP_RULES = frozenset({"COST_PER_ENQUIRY_CEILING", "END_DATE", "SHARE_USED"})
MAX_ZONES = 5
MAX_VARIANTS = 2
PLAN_TYPE, FINDING_TYPE, TEXT_TYPE = "BOOST_PLAN", "BOOST_FINDING", "AD_TEXT_DRAFT"
PLAN, REVIEW = "PLAN_BOOST", "REVIEW_BOOST_RESULTS"
OPERATION_NAMES = (PLAN, REVIEW)
DISCLOSURE = "disclosure.paid_by_business"
Build = Callable[..., dict[str, Any]]


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = base_validate(payload, operation, L4_LAYER, None, "DMA_PAID_DOMAIN_INVALID")
        clean["skippedSources"] = skipped_sources(payload, (SOURCE,))
        return clean

    return validate


def _unknown(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """What the skill cannot see: which post worked, competitor ads and cost per result."""
    return [item("nei.which_post_worked"), item("nei.competitor_ads"), item("nei.cost_per_result")]


# ------------------------------------------------------------------------------------------------ PLAN_BOOST
def _first_plan(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_context(KINDS), spec_ledger(SKILL_ID, False))


def _readiness(context: Any) -> tuple[list[str], str, dict[str, Any] | None]:
    """The first missing fact names the reason; every missing one is named. The value of a fact is a status and never echoed."""
    missing: list[str] = []
    reason = ""
    destination: dict[str, Any] | None = None
    facts = {entry.get("key"): entry for entry in entries(context, "facts")}
    for name, code in READINESS:
        fact = facts.get(name)
        value = fact.get("value") if fact else None
        if fact is not None and str(value).strip().upper() in MET and evidence_of(fact) is not None:
            destination = fact if name == "destination" else destination
        else:
            missing.append(name)
            reason = reason or code
    return missing, reason, destination


def _advance_plan(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
    phase = carry.get("phase", "reads")
    if phase == "reads":
        return _plan_reads(payload, res, build)
    if phase == "plan":
        return _plan_model(payload, carry, {**carry["res"], **res}, build)
    if phase == "text":
        return _plan_text(payload, carry, res, build)
    more, rest = after_policy(payload, "INSTAGRAM", carry, res, build)
    return more if more is not None else _plan_final(payload, rest)


def _plan_reads(payload: dict[str, Any], res: Results, build: Build) -> Any:
    kind = "BOOST_PLAN_PROPOSALS"
    context = res.get("context")
    known = fact_keys(context)
    missing, reason, destination = _readiness(context)
    if missing:
        return not_ready_result(
            kind, reason, missing, known, next_step=item("readiness.set_up_first"),
            unknown=[item("nei.cost_per_result"), *standing_unknown(payload["skippedSources"])[:2]],
        )  # fmt: skip
    specs = []
    if read_connection(context, "instagram", (READ_SCOPE,))["state"] == "READY":
        specs.append(spec_observe(SOURCE, {"platform": "instagram"}, "recent_posts", "boost_candidates"))
    specs.extend(
        [
            spec_credit([("model.frontier", 1), ("model.mid", 1)]),
            spec_model(payload, "frontier", "operation=PLAN_BOOST; part=plan"),
        ]
    )
    requests, ids = batch(build, *specs)
    held = {"context": slim(context), "ledger": slim(res.get("ledger"))}
    return Next({"phase": "plan", "res": held, "destination": evidence_of(destination or {}) or {}}, requests, ids)


def _plan_model(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
    kind = "BOOST_PLAN_PROPOSALS"
    context = res.get("context")
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    seen = read_observation(res.get("observe"), payload)
    index = build_index(res, ("profile", "facts", "goals", "approved_offers", "brand"), observed=seen["evidence"])
    known = fact_keys(context)
    plan, code = _plan(parsed.get("plan"), payload, index, context, carry["destination"])
    info = model_info(res.get("model"))
    baseline = ledger_ready(res.get("ledger")) or bool(known & {"weekly_enquiry_count", "organic_pre_test"})
    prediction, why = prediction_for(parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, PLAN, baseline, "plan")
    withheld = [{"code": code}] if plan is None else []
    if why == "prediction_refused":
        withheld.append({"code": why})
    rest = {
        "res": carry["res"], "plan": plan, "prediction": prediction if plan else None, "why": why, "info": info, "withheld": withheld,
        "drafts": [], "kept": [], "seen": [fact["ref"] for fact in seen["facts"]][:6], "index": index,
    }  # fmt: skip
    if plan is None:
        return _plan_final(payload, rest)
    requests, ids = batch(build, spec_model(payload, "mid", "operation=PLAN_BOOST; part=ad_text", name="model2", suffix="n"))
    return Next({**rest, "phase": "text"}, requests, ids)


def _plan(
    raw: Any, payload: dict[str, Any], index: dict[str, dict[str, str]], context: Any, destination: dict[str, Any]
) -> tuple[dict[str, Any] | None, str]:
    """A plan only when every element cites evidence, names the cap by a share, holds no money and names no account."""
    if not isinstance(raw, Mapping):
        return None, "plan_invalid"
    candidate, zones = raw.get("candidatePost"), raw.get("audienceBasis")
    share, stop = raw.get("capShare"), raw.get("stopRule")
    if not isinstance(candidate, Mapping) or not isinstance(zones, Mapping) or not isinstance(stop, Mapping):
        return None, "plan_invalid"
    if not is_number(share) or not isinstance(share, int | float) or not 0 < share <= 1:
        return None, "cap_share_invalid"
    action = raw.get("callToAction")
    if action not in CALLS_TO_ACTION or stop.get("kind") not in STOP_RULES:
        return None, "plan_invalid"
    reference = candidate.get("ref")
    named = zones.get("zones")
    words = (
        [reference if isinstance(reference, str) else "", *(zone for zone in named if isinstance(zone, str))]
        if isinstance(named, list)
        else []
    )
    problem = screen_claims(words, brand_rules(context), forbid_money=True, relationship=payload.get("relationshipId"))
    if problem:
        return None, problem
    evidence = evidence_for(index, raw.get("evidenceIds"))
    ref_evidence = evidence_for(index, [reference]) if isinstance(reference, str) else None
    if evidence is None or ref_evidence is None:
        return None, "evidence_missing"
    owner_words = " ".join(
        str(entry.get("value", "")) for entry in entries(context, "facts") + entries(context, "profile")
    ).lower()
    if (
        not isinstance(named, list)
        or not 1 <= len(named) <= MAX_ZONES
        or not all(isinstance(zone, str) and clean_text(zone, 60) and zone.lower() in owner_words for zone in named)
    ):
        return None, "zone_invented"
    zone_evidence = evidence_for(index, zones.get("evidenceIds"))
    if zone_evidence is None:
        return None, "evidence_missing"
    proven_ids = candidate.get("provenIds", [])
    proof = evidence_for(index, proven_ids) if proven_ids else None
    proven = proof is not None and all(entry["provenance"] in OWNER_PROVENANCE for entry in proof)
    expected = range_of(raw.get("expectedRange"), index)
    every = {entry["id"]: entry for entry in [*evidence, *ref_evidence, *zone_evidence, *(proof or [])]}
    return {
        "type": PLAN_TYPE, "state": "PLAN",
        "candidatePost": {"ref": reference, "proven": proven, "provenance": "OWNER_SAID" if proven else "INFERRED"},
        "audienceBasis": {"zones": list(named), "evidence": zone_evidence},
        "destination": {"ref": destination.get("id", "")},
        "callToAction": action, "capShare": share, "capRef": "customer_cap",
        "stopRule": {"kind": stop["kind"], "ceilingRef": "setting"},
        "expectedRange": expected, "evidence": list(every.values()), "limitations": ["no_spend_data"],
        "needsExecutor": "ads", "needs": "ads executor", "executable": False, "standingRuleEligible": False,
        "ownerActs": ["APPROVAL", "SCOPE_CONFIRMATION"], **counsel(),
    }, ""  # fmt: skip


def _plan_text(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
    context = carry["res"]["context"]
    parsed = model_json(res.get("model2"))
    drafts: list[dict[str, Any]] = []
    withheld = list(carry["withheld"])
    rules, owned = brand_rules(context), owner_numbers(entries(context, "facts") + entries(context, "approved_offers"))
    text_info = model_info(res.get("model2"))
    variants = parsed.get("variants") if parsed else None
    if not isinstance(variants, list):
        withheld.append({"code": "text_unavailable"})
    for raw in variants[:MAX_VARIANTS] if isinstance(variants, list) else []:
        text = clean_text(raw.get("text"), 500) if isinstance(raw, Mapping) else None
        evidence = evidence_for(carry["index"], raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        if text is None or not isinstance(raw, Mapping):
            withheld.append({"code": "item_invalid"})
            continue
        if evidence is None:
            withheld.append({"code": "evidence_missing"})
            continue
        code = screen_text([text], language=payload["language"], raw_language=raw.get("language"), rules=rules, owned=owned)
        code = code or screen_claims([text], rules, forbid_money=True, relationship=payload.get("relationshipId"))
        if code:
            withheld.append({"code": code})
            continue
        drafts.append(
            {"label": f"d{len(drafts) + 1}", "text": text, "evidence": evidence, "ai": False, "limit": 500, "info": text_info}
        )
    rest = {**carry, "withheld": withheld, "drafts": drafts}
    if not drafts:
        return _plan_final(payload, rest)
    requests, ids = policy_batch(build, payload, "INSTAGRAM", drafts)
    return Next({**rest, "phase": "policy"}, requests, ids)


def _plan_final(payload: dict[str, Any], carry: dict[str, Any]) -> dict[str, Any]:
    kind = "BOOST_PLAN_PROPOSALS"
    context = carry["res"]["context"]
    known = fact_keys(context)
    plan, info, withheld = carry["plan"], carry["info"], list(carry["withheld"])
    unavailable = bool(carry.get("unavailable"))
    limits = ["no_spend_data", "counsel_not_reviewed"]
    proposals: list[dict[str, Any]] = [carry["prediction"]] if carry["prediction"] else []
    if plan is not None:
        proposals.append(
            {
                "proposalKey": _key("boost_plan", digest_of(plan)),
                "kind": "FINDING",
                "title": "Boost plan",
                "body": "A plan for one boost, as a share of the cap, for the owner to approve.",
                "payload": {**plan, **model_fields(info)},
            }
        )
    for draft in carry.get("kept", []):
        proposals.append(_ad_text(payload, draft, draft.get("info", info)))
    codes = [entry["code"] for entry in withheld]
    if codes:
        state = "POLICY_UNAVAILABLE" if unavailable else ("THIN_EVIDENCE" if "evidence_missing" in codes else "WITHHELD")
        proposals.append(
            finding_proposal(
                FINDING_TYPE, "Withheld", "What was withheld and why.", state, payload["operation"], *codes,
                withheld=list(dict.fromkeys(codes)), evidence=[], limitations=limits, **model_fields(info),
            )
        )  # fmt: skip
    if unavailable:
        limits.append("policy_unavailable")
    unknown = [*_unknown(payload), *standing_unknown(["meta.ad_library"]), *standing_unknown(payload["skippedSources"])[:1]]
    if carry["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": carry["why"]}))
    if unavailable:
        unknown.append(item("limit.policy_unavailable"))
    if plan is None and "evidence_missing" in codes:
        unknown.append(item("nei.not_enough_information"))
    refs = [entry["id"] for entry in (plan or {}).get("evidence", [])]
    observed = []
    if carry["seen"]:
        observed.append(item("posts.read", {"source": SOURCE, "count": len(carry["seen"])}, carry["seen"]))
    if plan is not None:
        observed.append(
            item(
                "plan.zones_said",
                {"count": len(plan["audienceBasis"]["zones"])},
                [e["id"] for e in plan["audienceBasis"]["evidence"]][:3],
            )
        )
    message = checked_message(
        known,
        observed=observed,
        unknown=list(unknown)[:8],
        ask=ask_unless_known(known, "best_post") if plan is not None else None,
        next_step=item("plan.approve_exact_ad") if plan is not None else item("plan.add_evidence"),
        options=[item("option.approve"), item("option.edit"), item("option.not_now")] if plan is not None else [],
        evidence_refs=[*refs, *carry["seen"]],
    )
    status = "COMPLETE" if plan is not None and not codes else "PARTIAL"
    return result_body(kind, status, proposals, limits, message, withheld)


def _ad_text(payload: dict[str, Any], draft: dict[str, Any], info: dict[str, str]) -> dict[str, Any]:
    verdict = draft["policy"]
    disclosure = {"line": DISCLOSURE, "language": payload["language"]}
    digest = digest_of({"text": draft["text"], "disclosure": disclosure})
    return {
        "proposalKey": _key("ad_text", digest),
        "kind": "CONTENT",
        "title": "Ad text",
        "body": draft["text"],
        "platformId": "INSTAGRAM",
        "payload": {
            "type": TEXT_TYPE,
            "state": "READY_FOR_REVIEW",
            "executable": False,
            "needs": "ads executor",
            "needsExecutor": "ads",
            "renderingDigest": digest,
            "disclosure": disclosure,
            "policyVerdictId": verdict.get("verdictId"),
            "policyVerdict": {"verdict": verdict["verdict"], "ruleSetVersion": verdict["ruleSetVersion"]},
            "evidence": draft["evidence"],
            "limitations": ["counsel_not_reviewed", "executor_not_built"],
            "standingRuleEligible": False,
            "ownerActs": ["APPROVAL", "SCOPE_CONFIRMATION"],
            **counsel(),
            **model_fields(info),
        },
    }


# ------------------------------------------------------------------------------------------------ REVIEW_BOOST_RESULTS
def _first_review(payload: dict[str, Any], build: Build) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return batch(build, spec_ledger(SKILL_ID, True), spec_context(["goals", "facts"]))


def _spend_recorded(ledger: Any) -> bool:
    """A result that came from spending: with none, there is nothing to measure."""
    return ledger_ready(ledger) and any(entry.get("metric") == "spend_used" for entry in entries(ledger, "results"))


def _advance_review(payload: dict[str, Any], carry: dict[str, Any], res: Results, build: Build) -> Any:
    if carry.get("phase") == "review":
        return _review_final(payload, {**carry["res"], **res})
    held = held_results(res, "context", "ledger")
    if not _spend_recorded(res.get("ledger")):
        return _review_final(payload, {**held, "ledger": {"status": "OK", "data": {"status": "not_enough_data"}}})
    requests, ids = batch(build, spec_credit([("model.mid", 1)]), spec_model(payload, "mid", "operation=REVIEW_BOOST_RESULTS"))
    return Next({"phase": "review", "res": held}, requests, ids)


def _recommendation(parsed: Mapping[str, Any] | None, res: Results, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """A discretionary pause or any change of the share is its own proposal, a successor that needs both owner acts.

    A stop at the rule the owner approved inside the artifact is the artifact being carried out: nothing is proposed for it.
    """
    raw = parsed.get("recommendation") if parsed else None
    if not isinstance(raw, Mapping) or raw.get("reason") != "DISCRETIONARY" or raw.get("action") not in {"PAUSE", "ADJUST"}:
        return []
    evidence = evidence_for(build_index(res, ("goals", "facts")), raw.get("evidenceIds"))
    change = raw.get("change") if raw["action"] == "ADJUST" else None
    if evidence is None or (
        raw["action"] == "ADJUST"
        and not (isinstance(change, Mapping) and is_number(change.get("capShare")) and 0 < change["capShare"] <= 1)
    ):
        return []
    state = "PAUSE_RECOMMENDATION" if raw["action"] == "PAUSE" else "ADJUST_RECOMMENDATION"
    return [
        finding_proposal(
            FINDING_TYPE, "Recommendation", "A change the owner decides, as a new version.", state, SKILL_ID, str(raw["action"]),
            evidence=evidence, limitations=["counsel_not_reviewed"], successorVersion=True, standingRuleEligible=False,
            ownerActs=["APPROVAL", "SCOPE_CONFIRMATION"], needsExecutor="ads", needs="ads executor",
            **({"change": {"capShare": change["capShare"]}} if isinstance(change, Mapping) else {}), **counsel(),
        )
    ]  # fmt: skip


def _review_final(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    parsed = model_json(res.get("model")) if ledger_ready(res.get("ledger")) else None
    body = review_result(
        payload, res, skill_id=SKILL_ID, kind="BOOST_RESULTS_REVIEW", finding_type=FINDING_TYPE, known=fact_keys(res.get("context")),
        ask_key="weekly_enquiry_count", nei=["nei.cost_per_result", "nei.which_post_worked"], thin_nei=["nei.nothing_to_measure"],
        extra=_recommendation(parsed, res, payload),
    )  # fmt: skip
    message = body["ownerMessage"]
    message["unknown"] = [*message["unknown"], *standing_unknown(["meta.ad_library"])][:8]
    held = [entry for entry in body["proposals"] if MONEY.search(json.dumps(entry, ensure_ascii=False))]
    if held:
        body["proposals"] = [entry for entry in body["proposals"] if entry not in held]
        body["withheld"] = [*body["withheld"], *({"code": "money_in_proposal"} for _ in held)]
    body["limitations"] = list(dict.fromkeys([*body["limitations"], "counsel_not_reviewed"]))
    return body


_PLAN, _PLAN_STEPS = staged(PLAN, _validate(PLAN), _first_plan, _advance_plan)
_REVIEW, _REVIEW_STEPS = staged(REVIEW, _validate(REVIEW), _first_review, _advance_review)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, PLAN): _PLAN,
    (SKILL_ID, REVIEW): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, PLAN): _PLAN_STEPS,
    (SKILL_ID, REVIEW): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, PLAN): {"FINDING": PLAN_TYPE, "CONTENT": TEXT_TYPE, "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, REVIEW): {"FINDING": FINDING_TYPE, "LESSON": "LEDGER_LESSON"},
}
