"""Skill 20, crisis communications: playbook, reputation alert and recovery note. It proposes; the owner decides what is said."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §2 to §7 and §10 of Skill 20 (SK-20-R001 to R015)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R102 to WC217-R116
# Constitutional basis: C-023, C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from .operating_scale import ReputationObservation
from .operation import _key
from .owner_message import item, owner_message
from .skill_shared_e import (
    SOURCE_PLACE,
    Built,
    Direct,
    Flow,
    Request,
    Steps,
    checked_prediction,
    cited_ids,
    credit_units_request,
    deletes_or_hides,
    lesson_proposals,
    make_flow,
    observe_request,
    observed_entries,
    scope_denied,
)
from .skill_support_b import error_of, observation, plain
from .skill_wave3_common import (
    Results,
    clean_text,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    domain_layer,
    entries,
    evidence_index,
    evidence_of,
    finding_proposal,
    has_banned_claim,
    ledger_group,
    ledger_request,
    model_info,
    model_json,
    not_ready,
    payload_language,
    pinned_layers,
    result_body,
)
from .skills import SkillInputDenied

SKILL_ID = "CRISIS_COMMUNICATIONS"
L4_LAYER = "skill_crisis_communications@1"
HORIZON_DAYS = 30
METRICS = ("google_rating",)
UNITS = frozenset({"points", "score"})
BASELINE_READS = 2
# Launch defaults (record section 1.7, G20-7): class first, count second; tuned on pilot data.
LOW_STAR_LIMIT = 2
LOW_STAR_COUNT = 3
LOW_STAR_DAYS = 7
MAX_STATEMENTS = 3
OWNER_REPORT_ID = "owner_report"
SEVERITIES = ("low", "medium", "high")
OPTION_CODES = frozenset({"reply_by_hand", "ask_reviewer_privately", "wait_and_watch", "contact_escalation_person"})
SCENARIOS = frozenset({"negative_review", "service_complaint", "general_delay"})
LIMITATIONS = ["comments_not_observable", "mentions_not_observable", "five_reviews_only"]
# The one class list is `CRISIS_CLASSES` of operating_scale.py; these patterns only choose a class from words (G20-3 is open).
_CLASS_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "CLINICAL",
        re.compile(
            r"\b(injur\w*|bleed\w*|burn(ed|t)|rash|allerg\w*|infect\w*|hospital\w*|food poisoning|vomit\w*|sick|ill|illness|"
            r"skin reaction|reaction on my skin)\b",
            re.IGNORECASE,
        ),
    ),
    ("SAFETY", re.compile(r"\b(unsafe|danger\w*|hazard\w*|safety|electric shock|assault\w*|harass\w*)\b", re.IGNORECASE)),
    (
        "LEGAL",
        re.compile(
            r"\b(lawyer\w*|legal (action|notice)|sue|suing|lawsuit|court|consumer forum|police|fir)\b",
            re.IGNORECASE,
        ),
    ),
    ("MEDIA", re.compile(r"\b(press|journalist\w*|newspaper|news channel|reporter)\b", re.IGNORECASE)),
    ("EXTORTION", re.compile(r"\b(blackmail\w*|extort\w*|unless you pay|pay me or)\b", re.IGNORECASE)),
)
_FAULT = re.compile(
    r"\b(our fault|we (were|are) (wrong|at fault|to blame)|we admit|we accept (full )?(blame|responsibility)|"
    r"take full responsibility|our mistake|we made a mistake|negligen\w*)\b",
    re.IGNORECASE,
)
_THREAT = re.compile(
    r"\b(sue|sued|suing|lawsuit|legal (action|steps|notice)|court|police|report you|take action against|"
    r"consequences|expose you|defam\w*)\b",
    re.IGNORECASE,
)
_LEGAL_CLAIM = re.compile(r"\b(illegal|unlawful|libel\w*|slander\w*|breach of|legally (liable|binding))\b", re.IGNORECASE)
_PERSONAL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\+?\d[\d\s()-]{7,}\d")
_REVIEW = re.compile(r"^review_([1-5])$")
_PROHIBITED = (
    ("fault_admitted", _FAULT),
    ("threat", _THREAT),
    ("legal_claim", _LEGAL_CLAIM),
    ("personal_data", _PERSONAL),
)

_BUILD, _ASSESS, _TRACK = "BUILD_CRISIS_PLAYBOOK", "ASSESS_REPUTATION_EVENT", "TRACK_CRISIS_RECOVERY"
DECLARED: dict[str, dict[str, bool]] = {
    _BUILD: {"ledger.read": False, "context.read": True, "credit.estimate": True, "llm.complete": True, "policy.check": False},
    _ASSESS: {
        "ledger.read": False,
        "context.read": True,
        "observe.read": False,
        "credit.estimate": True,
        "llm.complete": True,
        "policy.check": False,
    },
    _TRACK: {
        "ledger.read": True,
        "context.read": True,
        "observe.read": False,
        "credit.estimate": True,
        "llm.complete": True,
    },
}


def prohibited_in(text: str, owner_words: str) -> str | None:
    """The first rule a statement breaks. A phrase the owner herself used is hers to say, so it is not a breach."""
    spoken = owner_words.casefold()
    for code, pattern in _PROHIBITED:
        if any(match.group(0).casefold() not in spoken for match in pattern.finditer(text)):
            return code
    return None


def classify(texts: list[tuple[str, str]]) -> tuple[str, list[str]] | None:
    """The class of the first class pattern any quoted text or the owner's words match; code decides, never the model."""
    for name, pattern in _CLASS_PATTERNS:
        ids = [identifier for identifier, text in texts if pattern.search(text)]
        if ids:
            return name, ids
    return None


# ------------------------------------------------------------------------------------------------ input
def _validate(payload: dict[str, Any], operation: str, *, dated: bool) -> dict[str, Any]:
    clean: dict[str, Any] = {"toolResults": payload["toolResults"]} if "toolResults" in payload else {}
    clean["operation"] = operation
    clean["language"] = payload_language(payload)
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
    clean["contextRefs"] = context_refs(payload)
    place = payload.get("placeRef")
    clean["placeRef"] = clean_text(place, 120) if place is not None else None
    if place is not None and clean["placeRef"] is None:
        raise SkillInputDenied("DMA_CRISIS_PLACE_INVALID")
    as_of = payload.get("asOf")
    if dated:
        try:
            clean["asOf"] = date.fromisoformat(as_of).isoformat() if isinstance(as_of, str) else None
        except ValueError:
            clean["asOf"] = None
        if clean["asOf"] is None:
            raise SkillInputDenied("DMA_CRISIS_DATE_REQUIRED")
    for name in ("ownerReport", "ownerWords"):
        value = payload.get(name)
        clean[name] = clean_text(value, 1000) if value is not None else None
        if value is not None and clean[name] is None:
            raise SkillInputDenied("DMA_CRISIS_TEXT_INVALID")
    event_date = payload.get("eventDate")
    if event_date is not None:
        try:
            clean["eventDate"] = date.fromisoformat(event_date).isoformat() if isinstance(event_date, str) else None
        except ValueError:
            clean["eventDate"] = None
        if clean["eventDate"] is None:
            raise SkillInputDenied("DMA_CRISIS_DATE_INVALID")
    return clean


def _validate_build(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _BUILD, dated=False)


def _validate_assess(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _ASSESS, dated=True)


def _validate_track(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _TRACK, dated=True)


# ------------------------------------------------------------------------------------------------ reads
def _reads(
    payload: dict[str, Any], request: Request, *, ledger_required: bool, observe: bool
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    place = payload.get("placeRef") if observe else None
    requests = [
        ledger_request(request, SKILL_ID, ledger_required),
        context_request(request, ["facts", "profile"]),
        credit_units_request(request, {"observation.read.google_place": 1 if place else 0, "model.mid": 1}),
    ]
    ids = {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}
    if place:
        requests.append(observe_request(request, SOURCE_PLACE, "placeId", str(place), "rating_and_reviews", "op"))
        ids["place"] = requests[-1]["id"]
    return requests, ids


def _reads_build(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return _reads(payload, request, ledger_required=False, observe=False)


def _reads_assess(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return _reads(payload, request, ledger_required=False, observe=True)


def _reads_track(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return _reads(payload, request, ledger_required=True, observe=True)


# ------------------------------------------------------------------------------------------------ what was read
def _day(value: Any) -> date | None:
    try:
        return date.fromisoformat(value[:10]) if isinstance(value, str) else None
    except ValueError:
        return None


def _reviews(facts: Mapping[str, Mapping[str, Any]], observed_at: str) -> list[dict[str, Any]]:
    """The latest reviews as quoted evidence. Stars and dates are used only when the read returned them."""
    found: list[dict[str, Any]] = []
    for key, fact in facts.items():
        match = _REVIEW.fullmatch(key)
        if match is None or not isinstance(fact.get("value"), str):
            continue
        rating = facts.get(f"review_{match.group(1)}_rating", {}).get("value")
        posted = facts.get(f"review_{match.group(1)}_date", {}).get("value")
        found.append(
            {
                "n": int(match.group(1)),
                "id": str(fact["evidence"]),
                "text": plain(fact["value"], 200),
                "rating": rating if isinstance(rating, int) and not isinstance(rating, bool) and 1 <= rating <= 5 else None,
                "date": posted if isinstance(posted, str) else None,
                "observedAt": observed_at,
            }
        )
    return sorted(found, key=lambda review: int(review["n"]))


def _event(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    got = observation(res.get("place")) if res.get("place") is not None else None
    facts, observed_at = got if got is not None else ({}, "")
    reviews = _reviews(facts, observed_at)
    report = payload.get("ownerReport")
    texts = [(review["id"], review["text"]) for review in reviews]
    if report:
        texts.append((OWNER_REPORT_ID, report))
    as_of = _day(payload.get("asOf"))
    low = [
        review
        for review in reviews
        if review["rating"] is not None
        and review["rating"] <= LOW_STAR_LIMIT
        and (day := _day(review["date"])) is not None
        and as_of is not None
        and 0 <= (as_of - day).days <= LOW_STAR_DAYS
    ]
    state = "UNAVAILABLE" if res.get("place") is not None and got is None else ("NOT_REQUESTED" if got is None else "OK")
    return {
        "facts": facts,
        "at": observed_at,
        "reviews": reviews,
        "report": report,
        "class": classify(texts),
        "low": low,
        "state": state,
        "error": error_of(res.get("place")) if state == "UNAVAILABLE" else "",
    }


def _trigger(event: Mapping[str, Any]) -> str | None:
    """Class first, count second (G20-7); a single poor review or the owner's own report is the plain event."""
    if event["class"] is not None:
        return "CLASS"
    if len(event["low"]) >= LOW_STAR_COUNT:
        return "COUNT"
    if any(review["rating"] is not None and review["rating"] <= LOW_STAR_LIMIT for review in event["reviews"]):
        return "NEGATIVE_REVIEW"
    return "OWNER_REPORT" if event["report"] else None


def _alert_facts(event: Mapping[str, Any], payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    facts: list[dict[str, Any]] = []
    for key in ("rating", "review_count"):
        fact = event["facts"].get(key)
        if fact is not None and isinstance(fact.get("value"), (int, float)) and not isinstance(fact.get("value"), bool):
            facts.append(
                {
                    "id": str(fact["evidence"]),
                    "kind": key.upper(),
                    "value": fact["value"],
                    "provenance": "OBSERVED",
                    "observedAt": event["at"],
                }
            )
    facts.extend(
        {
            "id": review["id"],
            "kind": "REVIEW",
            "quote": review["text"],
            "rating": review["rating"],
            "untrusted": True,
            "provenance": "OBSERVED",
            "observedAt": review["observedAt"],
        }
        for review in event["reviews"]
    )
    if event["report"]:
        facts.append(
            {
                "id": OWNER_REPORT_ID,
                "kind": "OWNER_REPORT",
                "quote": event["report"],
                "untrusted": False,
                "provenance": "OWNER_SAID",
                "observedAt": payload["asOf"],
            }
        )
    return facts


def _contact_fact(context: Mapping[str, Any] | None, key: str) -> dict[str, Any] | None:
    return next(
        (entry for entry in entries(context, "facts") if entry.get("key") == key and evidence_of(entry) is not None), None
    )


def _unmet(res: Results) -> list[tuple[str, str]]:
    """The readiness gate: an escalation contact the owner gave and monitoring switched on, each named when missing."""
    unmet: list[tuple[str, str]] = []
    contact = _contact_fact(res.get("context"), "escalation_contact")
    if contact is None or not str(contact.get("value", "")).strip():
        unmet.append(("escalation_contact_missing", "ask.escalation_contact"))
    monitoring = _contact_fact(res.get("context"), "monitoring")
    if monitoring is None or str(monitoring.get("value", "")).casefold() not in {"on", "true"}:
        unmet.append(("monitoring_off", "ask.turn_on_monitoring"))
    return unmet


def _gate_ready(kind: str, res: Results) -> dict[str, Any] | None:
    unmet = _unmet(res)
    if not unmet:
        return None
    return not_ready(kind, unmet[0][0], unmet[0][1], [reason for reason, _ask in unmet])


def _cost_gate(kind: str, res: Results) -> dict[str, Any] | None:
    decision = credit_decision(res.get("credit"))
    return None if decision == "PROCEED" else cost_not_cleared(kind, decision, [])


def _spread_unknown(event: Mapping[str, Any]) -> list[dict[str, Any]]:
    """What the skill cannot see: when it last read, and that comments and mentions are out of reach."""
    unknown = [item("nei.last_read", {"at": event["at"] or "not_read"}), item("nei.spread_not_observable")]
    if event["state"] == "UNAVAILABLE":
        unknown.append(item("limit.source_unavailable", {"source": SOURCE_PLACE, "code": event["error"][:60]}))
    return unknown


# ------------------------------------------------------------------------------------------------ BUILD_CRISIS_PLAYBOOK
def _gate_build(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "CRISIS_PLAYBOOK"
    return scope_denied(kind, res) or _gate_ready(kind, res) or _cost_gate(kind, res)


def _text_build(payload: dict[str, Any], res: Results) -> str:
    return "operation=BUILD_CRISIS_PLAYBOOK scenarios=negative_review,service_complaint,general_delay"


def _statement(
    raw: Any, index: Mapping[str, dict[str, str]], owner_words: str, *, need_facts: bool
) -> tuple[str, list[str]] | str:
    """A drafted statement as (text, fact ids), or the code that withholds it. The owner approves the exact text."""
    if not isinstance(raw, Mapping):
        return "statement_invalid"
    text = clean_text(raw.get("text"), 600)
    if text is None:
        return "statement_invalid"
    supplied = raw.get("factIds", [])
    ids = cited_ids(index, supplied) if supplied or need_facts else []
    if ids is None:
        return "evidence_missing"
    if has_banned_claim(text):
        return "claim_not_allowed"
    if deletes_or_hides(text):
        return "review_removal_refused"
    return prohibited_in(text, owner_words) or (text, ids)


def _statement_proposal(text: str, ids: list[str], language: str, parts: tuple[str, ...], info: dict[str, str]) -> dict[str, Any]:
    return {
        "proposalKey": _key("content", SKILL_ID, "statement", *parts, text),
        "kind": "CONTENT",
        "title": "Holding statement",
        "body": text,
        "payload": {
            "type": "HOLDING_STATEMENT",
            "text": text,
            "language": language,
            "factIds": ids,
            "purpose": "HOLDING_REPLY",
            "publicationAllowed": False,
            "postedBy": "OWNER_BY_HAND",
            "modelUsed": info,
        },
    }


def _checks(proposals: list[dict[str, Any]]) -> list[list[Any]]:
    return [[position, entry["body"]] for position, entry in enumerate(proposals) if entry["kind"] == "CONTENT"]


def _build_build(payload: dict[str, Any], res: Results) -> Built:
    kind = "CRISIS_PLAYBOOK"
    parsed = model_json(res.get("model"))
    index = evidence_index(entries(res.get("context"), "facts"), entries(res.get("context"), "profile"))
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw_statements = parsed.get("statements", []) if parsed is not None else []
    for number, raw in enumerate(raw_statements[:MAX_STATEMENTS] if isinstance(raw_statements, list) else []):
        scenario = raw.get("scenario") if isinstance(raw, Mapping) else None
        found = _statement(raw, index, payload["ownerWords"] or "", need_facts=False)
        if isinstance(found, str):
            withheld.append({"code": found})
            continue
        proposal = _statement_proposal(found[0], found[1], payload["language"], (str(number),), model_info(res.get("model")))
        proposal["payload"]["scenario"] = scenario if scenario in SCENARIOS else "general_delay"
        proposals.append(proposal)
    contact, legal = _contact_fact(res.get("context"), "escalation_contact"), _contact_fact(res.get("context"), "legal_contact")
    monitoring = _contact_fact(res.get("context"), "monitoring")
    finding = finding_proposal(
        "CRISIS_PLAYBOOK_FINDING",
        "Crisis playbook",
        "What is in place for a bad review or a complaint, and what is still missing.",
        "PLAYBOOK",
        SKILL_ID,
        str(contact["id"] if contact else ""),
        escalationContactFactId=contact["id"] if contact else None,
        legalContactFactId=legal["id"] if legal else None,
        monitoringFactId=monitoring["id"] if monitoring else None,
        thresholds={
            "classFirst": True,
            "lowStarLimit": LOW_STAR_LIMIT,
            "lowStarCount": LOW_STAR_COUNT,
            "windowDays": LOW_STAR_DAYS,
            "basis": "LAUNCH_DEFAULT",
        },
        limitations=[*LIMITATIONS, *([] if legal else ["legal_contact_missing"])],
    )
    proposals.append(finding)
    unknown = [item("nei.spread_not_observable")]
    if parsed is None:
        unknown.append(item("limit.model_unavailable"))
    message = owner_message(
        observed=[item("playbook.ready")],
        unknown=unknown,
        ask=None if legal else item("ask.legal_contact"),
        next_step=item("statements.review") if len(proposals) > 1 else None,
        evidence_refs=list(index)[:20],
    )
    status = "COMPLETE" if parsed is not None and len(proposals) > 1 else "PARTIAL"
    return result_body(kind, status, proposals, [], message, withheld), _checks(proposals)


# ------------------------------------------------------------------------------------------------ ASSESS_REPUTATION_EVENT
def _escalated(payload: dict[str, Any], res: Results, event: dict[str, Any]) -> dict[str, Any]:
    """A legal, health, safety or other class from the one list: handed to the owner at once, with nothing drafted."""
    name, ids = event["class"]
    state = ReputationObservation(ids[0], SOURCE_PLACE, name, ids[0]).next_state
    contact, legal = _contact_fact(res.get("context"), "escalation_contact"), _contact_fact(res.get("context"), "legal_contact")
    alert = finding_proposal(
        "REPUTATION_EVENT",
        "Reputation event handed to you",
        "This is a matter for you to decide. Nothing has been drafted.",
        state,
        SKILL_ID,
        payload["asOf"],
        "CLASS",
        name,
        trigger="CLASS",
        classProvenance="INFERRED",
        classEvidence=ids,
        severity="HIGH",
        facts=_alert_facts(event, payload),
        options=[],
        handover={
            "to": "OWNER",
            "escalationContactFactId": contact["id"] if contact else None,
            "legalContactFactId": legal["id"] if legal else None,
        },
        lastReadAt=event["at"] or None,
        limitations=LIMITATIONS,
        **{"class": name},
    )
    message = owner_message(
        observed=[item("reputation.escalated", {"class": name.lower()})],
        unknown=_spread_unknown(event),
        ask=item("ask.contact_escalation_person"),
        next_step=item("handover.owner_decides"),
        evidence_refs=ids,
    )
    return result_body("REPUTATION_EVENT", "COMPLETE", [alert], LIMITATIONS, message)


def _gate_assess(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "REPUTATION_EVENT"
    denied = scope_denied(kind, res)
    if denied is not None:
        return denied
    event = _event(payload, res)
    if event["class"] is not None:
        return _escalated(payload, res, event)
    unmet = _gate_ready(kind, res)
    if unmet is not None:
        return unmet
    trigger = _trigger(event)
    if trigger is None:
        what = "needs_input" if not event["reviews"] and event["state"] != "OK" else "no_alert"
        message = owner_message(
            observed=[] if what == "needs_input" else [item("reputation.no_alert")],
            unknown=_spread_unknown(event),
            ask=item("ask.what_you_are_seeing") if what == "needs_input" else None,
            evidence_refs=[review["id"] for review in event["reviews"]],
        )
        return result_body(kind, "PARTIAL", [], [what, *LIMITATIONS], message)
    return _cost_gate(kind, res)


def _text_assess(payload: dict[str, Any], res: Results) -> str:
    event = _event(payload, res)
    quoted = [{"id": review["id"], "rating": review["rating"], "untrusted_quote": review["text"]} for review in event["reviews"]]
    report = {"id": OWNER_REPORT_ID, "owner_said": event["report"]} if event["report"] else None
    body = {"trigger": _trigger(event), "reviews": quoted, "ownerReport": report, "factKinds": sorted(event["facts"])}
    return f"operation=ASSESS_REPUTATION_EVENT\n{json.dumps(body)}"[:8000]


def _rating_change(event: Mapping[str, Any], res: Results) -> dict[str, Any] | None:
    ratings = [entry for entry in ledger_group(res.get("ledger"), "results") if entry.get("metric") == "google_rating"]
    current = event["facts"].get("rating")
    if not ratings or current is None or not isinstance(current.get("value"), (int, float)):
        return None
    previous = max(ratings, key=lambda entry: str(entry.get("observedAt", "")))
    if not isinstance(previous.get("value"), (int, float)):
        return None
    return {"from": previous["value"], "fromId": previous["id"], "to": current["value"], "toId": str(current["evidence"])}


def _build_assess(payload: dict[str, Any], res: Results) -> Built:
    kind = "REPUTATION_EVENT"
    event = _event(payload, res)
    trigger = _trigger(event) or "OWNER_REPORT"
    facts = _alert_facts(event, payload)
    ratings = [entry for entry in ledger_group(res.get("ledger"), "results") if entry.get("metric") == "google_rating"]
    index = evidence_index(facts, observed_entries(event["facts"], event["at"]), ledger_group(res.get("ledger"), "results"))
    parsed = model_json(res.get("model"))
    severity = parsed.get("severity") if parsed is not None else None
    raw_options = parsed.get("options") if parsed is not None else None
    options = [
        code for code in (raw_options if isinstance(raw_options, list) else []) if isinstance(code, str) and code in OPTION_CODES
    ][:4]
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    prediction = None
    if parsed is not None and len(ratings) >= BASELINE_READS:
        prediction = checked_prediction(
            parsed.get("prediction"), index, METRICS, UNITS, HORIZON_DAYS, SKILL_ID, _ASSESS, payload["asOf"]
        )
    if prediction is not None:
        proposals.append(prediction)
    first = str(facts[0]["id"]) if facts else OWNER_REPORT_ID
    state = ReputationObservation(first, SOURCE_PLACE, trigger, OWNER_REPORT_ID).next_state
    alert = finding_proposal(
        "REPUTATION_EVENT",
        "Reputation event",
        "A reading of what happened, the options and one holding statement for you to decide on.",
        state,
        SKILL_ID,
        payload["asOf"],
        trigger,
        trigger=trigger,
        classProvenance="INFERRED",
        classEvidence=[],
        severity=severity.upper() if severity in SEVERITIES else "NOT_ASSESSED",
        facts=facts,
        options=options,
        ratingChange=_rating_change(event, res),
        handover=None,
        lastReadAt=event["at"] or None,
        limitations=[*LIMITATIONS, *([] if parsed is not None else ["model_unavailable"])],
        **{"class": None},
    )
    proposals.append(alert)
    spoken = " ".join(filter(None, [payload["ownerWords"], event["report"]]))
    found: tuple[str, list[str]] | str | None = None
    if parsed is not None and "statement" in parsed:
        found = _statement(parsed.get("statement"), index, spoken, need_facts=True)
    if isinstance(found, str):
        withheld.append({"code": found})
    elif found is not None:
        proposals.append(
            _statement_proposal(found[0], found[1], payload["language"], (payload["asOf"],), model_info(res.get("model")))
        )
    lessons, lesson_withheld = lesson_proposals(parsed, res, SKILL_ID) if parsed is not None else ([], [])
    proposals.extend(lessons)
    unknown = _spread_unknown(event)
    if prediction is None:
        unknown.append(item("nei.not_enough_data"))
    message = owner_message(
        observed=[item("reputation.alert_raised", {"trigger": trigger.lower(), "state": state.lower()})],
        unknown=unknown,
        ask=item("ask.decide_response"),
        next_step=item("statement.review") if found is not None and not isinstance(found, str) else None,
        options=[item(f"option.{code}") for code in options],
        evidence_refs=[str(fact["id"]) for fact in facts],
    )
    status = "COMPLETE" if parsed is not None else "PARTIAL"
    output = result_body(kind, status, proposals, LIMITATIONS, message, [*withheld, *lesson_withheld])
    return output, _checks(proposals)


# ------------------------------------------------------------------------------------------------ TRACK_CRISIS_RECOVERY
def _baseline(res: Results) -> list[dict[str, Any]]:
    return [
        entry
        for entry in ledger_group(res.get("ledger"), "results")
        if entry.get("metric") == "google_rating"
        and entry.get("role") == "BASELINE"
        and isinstance(entry.get("value"), (int, float))
    ]


def _digest(payload: dict[str, Any], state: str, recovery: str, **fields: Any) -> dict[str, Any]:
    event_day, as_of = _day(payload.get("eventDate")), _day(payload.get("asOf"))
    days = (as_of - event_day).days if event_day is not None and as_of is not None else None
    return {
        "proposalKey": _key("digest", SKILL_ID, state, str(payload.get("asOf")), recovery),
        "kind": "DIGEST",
        "title": "Recovery note",
        "body": "How the rating stands against the usual range since the event.",
        "payload": {"type": "RECOVERY_DIGEST", "state": state, "recovery": recovery, "daysSinceEvent": days, **fields},
    }


def _gate_track(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "RECOVERY_NOTE"
    denied = scope_denied(kind, res) or _gate_ready(kind, res)
    if denied is not None:
        return denied
    event = _event(payload, res)
    current = event["facts"].get("rating")
    baseline = _baseline(res)
    if len(baseline) < BASELINE_READS or current is None or not isinstance(current.get("value"), (int, float)):
        reasons = ["ledger_thin"] if len(baseline) < BASELINE_READS else ["no_current_read"]
        digest = _digest(payload, "NOT_ENOUGH_DATA", "NOT_ENOUGH_DATA", rows=[], note=None, limitations=[*reasons, *LIMITATIONS])
        unknown = [item("nei.not_enough_data"), *_spread_unknown(event)]
        message = owner_message(unknown=unknown)
        return result_body(kind, "PARTIAL", [digest], [*reasons, *LIMITATIONS], message)
    return _cost_gate(kind, res)


def _text_track(payload: dict[str, Any], res: Results) -> str:
    event = _event(payload, res)
    body = {"rating": event["facts"]["rating"]["value"], "baseline": [entry["value"] for entry in _baseline(res)]}
    return f"operation=TRACK_CRISIS_RECOVERY\n{json.dumps(body)}"


def _build_track(payload: dict[str, Any], res: Results) -> Built:
    kind = "RECOVERY_NOTE"
    event = _event(payload, res)
    baseline = _baseline(res)
    values = [float(entry["value"]) for entry in baseline]
    current = event["facts"]["rating"]
    low, high = min(values), max(values)
    recovery = "WITHIN_BASELINE" if float(current["value"]) >= low else "BELOW_BASELINE"
    parsed = model_json(res.get("model"))
    note = clean_text(parsed.get("note"), 300) if parsed is not None else None
    if note is not None and has_banned_claim(note):
        note = None
    count = event["facts"].get("review_count")
    rows = [
        {
            "metric": "google_rating",
            "baselineLow": low,
            "baselineHigh": high,
            "baselineIds": [str(entry["id"]) for entry in baseline],
            "current": current["value"],
            "currentId": str(current["evidence"]),
            "reviewCount": count["value"] if count is not None else None,
            "observedAt": event["at"],
        }
    ]
    limitations = [*LIMITATIONS, *([] if note else ["model_unavailable"])]
    proposals = [_digest(payload, "RECOVERY", recovery, rows=rows, note=note, limitations=limitations)]
    lessons, withheld = lesson_proposals(parsed, res, SKILL_ID) if parsed is not None else ([], [])
    proposals.extend(lessons)
    message = owner_message(
        observed=[item("recovery.read", {"recovery": recovery.lower()})],
        unknown=_spread_unknown(event),
        next_step=item("recovery.review"),
        evidence_refs=[row["currentId"] for row in rows],
    )
    status = "COMPLETE" if note else "PARTIAL"
    return result_body(kind, status, proposals, limitations, message, withheld), []


def _flow(
    operation: str,
    validate: Callable[[dict[str, Any]], dict[str, Any]],
    reads: Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], dict[str, str]]],
    gate: Callable[[dict[str, Any], Results], dict[str, Any] | None],
    model_text: Callable[[dict[str, Any], Results], str],
    build: Callable[[dict[str, Any], Results], Built],
) -> tuple[Direct, Steps]:
    return make_flow(Flow(SKILL_ID, operation, DECLARED[operation], validate, reads, gate, model_text, build))


_BUILD_FLOW = _flow(_BUILD, _validate_build, _reads_build, _gate_build, _text_build, _build_build)
_ASSESS_FLOW = _flow(_ASSESS, _validate_assess, _reads_assess, _gate_assess, _text_assess, _build_assess)
_TRACK_FLOW = _flow(_TRACK, _validate_track, _reads_track, _gate_track, _text_track, _build_track)

MULTI = ((_BUILD, _BUILD_FLOW), (_ASSESS, _ASSESS_FLOW), (_TRACK, _TRACK_FLOW))
OPERATIONS: dict[tuple[str, str], Direct] = {(SKILL_ID, name): flow[0] for name, flow in MULTI}
STEPPED_OPERATIONS: dict[tuple[str, str], Steps] = {(SKILL_ID, name): flow[1] for name, flow in MULTI}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, _BUILD): {"CONTENT": "HOLDING_STATEMENT", "FINDING": "CRISIS_PLAYBOOK_FINDING"},
    (SKILL_ID, _ASSESS): {
        "FINDING": "REPUTATION_EVENT",
        "CONTENT": "HOLDING_STATEMENT",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "LEDGER_LESSON",
    },
    (SKILL_ID, _TRACK): {"DIGEST": "RECOVERY_DIGEST", "LESSON": "LEDGER_LESSON"},
}
