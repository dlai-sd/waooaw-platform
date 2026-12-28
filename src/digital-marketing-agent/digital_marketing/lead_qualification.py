"""Lead qualification, minimised reply input, escalation and the qualified baseline (WC229-R024)."""

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.2 (WC229-R024; AC031, AC032, CS-P52-01 to CS-P52-03)
# Constitutional basis: C-001, C-041, C-049, C-059, C-078
#
# A score never qualifies an enquiry that lacks what it must have; a raw count of enquiries is never a baseline, only qualified ones are; only the fields a reply
# needs are kept, and contact details only while consent is current; a signal in a closed class hands the enquiry to the owner; and a slot is only ever one the
# business offered: none is invented and no receipt is issued here. Everything that is a number or a field list is data in contracts/lead-qualification-rules.v1.json.

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from digital_marketing.lead_management import TAKEOVER_CLASSES, LeadState, require_contact_allowed

RULES_PATH = Path(__file__).resolve().parents[1] / "contracts" / "lead-qualification-rules.v1.json"

MANDATORY_MISSING = "MANDATORY_FIELD_MISSING"
CONTACT_MISSING = "CONTACT_MISSING"
SCORE_BELOW = "SCORE_BELOW_QUALIFYING"
NO_SCORE = "NO_SCORE_ASSESSED"
NO_QUALIFIED = "NO_QUALIFIED_ENQUIRIES"


@dataclass(frozen=True)
class LeadRules:
    mandatory: tuple[str, ...]
    contact_fields: tuple[str, ...]
    contact_required: bool
    reply_fields: tuple[str, ...]
    follow_up_fields: tuple[str, ...]
    qualifying_score: float
    escalation: Mapping[str, str]


def load_rules(path: Path | None = None) -> LeadRules:
    raw = json.loads((path or RULES_PATH).read_text(encoding="utf-8"))
    escalation = dict(raw["escalationSignals"])
    if not set(escalation.values()) <= TAKEOVER_CLASSES:
        raise ValueError("ESCALATION_CLASS_UNKNOWN")
    return LeadRules(
        tuple(raw["mandatoryFields"]),
        tuple(raw["contactFields"]),
        bool(raw["contactRequired"]),
        tuple(raw["replyDraftFields"]),
        tuple(raw["followUpFields"]),
        float(raw["qualifyingScore"]),
        escalation,
    )


def _present(value: Any) -> bool:
    return value is not None and (not isinstance(value, str) or bool(value.strip()))


def escalation(enquiry: Mapping[str, Any], rules: LeadRules | None = None) -> dict[str, str] | None:
    """The takeover class of the first signal the enquiry carries, or None. The reason is the signal's own name."""
    rules = rules or load_rules()
    signals = enquiry.get("signals")
    for signal in signals if isinstance(signals, Sequence) and not isinstance(signals, (str, bytes)) else ():
        if signal in rules.escalation:
            return {"class": rules.escalation[signal], "reason": str(signal)}
    return None


def qualify(enquiry: Mapping[str, Any], rules: LeadRules | None = None) -> dict[str, Any]:
    """The state of one enquiry. A signal in an escalation class hands it to the owner first. Missing mandatory fields or contact keep it at NEEDS_INPUT whatever its
    score is. A complete enquiry is QUALIFIED or UNQUALIFIED by its score, and with no score assessed it stays QUALIFICATION_PENDING: it is never guessed."""
    rules = rules or load_rules()
    taken = escalation(enquiry, rules)
    if taken is not None:
        return {"state": LeadState.HUMAN_TAKEOVER.value, "missing": [], "reasons": [taken["reason"]], "escalation": taken}
    missing = [name for name in rules.mandatory if not _present(enquiry.get(name))]
    reasons = [MANDATORY_MISSING] if missing else []
    if rules.contact_required and not any(_present(enquiry.get(name)) for name in rules.contact_fields):
        missing.append("contact")
        reasons.append(CONTACT_MISSING)
    if missing:
        return {"state": LeadState.NEEDS_INPUT.value, "missing": missing, "reasons": reasons, "escalation": None}
    score = enquiry.get("score")
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        return {"state": LeadState.QUALIFICATION_PENDING.value, "missing": [], "reasons": [NO_SCORE], "escalation": None}
    if score >= rules.qualifying_score:
        return {"state": LeadState.QUALIFIED.value, "missing": [], "reasons": [], "escalation": None}
    return {"state": LeadState.UNQUALIFIED.value, "missing": [], "reasons": [SCORE_BELOW], "escalation": None}


def reply_inputs(
    enquiry: Mapping[str, Any],
    *,
    consent_current: bool,
    suppressed: bool,
    rules: LeadRules | None = None,
) -> dict[str, Any]:
    """Only what a reply draft needs. Contact details are kept for follow-up only while consent is current and the person is not suppressed; a suppressed person
    yields nothing at all. The names of what was dropped are reported, never their values."""
    rules = rules or load_rules()
    if suppressed:
        require_contact_allowed(consent_current=consent_current, suppressed=True, commitment=None)
    kept = {name: enquiry[name] for name in rules.reply_fields if _present(enquiry.get(name))}
    follow_up = consent_current
    if follow_up:
        kept.update({name: enquiry[name] for name in rules.follow_up_fields if _present(enquiry.get(name))})
    dropped = sorted(name for name in enquiry if name not in kept and name not in {"signals", "score"})
    return {
        "fields": kept,
        "contactRetained": follow_up and any(name in kept for name in rules.follow_up_fields),
        "dropped": dropped,
    }


def qualified_baseline(enquiries: Sequence[Mapping[str, Any]], rules: LeadRules | None = None) -> dict[str, Any]:
    """The baseline of enquiries is the QUALIFIED ones. The raw count is reported beside it and never stands in for it: with none qualified there is no baseline,
    and enquiries not yet assessed are counted as such, not as qualified."""
    rules = rules or load_rules()
    states = [qualify(item, rules)["state"] for item in enquiries]
    qualified = states.count(LeadState.QUALIFIED.value)
    pending = sum(state in (LeadState.QUALIFICATION_PENDING.value, LeadState.NEEDS_INPUT.value) for state in states)
    if qualified == 0:
        return {
            "state": "NOT_ESTABLISHED",
            "reasons": [NO_QUALIFIED],
            "qualified": 0,
            "rawEnquiries": len(states),
            "notYetAssessed": pending,
        }
    return {"state": "ESTABLISHED", "reasons": [], "qualified": qualified, "rawEnquiries": len(states), "notYetAssessed": pending}


def slot_reply(requested: str | None, offered: Sequence[str]) -> dict[str, Any]:
    """What may be said about a booking request. Only a slot the business offered is ever named; with none the request is handed to the owner. No receipt exists here:
    a booking is the platform's gate, not this skill's word."""
    slots = [slot for slot in offered if isinstance(slot, str) and slot]
    if requested is not None and requested in slots:
        return {"state": "OFFER_REQUESTED_SLOT", "slots": [requested], "receipt": None, "handoff": False}
    if slots:
        return {"state": "OFFER_ALTERNATIVES", "slots": slots[:3], "receipt": None, "handoff": False}
    return {"state": "NO_SLOT_AVAILABLE", "slots": [], "receipt": None, "handoff": True}


__all__ = [
    "CONTACT_MISSING",
    "NO_QUALIFIED",
    "NO_SCORE",
    "SCORE_BELOW",
    "LeadRules",
    "escalation",
    "load_rules",
    "qualified_baseline",
    "qualify",
    "reply_inputs",
    "slot_reply",
]
