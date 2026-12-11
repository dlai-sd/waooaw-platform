"""Skill P6, creator, UGC and referral engine: consent wording for the owner's adviser, a referral plan, asks to customers with live consent and the read-back of results."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §6 Skill P6 (SK-P6-R001 to SK-P6-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R158 to WC218-R171
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _plain
from .owner_message import item
from .skill_wave3_common import (
    CHANNELS,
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
    ask_unless_known,
    brand_rules,
    build_index,
    executor_needed,
    fact_keys,
    guard_payload,
    owner_numbers,
    prediction_for,
    requested_sources,
    review_result,
    standing_gaps,
)
from .skill_wave6f_common import (
    Next,
    as_mapping,
    checked,
    content_proposal,
    not_ready,
    only_allow,
    owner_count,
    owner_entries,
    payload_channel,
    policy_call,
    refusal,
    rule_set_of,
    staged,
)
from .skill_wave6f_common import screened as _screened
from .skills import SkillInputDenied

SKILL_ID = "CREATOR_UGC_AND_REFERRAL"
L4_LAYER = "skill_community_builder@1"
HORIZON_DAYS = 30
METRICS = ("referral_conversions",)
# Never an input: the counsel status of this wave's wording is the strict default and nothing in a payload changes it (GP6-2).
COUNSEL = {"counsel_status": "NOT_REVIEWED", "usableNow": False}
ASK_TIMINGS = ("after_service", "after_good_feedback", "at_booking", "monthly")
REWARD_KINDS = ("none", "thank_you", "discount", "gift")
# A creator fee or a payment is never proposed: no creator-deal operation is built (GP6-4, GP6-8).
FEE_KINDS = frozenset({"paid_collaboration", "payment", "creator_fee", "fee", "cash"})
# The purpose of the consent an ask needs; the contact book names it when it exists (pack J, step 7).
ASK_PURPOSE = "referral_ask"
# The contact book lists no candidates by tool yet; this is the one key the platform answers with the candidate list or `not_enabled`.
LIST_PROBE = "advocate_candidates"
MESSAGE_EXECUTOR_PACK = "dma-group-g-executors-build-pack.md#12"
MAX_CONTACTS = 4
_CONTACT = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
_MINOR_BANDS = frozenset({"under_18", "child", "minor"})
_KEEP = ("toolResults",)
KIND_WORDING = "CONSENT_WORDING"
KIND_PLAN = "REFERRAL_PLAN_PROPOSALS"
KIND_ASKS = "ADVOCATE_ASKS"
KIND_STORY = "CONSENTED_STORY_PROPOSALS"
KIND_REVIEW = "REFERRAL_RESULTS_REVIEW"
_STANDING_NEI = ("nei.tagged_posts", "nei.referral_codes")


def screened(value: Any, maximum: int, *, language: str, rules: Mapping[str, Any], owned: set[float]) -> tuple[str | None, str]:
    """Customer-facing words after the screens of this skill: no money, no invented claim; people are what it is about."""
    return _screened(value, maximum, language=language, rules=rules, owned=owned, visual=False)


# ------------------------------------------------------------------------------------------------ input
def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_P6_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["channel"] = payload_channel(payload, "whatsapp")
        clean["observations"] = requested_sources(payload)
        contacts = payload.get("contactIds", [])
        if (
            not isinstance(contacts, list)
            or len(contacts) > MAX_CONTACTS
            or not all(isinstance(value, str) and _CONTACT.fullmatch(value) for value in contacts)
        ):
            raise SkillInputDenied("DMA_P6_CONTACTS_INVALID")
        clean["contactIds"] = list(dict.fromkeys(contacts))
        clean["paidCollaboration"] = payload.get("paidCollaboration") is True
        piece = payload.get("piece")
        clean["piece"] = dict(piece) if isinstance(piece, Mapping) else {}
        clean["asOf"] = clean_text(payload.get("asOf"), 40)
        return clean

    return validate


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _standing_unknown(payload: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """What the skill cannot see, always said: tagged posts and referral codes, and any other source a payload named."""
    named = [source for source in payload["observations"]]
    limits, unknown = standing_gaps(named)
    return [*[item(code) for code in _STANDING_NEI], *unknown], limits


# ------------------------------------------------------------------------------------------------ DRAFT_CONSENT_WORDING
def _plan_wording(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["facts", "profile"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=DRAFT_CONSENT_WORDING"),
    ]
    return requests, _ids(requests, "context", "credit", "model")


def _wording_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_WORDING, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_WORDING, res.get("model"), [])
    index = build_index(res, ("facts", "profile"))
    text, why = screened(
        parsed.get("text"),
        600,
        language=payload["language"],
        rules=brand_rules(context),
        owned=owner_numbers(entries(context, "facts")),
    )
    evidence = cite(index, parsed.get("evidenceIds"))
    if text is None or evidence is None:
        code = why if text is None else "evidence_missing"
        message = checked(
            known, unknown=[item("nei.wording_withheld"), item("limit.counsel_not_reviewed")],
            ask=ask_unless_known(known, "customer_ask_method"), next_step=item("consent.say_how_you_ask"),
        )  # fmt: skip
        return result_body(KIND_WORDING, "PARTIAL", [], ["wording_withheld"], message, [{"code": code}])
    proposal = content_proposal(
        "CONSENT_WORDING_DRAFT", "Consent wording draft", "Words that ask a customer for written consent, for the owner's adviser.",
        text, text=text, language=payload["language"], limitations=["counsel_not_reviewed", "not_for_use"], evidence=evidence,
        provenance="INFERRED", modelUsed=model_info(res.get("model")), **COUNSEL,
    )  # fmt: skip
    pending = {"proposal": proposal, "known": sorted(known), "refs": [entry["id"] for entry in evidence]}
    check = policy_call(request, payload["channel"], payload["language"], text, "claims.domain", "p1")
    return Next([check], {"policy": check["id"]}, pending)


def _wording_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = set(data["known"])
    held = only_allow(res.get("policy"))
    if held is not None:
        message = checked(
            known,
            unknown=[item("limit.wording_held", {"code": held}), item("limit.counsel_not_reviewed")],
            next_step=item("consent.say_how_you_ask"),
        )
        return result_body(KIND_WORDING, "PARTIAL", [], [held], message, [{"code": held}])
    proposal = data["proposal"]
    proposal["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get("policy"))})
    message = checked(
        known,
        observed=[item("said.about_asking", {"count": len(data["refs"])}, data["refs"][:6])],
        unknown=[item("limit.counsel_not_reviewed"), item("limit.not_usable_yet")],
        ask=ask_unless_known(known, "customer_ask_method"),
        next_step=item("consent.show_adviser"),
        options=[item("option.keep_draft"), item("option.change")],
        evidence_refs=data["refs"],
    )
    return result_body(KIND_WORDING, "COMPLETE", [proposal], ["counsel_not_reviewed", "not_for_use"], message)


# ------------------------------------------------------------------------------------------------ PLAN_REFERRAL_PROGRAMME
def _plan_referral(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["facts", "profile", "goals"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=PLAN_REFERRAL_PROGRAMME"),
    ]
    return requests, _ids(requests, "context", "ledger", "credit", "model")


def _reward_value_ref(raw: Any, context: Mapping[str, Any] | None) -> str | None:
    """A reward value only as a reference to a value the owner gave in her own turn; the skill never writes one."""
    if not isinstance(raw, str):
        return None
    given = {str(entry["id"]) for entry in owner_entries(context, "facts") if entry.get("key") in {"reward_value", "reward"}}
    return raw if raw in given else None


def _referral_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_PLAN, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_PLAN, res.get("model"), [])
    reward = parsed.get("rewardKind", "none")
    if payload["paidCollaboration"] or reward in FEE_KINDS:
        return refusal(
            KIND_PLAN,
            "PARTIAL",
            "creator_fee_refused",
            [item("limit.creator_fee_not_built")],
            "referral.owner_decides_fees",
            known,
        )
    timing = parsed.get("askTiming")
    if reward not in REWARD_KINDS or timing not in ASK_TIMINGS:
        message = checked(known, unknown=[item("nei.plan_withheld")], next_step=item("referral.say_what_you_give"))
        return result_body(KIND_PLAN, "PARTIAL", [], ["plan_withheld"], message, [{"code": "plan_invalid"}])
    index = build_index(res, ("facts", "profile", "goals"))
    withheld: list[dict[str, str]] = []
    disclosure = None
    if parsed.get("disclosureText") is not None:
        disclosure, why = screened(
            parsed.get("disclosureText"), 300, language=payload["language"], rules=brand_rules(context),
            owned=owner_numbers(entries(context, "facts")),
        )  # fmt: skip
        if disclosure is None:
            withheld.append({"code": why})
    evidence = cite(index, parsed.get("evidenceIds"))
    if (reward != "none" and disclosure is None) or evidence is None:
        withheld.append({"code": "disclosure_missing" if evidence is not None else "evidence_missing"})
        message = checked(known, unknown=[item("nei.plan_withheld")], next_step=item("referral.say_what_you_give"))
        return result_body(KIND_PLAN, "PARTIAL", [], ["plan_withheld"], message, withheld)
    value_ref = _reward_value_ref(parsed.get("rewardValueRef"), context)
    if parsed.get("rewardValueRef") is not None and value_ref is None:
        withheld.append({"code": "reward_not_owners"})
    fields: dict[str, Any] = {
        "askTiming": timing, "rewardKind": reward, "trackingMethod": "ownerCount", "evidence": evidence,
        "limitations": ["no_code_producer", "no_reward_executor"], "provenance": "INFERRED", "modelUsed": model_info(res.get("model")),
        **COUNSEL,
    }  # fmt: skip
    if value_ref is not None:
        fields["rewardValueRef"] = value_ref
    if disclosure is not None:
        fields["disclosureText"] = disclosure
    plan = content_proposal(
        "REFERRAL_PLAN",
        "Referral plan",
        "When to ask and what kind of thanks, for the owner to choose.",
        timing,
        reward,
        **fields,
    )
    prediction, why_none = prediction_for(
        parsed.get("prediction"),
        index,
        METRICS,
        HORIZON_DAYS,
        SKILL_ID,
        "PLAN_REFERRAL_PROGRAMME",
        ledger_ready(res.get("ledger")),
        "plan",
    )
    if why_none == "prediction_refused":
        withheld.append({"code": why_none})
    counted = owner_count(context, "referral_count")
    pending = {
        "plan": plan, "prediction": prediction, "why": why_none, "withheld": withheld, "known": sorted(known),
        "refs": [entry["id"] for entry in evidence], "count": counted, "rewardValue": value_ref is not None,
    }  # fmt: skip
    if disclosure is None:
        return _referral_done(payload, pending, None)
    check = policy_call(request, payload["channel"], payload["language"], disclosure, "claims.domain", "p1")
    return Next([check], {"policy": check["id"]}, pending)


def _referral_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    return _referral_done(payload, data, res.get("policy"))


def _referral_done(payload: Mapping[str, Any], pending: dict[str, Any], policy: Any) -> dict[str, Any]:
    known, withheld = set(pending["known"]), list(pending["withheld"])
    plan = pending["plan"]
    if "disclosureText" in plan["payload"]:
        held = only_allow(policy)
        if held is not None:
            withheld.append({"code": held})
            message = checked(
                known, unknown=[item("limit.plan_held", {"code": held})], next_step=item("referral.say_what_you_give")
            )
            return result_body(KIND_PLAN, "PARTIAL", [], [held], message, withheld)
        plan["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(policy)})
    unknown = [item("nei.reward_effect"), *_standing_unknown(payload)[0]]
    limits = ["no_code_producer", "no_reward_executor"]
    if pending["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": pending["why"]}))
        limits.append("prediction_nei")
    counted = pending["count"]
    observed = [item("referrals.as_told", {"count": counted["count"]}, [counted["ref"]])] if counted else []
    refs = list(dict.fromkeys([*pending["refs"], *([counted["ref"]] if counted else [])]))
    message = checked(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=None if pending["rewardValue"] else ask_unless_known(known, "reward_willingness"),
        next_step=item("referral.choose_ask"),
        options=[item("option.pick_timing"), item("option.pick_reward_kind")],
        evidence_refs=refs,
    )
    proposals = [*([pending["prediction"]] if pending["prediction"] else []), plan]
    return result_body(KIND_PLAN, "PARTIAL" if withheld else "COMPLETE", proposals, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ IDENTIFY_ADVOCATES
def _plan_advocates(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    wanted = payload["contactIds"] or [LIST_PROBE]
    requests = [
        request("contact.read", {"contactId": value}, "none", "a customer the platform returns", False, f"k{number}")
        for number, value in enumerate(wanted)
    ]
    names = [f"contact_{number}" for number in range(len(wanted))]
    requests += [
        context_request(request, ["facts"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=IDENTIFY_ADVOCATES"),
    ]
    return requests, _ids(requests, *names, "context", "ledger", "credit", "model")


def _read_contact(result: Any) -> dict[str, Any]:
    """One `contact.read` answer: not enabled, unusable, or a contact with its evidence and the consent it holds."""
    if not isinstance(result, Mapping):
        return {"state": "unavailable"}
    data = as_mapping(result.get("data"))
    if result.get("errorCode") == "not_enabled" or data.get("status") == "not_enabled":
        return {"state": "not_enabled"}
    contact = data.get("contactId")
    stamp, ident = _plain(data.get("observedAt", ""), 40), result.get("id")
    if result.get("status") not in {"OK", "PARTIAL"} or not isinstance(contact, str) or not _CONTACT.fullmatch(contact):
        return {"state": "unavailable"}
    if not stamp or not isinstance(ident, str) or not ident:
        return {"state": "unevidenced", "contactId": contact}
    held = {"state": "read", "contactId": contact, "evidence": {"id": ident, "provenance": "OBSERVED", "observedAt": stamp}}
    if data.get("mayBeMinor") is True or str(data.get("ageBand", "")).lower() in _MINOR_BANDS:
        return {**held, "state": "minor"}
    consent = data.get("consent")
    reference = consent.get("ref") if isinstance(consent, Mapping) else None
    live = (
        isinstance(consent, Mapping) and consent.get("state") == "live" and consent.get("purpose") == ASK_PURPOSE
        and isinstance(reference, str) and _REF.fullmatch(reference) and consent.get("channel") in CHANNELS
    )  # fmt: skip
    if not live or not isinstance(consent, Mapping):
        return {**held, "state": "no_consent"}
    return {**held, "state": "eligible", "consentRef": reference, "channel": consent["channel"]}


def _advocates_assemble(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    context = res.get("context")
    known = fact_keys(context)
    contacts = [_read_contact(result) for name, result in sorted(res.items()) if name.startswith("contact_")]
    standing, standing_limits = _standing_unknown(payload)
    states = [entry["state"] for entry in contacts]
    minors = [entry["contactId"] for entry in contacts if entry["state"] == "minor"]
    eligible = [entry for entry in contacts if entry["state"] == "eligible"][:MAX_CONTACTS]
    if not eligible:
        silent = not contacts or all(state in {"not_enabled", "unavailable"} for state in states)
        state, nei = (
            ("NO_CONTACT_LIST", "nei.customer_list_not_connected") if silent else ("NO_ADVOCATES", "nei.no_consented_contacts")
        )
        finding = finding_proposal(
            "REFERRAL_FINDING",
            "No advocate named",
            "No customer is named because none has a live matching consent.",
            state,
            "advocates",
            limitations=["contact_book_off"] if silent else ["no_live_consent"],
        )
        unknown = [item(nei), *standing]
        if minors:
            unknown.insert(0, item("limit.minor_goes_to_owner", {"count": len(minors)}))
        message = checked(known, unknown=unknown[:8], next_step=item("advocates.connect_list_first"))
        return result_body(
            KIND_ASKS, "PARTIAL", [finding], ["contact_book_off" if silent else "no_live_consent", *standing_limits], message
        )
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_ASKS, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_ASKS, res.get("model"), [])
    wording, why = screened(
        parsed.get("wording"),
        400,
        language=payload["language"],
        rules=brand_rules(context),
        owned=owner_numbers(entries(context, "facts")),
    )
    reward = parsed.get("rewardKind", "none")
    withheld: list[dict[str, str]] = []
    disclosure = _clean_line(parsed.get("disclosureText"), 300, payload, context)
    credit_line = _clean_line(parsed.get("creditLine"), 160, payload, context)
    if wording is None:
        withheld.append({"code": why})
    elif reward in FEE_KINDS or reward not in REWARD_KINDS:
        withheld.append({"code": "creator_fee_refused" if reward in FEE_KINDS else "reward_kind_invalid"})
    elif reward != "none" and disclosure is None:
        withheld.append({"code": "disclosure_missing"})
    elif parsed.get("citesContent") is True and credit_line is None:
        withheld.append({"code": "credit_line_missing"})
    if withheld:
        message = checked(known, unknown=[item("nei.asks_withheld"), *standing][:8], next_step=item("advocates.add_wording"))
        return result_body(KIND_ASKS, "PARTIAL", [], ["asks_withheld", *standing_limits], message, withheld)
    asks = [
        content_proposal(
            "ADVOCATE_ASK", "Ask for one customer", "A short ask for the owner to send herself.", entry["contactId"], entry["consentRef"],
            contactRef=entry["contactId"], channel=entry["channel"], wording=wording, consentRef=entry["consentRef"],
            creditLine=credit_line, disclosureText=disclosure, evidence=[entry["evidence"]], sentBy="owner",
            executorNeeded=executor_needed("none", MESSAGE_EXECUTOR_PACK), limitations=["no_message_executor", "counsel_not_reviewed"],
            provenance="INFERRED", modelUsed=model_info(res.get("model")), **COUNSEL,
        )
        for entry in eligible
    ]  # fmt: skip
    pending = {"asks": asks, "known": sorted(known), "minors": len(minors), "standing": standing_limits}
    checks = [
        policy_call(
            request,
            entry["channel"],
            payload["language"],
            str(wording),
            "consent.optin,claims.domain",
            f"p{number}",
            contact_id=entry["contactId"],
        )
        for number, entry in enumerate(eligible)
    ]
    return Next(checks, {f"policy_{number}": check["id"] for number, check in enumerate(checks)}, pending)


def _clean_line(value: Any, maximum: int, payload: Mapping[str, Any], context: Mapping[str, Any] | None) -> str | None:
    if value is None:
        return None
    text, _ = screened(
        value, maximum, language=payload["language"], rules=brand_rules(context), owned=owner_numbers(entries(context, "facts"))
    )
    return text


def _advocates_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    known = set(data["known"])
    kept: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for number, ask in enumerate(data["asks"]):
        held = only_allow(res.get(f"policy_{number}"))
        if held is None:
            ask["payload"].update({"policyVerdict": "ALLOW", "ruleSetVersion": rule_set_of(res.get(f"policy_{number}"))})
            kept.append(ask)
        else:
            withheld.append({"code": held})
    standing = _standing_unknown(payload)[0]
    unknown = [item("limit.owner_sends_herself"), item("limit.counsel_not_reviewed"), *standing]
    if data["minors"]:
        unknown.insert(0, item("limit.minor_goes_to_owner", {"count": data["minors"]}))
    refs = [ask["payload"]["consentRef"] for ask in kept]
    if not kept:
        message = checked(known, unknown=unknown[:8], next_step=item("advocates.add_wording"))
        return result_body(KIND_ASKS, "PARTIAL", [], ["asks_withheld"], message, withheld)
    message = checked(
        known,
        observed=[item("advocates.with_consent", {"count": len(kept)}, refs[:6])],
        unknown=unknown[:8],
        next_step=item("asks.approve_or_edit"),
        options=[item("option.approve_ask"), item("option.edit"), item("option.skip")],
        evidence_refs=[*refs, *[ask["payload"]["evidence"][0]["id"] for ask in kept]],
    )
    return result_body(
        KIND_ASKS, "PARTIAL" if withheld else "COMPLETE", kept, ["no_message_executor", *data["standing"]], message, withheld
    )


# ------------------------------------------------------------------------------------------------ PROPOSE_CONSENTED_STORY
def _plan_story(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return [], {}


def _story(payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    """No story is emitted in this wave: no consent store, no intake and `counsel_status` NOT_REVIEWED mean no use of customer content."""
    known: set[str] = set()
    piece = payload["piece"]
    if piece.get("mayBeMinor") is True:
        return refusal(KIND_STORY, "PARTIAL", "minor_to_owner", [item("limit.minor_goes_to_owner")], "minor.owner_decides", known)
    consent = piece.get("consentRef")
    if not isinstance(consent, str) or not _REF.fullmatch(consent):
        return not_ready(KIND_STORY, "consent_missing", "ask.consent_reference_for_piece", known, "story.needs_consent_first")
    message = checked(
        known,
        observed=[item("consent.on_file", {}, [consent])],
        unknown=[item("limit.counsel_not_reviewed"), item("limit.no_customer_content_use")],
        next_step=item("story.not_enabled_yet"),
        evidence_refs=[consent],
    )
    return result_body(KIND_STORY, "PARTIAL", [], ["counsel_not_reviewed", "no_content_use"], message)


# ------------------------------------------------------------------------------------------------ REVIEW_REFERRAL_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_REFERRAL_RESULTS"),
    ]
    return requests, _ids(requests, "ledger", "context", "credit", "model")


def _review(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    counted = owner_count(context, "referral_count")
    known = fact_keys(context)
    observed = [item("owner.count_told", {"count": counted["count"]}, [counted["ref"]])] if counted else []
    standing_limits = _standing_unknown(payload)[1]
    output = review_result(
        payload, res, skill_id=SKILL_ID, kind=KIND_REVIEW, finding_type="REFERRAL_FINDING", known=known,
        ask_key="referral_count", nei=["nei.referral_conversions", *_STANDING_NEI],
        thin_nei=["nei.referral_effect"], observed=observed,
    )  # fmt: skip
    if counted:
        output["proposals"].append(
            finding_proposal(
                "REFERRAL_FINDING", "Your own count", "The count the owner gave, labelled as hers.", "OWNER_COUNT", "referral_count",
                count=counted["count"], source="OWNER_SAID", evidence=[counted["evidence"]], limitations=["owner_said"],
            )
        )  # fmt: skip
    if standing_limits:
        output["limitations"] = list(dict.fromkeys([*output["limitations"], *standing_limits]))
    return output


# ------------------------------------------------------------------------------------------------ the operations
_WORDING, _WORDING_STEPS = staged(
    "DRAFT_CONSENT_WORDING", _validate("DRAFT_CONSENT_WORDING"), _plan_wording, [_wording_assemble, _wording_finish]
)
_PLAN, _PLAN_STEPS = staged(
    "PLAN_REFERRAL_PROGRAMME", _validate("PLAN_REFERRAL_PROGRAMME"), _plan_referral, [_referral_assemble, _referral_finish]
)
_ADVOCATES, _ADVOCATES_STEPS = staged(
    "IDENTIFY_ADVOCATES", _validate("IDENTIFY_ADVOCATES"), _plan_advocates, [_advocates_assemble, _advocates_finish]
)
_STORY, _STORY_STEPS = staged("PROPOSE_CONSENTED_STORY", _validate("PROPOSE_CONSENTED_STORY"), _plan_story, [_story])
_REVIEW, _REVIEW_STEPS = staged("REVIEW_REFERRAL_RESULTS", _validate("REVIEW_REFERRAL_RESULTS"), _plan_review, [_review])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "DRAFT_CONSENT_WORDING"): _WORDING,
    (SKILL_ID, "PLAN_REFERRAL_PROGRAMME"): _PLAN,
    (SKILL_ID, "IDENTIFY_ADVOCATES"): _ADVOCATES,
    (SKILL_ID, "PROPOSE_CONSENTED_STORY"): _STORY,
    (SKILL_ID, "REVIEW_REFERRAL_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "DRAFT_CONSENT_WORDING"): _WORDING_STEPS,
    (SKILL_ID, "PLAN_REFERRAL_PROGRAMME"): _PLAN_STEPS,
    (SKILL_ID, "IDENTIFY_ADVOCATES"): _ADVOCATES_STEPS,
    (SKILL_ID, "PROPOSE_CONSENTED_STORY"): _STORY_STEPS,
    (SKILL_ID, "REVIEW_REFERRAL_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "DRAFT_CONSENT_WORDING"): {"CONTENT": "CONSENT_WORDING_DRAFT"},
    (SKILL_ID, "PLAN_REFERRAL_PROGRAMME"): {"CONTENT": "REFERRAL_PLAN", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "IDENTIFY_ADVOCATES"): {"CONTENT": "ADVOCATE_ASK", "FINDING": "REFERRAL_FINDING"},
    (SKILL_ID, "PROPOSE_CONSENTED_STORY"): {"CONTENT": "CONSENTED_STORY"},
    (SKILL_ID, "REVIEW_REFERRAL_RESULTS"): {"FINDING": "REFERRAL_FINDING", "LESSON": "LEDGER_LESSON"},
}
