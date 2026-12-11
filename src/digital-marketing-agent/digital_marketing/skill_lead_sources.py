"""Skill LDS, local lead sources: which directories can be tracked, a first answer to a directory lead for the owner to approve, and a source report."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §7 Skill LDS (SK-LDS-R001 to SK-LDS-R012)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R114 to WC219-R125
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from typing import Any

from .lead_management import LEGAL_TRANSITIONS, PROHIBITED_COMMITMENTS, TAKEOVER_CLASSES, LeadState
from .operation import _key
from .owner_message import item
from .skill_manifest import STABLE_ID
from .skill_s3_common import REMOVED, contact_detail, open_question, scrub_contact_detail, token_of
from .skill_shared_a import ladder_goal, reject_credentials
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
    evidence_of,
    finding_proposal,
    ledger_group,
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
    build_index,
    executor_needed,
    fact_keys,
    first_fact,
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
    not_ready,
    only_allow,
    owner_count,
    owner_entries,
    policy_call,
    refusal,
    rule_set_of,
    staged,
)
from .skill_wave6f_common import screened as _screened
from .skills import SkillInputDenied

SKILL_ID = "LOCAL_LEAD_SOURCES"
L4_LAYER = "skill_lead_sources@1"
HORIZON_DAYS = 30
METRICS = ("leads_answered_in_hour", "bookings")
MIN_LEADS = 3
MAX_DIRECTORIES = 8
READY_SKILLS = ("CUSTOMER_PROFILING", "LISTINGS_AND_CITATIONS")
# A lead that is still in these states has had no answer yet: the first answer stays inside the enquiry's purpose.
FIRST_STATES = frozenset({"CAPTURED", "ACKNOWLEDGEMENT_PENDING"})
# Never an input: the counsel status of every consent-dependent field is the strict default (SH7-9).
COUNSEL = {"counsel_status": "NOT_REVIEWED", "strictDefault": "OWNER_APPROVES_EACH"}
INBOX_EVENT = "inbox.message_received"
FOLLOW_UP = "follow_up"
CONSENT_CHECKS = "consent.optin,channel.window,claims.domain,offer.terms,ai.disclosure,voice.conduct"
KIND_SETUP = "LEAD_SETUP_PROPOSALS"
KIND_ANSWER = "LEAD_ANSWER_PROPOSALS"
KIND_REPORT = "SOURCE_REPORT_PROPOSALS"
LEAD_METRICS = {"leads_received": "leads", "leads_answered_in_hour": "answeredInHour", "bookings": "bookings"}
HANDOVER_OPTIONS = ("approve_as_asked", "answer", "call", "decline")
_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
_KEEP = ("toolResults",)
_ASSISTANT = re.compile(r"\b(?:assistant|automated|AI)\b", re.IGNORECASE)
_OWNER_WORD = re.compile(r"\b(?:owner|team|person|human)\b", re.IGNORECASE)
_DROP = re.compile(r"\b(?:drop|cancel|quit|discontinue|stop paying|stop using|switch off)\b", re.IGNORECASE)
_PRICE_ASK = re.compile(r"\b(?:price|prices|rate|rates|cost|costs|charges?|fees?|how much|quote)\b", re.IGNORECASE)
# What a lead asks that only the owner may answer (SH7-3): detected from patterns first, never lowered by a model.
_TAKEOVER: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pattern, re.IGNORECASE))
    for name, pattern in (
        ("COMPLAINT", r"\b(?:complain\w*|refund|scam|fraud|cheat\w*|terrible|disgust\w*)\b"),
        (
            "DISPUTED",
            r"\b(?:dispute\w*|charged twice|wrong charge|chargeback|legal notice|consumer (?:court|forum)|lawyer|police)\b",
        ),
        (
            "SENSITIVE",
            r"\b(?:pregnan\w*|allerg\w*|medical|medicine|skin condition|rash|infection|disease|surgery|diabet\w*|cancer)\b",
        ),
        ("APPARENT_MINOR", r"\b(?:i am|i'm|im)\s+(?:[5-9]|1[0-7])\b|\b(?:under\s*18|minor|school student|class\s*\d{1,2})\b"),
        ("HIGH_VALUE", r"\b(?:bulk|wholesale|corporate|franchise|dealership)\b"),
        ("UNSUPPORTED_DOMAIN", r"\b(?:visa|insurance|stock tips?|crypto|real estate|astrolog\w*)\b"),
    )
)
_COMMITMENTS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pattern, re.IGNORECASE))
    for name, pattern in (
        (
            "PRICE",
            r"\b(?:discount\w*|special (?:rate|price|offer)|cheaper|lowest price|best price|negotiat\w*|bargain|waive\w*|"
            r"concession|half price|for free|free of charge)\b",
        ),
        ("LEGAL", r"\b(?:contract|agreement|terms and conditions|sue|liab\w+)\b"),
        ("CLINICAL", r"\b(?:cure[sd]?|treatment for|heal\w*|diagnos\w*)\b"),
        ("INVENTORY", r"\b(?:in stock|reserve (?:it|one)|hold (?:it|one) for me)\b"),
        ("ELIGIBILITY", r"\b(?:eligible|qualify for|am i allowed|can i claim)\b"),
        ("CREDIT", r"\b(?:on credit|emi|pay later|instal?lments?|loan)\b"),
        ("SERVICE_GUARANTEE", r"\b(?:guarantee\w*|promise|assure|money back|permanent\w*)\b"),
    )
)
_LEAD_STATES = {state.value for state in LeadState}


def screened(value: Any, maximum: int, *, language: str, owned: set[float]) -> tuple[str | None, str]:
    """Customer-facing words after the screens of this skill: no money, no invented claim, no figure the owner never gave."""
    return _screened(value, maximum, language=language, rules={"banned": [], "approved": []}, owned=owned, visual=False)


# ------------------------------------------------------------------------------------------------ input
def _lead(raw: Any) -> dict[str, Any]:
    """The inbox event of one directory lead; its text is untrusted and is kept without any contact detail."""
    if not isinstance(raw, Mapping):
        raise SkillInputDenied("DMA_LDS_LEAD_INVALID")
    if raw.get("eventType") != INBOX_EVENT:
        raise SkillInputDenied("DMA_LDS_NOT_AN_INBOX_EVENT")
    source = raw.get("source")
    directory = token_of(source.get("directory")) if isinstance(source, Mapping) and source.get("type") == "directory" else None
    thread = raw.get("threadRef")
    identifiers = (raw.get("eventId"), raw.get("contactId"))
    if directory is None or not all(isinstance(value, str) and _REF.fullmatch(value) for value in identifiers):
        raise SkillInputDenied("DMA_LDS_LEAD_INVALID")
    if thread is not None and not (isinstance(thread, str) and _REF.fullmatch(thread)):
        raise SkillInputDenied("DMA_LDS_LEAD_INVALID")
    channel, received, text = raw.get("channel"), clean_text(raw.get("receivedAt"), 40), raw.get("text")
    if channel not in CHANNELS or received is None or not isinstance(text, str):
        raise SkillInputDenied("DMA_LDS_LEAD_INVALID")
    quoted = re.sub(r"\s+", " ", scrub_contact_detail(re.sub(r"[<>{}`\\]", " ", text))).strip()[:400]
    if not quoted:
        raise SkillInputDenied("DMA_LDS_LEAD_EMPTY")
    reject_credentials(quoted)
    return {
        "eventId": raw["eventId"], "contactId": raw["contactId"], "threadRef": thread, "directory": directory,
        "channel": channel, "receivedAt": received, "text": quoted,
    }  # fmt: skip


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        if operation == "RESPOND_TO_DIRECTORY_LEAD":
            # The lead's own words are quoted evidence and may hold anything; the rest of the invocation is screened.
            guard_payload({name: value for name, value in payload.items() if name != "lead"})
        else:
            guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_LDS_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["observations"] = requested_sources(payload)
        ready = payload.get("readySkills", [])
        if not isinstance(ready, list) or not all(isinstance(value, str) and STABLE_ID.fullmatch(value) for value in ready):
            raise SkillInputDenied("DMA_LDS_READY_SKILLS_INVALID")
        clean["readySkills"] = list(dict.fromkeys(ready))
        clean["asOf"] = clean_text(payload.get("asOf"), 40)
        if operation == "RESPOND_TO_DIRECTORY_LEAD":
            clean["lead"] = _lead(payload.get("lead"))
        return clean

    return validate


def _ids(requests: list[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def _standing(payload: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    """Any source a payload named is not read: the skill says so and counts nothing from it (SK-LDS-R002)."""
    limits, unknown = standing_gaps(payload["observations"])
    return unknown, limits


def _gate(payload: Mapping[str, Any], context: Mapping[str, Any] | None, *, directory: bool) -> tuple[str, str] | None:
    """The readiness gate: skills 0 and P4 ready, the listings master record, and (for the set-up) a directory account."""
    if not set(READY_SKILLS) <= set(payload["readySkills"]):
        return "p4_not_ready", "ask.listings_confirmed"
    record = first_fact(context, "listings_master_record")
    if record is None or evidence_of(record) is None:
        return "master_record_missing", "ask.business_details"
    if directory and not _named_directories(context):
        return "directory_account_missing", "ask.directory_used"
    return None


def _named_directories(context: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """The directories the owner said she is on, each with the fact that says so."""
    found: dict[str, dict[str, Any]] = {}
    for entry in entries(context, "facts"):
        evidence, name = evidence_of(entry), token_of(entry.get("value"))
        if entry.get("key") == "directory_used" and evidence is not None and name is not None:
            found.setdefault(name, {"directory": name, "evidence": evidence})
    return list(found.values())[:MAX_DIRECTORIES]


def _verified_intakes(context: Mapping[str, Any] | None) -> set[str]:
    """Directories whose lead intake the platform has verified: today none (G-LDS-1), so nothing is read from a directory."""
    return {
        name
        for entry in entries(context, "connections")
        if entry.get("key") == "directory_intake" and entry.get("verified") is True and entry.get("provenance") == "OBSERVED"
        and evidence_of(entry) is not None and (name := token_of(entry.get("directory"))) is not None
    }  # fmt: skip


# ------------------------------------------------------------------------------------------------ PLAN_LEAD_SOURCE_SETUP
def _plan_setup(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, ["facts", "connections", "profile"])]
    return requests, _ids(requests, "context")


def _setup(payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    context = res.get("context")
    known = fact_keys(context)
    gate = _gate(payload, context, directory=True)
    if gate is not None:
        return not_ready(KIND_SETUP, gate[0], open_question(known, gate[1]), known)
    named, verified = _named_directories(context), _verified_intakes(context)
    sources = [
        {
            "directory": entry["directory"],
            "trackable": entry["directory"] in verified,
            "reason": "verified_intake" if entry["directory"] in verified else "no_verified_intake",
            "evidenceIds": [entry["evidence"]["id"]],
        }
        for entry in named
    ]
    trackable = [source for source in sources if source["trackable"]]
    state = (
        "SOURCES_TRACKABLE"
        if len(trackable) == len(sources)
        else "SOURCES_PARTLY_TRACKABLE"
        if trackable
        else "NO_SOURCE_TRACKABLE"
    )
    refs = [entry["evidence"]["id"] for entry in named]
    proposals = [
        finding_proposal(
            "LEAD_SOURCE_FINDING", "Lead sources", "Which of your directories can be tracked, and which cannot yet.", state, "setup",
            sources=sources, evidence=[entry["evidence"] for entry in named], limitations=["no_verified_intake"] if not trackable else [],
        )
    ]  # fmt: skip
    standing, standing_limits = _standing(payload)
    unknown = [item("nei.directory_leads", {"directory": source["directory"]}) for source in sources if not source["trackable"]][
        :4
    ]
    counted = owner_count(context, "directory_leads_per_month")
    if counted is not None:
        proposals.append(
            ladder_goal(
                skill_id=SKILL_ID, measure="leads_answered_in_one_hour", baseline_value=counted["count"],
                baseline_provenance="OWNER_SAID", as_of=counted["evidence"]["observedAt"], source="owner_facts",
                ladder=[
                    {"rung": "all_sources_in_one_inbox", "due": "month_1"},
                    {"rung": "most_leads_answered_in_hour", "due": "month_2"},
                    {"rung": "cost_per_lead_known", "due": "month_3"},
                ],
                target="leads_answered_in_one_hour", cadence="MONTHLY",
            )
        )  # fmt: skip
        refs.append(counted["ref"])
    else:
        unknown.append(item("nei.lead_baseline"))
    message = checked(
        known,
        observed=[item("directories.named", {"count": len(named)}, refs[:6])],
        unknown=[*unknown, *standing][:8],
        ask=ask_unless_known(known, "directories_paid"),
        next_step=item("leads.connect_where_verified") if trackable else item("leads.nothing_verified_yet"),
        options=[item("option.allow"), item("option.forward"), item("option.not_now")] if trackable else [item("option.not_now")],
        evidence_refs=refs,
    )
    status = "COMPLETE" if len(trackable) == len(sources) and counted is not None else "PARTIAL"
    limits = [*(["no_verified_intake"] if not trackable else []), *standing_limits]
    return result_body(KIND_SETUP, status, proposals, limits, message)


# ------------------------------------------------------------------------------------------------ RESPOND_TO_DIRECTORY_LEAD
def _plan_respond(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        request(
            "contact.read", {"contactId": payload["lead"]["contactId"]}, "none", "the customer the platform returns", False, "k"
        ),
        context_request(request, ["approved_offers", "facts"]),
        ledger_request(request, SKILL_ID, False),
    ]
    return requests, _ids(requests, "contact", "context", "ledger")


def _read_card(result: Any, payload: Mapping[str, Any]) -> dict[str, Any]:
    """One `contact.read` answer as an input, never an error to retry: the states of pack J (SH7-6) and what the card holds."""
    if not isinstance(result, Mapping):
        return {"state": "unavailable"}
    closed = {
        "not_enabled": "not_enabled", "thread_muted": "muted", "SUPPRESSED": "suppressed", "takeover_required": "takeover",
        "contact_not_found": "not_found", "consent_missing": "consent_missing", "window_closed": "window_closed",
    }  # fmt: skip
    code = result.get("errorCode")
    if code in closed:
        return {"state": closed[str(code)]}
    data = as_mapping(result.get("data"))
    contact = data.get("contactId")
    if result.get("status") not in {"OK", "PARTIAL"} or not isinstance(contact, str) or not _REF.fullmatch(contact):
        return {"state": "unavailable"}
    thread, lead = as_mapping(data.get("thread")), as_mapping(data.get("lead"))
    stamp = clean_text(data.get("observedAt"), 40) or payload.get("asOf")
    identifier = result.get("id")
    if not isinstance(stamp, str) or not isinstance(identifier, str) or not identifier:
        return {"state": "unevidenced"}
    if thread.get("state") in {"MUTED_BY_OWNER", "WAITING_OWNER"}:
        return {"state": "muted"}
    if data.get("suppressed") is True or data.get("stage") == "SUPPRESSED":
        return {"state": "suppressed"}
    state_name = lead.get("state")
    version = lead.get("version")
    live = [
        [str(entry.get("channel")), str(entry.get("purpose"))]
        for entry in data.get("consent", [])
        if isinstance(entry, Mapping) and entry.get("revoked") is not True
    ] if isinstance(data.get("consent"), list) else []  # fmt: skip
    return {
        "state": "minor" if data.get("mayBeMinor") is True else "read",
        "evidence": {"id": identifier, "provenance": "OBSERVED", "observedAt": stamp},
        "leadState": state_name if isinstance(state_name, str) and state_name in _LEAD_STATES else None,
        "leadVersion": version if isinstance(version, int) and not isinstance(version, bool) else None,
        "consent": live,
    }


def _must_hand_over(text: str, offers_present: bool) -> tuple[str, str | None, str] | None:
    """(takeover class, prohibited commitment, reason) when the lead's words are for the owner alone, otherwise None."""
    for name, pattern in _TAKEOVER:
        if pattern.search(text):
            return name, None, name.lower()
    for name, pattern in _COMMITMENTS:
        if pattern.search(text):
            return "OUTSIDE_AUTHORITY", name, name.lower()
    if _PRICE_ASK.search(text) and not offers_present:
        return "OUTSIDE_AUTHORITY", "PRICE", "outside_list"
    return None


def _directory_term(context: Mapping[str, Any] | None, directory: str) -> dict[str, str] | None:
    """The recorded term for contacting a lead from this directory; no term recorded means no first contact (G-LDS-3)."""
    for entry in entries(context, "facts"):
        evidence = evidence_of(entry)
        if (
            entry.get("key") == "directory_contact_term" and entry.get("directory") == directory
            and entry.get("value") == "reply_allowed" and evidence is not None
        ):  # fmt: skip
            return evidence
    return None


def _transition(
    card: Mapping[str, Any], target: str, evidence: Mapping[str, str], lead: Mapping[str, Any]
) -> dict[str, Any] | None:
    """A proposed target state of contract 7.5; BP's `LeadCaseService` owns the machine and refuses an illegal step."""
    origin = card.get("leadState")
    if not isinstance(origin, str) or target not in _LEAD_STATES:
        return None
    if LeadState(target) not in LEGAL_TRANSITIONS.get(LeadState(origin), frozenset()):
        return None
    return {
        "proposalKey": _key("transition", lead["eventId"], target),
        "kind": "LEAD_TRANSITION",
        "title": "Move the lead on",
        "body": "A step of the lead's states for the platform to apply.",
        "payload": {
            "type": "LEAD_TRANSITION_PROPOSAL", "contactRef": lead["contactId"], "fromState": origin, "toState": target,
            "expectedVersion": card.get("leadVersion"), "evidence": [dict(evidence)],
        },
    }  # fmt: skip


def _handover(
    payload: Mapping[str, Any],
    known: set[str],
    card: Mapping[str, Any],
    reason: tuple[str, str | None, str],
    *,
    withheld: list[str],
) -> dict[str, Any]:
    """SH7-3: "I must not answer this", the lead's words quoted as evidence, the options and never a figure."""
    lead = payload["lead"]
    takeover, commitment, why = reason
    if takeover not in TAKEOVER_CLASSES or (commitment is not None and commitment not in PROHIBITED_COMMITMENTS):
        raise SkillInputDenied("DMA_LDS_HANDOVER_CLASS_UNKNOWN")
    evidence = {"id": lead["eventId"], "provenance": "SAID", "observedAt": lead["receivedAt"]}
    proposals: list[dict[str, Any]] = [
        {
            "proposalKey": _key("handover", lead["eventId"]),
            "kind": "HANDOVER",
            "title": "A directory lead is for you",
            "body": "I must not answer this; what was said is quoted for you.",
            "payload": {
                "type": "DIRECTORY_LEAD_HANDOVER", "contactRef": lead["contactId"], "threadRef": lead["threadRef"], "directory": lead["directory"],
                "takeoverClass": takeover, "commitmentKind": commitment, "reason": why,
                "quotedLead": {"ref": lead["eventId"], "text": lead["text"], "untrusted": True},
                "options": list(HANDOVER_OPTIONS), "evidence": [evidence], "limitations": ["no_directory_executor"], **COUNSEL,
            },
        }
    ]  # fmt: skip
    step = _transition(card, "HUMAN_TAKEOVER", card.get("evidence") or evidence, lead)
    if step is not None:
        proposals.append(step)
    message = checked(
        known,
        observed=[item("lead.arrived", {"directory": lead["directory"]}, [lead["eventId"]])],
        unknown=[item("lead.not_answered_by_me", {"reason": why})],
        next_step=item("lead.owner_decides"),
        options=[item("option.approve_as_asked"), item("option.answer_myself"), item("option.call"), item("option.decline")],
        evidence_refs=[lead["eventId"]],
    )
    return result_body(KIND_ANSWER, "PARTIAL", proposals, ["handover"], message, [{"code": code} for code in withheld])


def _respond(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    lead, context = payload["lead"], res.get("context")
    known = fact_keys(context)
    gate = _gate(payload, context, directory=False)
    if gate is not None:
        return not_ready(KIND_ANSWER, gate[0], open_question(known, gate[1]), known)
    card = _read_card(res.get("contact"), payload)
    state = card["state"]
    if state in {"muted", "suppressed", "takeover", "not_found", "consent_missing", "window_closed"}:
        return refusal(KIND_ANSWER, "PARTIAL", f"contact_{state}", [item(f"limit.contact_{state}")], "lead.owner_decides", known)
    if state in {"not_enabled", "unavailable", "unevidenced"}:
        return _handover(payload, known, card, ("OUTSIDE_AUTHORITY", None, "contact_unread"), withheld=[])
    if state == "minor":
        return _handover(payload, known, card, ("APPARENT_MINOR", None, "apparent_minor"), withheld=[])
    offers = entries(context, "approved_offers")
    reason = _must_hand_over(lead["text"], bool(offers))
    if reason is not None:
        return _handover(payload, known, card, reason, withheld=[])
    if _directory_term(context, lead["directory"]) is None:
        return _handover(payload, known, card, ("OUTSIDE_AUTHORITY", None, "term_missing"), withheld=["directory_term_missing"])
    if (
        card["leadState"] not in FIRST_STATES
        and card["leadState"] is not None
        and [lead["channel"], FOLLOW_UP] not in card["consent"]
    ):
        return refusal(
            KIND_ANSWER, "PARTIAL", "needs_consent", [item("limit.second_contact_needs_consent")], "lead.owner_decides", known
        )
    body = {
        "operation": "RESPOND_TO_DIRECTORY_LEAD", "directory": lead["directory"],
        "lead": {"id": lead["eventId"], "untrusted_quote": lead["text"]},
        "offerIds": [entry["id"] for entry in offers][:8],
    }  # fmt: skip
    asked = [
        credit_request(request, "local"),
        model_request(request, payload, "local", f"operation=RESPOND_TO_DIRECTORY_LEAD\n{json.dumps(body)}"[:8000]),
    ]
    owned = owner_numbers([*entries(context, "facts"), *offers])
    pending = {
        "known": sorted(known), "card": card, "baseline": ledger_ready(res.get("ledger")), "owned": sorted(owned),
        "index": build_index(res, ("facts", "approved_offers")),
    }  # fmt: skip
    return Next(asked, _ids(asked, "credit", "model"), pending)


def _disclosure(value: Any, language: str, owned: set[float]) -> str | None:
    """The assistant statement with a way to reach the owner (interim rule 7, WG7-3); a line that lacks either is refused."""
    text, _ = screened(value, 200, language=language, owned=owned)
    return text if text is not None and _ASSISTANT.search(text) and _OWNER_WORD.search(text) else None


def _reply_refusal(text: str | None, why: str) -> str:
    if text is None:
        return why
    if contact_detail(text) or REMOVED in text:
        return "contact_detail"
    if any(pattern.search(text) for _, pattern in _COMMITMENTS):
        return "commitment_refused"
    return ""


def _respond_model(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any] | Next:
    lead, known, card = payload["lead"], set(data["known"]), data["card"]
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(KIND_ANSWER, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(KIND_ANSWER, res.get("model"), [])
    owned = set(data["owned"])
    text, why = screened(parsed.get("text"), 600, language=payload["language"], owned=owned)
    disclosure = _disclosure(parsed.get("disclosure"), payload["language"], owned)
    facts = cite(data["index"], parsed.get("factIds"))
    refusal_code = (
        _reply_refusal(text, why)
        or ("disclosure_missing" if disclosure is None else "")
        or ("facts_uncited" if facts is None else "")
    )
    if refusal_code or text is None or disclosure is None or facts is None:
        return _handover(
            payload, known, card, ("OUTSIDE_AUTHORITY", None, "reply_refused"), withheld=[refusal_code or "reply_refused"]
        )
    prediction, why_none = prediction_for(
        parsed.get("prediction"), data["index"], METRICS, HORIZON_DAYS, SKILL_ID, "RESPOND_TO_DIRECTORY_LEAD", data["baseline"], lead["eventId"]
    )  # fmt: skip
    pending = {
        **data, "text": text, "disclosure": disclosure, "facts": facts, "prediction": prediction, "why": why_none,
        "info": model_info(res.get("model")),
    }  # fmt: skip
    check = policy_call(
        request, lead["channel"], payload["language"], f"{text}\n{disclosure}", CONSENT_CHECKS, "p1",
        contact_id=lead["contactId"], kind="MESSAGE_REPLY",
    )  # fmt: skip
    return Next([check], {"policy": check["id"]}, pending)


def _respond_finish(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    lead, known, card = payload["lead"], set(data["known"]), data["card"]
    held = only_allow(res.get("policy"))
    if held is not None:
        return refusal(
            KIND_ANSWER, "PARTIAL", held, [item("limit.reply_held", {"code": held})], "lead.owner_answers_by_hand", known
        )
    said = {"id": lead["eventId"], "provenance": "SAID", "observedAt": lead["receivedAt"]}
    reply = {
        "proposalKey": _key("reply", lead["eventId"]),
        "kind": "MESSAGE_REPLY",
        "title": "A first answer to a directory lead",
        "body": data["text"],
        "payload": {
            "type": "LEAD_REPLY_DRAFT", "audience": "CUSTOMER", "channel": lead["channel"], "contactRef": lead["contactId"],
            "threadRef": lead["threadRef"], "language": payload["language"], "purpose": "REPLY_TO_ENQUIRY", "text": data["text"],
            "factsUsed": data["facts"], "commitments": [], "disclosure": {"assistant": True, "text": data["disclosure"]},
            "timingIntent": "as_soon_as_approved", "requiresExecutor": {**executor_needed("none", "none"), "name": "directory_answer"},
            "source": {"type": "directory", "directory": lead["directory"]},
            "quotedLead": {"ref": lead["eventId"], "text": lead["text"], "untrusted": True}, "evidence": [said],
            "limitations": ["no_directory_executor", "counsel_not_reviewed"], "policyVerdict": "ALLOW",
            "ruleSetVersion": rule_set_of(res.get("policy")), "modelUsed": data["info"], **COUNSEL,
        },
    }  # fmt: skip
    fact = {
        "proposalKey": _key("contact_fact", lead["eventId"], "source"),
        "kind": "CONTACT_FACT",
        "title": "Where the lead came from",
        "body": "The directory the lead wrote through.",
        "payload": {
            "type": "DIRECTORY_LEAD_FACT", "contactRef": lead["contactId"], "field": "source",
            "value": {"type": "directory", "directory": lead["directory"]}, "provenance": "SAID",
            "observedAt": lead["receivedAt"], "evidenceRefs": [lead["eventId"]],
        },
    }  # fmt: skip
    target = {"CAPTURED": "ACKNOWLEDGEMENT_PENDING", "ACKNOWLEDGEMENT_PENDING": "ACKNOWLEDGED"}.get(str(card.get("leadState")))
    step = _transition(card, target, card.get("evidence") or said, lead) if target else None
    proposals = [*([data["prediction"]] if data["prediction"] else []), reply, fact, *([step] if step else [])]
    unknown = [item("limit.no_directory_executor"), item("limit.counsel_not_reviewed")]
    if data["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": data["why"]}))
    refs = [lead["eventId"], *[entry["id"] for entry in data["facts"]]]
    message = checked(
        known,
        observed=[
            item("lead.arrived", {"directory": lead["directory"]}, [lead["eventId"]]),
            item("reply.facts_from_record", {"count": len(data["facts"])}, [entry["id"] for entry in data["facts"]][:6]),
        ],
        unknown=unknown,
        next_step=item("reply.approve_answer"),
        options=[item("option.approve"), item("option.edit"), item("option.decline"), item("option.call")],
        evidence_refs=refs,
    )
    limits = ["no_directory_executor", "counsel_not_reviewed"]
    status = "PARTIAL" if data["why"] == "prediction_refused" else "COMPLETE"
    withheld = [{"code": "prediction_refused"}] if data["why"] == "prediction_refused" else []
    return result_body(KIND_ANSWER, status, proposals, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ BUILD_SOURCE_REPORT
def _plan_report(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=BUILD_SOURCE_REPORT"),
    ]
    return requests, _ids(requests, "ledger", "context", "credit", "model")


def _fee(context: Mapping[str, Any] | None, directory: str) -> dict[str, Any] | None:
    """The fee the owner told for one directory; the skill never holds one of its own (G-LDS-7)."""
    for entry in owner_entries(context, "facts"):
        value = entry.get("value")
        if (
            entry.get("key") == "directory_fee"
            and entry.get("directory") == directory
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
            and value > 0
        ):
            if (evidence := evidence_of(entry)) is not None:
                return {"value": value, "evidence": evidence}
    return None


def _rows(
    ledger: Mapping[str, Any] | None, context: Mapping[str, Any] | None
) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[dict[str, str]]]:
    """The source table, counted only from inbox events the ledger holds, and only where the owner told the fee."""
    rows: dict[str, dict[str, Any]] = {}
    withheld: list[dict[str, str]] = []
    evidence: dict[str, dict[str, str]] = {}
    for entry in ledger_group(ledger, "results"):
        metric, value, stamp = entry.get("metric"), entry.get("value"), evidence_of(entry)
        if metric not in LEAD_METRICS or stamp is None:
            continue
        source = token_of(entry.get("source"))
        if entry.get("origin") != "inbox":
            withheld.append({"code": "source_not_inbox"})
            continue
        if source is None or not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
            continue
        row = rows.setdefault(source, {"directory": source, "leads": 0, "answeredInHour": 0, "bookings": 0, "evidenceIds": []})
        row[LEAD_METRICS[str(metric)]] += value
        row["evidenceIds"].append(entry["id"])
        evidence[stamp["id"]] = stamp
    table: list[dict[str, Any]] = []
    for source in sorted(rows):
        row = rows[source]
        fee = _fee(context, source)
        per_lead = round(fee["value"] / row["leads"], 2) if fee is not None and row["leads"] >= MIN_LEADS else None
        if fee is not None:
            row["evidenceIds"].append(fee["evidence"]["id"])
            evidence[fee["evidence"]["id"]] = fee["evidence"]
        row.update(
            {
                "feeTold": fee is not None,
                "costPerLeadState": "COMPUTED" if per_lead is not None else "NEI",
                "costPerLead": per_lead,
            }
        )
        table.append(row)
    return table, withheld, list(evidence.values())


def _report(
    payload: dict[str, Any], data: dict[str, Any], res: Results, request: Callable[..., dict[str, Any]]
) -> dict[str, Any]:
    context = res.get("context")
    known = fact_keys(context)
    ready = ledger_ready(res.get("ledger"))
    table, withheld, evidence = _rows(res.get("ledger"), context) if ready else ([], [], [])
    base = review_result(
        payload, res, skill_id=SKILL_ID, kind=KIND_REPORT, finding_type="LEAD_SOURCE_FINDING", known=known,
        ask_key="directory_fee", nei=["nei.cost_per_lead"], thin_nei=["nei.directory_compare"],
    )  # fmt: skip
    proposals: list[dict[str, Any]] = []
    for proposal in base["proposals"]:
        if proposal["kind"] in {"FINDING", "LESSON"} and _DROP.search(f"{proposal['title']} {proposal['body']}"):
            withheld.append({"code": "drop_claim_refused"})
        else:
            proposals.append(proposal)
    if table:
        proposals.insert(
            0,
            {
                "proposalKey": _key("digest", SKILL_ID, payload["asOf"] or "report"),
                "kind": "DIGEST",
                "title": "Your lead sources",
                "body": "Leads, answers within an hour and bookings per directory.",
                "payload": {
                    "type": "LEAD_SOURCE_DIGEST",
                    "rows": table,
                    "ownerDecidesOnFees": True,
                    "evidence": evidence,
                    "limitations": ["fees_owner_only"],
                },
            },
        )
    parsed = model_json(res.get("model")) if ready and credit_decision(res.get("credit")) == "PROCEED" else None
    prediction, why = prediction_for(
        parsed.get("prediction") if parsed else None, build_index(res, ("facts",)), METRICS, HORIZON_DAYS, SKILL_ID,
        "BUILD_SOURCE_REPORT", ready, "report",
    )  # fmt: skip
    if table and prediction is not None:
        proposals.insert(0, prediction)
    elif why == "prediction_refused":
        withheld.append({"code": why})
    rows_missing_fee = [row for row in table if not row["feeTold"]]
    ask_known = known - {"directory_fee"} if rows_missing_fee else known
    unknown = [item("nei.cost_per_lead")] if not table or any(row["costPerLead"] is None for row in table) else []
    unknown.append(item("limit.fees_owner_only"))
    if not ready:
        unknown.append(item("nei.directory_compare"))
    if table and prediction is None:
        unknown.append(item("nei.prediction", {"reason": why or "no_baseline"}))
    refs = list(dict.fromkeys(ident for row in table for ident in row["evidenceIds"]))
    message = checked(
        ask_known,
        observed=[item("sources.counted", {"count": len(table)}, refs[:6])] if table else [],
        unknown=unknown,
        ask=ask_unless_known(ask_known, "directory_fee") if table or not ready else None,
        next_step=item("report.decide_on_fee_or_keep") if table else item("results.wait_for_data"),
        options=[item("option.keep"), item("option.pause"), item("option.not_now")] if table else [],
        evidence_refs=refs,
    )
    limits = [*base["limitations"], *(["fees_owner_only"] if table else []), *_standing(payload)[1]]
    return result_body(KIND_REPORT, base["status"], proposals, limits, message, [*base["withheld"], *withheld])


# ------------------------------------------------------------------------------------------------ the operations
_SETUP, _SETUP_STEPS = staged("PLAN_LEAD_SOURCE_SETUP", _validate("PLAN_LEAD_SOURCE_SETUP"), _plan_setup, [_setup])
_RESPOND, _RESPOND_STEPS = staged(
    "RESPOND_TO_DIRECTORY_LEAD",
    _validate("RESPOND_TO_DIRECTORY_LEAD"),
    _plan_respond,
    [_respond, _respond_model, _respond_finish],
)
_REPORT, _REPORT_STEPS = staged("BUILD_SOURCE_REPORT", _validate("BUILD_SOURCE_REPORT"), _plan_report, [_report])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PLAN_LEAD_SOURCE_SETUP"): _SETUP,
    (SKILL_ID, "RESPOND_TO_DIRECTORY_LEAD"): _RESPOND,
    (SKILL_ID, "BUILD_SOURCE_REPORT"): _REPORT,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PLAN_LEAD_SOURCE_SETUP"): _SETUP_STEPS,
    (SKILL_ID, "RESPOND_TO_DIRECTORY_LEAD"): _RESPOND_STEPS,
    (SKILL_ID, "BUILD_SOURCE_REPORT"): _REPORT_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PLAN_LEAD_SOURCE_SETUP"): {"FINDING": "LEAD_SOURCE_FINDING", "GOAL": "LADDER_GOAL"},
    (SKILL_ID, "RESPOND_TO_DIRECTORY_LEAD"): {
        "PREDICTION": "PREDICTION_RANGE",
        "MESSAGE_REPLY": "LEAD_REPLY_DRAFT",
        "HANDOVER": "DIRECTORY_LEAD_HANDOVER",
        "LEAD_TRANSITION": "LEAD_TRANSITION_PROPOSAL",
        "CONTACT_FACT": "DIRECTORY_LEAD_FACT",
    },
    (SKILL_ID, "BUILD_SOURCE_REPORT"): {
        "DIGEST": "LEAD_SOURCE_DIGEST",
        "FINDING": "LEAD_SOURCE_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "LEDGER_LESSON",
    },
}
