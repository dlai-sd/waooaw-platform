"""Skill P4, listings and citations: audits the master record against what can be read; the owner applies each correction."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §2 to §7 and §10 of Skill P4 (SK-P4-R001 to R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R117 to WC217-R129
# Constitutional basis: C-023, C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item, owner_message
from .skill_shared_e import (
    SOURCE_PLACE,
    SOURCE_SITE,
    Built,
    Direct,
    Flow,
    Request,
    Steps,
    checked_prediction,
    credit_units_request,
    lesson_proposals,
    make_flow,
    observe_request,
    observed_entries,
    scope_denied,
)
from .skill_support_b import CredentialInArgsError, error_of, observation, plain, refuse_credentials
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
    ledger_ready,
    ledger_request,
    model_json,
    not_ready,
    payload_language,
    pinned_layers,
    result_body,
)
from .skills import SkillInputDenied

SKILL_ID = "LISTINGS_AND_CITATIONS"
L4_LAYER = "skill_listings_and_citations@1"
HORIZON_DAYS = 28
METRICS = ("listing_consistency",)
UNITS = frozenset({"percent"})
FIELDS = ("name", "address", "phone", "category")
REQUIRED_FIELDS = ("name", "address", "phone")
MASTER_KEYS = {
    "name": "business_name",
    "address": "business_address",
    "phone": "business_phone",
    "category": "business_category",
}
# A verified legal field is never changed by a proposal (G-P4: one master record, no edits to verified legal details).
LEGAL_FIELDS = frozenset({"legal_name", "gstin", "registration_number", "pan"})
WEIGHT = {"phone": 1, "name": 2, "address": 3, "category": 4}
# The directories the pack names (section 3). None is readable yet: no verified API and no scraping (record section 3.5).
UNREADABLE_DIRECTORIES = ("Justdial", "Sulekha", "Practo", "Zomato", "Apple Maps", "Bing Places")
SOURCES = (("google", SOURCE_PLACE, "placeRef", "placeId", "place"), ("site", SOURCE_SITE, "siteRef", "url", "site"))
CHECKLIST_STEPS = (
    "owner_signs_in_themselves",
    "owner_compares_each_value",
    "owner_saves_the_change",
    "owner_keeps_login_private",
)
MAX_ROWS = 40
_ACCOUNT_CREATION = re.compile(
    r"\b(creat\w* (an |a |your )?account|sign(ing)? up for|register(ing)? (an |a )?account|open(ing)? an account)\b",
    re.IGNORECASE,
)
_AUDIT, _PREPARE = "AUDIT_LISTINGS", "PREPARE_LISTING_CORRECTIONS"
DECLARED: dict[str, dict[str, bool]] = {
    _AUDIT: {"ledger.read": False, "context.read": True, "observe.read": False, "credit.estimate": True, "llm.complete": True},
    _PREPARE: {"ledger.read": False, "context.read": True, "credit.estimate": True, "llm.complete": True, "policy.check": False},
}


# ------------------------------------------------------------------------------------------------ input
def _ref(value: Any, code: str) -> str | None:
    if value is None:
        return None
    text = clean_text(value, 200)
    if text is None:
        raise SkillInputDenied(code)
    return text


def _validate(payload: dict[str, Any], operation: str) -> dict[str, Any]:
    clean: dict[str, Any] = {"toolResults": payload["toolResults"]} if "toolResults" in payload else {}
    clean["operation"] = operation
    clean["language"] = payload_language(payload)
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
    clean["contextRefs"] = context_refs(payload)
    clean["placeRef"] = _ref(payload.get("placeRef"), "DMA_LISTINGS_SOURCE_INVALID")
    clean["siteRef"] = _ref(payload.get("siteRef"), "DMA_LISTINGS_SOURCE_INVALID")
    rows = payload.get("auditRows", [])
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise SkillInputDenied("DMA_LISTINGS_ROWS_INVALID")
    checked = []
    for row in rows:
        valid = isinstance(row, Mapping) and all(
            isinstance(row.get(name), str) and row[name] for name in ("rowId", "listing", "field")
        )
        if not valid:
            raise SkillInputDenied("DMA_LISTINGS_ROWS_INVALID")
        checked.append(
            {
                "rowId": plain(row["rowId"], 40),
                "listing": plain(row["listing"], 60),
                "field": plain(row["field"], 40),
                "found": plain(row.get("found", ""), 200),
                "observationId": plain(row.get("observationId") or "", 256) or None,
            }
        )
    clean["auditRows"] = checked
    return clean


def _validate_audit(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _AUDIT)


def _validate_prepare(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _PREPARE)


# ------------------------------------------------------------------------------------------------ reads
def _reads_audit(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    units = {
        "observation.read.google_place": 1 if payload["placeRef"] else 0,
        "observation.read.site_audit": 1 if payload["siteRef"] else 0,
        "model.mid": 1,
    }
    requests = [
        ledger_request(request, SKILL_ID, False),
        context_request(request, ["facts", "profile"]),
        credit_units_request(request, units),
    ]
    ids = {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}
    for _listing, source, ref_key, target_key, name in SOURCES:
        if payload[ref_key]:
            question = "listing_basics" if source == SOURCE_PLACE else "site_basics"
            requests.append(observe_request(request, source, target_key, str(payload[ref_key]), question, f"o{name[0]}"))
            ids[name] = requests[-1]["id"]
    return requests, ids


def _reads_prepare(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, False),
        context_request(request, ["facts", "profile"]),
        credit_units_request(request, {"model.mid": 1}),
    ]
    return requests, {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}


# ------------------------------------------------------------------------------------------------ the master record
def _norm(field: str, value: Any) -> str:
    text = " ".join(str(value).casefold().split())
    if field == "phone":
        digits = re.sub(r"\D", "", text)
        return digits[-10:]
    return re.sub(r"[^\w ]", "", text)


def _master(res: Results) -> dict[str, dict[str, Any]]:
    """The master record fields the owner confirmed, by field: name, address, phone and a category when she gave one."""
    facts = {entry["key"]: entry for entry in entries(res.get("context"), "facts") if isinstance(entry.get("key"), str)}
    found: dict[str, dict[str, Any]] = {}
    for field, key in MASTER_KEYS.items():
        entry = facts.get(key)
        confirmed = entry is not None and entry.get("state") == "CONFIRMED" and evidence_of(entry) is not None
        if entry is not None and confirmed and str(entry.get("value", "")).strip():
            found[field] = entry
    return found


def _gate_master(kind: str, res: Results) -> dict[str, Any] | None:
    """An unconfirmed master record returns NOT_READY and only the confirmation question; nothing is audited or corrected."""
    if all(field in _master(res) for field in REQUIRED_FIELDS):
        return None
    return not_ready(kind, "master_record_unconfirmed", "ask.confirm_master_record")


def _owner_directories(res: Results) -> list[dict[str, Any]]:
    return [
        entry
        for entry in entries(res.get("context"), "facts")
        if entry.get("key") == "directory"
        and entry.get("provenance") == "OWNER_SAID"
        and clean_text(entry.get("value"), 60) is not None
    ]


def _directories(res: Results) -> list[dict[str, Any]]:
    """Directories are never scored: one the owner named is OWNER_SAID and unverified, the rest are not observable yet."""
    named = {str(entry["value"]).casefold(): entry for entry in _owner_directories(res)}
    listed: list[dict[str, Any]] = []
    for name in UNREADABLE_DIRECTORIES:
        entry = named.pop(name.casefold(), None)
        listed.append(_directory(name, entry))
    listed.extend(_directory(str(entry["value"]), entry) for entry in named.values())
    return listed


def _directory(name: str, entry: Mapping[str, Any] | None) -> dict[str, Any]:
    return {
        "name": name,
        "status": "OWNER_SAID" if entry is not None else "NOT_OBSERVABLE_YET",
        "verified": False,
        "scored": False,
        "provenance": "OWNER_SAID" if entry is not None else None,
        "factId": entry["id"] if entry is not None else None,
    }


# ------------------------------------------------------------------------------------------------ the audit
def _audit(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    master = _master(res)
    rows: list[dict[str, Any]] = []
    not_checked: list[dict[str, str]] = []
    read: list[str] = []
    failed: list[dict[str, str]] = []
    for listing, source, ref_key, _target, name in SOURCES:
        if not payload[ref_key]:
            continue
        got = observation(res.get(name)) if res.get(name) is not None else None
        if got is None:
            failed.append({"source": source, "code": error_of(res.get(name))[:60]})
            continue
        read.append(listing)
        facts, observed_at = got
        for field, entry in master.items():
            found = facts.get(field)
            if found is None or not isinstance(found.get("value"), str) or not found["value"].strip():
                not_checked.append({"listing": listing, "field": field})
                continue
            same = _norm(field, entry["value"]) == _norm(field, found["value"])
            rows.append(
                {
                    "rowId": _key(listing, field)[:12],
                    "listing": listing,
                    "field": field,
                    "master": plain(entry["value"], 200),
                    "found": plain(found["value"], 200),
                    "status": "MATCH" if same else "MISMATCH",
                    "whoFixes": "OWNER_BY_HAND",
                    "observationId": str(found["evidence"]),
                    "observedAt": observed_at,
                    "masterFactId": entry["id"],
                }
            )
    matching = sum(1 for row in rows if row["status"] == "MATCH")
    known = len(SOURCES) + len(UNREADABLE_DIRECTORIES)
    return {
        "rows": rows,
        "notChecked": not_checked,
        "read": read,
        "failed": failed,
        "coverage": {"sourcesRead": len(read), "sourcesKnown": known},
        "consistency": {
            "matching": matching,
            "checkable": len(rows),
            "share": round(matching / len(rows), 4) if rows else None,
            "scope": "SOURCES_READ",
            "wholeWeb": False,
        },
    }


def _ranked(rows: list[dict[str, Any]], raw_rank: Any) -> tuple[list[dict[str, Any]], str]:
    """Mismatches first, ordered by the model's ranking when it names real rows, otherwise by a fixed field weight."""
    mismatches = [row for row in rows if row["status"] == "MISMATCH"]
    by_weight = sorted(mismatches, key=lambda row: (WEIGHT.get(row["field"], 9), row["listing"]))
    ids = [value for value in raw_rank if isinstance(value, str)] if isinstance(raw_rank, list) else []
    chosen = [row for value in dict.fromkeys(ids) for row in mismatches if row["rowId"] == value]
    ordered = [*chosen, *[row for row in by_weight if row not in chosen]] if chosen else by_weight
    return [*ordered, *[row for row in rows if row["status"] == "MATCH"]], "MODEL" if chosen else "RULE"


def _audit_finding(
    audit: Mapping[str, Any], res: Results, rows: list[dict[str, Any]], ranked_by: str, state: str, summary: str | None
) -> dict[str, Any]:
    limitations = [
        "directories_not_observable",
        "no_web_score",
        *(f"source_unavailable_{failure['source'].split('.')[0]}" for failure in audit["failed"]),
    ]
    return finding_proposal(
        "LISTING_AUDIT",
        "Listing audit",
        summary or "How your confirmed name, address and phone compare with what could be read.",
        state,
        SKILL_ID,
        str(audit["consistency"]["share"]),
        rows=rows,
        directories=_directories(res),
        coverage=audit["coverage"],
        consistency=audit["consistency"],
        rankedBy=ranked_by,
        notChecked=audit["notChecked"],
        limitations=limitations,
    )


def _audit_message(audit: Mapping[str, Any], res: Results, nei_data: bool) -> dict[str, Any]:
    cover = audit["coverage"]
    consistency = audit["consistency"]
    failures = [
        item("limit.source_unavailable", {"source": failure["source"], "code": failure["code"]}) for failure in audit["failed"]
    ]
    unknown = [
        item("nei.directories_not_observable", {"count": len(UNREADABLE_DIRECTORIES)}),
        item("nei.coverage", {"read": cover["sourcesRead"], "known": cover["sourcesKnown"]}),
        *failures,
    ]
    if nei_data:
        unknown.append(item("nei.not_enough_data"))
    observed = (
        [item("audit.ready", {"matching": consistency["matching"], "checkable": consistency["checkable"]})]
        if consistency["checkable"]
        else []
    )
    return owner_message(
        observed=observed,
        unknown=unknown,
        next_step=item("audit.review") if observed else None,
        evidence_refs=[row["observationId"] for row in audit["rows"]],
    )


def _gate_audit(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "LISTING_AUDIT"
    denied = scope_denied(kind, res) or _gate_master(kind, res)
    if denied is not None:
        return denied
    audit = _audit(payload, res)
    if not audit["rows"]:
        finding = _audit_finding(audit, res, [], "RULE", "NOT_ENOUGH_INFORMATION", None)
        limitations = ["no_checkable_listing", *finding["payload"]["limitations"]]
        return result_body(kind, "PARTIAL", [finding], limitations, _audit_message(audit, res, True))
    decision = credit_decision(res.get("credit"))
    return None if decision == "PROCEED" else cost_not_cleared(kind, decision, [])


def _text_audit(payload: dict[str, Any], res: Results) -> str:
    audit = _audit(payload, res)
    body = [
        {"rowId": row["rowId"], "listing": row["listing"], "field": row["field"], "status": row["status"]}
        for row in audit["rows"]
    ]
    return f"operation=AUDIT_LISTINGS\n{json.dumps(body)}"


def _build_audit(payload: dict[str, Any], res: Results) -> Built:
    kind = "LISTING_AUDIT"
    audit = _audit(payload, res)
    parsed = model_json(res.get("model"))
    rows, ranked_by = _ranked(audit["rows"], parsed.get("rank") if parsed is not None else None)
    summary = clean_text(parsed.get("summary"), 300) if parsed is not None else None
    if summary is not None and has_banned_claim(summary):
        summary = None
    ready = ledger_ready(res.get("ledger"))
    observed: list[dict[str, Any]] = []
    for name in ("place", "site"):
        got = observation(res.get(name))
        if got is not None:
            observed.extend(observed_entries(got[0], got[1]))
    index = evidence_index(observed, ledger_group(res.get("ledger"), "results"))
    prediction = None
    if parsed is not None and ready:
        prediction = checked_prediction(
            parsed.get("prediction"), index, METRICS, UNITS, HORIZON_DAYS, SKILL_ID, _AUDIT, str(len(rows))
        )
    finding = _audit_finding(audit, res, rows, ranked_by, "AUDIT", summary)
    proposals = [*([prediction] if prediction else []), finding]
    lessons, withheld = lesson_proposals(parsed, res, SKILL_ID) if parsed is not None else ([], [])
    proposals.extend(lessons)
    message = _audit_message(audit, res, prediction is None)
    status = "COMPLETE" if parsed is not None else "PARTIAL"
    return result_body(kind, status, proposals, finding["payload"]["limitations"], message, withheld), []


# ------------------------------------------------------------------------------------------------ the corrections
def _confirmed_listings(payload: Mapping[str, Any], res: Results) -> dict[str, str]:
    """The listings the owner confirmed (by lower-case name): her own Google listing and site, and the directories she named."""
    named = {str(entry["value"]).casefold(): plain(entry["value"], 60) for entry in _owner_directories(res)}
    audited = {row["listing"] for row in payload["auditRows"] if row["observationId"]}
    return {**{listing: listing for listing in ("google", "site") if listing in audited}, **named}


def _gate_prepare(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "LISTING_CORRECTIONS"
    denied = scope_denied(kind, res) or _gate_master(kind, res)
    if denied is not None:
        return denied
    decision = credit_decision(res.get("credit"))
    return None if decision == "PROCEED" else cost_not_cleared(kind, decision, [])


def _text_prepare(payload: dict[str, Any], res: Results) -> str:
    rows = [{"rowId": row["rowId"], "listing": row["listing"], "field": row["field"]} for row in payload["auditRows"]]
    return f"operation=PREPARE_LISTING_CORRECTIONS\n{json.dumps(rows)}"


def _instruction(raw: Any) -> tuple[str | None, str | None]:
    """Model text for one correction, or the code that withholds it: no credential and no account creation, ever."""
    if raw is None:
        return None, None
    text = clean_text(raw, 300)
    if text is None or has_banned_claim(text):
        return None, "instruction_invalid"
    try:
        refuse_credentials({"text": text})
    except CredentialInArgsError:
        return None, "credential_refused"
    if _ACCOUNT_CREATION.search(text):
        return None, "account_creation_refused"
    return text, None


def _build_prepare(payload: dict[str, Any], res: Results) -> Built:
    kind = "LISTING_CORRECTIONS"
    master = _master(res)
    confirmed = _confirmed_listings(payload, res)
    parsed = model_json(res.get("model"))
    raw_by_row: dict[str, Any] = {}
    raw_corrections = parsed.get("corrections") if parsed is not None else None
    for raw in raw_corrections if isinstance(raw_corrections, list) else []:
        if isinstance(raw, Mapping):
            raw_by_row[str(raw.get("rowId"))] = raw.get("text")
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for row in payload["auditRows"]:
        field, listing = row["field"], row["listing"]
        entry = master.get(field)
        code: str | None = None
        if field in LEGAL_FIELDS:
            code = "legal_field_refused"
        elif listing.casefold() not in confirmed:
            code = "listing_unconfirmed"
        elif entry is None or not row["observationId"]:
            code = "master_value_missing"
        instruction, refusal = _instruction(raw_by_row.get(row["rowId"]))
        code = code or refusal
        if code is not None or entry is None:
            withheld.append({"code": code or "master_value_missing"})
            continue
        value = plain(entry["value"], 200)
        proposals.append(
            {
                "proposalKey": _key("content", SKILL_ID, "correction", row["rowId"], value),
                "kind": "CONTENT",
                "title": f"Correct {field} on {listing}",
                "body": f"{instruction}\n{value}" if instruction else value,
                "payload": {
                    "type": "LISTING_CORRECTION",
                    "rowId": row["rowId"],
                    "listing": listing,
                    "field": field,
                    "before": row["found"],
                    "value": value,
                    "masterFactId": entry["id"],
                    "observationId": row["observationId"],
                    "instruction": instruction,
                    "interface": "NONE",
                    "submission": "NONE",
                    "accountOwner": "OWNER",
                },
            }
        )
    raw_checklist = parsed.get("checklist", []) if parsed is not None else []
    for raw in raw_checklist if isinstance(raw_checklist, list) else []:
        name = raw.get("listing") if isinstance(raw, Mapping) else None
        if not isinstance(name, str) or name.casefold() not in confirmed:
            withheld.append({"code": "listing_unconfirmed"})
    warning, _refusal = _instruction(parsed.get("warning") if parsed is not None else None)
    listings = sorted(confirmed.values())
    checklist = finding_proposal(
        "LISTING_CHECKLIST",
        "Manual claim checklist",
        "Each account is yours; you sign in and you make each change.",
        "CHECKLIST",
        SKILL_ID,
        ",".join(listings),
        items=[
            {"listing": listing, "accountOwner": "OWNER", "interface": "NONE", "steps": list(CHECKLIST_STEPS)}
            for listing in listings
        ],
        salesCallWarning={"code": "warning.directory_sales_calls", "text": warning},
        ownerOwnsEveryAccount=True,
        submission="NONE",
        limitations=["no_directory_interface"],
    )
    proposals.append(checklist)
    message = owner_message(
        observed=[item("corrections.ready")],
        unknown=[item("nei.directories_not_observable", {"count": len(UNREADABLE_DIRECTORIES)})],
        next_step=item("corrections.review"),
        evidence_refs=[row["observationId"] for row in payload["auditRows"] if row["observationId"]],
    )
    status = "COMPLETE" if len(proposals) > 1 else "PARTIAL"
    checks = [[position, entry["body"]] for position, entry in enumerate(proposals) if entry["kind"] == "CONTENT"]
    return result_body(kind, status, proposals, ["no_directory_interface"], message, withheld), checks


def _flow(
    operation: str,
    validate: Callable[[dict[str, Any]], dict[str, Any]],
    reads: Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], dict[str, str]]],
    gate: Callable[[dict[str, Any], Results], dict[str, Any] | None],
    model_text: Callable[[dict[str, Any], Results], str],
    build: Callable[[dict[str, Any], Results], Built],
) -> tuple[Direct, Steps]:
    kind = "LISTING_CORRECTION"
    flow = Flow(SKILL_ID, operation, DECLARED[operation], validate, reads, gate, model_text, build, policy_kind=kind)
    return make_flow(flow)


_AUDIT_FLOW = _flow(_AUDIT, _validate_audit, _reads_audit, _gate_audit, _text_audit, _build_audit)
_PREPARE_FLOW = _flow(_PREPARE, _validate_prepare, _reads_prepare, _gate_prepare, _text_prepare, _build_prepare)

OPERATIONS: dict[tuple[str, str], Direct] = {(SKILL_ID, _AUDIT): _AUDIT_FLOW[0], (SKILL_ID, _PREPARE): _PREPARE_FLOW[0]}
STEPPED_OPERATIONS: dict[tuple[str, str], Steps] = {(SKILL_ID, _AUDIT): _AUDIT_FLOW[1], (SKILL_ID, _PREPARE): _PREPARE_FLOW[1]}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, _AUDIT): {"FINDING": "LISTING_AUDIT", "PREDICTION": "PREDICTION_RANGE", "LESSON": "LEDGER_LESSON"},
    (SKILL_ID, _PREPARE): {"CONTENT": "LISTING_CORRECTION", "FINDING": "LISTING_CHECKLIST"},
}
