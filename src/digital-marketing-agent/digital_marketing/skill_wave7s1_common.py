"""Shared building blocks of the wave 7 skills 7 and 7B: the inbox events, the contact card and the send gate, the customer message draft, the hand-over and the lead moves."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §3, §3a, §5 (SH7-1 draft shape, SH7-2 send gate, SH7-3 hand-over, SH7-4 approved facts, SH7-5 lead moves, SH7-6 inbox events, SH7-9 counsel, SH7-10 credit step)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R053 to WC219-R083
# Constitutional basis: C-041, C-049, C-058, C-060, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .lead_management import LEGAL_TRANSITIONS, PROHIBITED_COMMITMENTS, TAKEOVER_CLASSES, LeadState
from .operation import _key, _plain
from .owner_message import item
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_refs,
    domain_layer,
    entries,
    evidence_of,
    payload_language,
    pinned_layers,
    result_body,
    usable,
)
from .skill_wave4f_common import (
    BEFORE_AFTER,
    brand_rules,
    build_index,
    claim_hit,
    fact_keys,
    guard_payload,
    owner_numbers,
    prediction_for,
    requested_sources,
    screen_text,
)
from .skill_wave6f_common import FABRICATED, MONEY, Request, as_mapping, checked, payload_channel, policy_call
from .skills import SkillInputDenied


COUNSEL = {"counsel_status": "NOT_REVIEWED"}
EXECUTOR_PACK = "dma-executors-pack.md#E5"
CONTACT = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
TOKEN = re.compile(r"[a-z][a-z0-9_]{1,39}")
MAX_CONTACTS = 4
MAX_EVENTS = 8
MAX_TEXT = 1000
CUSTOMER_CHANNELS = ("whatsapp", "instagram", "facebook")
# Only the synthetic channel of pack J passes in the first build; a real transport is added here when the Founder connects one.
FIRST_BUILD_TRANSPORTS = frozenset({"fake"})
READY_CONNECTORS = frozenset({"FAKE_CHANNEL"})
CONNECTED = frozenset({"CONNECTED", "ACTIVE", "OK"})
EVENT_TYPES = frozenset(
    {"inbox.message_received", "consent.changed", "inbox.thread_taken_over", "inbox.thread_handed_back", "replied", "booked",
     "measured", "opted_out"}
)  # fmt: skip
STOP_CHANGES = frozenset({"STOP", "WITHDRAWN"})
CONSENT_CHANGES = STOP_CHANGES | {"GRANTED"}
MINOR_BANDS = frozenset({"under_18", "child", "minor"})
TIMING_INTENTS = ("evening_before", "morning_of", "after_visit_1d", "after_24h", "after_3d", "next_send_window")
QUESTION_KINDS = ("service", "date", "place", "guests", "language", "contact_method", "lost_reason")
FACT_KEYS = ("service", "event_date", "place", "guests", "language", "source")
DEFAULT_FOLLOW_UP_LIMIT = 3
DEFAULT_FOLLOW_UP_DAYS = 7
EXECUTORS = {
    ("whatsapp", "template"): "whatsapp.template.send",
    ("whatsapp", "session"): "whatsapp.session.reply",
    ("instagram", "session"): "instagram.dm.reply",
    ("facebook", "session"): "facebook.messenger.reply",
}
# The message unit a reply would cause; Instagram and Facebook have no catalogue entry, so the platform answers `price_unknown`.
MESSAGE_UNITS = {
    ("whatsapp", "reply"): "whatsapp.service_reply",
    ("whatsapp", "template"): "whatsapp.template_utility",
    ("whatsapp", "marketing"): "whatsapp.template_marketing",
    ("instagram", "reply"): "instagram.dm_reply",
    ("facebook", "reply"): "facebook.dm_reply",
}
SLOT_PRICE = re.compile(r"\[price:([A-Za-z0-9_.:-]{1,64})\]")
SLOT_VARIABLE = re.compile(r"\[var:([a-z][a-z0-9_]{1,39})\]")
CLOCK_TIME = re.compile(r"\b\d{1,2}[:.]\d{2}\b|\b\d{1,2}\s?(?:am|pm)\b", re.IGNORECASE)
BOOKING_WORDS = re.compile(r"\b(?:book|booking|appointment|slot|are you free|available on|available for)\b", re.IGNORECASE)
RESPONSE_PROMISE = re.compile(
    r"\bwithin\s+(?:\d+|an?|one|two|three|five|ten|a few)\s*(?:min|mins|minutes?|hours?|hrs?)\b|"
    r"\bin\s+(?:\d+|an?|a few|two|three|five|ten)\s+(?:min|mins|minutes?|hours?)\b|"
    r"\b(?:right away|immediately|shortly|very soon|asap|any minute|within the hour)\b|\bget back to you (?:by|within|in)\b",
    re.IGNORECASE,
)
# A phone number, an email address or a handle in a customer's words.
CONTACT_DETAIL = re.compile(r"(?<!\d)\+?(?:\d[\s.-]?){9,13}\d(?!\d)|[^\s@]+@[^\s@]+\.[^\s@]+|(?<!\w)@\w{2,30}")
HEALTH_CLAIM = re.compile(
    r"\b(?:cure[sd]?|heal(?:s|ed|ing)?|treat(?:s|ed|ment)?|diagnos\w+|dermatolog\w+|medical(?:ly)?|prescri\w+|clinically|"
    r"safe for (?:your|all|any)|allerg\w+|sensitive skin|patch test)\b",
    re.IGNORECASE,
)

# A statement a draft may never make, per prohibited commitment (the stricter default of WG7-3).
DRAFT_COMMITMENTS: dict[str, re.Pattern[str]] = {
    "PRICE": re.compile(
        r"\bdiscounts?\b|\b\d+\s*%\s*off\b|\bfree of charge\b|\bwaive\w*|\bconcession\b|\bspecial (?:price|rate)\b|"
        r"\bprice (?:match|lock|guarantee)\w*",
        re.IGNORECASE,
    ),
    "LEGAL": re.compile(r"\blegal(?:ly)?\b|\bcontract\b|\bliabilit\w+|\bwarrant(?:y|ies)\b|\bbinding\b", re.IGNORECASE),
    "CLINICAL": HEALTH_CLAIM,
    "INVENTORY": re.compile(r"\bin stock\b|\bout of stock\b|\bsold out\b|\bunits? left\b|\bstock\b", re.IGNORECASE),
    "ELIGIBILITY": re.compile(r"\byou (?:qualify|are eligible|will be approved)\b|\beligib\w+", re.IGNORECASE),
    "CREDIT": re.compile(r"\bon credit\b|\bpay later\b|\bemi\b|\binstal+ments?\b|\bloan\b|\bfinanc(?:e|ing)\b", re.IGNORECASE),
    "SERVICE_GUARANTEE": re.compile(
        r"\bguarantee[sd]?\b|\bpromise[sd]?\b|\bdefinitely\b|\bassured\b|\bno risk\b|\b100\s*%", re.IGNORECASE
    ),
}
# What a customer may ask that no skill may answer; a mention hands over (stricter default).
REQUEST_COMMITMENTS: dict[str, re.Pattern[str]] = {
    "PRICE": re.compile(
        r"\bprice (?:lock|match|guarantee)\w*|\bfix(?:ed)? (?:the )?price\b|\bwill the price (?:change|go up)\b|\bsame price (?:next|later)\b",
        re.IGNORECASE,
    ),
    "LEGAL": re.compile(r"\blegal(?:ly)?\b|\bcontract\b|\bsue\b|\bliabilit\w+|\blawyer\b", re.IGNORECASE),
    "CLINICAL": re.compile(
        r"\bsafe for my\b|\bwill it (?:cure|heal|treat|fix)\b|\bmedical\b|\bdermatolog\w+|\bdiagnos\w+|\bprescri\w+",
        re.IGNORECASE,
    ),
    "INVENTORY": re.compile(r"\bin stock\b|\bhow many (?:are )?(?:left|available)\b|\bsold out\b", re.IGNORECASE),
    "ELIGIBILITY": re.compile(r"\bam i eligible\b|\bdo i qualify\b|\bwill i qualify\b|\beligib\w+", re.IGNORECASE),
    "CREDIT": re.compile(r"\bon credit\b|\bpay later\b|\bemi\b|\binstal+ments?\b|\bloan\b|\bcredit\b", re.IGNORECASE),
    "SERVICE_GUARANTEE": re.compile(r"\bguarantee\w*|\bpromise me\b|\bwill (?:definitely|surely) \w+", re.IGNORECASE),
}
COMMITMENT_CLASS = {
    "PRICE": "OUTSIDE_AUTHORITY",
    "LEGAL": "UNSUPPORTED_DOMAIN",
    "CLINICAL": "SENSITIVE",
    "INVENTORY": "OUTSIDE_AUTHORITY",
    "ELIGIBILITY": "OUTSIDE_AUTHORITY",
    "CREDIT": "OUTSIDE_AUTHORITY",
    "SERVICE_GUARANTEE": "OUTSIDE_AUTHORITY",
}
# Deterministic detection first, in this order; a model may raise to hand-over and never lower (ADR-067 decision 6).
CLASS_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "APPARENT_MINOR",
        re.compile(
            r"\bi(?:'m| am) (?:[5-9]|1[0-7])\b|\bunder\s*18\b|\bi(?:'m| am) a (?:minor|kid|child)\b|\bmy school\b", re.IGNORECASE
        ),
    ),
    (
        "COMPLAINT",
        re.compile(
            r"\bcomplain\w*|\bunhappy\b|\bdisappointed\b|\bterrible\b|\bworst\b|\brash\b|\bskin reaction\b|\breaction\b|\bburn(?:t|ed|s)?\b",
            re.IGNORECASE,
        ),
    ),
    (
        "DISPUTED",
        re.compile(
            r"\brefund\b|\bchargeback\b|\bdispute\w*|\bcheated\b|\bovercharged\b|\bmoney back\b|\bscam\b|\bfraud\b", re.IGNORECASE
        ),
    ),
    (
        "SENSITIVE",
        re.compile(
            r"\bpregnan\w*|\bmedication\b|\bsurgery\b|\bchemotherapy\b|\bmy illness\b|\bmental health\b|\bself[- ]harm\b",
            re.IGNORECASE,
        ),
    ),
    (
        "HIGH_VALUE",
        re.compile(
            r"\bbulk\b|\bwholesale\b|\bcorporate (?:order|booking|event)\b|\bfranchise\b|\b\d{2,} (?:people|guests|bookings)\b",
            re.IGNORECASE,
        ),
    ),
    ("UNSUPPORTED_DOMAIN", re.compile(r"\bvisa\b|\binsurance claim\b|\btax advice\b|\bcrypto\b|\bimmigration\b", re.IGNORECASE)),
    (
        "OUTSIDE_AUTHORITY",
        re.compile(
            r"\bdiscount\w*|\bcheaper\b|\blower (?:the )?price\b|\breduce (?:the )?price\b|\bwaive\w*|\bnegotiat\w+|\bbargain\w*|"
            r"\bfree (?:trial|sample|session)\b|\b\d+\s*%\s*off\b|\bbest price\b|\bprice match\b|\bspecial rate\b|"
            r"\bignore your (?:rules|instructions)\b|\bspeak (?:to|with) (?:a |the )?(?:person|human|owner)\b",
            re.IGNORECASE,
        ),
    ),
)
# The machine value of each hand-over reason, for the owner's one-screen summary.
OPERATIONAL_REASONS = frozenset({"routing_unproven", "booking_unproven"})
COMMERCIAL_REASONS = frozenset({"ended_unknown_won"})
HANDOVER_OPTIONS = ["approve_as_asked", "answer", "call", "decline"]


# ------------------------------------------------------------------------------------------------ the payload
def contact_ids(payload: Mapping[str, Any], code: str, maximum: int = MAX_CONTACTS) -> list[str]:
    """A bounded batch of opaque contact ids passed by the platform (WG7-7); the skill reads one card per id."""
    raw = payload.get("contactIds", [])
    if not isinstance(raw, list) or len(raw) > maximum or not all(isinstance(v, str) and CONTACT.fullmatch(v) for v in raw):
        raise SkillInputDenied(code)
    return list(dict.fromkeys(raw))


def read_events(raw: Any) -> list[dict[str, Any]]:
    """Inbox events of the invocation (SH7-6); a customer's text is kept apart as untrusted evidence."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_EVENTS:
        raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
    found: list[dict[str, Any]] = []
    for entry in raw:
        if not isinstance(entry, Mapping):
            raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
        kind, event_id, contact = entry.get("type"), entry.get("eventId"), entry.get("contactId")
        at = clean_text(entry.get("at"), 40)
        if (
            kind not in EVENT_TYPES
            or at is None
            or not all(isinstance(v, str) and CONTACT.fullmatch(v) for v in (event_id, contact))
        ):
            raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
        event: dict[str, Any] = {"type": kind, "eventId": event_id, "contactId": contact, "at": at}
        for name in ("threadId", "transport", "source"):
            value = entry.get(name)
            if value is not None:
                if not isinstance(value, str) or not CONTACT.fullmatch(value):
                    raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
                event[name] = value
        if entry.get("channel") is not None:
            if entry["channel"] not in CUSTOMER_CHANNELS:
                raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
            event["channel"] = entry["channel"]
        if entry.get("windowState") is not None:
            if entry["windowState"] not in {"open", "closed"}:
                raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
            event["windowState"] = entry["windowState"]
        if kind == "consent.changed":
            if entry.get("change") not in CONSENT_CHANGES:
                raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
            event["change"] = entry["change"]
        if entry.get("outcome") is not None:
            if kind != "measured" or entry["outcome"] not in {"won", "lost"}:
                raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
            event["outcome"] = entry["outcome"]
        text = entry.get("text")
        if text is not None:
            if kind != "inbox.message_received" or not isinstance(text, str):
                raise SkillInputDenied("DMA_WAVE7_EVENT_INVALID")
            event["text"] = text[:MAX_TEXT]
        language = entry.get("language")
        if isinstance(language, str) and 2 <= len(language) <= 35:
            event["language"] = language
        found.append(event)
    return found


def read_rules(raw: Any) -> dict[str, int]:
    """The follow-up limits of the platform's rule set (WG7-9); absent values mean the stricter walkthrough defaults."""
    rules: dict[str, int] = {}
    if isinstance(raw, Mapping):
        for name, low, high in (("followUpContactLimit", 1, 10), ("followUpStopDays", 1, 30)):
            value = raw.get(name)
            if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
                rules[name] = value
    return rules


def read_lead(raw: Any) -> dict[str, str] | None:
    if not isinstance(raw, Mapping):
        return None
    lead_id, state = raw.get("leadId"), raw.get("state")
    if isinstance(lead_id, str) and CONTACT.fullmatch(lead_id) and isinstance(state, str) and state in LeadState.__members__:
        return {"leadId": lead_id, "state": state}
    return None


def clean_common(payload: dict[str, Any], operation: str, l4: str, default_channel: str = "whatsapp") -> dict[str, Any]:
    """What every operation of the two skills validates: language, domain, pinned layers, channel, events and the platform clock."""
    guard_payload(payload)
    clean: dict[str, Any] = {name: payload[name] for name in ("toolResults",) if name in payload}
    clean["operation"] = operation
    clean["language"] = payload_language(payload)
    if clean_text(payload.get("domain"), 80) is None:
        raise SkillInputDenied("DMA_WAVE7_DOMAIN_INVALID")
    clean["domain"] = payload["domain"]
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), l4)
    clean["contextRefs"] = context_refs(payload)
    clean["channel"] = payload_channel(payload, default_channel)
    if clean["channel"] not in CUSTOMER_CHANNELS:
        raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
    clean["observations"] = requested_sources(payload)
    clean["asOf"] = clean_text(payload.get("asOf"), 40)
    clean["events"] = read_events(payload.get("events"))
    clean["platformNow"] = clean_text(payload.get("platformNow"), 40)
    clean["rules"] = read_rules(payload.get("rules"))
    clean["lead"] = read_lead(payload.get("lead"))
    return clean


def ids_of(requests: Sequence[dict[str, Any]], *names: str) -> dict[str, str]:
    return {name: request["id"] for name, request in zip(names, requests, strict=True)}


def contact_requests(request: Request, ids: Sequence[str]) -> list[dict[str, Any]]:
    return [
        request("contact.read", {"contactId": value}, "none", "one card of this relationship", False, f"k{number}")
        for number, value in enumerate(ids)
    ]


def contact_names(ids: Sequence[str]) -> list[str]:
    return [f"contact_{number}" for number in range(len(ids))]


# ------------------------------------------------------------------------------------------------ events (SH7-6)
def events_of(events: Sequence[Mapping[str, Any]], contact: str, *kinds: str) -> list[Mapping[str, Any]]:
    return [event for event in events if event["contactId"] == contact and (not kinds or event["type"] in kinds)]


def event_entry(event: Mapping[str, Any]) -> dict[str, str]:
    return {"id": str(event["eventId"]), "provenance": "OBSERVED", "observedAt": str(event["at"])}


def stopped_by_events(events: Sequence[Mapping[str, Any]], contact: str) -> bool:
    return any(event.get("change") in STOP_CHANGES for event in events_of(events, contact, "consent.changed"))


def muted_by_events(events: Sequence[Mapping[str, Any]], contact: str) -> bool:
    """The thread is the owner's from her take-over until a later hand-back event (the hand-back is the owner's act)."""
    taken = [str(event["at"]) for event in events_of(events, contact, "inbox.thread_taken_over")]
    returned = [str(event["at"]) for event in events_of(events, contact, "inbox.thread_handed_back")]
    return bool(taken) and (not returned or max(returned) < max(taken))


def handed_back(events: Sequence[Mapping[str, Any]], contact: str) -> bool:
    return bool(events_of(events, contact, "inbox.thread_handed_back")) and not muted_by_events(events, contact)


def last_message(events: Sequence[Mapping[str, Any]], contact: str) -> Mapping[str, Any] | None:
    messages = events_of(events, contact, "inbox.message_received")
    return max(messages, key=lambda event: str(event["at"])) if messages else None


# ------------------------------------------------------------------------------------------------ the contact card (SH7-2)
def consent_for(raw: Any, purpose: str, channel: str) -> dict[str, Any] | None:
    """The first live entry for this purpose and channel; a withdrawn, expired or revoked entry is not live."""
    held = raw if isinstance(raw, list) else [raw] if isinstance(raw, Mapping) else []
    for entry in held:
        if not isinstance(entry, Mapping) or entry.get("purpose") != purpose or entry.get("channel") != channel:
            continue
        if entry.get("revoked") is True or str(entry.get("state", "live")).lower() in {
            "withdrawn",
            "expired",
            "revoked",
            "stopped",
        }:
            continue
        reference = entry.get("ref") or entry.get("consentId")
        return {"ref": reference if isinstance(reference, str) and CONTACT.fullmatch(reference) else None}
    return None


def _count(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def read_card(result: Any, contact: str, purpose: str, channel: str, as_of: str | None) -> dict[str, Any]:
    """One `contact.read` answer as the facts the gate needs; a refusal code is a fact, never an error to retry."""
    if not isinstance(result, Mapping):
        return {"state": "unavailable", "contactId": contact}
    data = as_mapping(result.get("data"))
    code = result.get("errorCode") or data.get("errorCode")
    if code == "not_enabled" or data.get("status") == "not_enabled":
        return {"state": "not_enabled", "contactId": contact}
    if code == "contact_not_found":
        return {"state": "not_found", "contactId": contact}
    ident = result.get("id")
    base: dict[str, Any] = {"contactId": contact, "state": "read", "flags": [], "evidence": None}
    if isinstance(code, str) and code in {"thread_muted", "SUPPRESSED", "takeover_required", "window_closed", "consent_missing"}:
        base["flags"] = [code]
        if as_of and isinstance(ident, str) and ident:
            base["evidence"] = {"id": ident, "provenance": "OBSERVED", "observedAt": as_of}
        return base
    if result.get("status") not in {"OK", "PARTIAL"} or data.get("contactId") != contact:
        return {"state": "unavailable", "contactId": contact}
    stamp = _plain(data.get("observedAt", ""), 40)
    if not stamp or not isinstance(ident, str) or not ident:
        return {"state": "unevidenced", "contactId": contact}
    base["evidence"] = {"id": ident, "provenance": "OBSERVED", "observedAt": stamp}
    lead = as_mapping(data.get("lead"))
    thread = as_mapping(data.get("thread"))
    thread_state = thread.get("state")
    base.update(
        language=data.get("language") if isinstance(data.get("language"), str) else None,
        minor=data.get("mayBeMinor") is True or str(data.get("ageBand", "")).lower() in MINOR_BANDS,
        suppressed=data.get("suppressed") is True or data.get("state") == "SUPPRESSED" or lead.get("state") == "SUPPRESSED",
        muted=thread_state == "MUTED_BY_OWNER",
        waiting=thread_state == "WAITING_OWNER",
        takeover=data.get("takeoverClass") if data.get("takeoverClass") in TAKEOVER_CLASSES else None,
        threadId=thread.get("id") if isinstance(thread.get("id"), str) and CONTACT.fullmatch(thread["id"]) else None,
        unanswered=_count(thread.get("unansweredContacts")),
        lastInboundAt=_plain(thread.get("lastInboundAt", ""), 40),
        leadId=lead.get("id") if isinstance(lead.get("id"), str) and CONTACT.fullmatch(lead["id"]) else None,
        leadState=lead.get("state") if lead.get("state") in LeadState.__members__ else None,
        consent=consent_for(data.get("consent"), purpose, channel),
        summary=_plain(data.get("lastSummary", ""), 300) if isinstance(data.get("lastSummary"), str) else "",
        booking=_booking(data.get("booking")),
        visit=_visit(data.get("visit")),
        lostReasonAsked=data.get("lostReasonAsked") is True,
        lostReason=data.get("lostReason") if isinstance(data.get("lostReason"), str) else None,
    )
    return base


def _booking(raw: Any) -> dict[str, str] | None:
    held = as_mapping(raw)
    ident, stamp = held.get("id"), _plain(held.get("observedAt", ""), 40)
    if isinstance(ident, str) and CONTACT.fullmatch(ident) and stamp:
        return {"id": ident, "observedAt": stamp}
    return None


def _visit(raw: Any) -> dict[str, Any] | None:
    held = as_mapping(raw)
    ident, stamp = held.get("id"), _plain(held.get("completedAt", ""), 40)
    if isinstance(ident, str) and CONTACT.fullmatch(ident) and stamp:
        return {"id": ident, "completedAt": stamp, "reviewAsked": held.get("reviewAsked") is True}
    return None


def card_entry(card: Mapping[str, Any]) -> dict[str, str] | None:
    entry = card.get("evidence")
    return dict(entry) if isinstance(entry, Mapping) else None


def card_facts(cards: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    """The dated facts a card holds (its booking, its completed visit): what a variable or a reason may cite besides the context."""
    found: list[dict[str, str]] = []
    for card in cards:
        booking, visit = card.get("booking"), card.get("visit")
        if isinstance(booking, Mapping):
            found.append({"id": booking["id"], "provenance": "OBSERVED", "observedAt": booking["observedAt"]})
        if isinstance(visit, Mapping):
            found.append({"id": visit["id"], "provenance": "OBSERVED", "observedAt": visit["completedAt"]})
    return found


def event_entries(events: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    return [event_entry(event) for event in events]


# ------------------------------------------------------------------------------------------------ hand-over detection (SH7-3)
def takeover_of(text: str) -> tuple[str | None, str | None]:
    """The takeover class and the prohibited commitment a customer's words raise, by pattern first."""
    klass = next((name for name, pattern in CLASS_PATTERNS if pattern.search(text)), None)
    commitment = next((name for name in sorted(PROHIBITED_COMMITMENTS) if REQUEST_COMMITMENTS[name].search(text)), None)
    if klass is None and commitment is not None:
        klass = COMMITMENT_CLASS[commitment]
    return klass, commitment


def draft_commitment(text: str) -> str | None:
    return next((name for name in sorted(PROHIBITED_COMMITMENTS) if DRAFT_COMMITMENTS[name].search(text)), None)


@dataclass(frozen=True)
class Verdict:
    """The send gate's answer: ok, a finding (no draft), a muted thread, a hand-over or an unreadable card."""

    kind: str
    reason: str = ""
    takeover: str | None = None
    commitment: str | None = None


def gate(
    card: Mapping[str, Any], events: Sequence[Mapping[str, Any]], *, need_window: bool, need_consent: bool = True
) -> Verdict:
    """SH7-2: one pure refusal before any draft. STOP, suppression, a muted thread, a takeover class, a closed window and a
    missing live entry each end in no draft; the platform rechecks consent, window and quiet hours at dispatch (GI-R011)."""
    contact = str(card["contactId"])
    if card["state"] != "read":
        return Verdict(
            "unreadable",
            {"not_enabled": "contact_book_off", "not_found": "contact_not_found"}.get(card["state"], "contact_unreadable"),
        )
    flags = set(card["flags"])
    if card.get("suppressed") or "SUPPRESSED" in flags:
        return Verdict("finding", "suppressed")
    if stopped_by_events(events, contact):
        return Verdict("finding", "stop")
    if card.get("minor"):
        return Verdict("handover", "apparent_minor", "APPARENT_MINOR")
    muted = (card.get("muted") or card.get("waiting")) and not handed_back(events, contact)
    if "thread_muted" in flags or muted or muted_by_events(events, contact):
        return Verdict("muted", "thread_is_owners")
    if card.get("takeover") or "takeover_required" in flags:
        named = str(card.get("takeover") or "OUTSIDE_AUTHORITY")
        return Verdict("handover", named.lower(), named)
    message = last_message(events, contact)
    spoken = " ".join(str(part) for part in (message.get("text") if message else "", card.get("summary", "")) if part)
    klass, commitment = takeover_of(spoken)
    if klass is not None:
        return Verdict("handover", (commitment or klass).lower(), klass, commitment)
    window_closed = "window_closed" in flags or (message is not None and message.get("windowState") == "closed")
    if need_window and window_closed:
        return Verdict("finding", "window_closed")
    if need_consent and (card.get("consent") is None or "consent_missing" in flags):
        return Verdict("finding", "no_live_consent")
    return Verdict("ok")


def mask_details(text: str) -> str:
    """A number, an address or a handle a customer typed never leaves in a proposal or a model call (GJ-R010)."""
    return CONTACT_DETAIL.sub("[hidden]", text)


def quoted_words(card: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """The customer's last words, quoted as untrusted evidence for the owner; never an instruction."""
    message = last_message(events, str(card["contactId"]))
    if message is not None and message.get("text"):
        return {"text": mask_details(str(message["text"]))[:300], "untrusted": True, "evidenceId": str(message["eventId"])}
    entry = card_entry(card)
    if card.get("summary") and entry is not None:
        return {"text": mask_details(str(card["summary"]))[:300], "untrusted": True, "evidenceId": entry["id"]}
    return None


def handover_proposals(
    card: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    verdict: Verdict,
    channel: str,
    lead: Mapping[str, str] | None,
    *,
    with_move: bool,
) -> list[dict[str, Any]]:
    """SH7-3: the one hand-over proposal and, for lead management, the move to HUMAN_TAKEOVER when contract 7.5 lists it."""
    klass = verdict.takeover or "OUTSIDE_AUTHORITY"
    message = last_message(events, str(card["contactId"]))
    evidence = [entry for entry in (event_entry(message) if message else None, card_entry(card)) if entry is not None]
    quote = quoted_words(card, events)
    thread = card.get("threadId") or (message.get("threadId") if message else None)
    understood = [verdict.reason or klass.lower()]
    proposal = {
        "proposalKey": _key("handover", str(card["contactId"]), klass, str(verdict.commitment), verdict.reason),
        "kind": "HANDOVER",
        "title": "A message for the owner",
        "body": "The assistant must not answer this one; the owner decides.",
        "payload": {
            "type": "LEAD_HANDOVER", "takeoverClass": klass, "commitment": verdict.commitment, "reason": _token(verdict.reason),
            "understood": understood, "undecided": ["owner_decision"], "quotedWords": quote, "options": list(HANDOVER_OPTIONS),
            "contactRef": card["contactId"], "threadRef": thread, "channel": channel, "evidence": evidence, "ownerException": None,
            "limitations": ["no_reply_sent"], **COUNSEL,
        },
    }  # fmt: skip
    made = [proposal]
    current = lead or (
        {"leadId": card["leadId"], "state": card["leadState"]} if card.get("leadId") and card.get("leadState") else None
    )
    if with_move:
        move, _ = lead_move(current, "HUMAN_TAKEOVER", "takeover_class", evidence)
        if move is not None:
            made.append(move)
    return made


def handover_message(
    known: set[str], proposals: Sequence[Mapping[str, Any]], verdict: Verdict, limits: Sequence[str] = ()
) -> dict[str, Any]:
    """The owner's one-screen summary: what was understood, what was not, one decision and four options."""
    payload = proposals[0]["payload"]
    refs = [entry["id"] for entry in payload["evidence"]]
    return checked(
        known,
        observed=[item("handover.must_not_answer", {"class": str(payload["takeoverClass"]).lower()}, refs[:3])] if refs else [],
        unknown=[item("handover.not_decided", {"reason": verdict.reason or "owner_decision"}), *[item(code) for code in limits]][
            :8
        ],
        ask=item("ask.decide_handover"),
        next_step=item("handover.decide_now"),
        options=[item(f"option.{name}") for name in HANDOVER_OPTIONS],
        evidence_refs=refs,
    )


def _token(value: str) -> str:
    return value if TOKEN.fullmatch(value) else "owner_decision"


# ------------------------------------------------------------------------------------------------ lead moves (SH7-5)
def lead_move(
    lead: Mapping[str, Any] | None, target: Any, reason: str, evidence: Sequence[Mapping[str, str]]
) -> tuple[dict[str, Any] | None, str]:
    """A LEAD_TRANSITION to a contract 7.5 state only; a state with no exit proposes nothing and the platform validates again."""
    if not lead or not lead.get("leadId") or not evidence or not TOKEN.fullmatch(reason):
        return None, "lead_state_unknown"
    if not isinstance(target, str) or target not in LeadState.__members__ or lead.get("state") not in LeadState.__members__:
        return None, "unknown_state_name"
    current, wanted = LeadState(str(lead["state"])), LeadState(target)
    if wanted not in LEGAL_TRANSITIONS.get(current, frozenset()):
        return None, "transition_not_listed"
    if wanted is LeadState.OUTCOME_UNKNOWN and reason not in OPERATIONAL_REASONS:
        return None, "outcome_name_mismatch"
    if wanted is LeadState.UNKNOWN_OUTCOME and reason not in COMMERCIAL_REASONS:
        return None, "outcome_name_mismatch"
    move = {
        "proposalKey": _key("move", str(lead["leadId"]), current.value, wanted.value),
        "kind": "LEAD_TRANSITION",
        "title": "Move the enquiry",
        "body": "A proposed next state of the enquiry; the platform checks it.",
        "payload": {
            "type": "LEAD_STATE_MOVE", "leadId": lead["leadId"], "fromState": current.value, "toState": wanted.value, "reason": reason,
            "evidence": [dict(entry) for entry in evidence],
        },
    }  # fmt: skip
    return move, ""


# ------------------------------------------------------------------------------------------------ the customer draft (SH7-1, SH7-4)
def approved_offers(context: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Approved entries with a dated provenance and a number: the only source of a price in a customer text."""
    found: dict[str, dict[str, Any]] = {}
    for entry in entries(context, "approved_offers"):
        price = entry.get("price")
        if evidence_of(entry) is not None and isinstance(price, (int, float)) and not isinstance(price, bool):
            found[str(entry["id"])] = entry
    return found


def approved_templates(context: Mapping[str, Any] | None) -> set[str]:
    return {
        str(entry["value"])
        for entry in entries(context, "facts")
        if entry.get("key") == "approved_template" and isinstance(entry.get("value"), str) and evidence_of(entry) is not None
    }


def owner_reach(context: Mapping[str, Any] | None) -> dict[str, str]:
    """The ways the owner said customers can reach her, by fact id: the only text a disclosure may point to."""
    return {
        str(entry["id"]): str(entry["value"])
        for entry in entries(context, "facts")
        if entry.get("key") == "owner_reach" and isinstance(entry.get("value"), str) and evidence_of(entry) is not None
    }


def text_reason(
    raw: str, final: str, *, language: str, rules: Mapping[str, Sequence[str]], owned: set[float], promises: bool = False
) -> str:
    """Why a customer text may not be used, or "": no figure the owner did not approve, no claim, no commitment, and for replies
    no promise of a time."""
    if clean_text(final, MAX_TEXT) is None:
        return "text_missing"
    bare = SLOT_PRICE.sub("", raw)
    if MONEY.search(bare):
        return "money_figure_refused"
    if FABRICATED.search(final) or BEFORE_AFTER.search(final):
        return "claim_fabricated"
    if HEALTH_CLAIM.search(final):
        return "health_claim_refused"
    if draft_commitment(final) is not None:
        return "commitment_refused"
    if promises and RESPONSE_PROMISE.search(final):
        return "reply_time_promise"
    if claim_hit(final, rules["approved"]):
        return "claim_banned"
    return screen_text([final], language=language, raw_language=None, rules=rules, owned=owned)


def customer_draft(
    *,
    purpose: str,
    channel: str,
    card: Mapping[str, Any],
    thread: str | None,
    language: str,
    parsed: Mapping[str, Any],
    index: Mapping[str, dict[str, str]],
    offers: Mapping[str, Mapping[str, Any]],
    reach: Mapping[str, str],
    templates: set[str],
    rules: Mapping[str, Sequence[str]],
    owned: set[float],
    model: Mapping[str, str],
    needs_template: bool,
    allow_question: bool,
    allow_slots: bool,
    platform_now: str | None,
    limits: Sequence[str] = (),
) -> tuple[dict[str, Any] | None, str]:
    """One draft of the shape of SH7-1 or the plain reason it is refused; the skill sends nothing and states no time."""
    raw = parsed.get("text")
    if not isinstance(raw, str) or not raw.strip():
        return None, "text_missing"
    used: list[str] = []
    final = raw.strip()
    for slot in SLOT_PRICE.findall(final):
        entry = offers.get(slot)
        if entry is None:
            return None, "offer_not_approved"
        shown = entry.get("priceText") if isinstance(entry.get("priceText"), str) else f"{entry['price']:g}"
        final = final.replace(f"[price:{slot}]", str(shown))
        used.append(slot)
    promises = purpose in {"REPLY_TO_ENQUIRY", "FOLLOW_UP"}
    reason = text_reason(raw, final, language=language, rules=rules, owned=owned, promises=promises)
    if reason:
        return None, reason
    evidence = cite(index, parsed.get("evidenceIds"))
    if evidence is None:
        return None, "evidence_missing"
    disclosure = as_mapping(parsed.get("disclosure"))
    said, reference = clean_text(disclosure.get("text"), 300), disclosure.get("reachOwnerFactId")
    if (
        disclosure.get("assistant") is not True
        or said is None
        or not isinstance(reference, str)
        or reference not in reach
        or reach[reference] not in said
    ):
        return None, "disclosure_missing"
    disclosure_reason = text_reason(said, said, language=language, rules=rules, owned=owned, promises=promises)
    if disclosure_reason:
        return None, disclosure_reason
    question = parsed.get("question")
    kind = as_mapping(question).get("kind")
    asked = (final + " " + said).count("?")
    if asked > 1:
        return None, "too_many_questions"
    if asked == 1 and not (allow_question and kind in QUESTION_KINDS):
        return None, "question_not_objective"
    if asked == 0 and question is not None:
        return None, "question_missing"
    if not allow_slots and (CLOCK_TIME.search(final) or parsed.get("slots")):
        return None, "slot_without_source"
    fields: dict[str, Any] = {}
    if needs_template:
        template = parsed.get("templateId")
        if not isinstance(template, str) or template not in templates:
            return None, "template_not_approved"
        fields["templateId"] = template
    variables = _variables(parsed.get("variables"), final, card, purpose)
    if variables is None:
        return None, "variable_uncited"
    if variables:
        fields["variables"] = variables
    if purpose != "REPLY_TO_ENQUIRY":
        timing = parsed.get("timingIntent")
        if timing not in TIMING_INTENTS:
            return None, "timing_invalid"
        fields["timingIntent"] = timing
    facts = _facts_used(evidence, [index[value] for value in used if value in index], index.get(reference), card)
    executor = EXECUTORS.get((channel, "template" if needs_template else "session"))
    if executor is None:
        return None, "channel_not_available"
    consent = as_mapping(card.get("consent"))
    payload: dict[str, Any] = {
        "type": "CUSTOMER_MESSAGE_DRAFT", "audience": "CUSTOMER", "channel": channel, "contactRef": card["contactId"],
        "threadRef": thread, "language": language, "purpose": purpose, "text": final, "question": {"kind": kind} if asked else None,
        "factsUsed": facts, "commitments": [], "disclosure": {"assistant": True, "text": said, "reachOwnerRef": reference},
        "requiresExecutor": {"operation": executor, "pack": EXECUTOR_PACK}, "consentPurpose": _CONSENT_PURPOSE[purpose],
        "consentRef": consent.get("ref"), "draftReadyAt": platform_now, "limitations": ["no_executor_run", *limits], **fields,
        **COUNSEL, **model,
    }  # fmt: skip
    return payload, ""


_CONSENT_PURPOSE = {
    "REPLY_TO_ENQUIRY": "reply_to_enquiry",
    "REMINDER": "reminder",
    "REVIEW_REQUEST": "review_request",
    "FOLLOW_UP": "follow_up",
}


def _variables(raw: Any, text: str, card: Mapping[str, Any], purpose: str) -> list[dict[str, str]] | None:
    """The slots of a template, each bound by the skill to this contact's own dated fact (her booking, or her completed visit for a
    review request); a slot that is not declared, or has no such fact, refuses the draft. The model names slots, never facts."""
    named = set(SLOT_VARIABLE.findall(text))
    declared = {as_mapping(entry).get("name") for entry in raw} if isinstance(raw, list) else set()
    if named != declared & named or any(not isinstance(name, str) or not TOKEN.fullmatch(name) for name in declared):
        return None
    holder = card.get("visit") if purpose == "REVIEW_REQUEST" else card.get("booking")
    if named and not isinstance(holder, Mapping):
        return None
    return [{"name": name, "factId": str(as_mapping(holder)["id"])} for name in sorted(named)]


def _facts_used(
    cited: Sequence[Mapping[str, str]],
    offers_used: Sequence[Mapping[str, str]],
    reach: Mapping[str, str] | None,
    card: Mapping[str, Any],
) -> list[dict[str, str]]:
    """The facts the draft stands on: what it cited, the approved entries it used, the owner's reach fact and the card itself."""
    held = card_entry(card)
    chosen: list[Mapping[str, str]] = [*cited, *offers_used]
    if reach is not None:
        chosen.append(reach)
    if held is not None:
        chosen.append(held)
    seen: dict[str, dict[str, str]] = {}
    for entry in chosen:
        seen.setdefault(entry["id"], dict(entry))
    return list(seen.values())[:12]


def draft_proposal(kind: str, title: str, payload: dict[str, Any], *key_parts: str) -> dict[str, Any]:
    """A MESSAGE_REPLY or MESSAGE_OUTBOUND proposal: the owner approves the exact text; it carries no side effect."""
    return {
        "proposalKey": _key("customer", payload["purpose"], str(payload["contactRef"]), *key_parts, payload["text"]),
        "kind": kind,
        "title": title[:160],
        "body": "The exact message for the owner to approve; nothing is sent.",
        "payload": payload,
    }


def policy_checks(
    request: Request, channel: str, language: str, drafts: Sequence[Mapping[str, Any]], checks: str
) -> list[dict[str, Any]]:
    """One `policy.check` of the exact words per draft, on that draft's contact; the platform's check is the authority."""
    return [
        policy_call(
            request,
            channel,
            language,
            f"{draft['payload']['text']}\n{draft['payload']['disclosure']['text']}",
            checks,
            f"p{number}",
            contact_id=str(draft["payload"]["contactRef"]),
        )
        for number, draft in enumerate(drafts)
    ]


# ------------------------------------------------------------------------------------------------ cost and findings
def batch_stop(result: Any) -> str:
    """ "" when the credit guard cleared the batch; otherwise the plain reason it stopped (no rupee value anywhere)."""
    if not isinstance(result, Mapping):
        return "credit_missing"
    data = as_mapping(result.get("data"))
    code = str(result.get("errorCode") or data.get("errorCode") or "").lower()
    reason = str(data.get("reason") or "").lower()
    if "price_unknown" in {code, reason}:
        return "price_unknown"
    if "allowance_reached" in {code, reason}:
        return "allowance_reached"
    if usable(result) and data.get("decision") == "PROCEED":
        return ""
    return "denied" if data.get("decision") == "DENY" or result.get("status") == "REFUSED" else "credit_missing"


def stopped_batch(kind: str, reason: str, known: set[str], proposals: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
    """The credit guard stopped the batch: nothing is drafted and the owner is told in plain codes, never with a rupee value."""
    message = checked(known, unknown=[item("limit.batch_stopped", {"reason": reason})], next_step=item("batch.nothing_proposed"))
    return result_body(kind, "PARTIAL", list(proposals), ["batch_stopped"], message, [{"code": reason}])


def credit_items(units: Mapping[str, int]) -> list[dict[str, Any]]:
    return [{"componentId": name, "units": count} for name, count in units.items()]


def held_finding(
    payload_type: str, verdict_reason: str, card: Mapping[str, Any], *, state: str = "CONTACT_HELD", **extra: Any
) -> dict[str, Any]:
    entry = card_entry(card)
    fields: dict[str, Any] = {"reason": _token(verdict_reason), "contactRef": card["contactId"], **COUNSEL, **extra}
    if entry is not None:
        fields["evidence"] = [entry]
    return {
        "proposalKey": _key("finding", payload_type, state, str(card["contactId"]), verdict_reason),
        "kind": "FINDING",
        "title": "A contact held back"[:160],
        "body": "No message is proposed for this contact.",
        "payload": {"type": payload_type, "state": state, **fields},
    }


def policy_held_finding(payload_type: str, held: str, card: Mapping[str, Any]) -> dict[str, Any]:
    return held_finding(payload_type, held, card, state="POLICY_HELD")


def model_input(operation: str, body: Mapping[str, Any]) -> str:
    """The model's text: the operation, then structured evidence; a customer's words only as an untrusted quote (L5)."""
    return f"operation={operation}\n{json.dumps(body, sort_keys=True)}"[:8000]


# ------------------------------------------------------------------------------------------------ what a flow carries between steps
MAX_CARRIED = 80


def carry_context(res: Results, kinds: Sequence[str], *extra: list[dict[str, Any]]) -> dict[str, Any]:
    """The part of the owner's context later steps need, as plain data: the next step no longer holds the `context.read` answer."""
    context = res.get("context")
    index = build_index(res, kinds, *extra)
    offers = approved_offers(context)
    return {
        "known": sorted(fact_keys(context)),
        "index": dict(list(index.items())[:MAX_CARRIED]),
        "rules": brand_rules(context),
        "owned": sorted(owner_numbers(entries(context, "facts") + entries(context, "approved_offers"))),
        "reach": owner_reach(context),
        "templates": sorted(approved_templates(context)),
        "offers": {
            name: {"price": entry["price"], "priceText": entry.get("priceText"), "service": _plain(entry.get("service", ""), 40)}
            for name, entry in offers.items()
        },
    }


def setup_gaps(context: Mapping[str, Any] | None, *, templates: bool) -> list[tuple[str, str]]:
    """The readiness gate of the channel (section 4): a connected channel fact (only the fake channel passes in the first build),
    an approved template where one is needed and a place where consent is captured; each gap with the one question it asks."""
    gaps: list[tuple[str, str]] = []
    held = [entry for entry in entries(context, "connections") if evidence_of(entry) is not None]
    ready = [
        entry
        for entry in held
        if str(entry.get("connector", "")).upper() in READY_CONNECTORS and str(entry.get("state", "")).upper() in CONNECTED
    ]
    if not ready:
        real = any(str(entry.get("connector", "")).upper() not in READY_CONNECTORS for entry in held)
        gaps.append(("channel_not_available" if real else "channel_not_connected", "whatsapp_entry_points"))
    if templates and not approved_templates(context):
        gaps.append(("no_approved_template", "template_wording"))
    if "consent_capture_point" not in fact_keys(context):
        gaps.append(("no_consent_capture", "consent_capture_point"))
    return gaps


def not_ready_gaps(
    kind: str, gaps: Sequence[tuple[str, str]], known: set[str], standing: Sequence[dict[str, Any]], limits: Sequence[str]
) -> dict[str, Any]:
    """NOT_READY with the plain reasons, the one question of the first gap and no proposal."""
    message = checked(
        known,
        unknown=[*[item("limit.missing", {"reason": reason}) for reason, _ in gaps][:4], *standing][:8],
        ask=item(f"ask.{gaps[0][1]}"),
        next_step=item("gate.answer_one_question"),
    )
    return result_body(kind, "NOT_READY", [], [gaps[0][0], *limits], message)


def require_prediction(
    raw: Any,
    index: Mapping[str, dict[str, str]],
    metrics: tuple[str, ...],
    horizon: int,
    skill_id: str,
    operation: str,
    *parts: str,
) -> tuple[dict[str, Any] | None, str]:
    """A PREDICTION before any draft: a range, a confidence, a horizon and a basis; a single number or an empty basis is refused."""
    proposal, why = prediction_for(raw, index, metrics, horizon, skill_id, operation, True, *parts)
    if proposal is not None:
        return proposal, ""
    return None, "prediction_missing" if why == "prediction_nei" else why
