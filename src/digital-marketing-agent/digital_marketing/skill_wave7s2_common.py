"""Shared building blocks of the wave 7 skills 16 and P5: the contact card reader, the customer draft shape, the hand-over builder and the text rules."""

# Implements: architecture/reference/components/dma-skills-wave-7-pack.md §3a, §5 (SH7-1 draft shape, SH7-2 send gate, SH7-3 hand-over builder, SH7-4 approved facts, SH7-9 counsel carrier, SH7-10 credit step)
# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R084 to WC219-R113
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from typing import Any

from .operation import _key, _plain
from .owner_message import OWNER_MESSAGE_KEYS, item
from .skill_wave3_common import USABLE, entries, evidence_of, result_body
from .skill_wave4f_common import BEFORE_AFTER, ask_unless_known, screen_text
from .skill_wave6f_common import FABRICATED, as_mapping, checked

Request = Callable[..., dict[str, Any]]
# Never an input: the counsel status of every consent-dependent field is the strict default (SH7-9, WG7-3).
COUNSEL = {"counsel_status": "NOT_REVIEWED"}
EXECUTOR_PACK = "dma-group-g-executors-build-pack.md#12"
# The purposes a message to an existing customer can be sent for; a consent to reply to an enquiry is none of them (WG7-3 rule 2).
FOLLOW_UP_PURPOSES = frozenset({"reminder", "follow_up", "review_request", "reactivation"})
CONTACT_ID = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
TOKEN = re.compile(r"[a-z][a-z0-9_]{1,39}")
# A thread the owner holds: the skill proposes nothing into it (pack J, SH7-2).
MUTED_STATES = frozenset({"MUTED_BY_OWNER", "WAITING_OWNER", "HUMAN_TAKEOVER"})
HANDOVER_CLASSES = frozenset(
    {"SENSITIVE", "DISPUTED", "HIGH_VALUE", "COMPLAINT", "APPARENT_MINOR", "UNSUPPORTED_DOMAIN", "OUTSIDE_AUTHORITY"}
)
_MINOR_BANDS = frozenset({"under_18", "child", "minor"})
# The pack J answers a skill reads as inputs, never as errors to retry (SH7-6).
_ERROR_STATES = {
    "thread_muted": "muted",
    "window_closed": "window_closed",
    "consent_missing": "no_consent",
    "contact_not_found": "not_found",
    "takeover_required": "handover",
    "SUPPRESSED": "suppressed",
    "not_enabled": "not_enabled",
}
HEALTH = re.compile(
    r"\b(?:allerg\w*|rash|infect\w*|pregnan\w*|medic\w*|doctor|clinic\w*|diagnos\w*|treatment|pain|injur\w*|reaction|burns?|burnt)\b",
    re.IGNORECASE,
)
COMPLAINT = re.compile(
    r"\b(?:complain\w*|refund|unhappy|disappointed|angry|not happy|bad experience|upset|rude)\b", re.IGNORECASE
)
CONTACT_DETAIL = re.compile(r"\+?\d[\d\s().-]{7,}\d|[\w.+-]+@[\w-]+\.[\w.]+|(?<!\w)@\w{2,}|https?://\S+", re.IGNORECASE)
_DIGITS = re.compile(r"\d{6,}")
# A placeholder in a customer text means the wording differs per person (a name, a service): never one text for everyone.
PLACEHOLDER = re.compile(r"\[[^\]]{1,40}\]")
# Prohibited commitments of SH7-3: a guarantee, a refund or credit, a legal or clinical statement, stock, eligibility.
COMMITMENT = re.compile(
    r"(?<!\w)(?:guarantee[sd]?|promise[sd]?|assure[sd]?|certainly|definitely|money[- ]back|refund\w*|compensat\w+|legal(?:ly)?|"
    r"lawsuit|sue|in stock|reserved for you|pre-?approved|eligible|loan|credit)(?!\w)",
    re.IGNORECASE,
)
OFFER_WORDS = re.compile(r"\b(?:discounts?|offers?|deals?|specials?|free|combo|package|complimentary)\b|%\s*off", re.IGNORECASE)
EXECUTORS = {"whatsapp": "whatsapp.template.send", "email": "email.send"}
_PURPOSE_UNITS = {"REMINDER": "whatsapp.template_utility"}


class DraftInvalidError(ValueError):
    """A customer draft broke the SH7-1 shape; ``str(error)`` names the rule."""


# ------------------------------------------------------------------------------------------------ the readiness gate (SH3-6)
def stop_result(
    kind: str, reason: str, question: str, known: set[str], next_step: str, nei: Sequence[str] = ()
) -> dict[str, Any]:
    """The readiness gate: the plain reason, at most one objective question (none when it is already known), one next step and no proposal."""
    message = checked(
        known,
        unknown=[item("not_ready.reason", {"reason": reason}), *[item(code) for code in nei]],
        ask=ask_unless_known(known, question),
        next_step=item(next_step),
    )
    return result_body(kind, "NOT_READY", [], [reason], message)


# ------------------------------------------------------------------------------------------------ small readers
def iso_date(value: Any) -> str | None:
    """An ISO calendar date from a date or a date-time text, None when it is not one."""
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return None


def mask_details(text: str, maximum: int = 300) -> str:
    """Customer words kept as evidence: a number, an address or a link in them never leaves the skill."""
    return _plain(CONTACT_DETAIL.sub("[removed]", _DIGITS.sub("[removed]", text)), maximum)


def message_unit(channel: str, purpose: str) -> str:
    """The catalogue unit a send would cost (SH7-10): email has no entry, so the platform answers `price_unknown`."""
    return "email.send" if channel == "email" else _PURPOSE_UNITS.get(purpose, "whatsapp.template_marketing")


def credit_items_request(request: Request, tier: str, units: Mapping[str, int]) -> dict[str, Any]:
    """`credit.estimate` before the drafting call and for the message units the proposals would cause."""
    items: list[dict[str, Any]] = [{"componentId": f"model.{tier}", "units": 1}]
    items.extend({"componentId": name, "units": count} for name, count in units.items() if count > 0)
    return request("credit.estimate", {"items": items}, "none", "estimate before the drafting call and the messages", True, "e")


def requested_executor(channel: str, purpose: str, operation: str | None = None) -> dict[str, str]:
    """What the proposal waits for: named, never called; no executor pack exists for these operations (pack G section 12)."""
    name = operation or EXECUTORS.get(channel, "whatsapp.template.send")
    return {"operation": name, "pack": EXECUTOR_PACK, "state": "NO_PACK", "purpose": purpose}


# ------------------------------------------------------------------------------------------------ the contact card (SH7-6)
def _consent_entries(raw: Any, channel: str) -> list[dict[str, str]]:
    """The live consent entries of the card for this channel, each with a reference and a date; any other is not consent."""
    found = raw if isinstance(raw, list) else [raw]
    live: list[dict[str, str]] = []
    for entry in found:
        if not isinstance(entry, Mapping) or entry.get("revoked") is True or entry.get("state") not in (None, "live"):
            continue
        reference = entry.get("ref") or entry.get("consentId")
        recorded = _plain(entry.get("recordedAt", ""), 40)
        purpose = entry.get("purpose")
        if (
            entry.get("channel") == channel
            and isinstance(reference, str)
            and REF.fullmatch(reference)
            and recorded
            and isinstance(purpose, str)
            and TOKEN.fullmatch(purpose)
        ):
            live.append(
                {"ref": reference, "purpose": purpose, "channel": channel, "recordedAt": recorded, "provenance": "OBSERVED"}
            )
    return live


def _stopped(data: Mapping[str, Any]) -> bool:
    consent = data.get("consent")
    withdrawn = isinstance(consent, list) and any(
        isinstance(entry, Mapping) and entry.get("revoked") is True and entry.get("reason") == "STOP" for entry in consent
    )
    return data.get("suppressed") is True or data.get("stopped") is True or withdrawn


def _handover_class(data: Mapping[str, Any], thread: Mapping[str, Any], summary: str) -> str | None:
    """Deterministic first: a class the platform set, a minor, a health word or a complaint word in the last summary."""
    held = thread.get("takeoverClass") or data.get("takeoverClass")
    if isinstance(held, str) and held.upper() in HANDOVER_CLASSES:
        return held.upper()
    if data.get("mayBeMinor") is True or str(data.get("ageBand", "")).lower() in _MINOR_BANDS:
        return "APPARENT_MINOR"
    if HEALTH.search(summary):
        return "SENSITIVE"
    return "COMPLAINT" if COMPLAINT.search(summary) else None


def read_contact(result: Any, requested: str, channel: str) -> dict[str, Any]:
    """One `contact.read` answer as a state: not enabled, unreadable, final, held by the owner, or a contact with its consent.

    The card never carries a number or a handle; the evidence is the result id and the date of the read. Only a live consent
    entry with a reference and a date makes a contact contactable, and never beyond the purpose it names.
    """
    gone: dict[str, Any] = {"state": "unavailable", "contactId": requested, "klass": None, "consents": []}
    if not isinstance(result, Mapping):
        return gone
    code, data = result.get("errorCode"), as_mapping(result.get("data"))
    if isinstance(code, str) and code in _ERROR_STATES:
        return {**gone, "state": _ERROR_STATES[code]}
    if data.get("status") == "not_enabled":
        return {**gone, "state": "not_enabled"}
    if result.get("status") not in USABLE or data.get("contactId") != requested:
        return gone
    stamp, ident = _plain(data.get("observedAt", ""), 40), result.get("id")
    if not stamp or not isinstance(ident, str) or not ident:
        return {**gone, "state": "unevidenced"}
    thread = as_mapping(data.get("thread"))
    summary = mask_details(str(thread.get("summary", "")))
    klass = _handover_class(data, thread, summary)
    consents = _consent_entries(data.get("consent"), channel)
    thread_state = str(thread.get("state", ""))
    if _stopped(data):
        state = "suppressed"
    elif klass == "APPARENT_MINOR":
        state = "minor"
    elif thread_state in MUTED_STATES:
        state = "muted"
    elif not any(entry["purpose"] in FOLLOW_UP_PURPOSES for entry in consents):
        state = "no_consent"
    else:
        state = "eligible"
    frequency = as_mapping(data.get("frequency"))
    thread_ref = thread.get("id") if isinstance(thread.get("id"), str) and REF.fullmatch(str(thread.get("id"))) else None
    return {
        "state": state,
        "contactId": requested,
        "evidence": {"id": ident, "provenance": "OBSERVED", "observedAt": stamp},
        "consents": consents,
        "threadRef": thread_ref,
        "threadState": thread_state,
        "klass": klass,
        "summary": summary,
        "language": _plain(data.get("language", ""), 35) or None,
        "askedWithinRule": frequency.get("reviewAskWithinRule") is True,
    }


def consent_for(card: Mapping[str, Any], purpose: str) -> dict[str, str] | None:
    """The live entry for exactly this purpose: a consent to reply to an enquiry never stands for a reminder or a request."""
    return next((entry for entry in card["consents"] if entry["purpose"] == purpose), None)


def read_batch(
    results: Mapping[str, Any], ids: Sequence[str], channel: str, prefix: str = "contact_"
) -> dict[str, dict[str, Any]]:
    return {contact: read_contact(results.get(f"{prefix}{number}"), contact, channel) for number, contact in enumerate(ids)}


def contact_requests(request: Request, ids: Sequence[str]) -> list[dict[str, Any]]:
    """One `contact.read` per id of the bounded batch the platform passed (WG7-7); the skill searches nowhere else."""
    return [
        request("contact.read", {"contactId": contact}, "none", "a customer the platform returns", False, f"k{number}")
        for number, contact in enumerate(ids)
    ]


# ------------------------------------------------------------------------------------------------ the visit record
def visit_records(context: Mapping[str, Any] | None) -> dict[str, list[dict[str, Any]]]:
    """Visits the owner told, per contact: a dated `visit` fact with a provenance. There is no other source (WG7-7)."""
    by_contact: dict[str, list[dict[str, Any]]] = {}
    for entry in entries(context, "facts"):
        contact, visited = entry.get("contactId"), iso_date(entry.get("visitedOn"))
        evidence = evidence_of(entry)
        if entry.get("key") != "visit" or visited is None or evidence is None:
            continue
        if not isinstance(contact, str) or not CONTACT_ID.fullmatch(contact):
            continue
        record = {"visitedOn": visited, "completed": entry.get("status", "completed") == "completed", "evidence": evidence}
        by_contact.setdefault(contact, []).append(record)
    return by_contact


def approved_offers(context: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    return {str(entry["id"]): entry for entry in entries(context, "approved_offers") if evidence_of(entry) is not None}


# ------------------------------------------------------------------------------------------------ text rules (SH7-3, SH7-4)
def offer_refusal(text: str, offer_ref: Any, offers: Mapping[str, Mapping[str, Any]], as_of: str | None) -> str:
    """An offer, price or term in a customer text must be an entry of `approved_offers` (SH7-4); otherwise the skill says it will check."""
    mentions = OFFER_WORDS.search(text) is not None
    if offer_ref is None:
        return "offer_not_approved" if mentions else ""
    entry = offers.get(offer_ref) if isinstance(offer_ref, str) else None
    if entry is None:
        return "offer_not_approved"
    until = iso_date(entry.get("validUntil"))
    return "offer_expired" if until is not None and as_of is not None and until < as_of else ""


def customer_text_refusal(
    text: str,
    *,
    language: str,
    rules: Mapping[str, Sequence[str]],
    owned: set[float],
    links: Sequence[str] = (),
) -> str:
    """Why a text a model wrote for a customer is refused: contact detail, an invented claim, a health word, a prohibited
    commitment, a banned claim, a figure the owner never gave. The empty string means it may be used."""
    bare = text
    for link in links:
        bare = bare.replace(link, " ")
    if CONTACT_DETAIL.search(bare):
        return "contact_detail"
    if PLACEHOLDER.search(bare):
        return "personal_placeholder"
    if FABRICATED.search(text) or BEFORE_AFTER.search(text):
        return "claim_fabricated"
    if HEALTH.search(text):
        return "health_claim"
    if COMMITMENT.search(text):
        return "commitment_refused"
    return screen_text([text], language=language, raw_language=None, rules=rules, owned=owned)


# ------------------------------------------------------------------------------------------------ the draft (SH7-1)
def validate_draft(payload: Mapping[str, Any]) -> None:
    """The one validator of a customer-facing draft: no commitment, none of the OwnerMessage fields, an id and never a number."""
    if payload.get("commitments") != []:
        raise DraftInvalidError("commitments_not_empty")
    if OWNER_MESSAGE_KEYS & set(payload):
        raise DraftInvalidError("owner_message_field")
    if payload.get("audience") not in {"CUSTOMER", "PUBLIC"}:
        raise DraftInvalidError("audience_invalid")
    reference = payload.get("contactRef")
    if reference is not None and (
        not isinstance(reference, str)
        or not CONTACT_ID.fullmatch(reference)
        or "@" in reference
        or _DIGITS.fullmatch(reference) is not None
    ):
        raise DraftInvalidError("contact_ref_not_an_id")
    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        raise DraftInvalidError("text_missing")


def customer_draft(
    payload_type: str,
    *,
    audience: str,
    channel: str,
    language: str,
    purpose: str,
    text: str,
    contact_ref: str | None,
    thread_ref: str | None,
    facts_used: Sequence[Mapping[str, Any]],
    model: Mapping[str, Any],
    timing_intent: str,
    executor: Mapping[str, str],
    **extra: Any,
) -> dict[str, Any]:
    """A customer message draft: the SH7-1 fields, an empty `commitments`, nothing sent and nothing automatic."""
    payload: dict[str, Any] = {
        "type": payload_type,
        "audience": audience,
        "channel": channel,
        "contactRef": contact_ref,
        "threadRef": thread_ref,
        "language": language,
        "purpose": purpose,
        "text": text,
        "factsUsed": [dict(fact) for fact in facts_used],
        "commitments": [],
        "disclosure": {"assistant": "added_by_platform", "ownerRoute": "inbox"},
        "timingIntent": timing_intent,
        "requiresExecutor": dict(executor),
        "automatic": False,
        **COUNSEL,
        "modelUsed": dict(model),
        **extra,
    }
    validate_draft(payload)
    return payload


def outbound_proposal(title: str, payload: dict[str, Any], *key_parts: str) -> dict[str, Any]:
    """A `MESSAGE_OUTBOUND` proposal: the exact text the owner approves; its side effects are empty by construction."""
    return {
        "proposalKey": _key("outbound", payload["type"], *key_parts),
        "kind": "MESSAGE_OUTBOUND",
        "title": title[:160],
        "body": payload["text"],
        "payload": payload,
    }


# ------------------------------------------------------------------------------------------------ the hand-over (SH7-3)
def handover_proposal(
    payload_type: str,
    *,
    subject: tuple[str, str],
    klass: str,
    reason: str,
    evidence: Sequence[Mapping[str, Any]],
    thread_ref: str | None = None,
    quoted: str | None = None,
    **extra: Any,
) -> dict[str, Any]:
    """ "I must not answer this": the class, why, the customer's words quoted as untrusted evidence, and what the owner may do.

    The platform calls the hand-over route when the owner sees it; the skill never does.
    """
    name, value = subject
    payload: dict[str, Any] = {
        "type": payload_type,
        "class": klass,
        "reason": reason,
        name: value,
        "threadRef": thread_ref,
        "options": ["approve_as_asked", "answer_myself", "call", "decline"],
        "evidence": [dict(entry) for entry in evidence],
        "calledBy": "platform",
        **COUNSEL,
        **extra,
    }
    if quoted:
        payload["quoted"] = {"text": mask_details(quoted), "untrusted": True}
    return {
        "proposalKey": _key("handover", payload_type, name, value, klass),
        "kind": "HANDOVER",
        "title": f"Hand over to the owner: {klass.lower()}"[:160],
        "body": "The owner decides before anything is said.",
        "payload": payload,
    }
