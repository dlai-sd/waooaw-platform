"""Lead qualification, minimised reply input, escalation and the qualified baseline (WC229-R024)."""

# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.2 (WC229-R024; AC031, AC032, CS-P52-01 to CS-P52-03)
# Constitutional basis: C-001, C-041, C-049, C-059, C-078
#
# Deterministic governance only decides what must hold before an enquiry can be judged: contact, the fields a business declares mandatory, consent and the escalation
# classes. Whether the enquiry is a good lead is a professional judgement made through the intelligence mesh and accepted here only when it cites evidence the enquiry has;
# there is no universal score, a score exists only where a business declares its own method, and missing evidence stays unknown. A raw count of enquiries is never a
# baseline, only judged-qualified ones are; only the fields a reply needs are kept, and contact details only while consent is current; and a slot is only ever one the
# business offered: none is invented and no receipt is issued here. Everything that is a list or a method is data in contracts/lead-qualification-rules.v1.json or a
# business's own rules.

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
CRITERIA_UNRESOLVED = "BUSINESS_CRITERIA_UNRESOLVED"
NO_JUDGEMENT = "NO_JUDGEMENT_YET"
JUDGEMENT_NOT_EVIDENCED = "JUDGEMENT_NOT_EVIDENCED"
SCORE_METHOD_UNKNOWN = "SCORE_METHOD_UNDECLARED"
NO_QUALIFIED = "NO_QUALIFIED_ENQUIRIES"


@dataclass(frozen=True)
class LeadRules:
    mandatory: tuple[str, ...]
    contact_fields: tuple[str, ...]
    contact_required: bool
    reply_fields: tuple[str, ...]
    follow_up_fields: tuple[str, ...]
    score_methods: Mapping[str, Mapping[str, Any]]
    escalation: Mapping[str, str]


def load_rules(path: Path | None = None, business: Mapping[str, Any] | None = None) -> LeadRules:
    """The default governance rules with a business's own rules laid over them (`mandatoryFields`, `contactRequired`, `scoreMethods` and the reply field lists)."""
    raw = json.loads((path or RULES_PATH).read_text(encoding="utf-8"))
    own = business or {}
    escalation = dict(raw["escalationSignals"])
    if not set(escalation.values()) <= TAKEOVER_CLASSES:
        raise ValueError("ESCALATION_CLASS_UNKNOWN")
    methods = dict(own.get("scoreMethods", raw["scoreMethods"]))
    if any(not isinstance(spec, Mapping) or not isinstance(spec.get("qualifiesAt"), (int, float)) for spec in methods.values()):
        raise ValueError("SCORE_METHOD_INVALID")
    return LeadRules(
        tuple(own.get("mandatoryFields", raw["mandatoryFields"])),
        tuple(raw["contactFields"]),
        bool(own.get("contactRequired", raw["contactRequired"])),
        tuple(own.get("replyDraftFields", raw["replyDraftFields"])),
        tuple(raw["followUpFields"]),
        methods,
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


JUDGED_STATES = ("QUALIFIED", "UNQUALIFIED")
UNDETERMINED = "UNDETERMINED"
JUDGED_UNDETERMINED = "JUDGED_UNDETERMINED"


def _criteria(judgement: Mapping[str, Any]) -> list[tuple[str, list[str]]] | None:
    """The criteria of a judgement as (name, the evidence each rests on). Each criterion carries its own evidence; a criterion with none, or a malformed one, makes the whole
    judgement unusable. The names are the reasoner's own: no fixed list of criteria exists."""
    raw = judgement.get("criteria")
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)) or not raw:
        return None
    found: list[tuple[str, list[str]]] = []
    for entry in raw:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("name"), str) or not entry["name"].strip():
            return None
        refs = entry.get("evidenceIds")
        if (
            not isinstance(refs, Sequence)
            or isinstance(refs, (str, bytes))
            or not refs
            or not all(isinstance(ref, str) for ref in refs)
        ):
            return None
        found.append((entry["name"], [str(ref) for ref in refs]))
    return found


def _evidenced(judgement: Mapping[str, Any], enquiry: Mapping[str, Any]) -> bool:
    """A judgement counts only when it names a state and every criterion cites evidence the enquiry actually has. That the evidence SUPPORTS the criterion is a semantic
    question no deterministic check settles: it stays an acceptance obligation of the qualification, judged, and is not claimed here."""
    held = {str(ref) for ref in enquiry.get("evidenceIds") or ()}
    criteria = _criteria(judgement)
    return (
        judgement.get("state") in (*JUDGED_STATES, UNDETERMINED)
        and criteria is not None
        and all(ref in held for _name, refs in criteria for ref in refs)
    )


def qualify(
    enquiry: Mapping[str, Any],
    rules: LeadRules | None = None,
    judgement: Mapping[str, Any] | None = None,
    unresolved: Sequence[str] = (),
) -> dict[str, Any]:
    """The state of one enquiry. Governance comes first and cannot be overridden by a judgement or a score: a signal in an escalation class hands it to the owner, and a
    missing mandatory field or missing contact keeps it at NEEDS_INPUT. Past governance, QUALIFIED or UNQUALIFIED is a professional JUDGEMENT, accepted only when it cites
    evidence the enquiry has; else, where the business declared a scoring method and the enquiry carries a score under it, that method decides (a score is never required);
    else the enquiry stays QUALIFICATION_PENDING, because nothing has been judged. Nothing is guessed and no universal score exists."""
    rules = rules or load_rules()
    taken = escalation(enquiry, rules)
    if taken is not None:
        return {
            "state": LeadState.HUMAN_TAKEOVER.value,
            "missing": [],
            "reasons": [taken["reason"]],
            "escalation": taken,
            "basis": "GOVERNANCE",
        }
    if unresolved:
        # A business criterion that is conflicting, superseded without a successor, malformed or not the owner's word is unresolved: it never falls back to a permissive default,
        # and no judgement or score can override it. The owner is asked.
        return {
            "state": LeadState.NEEDS_INPUT.value,
            "missing": list(unresolved),
            "reasons": [CRITERIA_UNRESOLVED],
            "escalation": None,
            "basis": "GOVERNANCE",
        }
    missing = [name for name in rules.mandatory if not _present(enquiry.get(name))]
    reasons = [MANDATORY_MISSING] if missing else []
    if rules.contact_required and not any(_present(enquiry.get(name)) for name in rules.contact_fields):
        missing.append("contact")
        reasons.append(CONTACT_MISSING)
    if missing:
        return {
            "state": LeadState.NEEDS_INPUT.value,
            "missing": missing,
            "reasons": reasons,
            "escalation": None,
            "basis": "GOVERNANCE",
        }
    notes: list[str] = []
    if judgement is not None:
        if _evidenced(judgement, enquiry):
            criteria = _criteria(judgement) or []
            if judgement["state"] == UNDETERMINED:
                notes.append(JUDGED_UNDETERMINED)
            else:
                return {
                    "state": str(judgement["state"]),
                    "missing": [],
                    "reasons": [],
                    "escalation": None,
                    "basis": "PROFESSIONAL_JUDGEMENT",
                    "criteria": [name for name, _refs in criteria][:8],
                    "evidenceIds": list(dict.fromkeys(ref for _name, refs in criteria for ref in refs))[:16],
                }
        else:
            notes.append(JUDGEMENT_NOT_EVIDENCED)
    score = enquiry.get("score")
    method = enquiry.get("scoreMethod")
    if isinstance(score, (int, float)) and not isinstance(score, bool):
        spec = rules.score_methods.get(str(method)) if method is not None else None
        if spec is None:
            notes.append(SCORE_METHOD_UNKNOWN)
        else:
            state = LeadState.QUALIFIED if score >= float(spec["qualifiesAt"]) else LeadState.UNQUALIFIED
            return {
                "state": state.value,
                "missing": [],
                "reasons": notes,
                "escalation": None,
                "basis": f"BUSINESS_SCORE_METHOD:{method}",
            }
    return {
        "state": LeadState.QUALIFICATION_PENDING.value,
        "missing": [],
        "reasons": [*notes, NO_JUDGEMENT],
        "escalation": None,
        "basis": "NONE",
    }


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
    states = [
        qualify(item, rules, item.get("judgement") if isinstance(item.get("judgement"), Mapping) else None)["state"]
        for item in enquiries
    ]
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
    "JUDGED_UNDETERMINED",
    "JUDGEMENT_NOT_EVIDENCED",
    "CRITERIA_UNRESOLVED",
    "NO_JUDGEMENT",
    "NO_QUALIFIED",
    "SCORE_METHOD_UNKNOWN",
    "UNDETERMINED",
    "LeadRules",
    "escalation",
    "load_rules",
    "qualified_baseline",
    "qualify",
    "reply_inputs",
    "slot_reply",
]
