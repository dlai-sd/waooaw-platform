"""Skill 19, multi-location management: per-location facts, scorecard and read-back. One location per proposal, never mixed."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §2 to §7 and §10 of Skill 19 (SK-19-R001 to R015)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R130 to WC217-R144
# Constitutional basis: C-034, C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from contracts.cde.foundation import CdeDenied, CdeReason

from .operating_scale import LocationBinding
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
    ledger_ready,
    ledger_request,
    model_json,
    not_ready,
    payload_language,
    pinned_layers,
    result_body,
)
from .skills import SkillInputDenied

SKILL_ID = "MULTI_LOCATION_OPERATIONS"
L4_LAYER = "skill_multi_location@1"
HORIZON_DAYS = 30
METRICS = ("location_consistency",)
UNITS = frozenset({"percent"})
# Record section 1.6: the core facts a location is checked on, and the four that make a location "consistent" (LD).
CORE_FIELDS = ("name", "address", "phone", "hours", "category", "services", "website")
CONSISTENT_FIELDS = ("name", "phone", "address", "hours")
ASK_FIELDS = ("hours", "phone", "address")
# One step carries at most eight requests: the ledger, the context, the estimate and five reads.
MAX_READS = 5
MAX_LOCATIONS = 50
GOOGLE_RESULTS = {
    "state": "NOT_OBSERVED",
    "measures": ["calls", "directions", "searches"],
    "baseline": "OWN_LOCATION",
    "rankedAgainstOthers": False,
    "reason": "google_access_not_approved",
}
_REFUSALS = {
    CdeReason.AUTHORITY_DENIED: "location_not_approved",
    CdeReason.STOPPED: "location_stopped",
    CdeReason.NOT_ACCESSIBLE: "account_mismatch",
}
_CHECK, _SCORECARD, _REVIEW = "CHECK_LOCATION_FACTS", "BUILD_LOCATION_SCORECARD", "REVIEW_LOCATION_RESULTS"
DECLARED: dict[str, dict[str, bool]] = {
    _CHECK: {"ledger.read": False, "context.read": True, "credit.estimate": True, "llm.complete": False},
    _SCORECARD: {
        "ledger.read": False,
        "context.read": True,
        "observe.read": False,
        "credit.estimate": True,
        "llm.complete": True,
    },
    _REVIEW: {"ledger.read": True, "context.read": True, "credit.estimate": True, "llm.complete": True},
}


# ------------------------------------------------------------------------------------------------ the definition of consistency
def _norm(field: str, value: Any) -> str:
    text = " ".join(str(value).casefold().split())
    if field == "phone":
        return re.sub(r"\D", "", text)[-10:]
    if field == "website":
        return re.sub(r"^https?://(www\.)?", "", text).rstrip("/")
    return re.sub(r"[^\w ]", "", text)


def location_consistency(brand: Mapping[str, str], overrides: Mapping[str, str], public: Mapping[str, str]) -> dict[str, Any]:
    """Per location: matching core facts over checkable core facts. A recorded override replaces the brand value, so it is
    never counted as an inconsistency; a fact missing on either side is not checkable. "Consistent" needs name, phone,
    address and hours all matching (launch default)."""
    expected = {**brand, **overrides}
    fields = {
        field: _norm(field, expected[field]) == _norm(field, public[field])
        for field in CORE_FIELDS
        if field in expected and field in public
    }
    matching = sum(1 for same in fields.values() if same)
    checkable = len(fields)
    return {
        "matching": matching,
        "checkable": checkable,
        "percent": round(100 * matching / checkable) if checkable else None,
        "consistent": all(fields.get(field) is True for field in CONSISTENT_FIELDS) if checkable else None,
        "fields": fields,
    }


def overall_consistency(per_location: Mapping[str, Mapping[str, Any]], locations: int) -> dict[str, Any]:
    """The mean over the locations that could be checked, shown with its coverage (locations checked over locations)."""
    percents = [entry["percent"] for entry in per_location.values() if entry["percent"] is not None]
    return {
        "percent": round(sum(percents) / len(percents), 1) if percents else None,
        "locationsChecked": len(percents),
        "locations": locations,
    }


# ------------------------------------------------------------------------------------------------ input
def _refs(value: Any, code: str) -> list[str]:
    if not isinstance(value, list) or len(value) > MAX_LOCATIONS:
        raise SkillInputDenied(code)
    refs = [clean_text(entry, 80) for entry in value]
    if not all(refs):
        raise SkillInputDenied(code)
    return [str(ref) for ref in dict.fromkeys(refs)]


def _validate_binding(raw: Any) -> dict[str, Any] | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping) or not isinstance(raw.get("accountByLocation", {}), Mapping):
        raise SkillInputDenied("DMA_LOCATIONS_INVALID")
    version = clean_text(raw.get("hierarchyVersion"), 40)
    if version is None:
        raise SkillInputDenied("DMA_LOCATIONS_INVALID")
    accounts = {str(name): str(value) for name, value in raw.get("accountByLocation", {}).items()}
    return {
        "hierarchyVersion": version,
        "approvedLocations": _refs(raw.get("approvedLocations", []), "DMA_LOCATIONS_INVALID"),
        "stoppedLocations": _refs(raw.get("stoppedLocations", []), "DMA_LOCATIONS_INVALID"),
        "accountByLocation": accounts,
    }


def _validate_locations(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or len(raw) > MAX_LOCATIONS:
        raise SkillInputDenied("DMA_LOCATIONS_INVALID")
    found = []
    for entry in raw:
        reference = clean_text(entry.get("locationRef"), 80) if isinstance(entry, Mapping) else None
        if reference is None:
            raise SkillInputDenied("DMA_LOCATIONS_INVALID")
        place = clean_text(entry.get("placeRef"), 120) if entry.get("placeRef") is not None else None
        found.append({"locationRef": reference, "placeRef": place})
    return found


def _validate_owner_facts(raw: Any) -> list[dict[str, str]]:
    if not isinstance(raw, list) or len(raw) > 4 * MAX_LOCATIONS:
        raise SkillInputDenied("DMA_LOCATIONS_FACTS_INVALID")
    found = []
    for entry in raw:
        reference = clean_text(entry.get("locationRef"), 80) if isinstance(entry, Mapping) else None
        value = clean_text(entry.get("value"), 200) if isinstance(entry, Mapping) else None
        if reference is None or value is None or entry.get("field") not in CORE_FIELDS:
            raise SkillInputDenied("DMA_LOCATIONS_FACTS_INVALID")
        found.append({"locationRef": reference, "field": str(entry["field"]), "value": value})
    return found


def _validate(payload: dict[str, Any], operation: str) -> dict[str, Any]:
    clean: dict[str, Any] = {"toolResults": payload["toolResults"]} if "toolResults" in payload else {}
    clean["operation"] = operation
    clean["language"] = payload_language(payload)
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
    clean["contextRefs"] = context_refs(payload)
    clean["locationBinding"] = _validate_binding(payload.get("locationBinding"))
    clean["accountRef"] = clean_text(payload.get("accountRef"), 80) if payload.get("accountRef") is not None else None
    clean["locations"] = _validate_locations(payload.get("locations", []))
    requested = payload.get("requestedLocations")
    clean["requestedLocations"] = _refs(requested, "DMA_LOCATIONS_INVALID") if requested is not None else None
    clean["ownerFacts"] = _validate_owner_facts(payload.get("ownerFacts", []))
    as_of = payload.get("asOf")
    try:
        clean["asOf"] = date.fromisoformat(as_of).isoformat() if isinstance(as_of, str) else None
    except ValueError:
        clean["asOf"] = None
    if operation == _CHECK and clean["asOf"] is None:
        raise SkillInputDenied("DMA_LOCATIONS_DATE_REQUIRED")
    if clean["locationBinding"] is not None and clean["accountRef"] is None:
        raise SkillInputDenied("DMA_LOCATIONS_ACCOUNT_REQUIRED")
    return clean


def _validate_check(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _CHECK)


def _validate_scorecard(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _SCORECARD)


def _validate_review(payload: dict[str, Any]) -> dict[str, Any]:
    return _validate(payload, _REVIEW)


# ------------------------------------------------------------------------------------------------ the location scope
def _binding(payload: Mapping[str, Any]) -> LocationBinding:
    raw = payload["locationBinding"]
    return LocationBinding(
        raw["hierarchyVersion"],
        frozenset(raw["approvedLocations"]),
        frozenset(raw["stoppedLocations"]),
        dict(raw["accountByLocation"]),
    )


def _refuse(kind: str, reason: str, location: str | None = None) -> dict[str, Any]:
    params = {"reason": reason, **({"locationRef": location} if location else {})}
    return result_body(kind, "NOT_READY", [], [reason], owner_message(unknown=[item("location.refused", params)]))


def _scope(kind: str, payload: Mapping[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """The list gate and the location gate. A request that names a location outside the approved set, a stopped one or
    one under another account is refused through `LocationBinding.require_action`; otherwise the acting set is returned."""
    raw = payload["locationBinding"]
    if raw is None or not raw["approvedLocations"]:
        return not_ready(kind, "no_locations_list", "ask.location_list"), []
    if len(raw["approvedLocations"]) < 2:
        return not_ready(kind, "single_location", "ask.location_list"), []
    binding = _binding(payload)
    requested = payload["requestedLocations"]
    named = requested if requested is not None else [entry["locationRef"] for entry in payload["locations"]]
    if requested is None and not named:
        named = sorted(binding.approved_locations)
    acting: list[str] = []
    for reference in named:
        try:
            binding.require_action(reference, payload["accountRef"])
        except CdeDenied as denied:
            if requested is not None:
                return _refuse(kind, _REFUSALS.get(denied.reason, "location_not_approved"), reference), []
            continue
        acting.append(reference)
    return None, sorted(dict.fromkeys(acting))


def _acting(payload: Mapping[str, Any]) -> list[str]:
    return _scope("", payload)[1]


def _place_of(payload: Mapping[str, Any], reference: str) -> str | None:
    return next((entry["placeRef"] for entry in payload["locations"] if entry["locationRef"] == reference), None)


# ------------------------------------------------------------------------------------------------ reads
def _context_ledger(request: Request, ledger_required: bool, units: Mapping[str, int]) -> list[dict[str, Any]]:
    return [
        ledger_request(request, SKILL_ID, ledger_required),
        context_request(request, ["facts", "connections"]),
        credit_units_request(request, units),
    ]


def _reads_plain(
    payload: dict[str, Any], request: Request, *, ledger_required: bool
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _scope("", payload)[0] is not None:
        return [], {}
    requests = _context_ledger(request, ledger_required, {"model.mid": 1})
    return requests, {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}


def _reads_check(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return _reads_plain(payload, request, ledger_required=False)


def _reads_review(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    return _reads_plain(payload, request, ledger_required=True)


def _readable(payload: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The acting locations that have a place reference, at most five a step; the rest stay in `missingLocations`."""
    found = [(reference, place) for reference in _acting(payload) if (place := _place_of(payload, reference))]
    return found[:MAX_READS]


def _reads_scorecard(payload: dict[str, Any], request: Request) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _scope("", payload)[0] is not None:
        return [], {}
    readable = _readable(payload)
    requests = _context_ledger(request, False, {"observation.read.google_place": len(readable), "model.mid": 1})
    ids = {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}
    for number, (reference, place) in enumerate(readable):
        requests.append(observe_request(request, SOURCE_PLACE, "placeId", place, "listing_basics", f"o{number}"))
        ids[f"obs:{reference}"] = requests[-1]["id"]
    return requests, ids


# ------------------------------------------------------------------------------------------------ owner facts and public facts
def _owner_values(res: Results) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, dict[str, Any]]]]:
    """The facts the owner gave with evidence: brand level, and per location (a location override replaces the brand value)."""
    brand: dict[str, dict[str, Any]] = {}
    local: dict[str, dict[str, dict[str, Any]]] = {}
    for entry in entries(res.get("context"), "facts"):
        key = entry.get("key")
        if key not in CORE_FIELDS or evidence_of(entry) is None or not str(entry.get("value", "")).strip():
            continue
        reference = entry.get("locationRef")
        if isinstance(reference, str) and reference:
            local.setdefault(reference, {})[str(key)] = entry
        else:
            brand[str(key)] = entry
    return brand, local


def _location_rows(
    reference: str, res: Results, facts: Mapping[str, Mapping[str, Any]], observed_at: str
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    brand, local = _owner_values(res)
    mine = local.get(reference, {})
    public = {
        field: str(fact["value"])
        for field, fact in facts.items()
        if field in CORE_FIELDS and isinstance(fact.get("value"), str) and fact["value"].strip()
    }
    consistency = location_consistency(
        {field: str(entry["value"]) for field, entry in brand.items()},
        {field: str(entry["value"]) for field, entry in mine.items()},
        public,
    )
    rows = []
    for field in CORE_FIELDS:
        owner = mine.get(field) or brand.get(field)
        if owner is None and field not in public:
            continue
        evidence = evidence_of(owner) if owner is not None else None
        rows.append(
            {
                "field": field,
                "ownerValue": plain(owner["value"], 200) if owner is not None else None,
                "publicValue": plain(public[field], 200) if field in public else None,
                "match": consistency["fields"].get(field),
                "ownerFactId": evidence["id"] if evidence else None,
                "observationId": str(facts[field]["evidence"]) if field in public else None,
                "provenance": {
                    "owner": evidence["provenance"] if evidence else None,
                    "public": "OBSERVED" if field in public else None,
                },
                "observedAt": observed_at if field in public else (evidence["observedAt"] if evidence else None),
                "override": bool(owner is not None and field in mine and owner.get("override") is True),
            }
        )
    return rows, consistency


def _scorecard(payload: Mapping[str, Any], res: Results) -> dict[str, Any]:
    """Each acting location, read or not: its rows and consistency, or why it is missing. A missing one is never zero."""
    readable = {reference for reference, _place in _readable(payload)}
    locations: dict[str, dict[str, Any]] = {}
    for reference in _acting(payload):
        place = _place_of(payload, reference)
        if reference not in readable:
            reason = "over_limit" if place else "no_place_ref"
            locations[reference] = {"read": False, "reason": reason, "rows": [], "consistency": None, "observed": []}
            continue
        result = res.get(f"obs:{reference}")
        got = observation(result)
        if got is None:
            locations[reference] = {
                "read": False,
                "reason": error_of(result)[:60],
                "rows": [],
                "consistency": None,
                "observed": [],
            }
            continue
        rows, consistency = _location_rows(reference, res, got[0], got[1])
        locations[reference] = {
            "read": True,
            "reason": None,
            "rows": rows,
            "consistency": consistency,
            "observed": observed_entries(got[0], got[1]),
        }
    return locations


def _aggregate(payload: Mapping[str, Any], locations: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    binding = _binding(payload)
    values = {
        reference: (entry["consistency"]["percent"] if entry["consistency"] is not None else None)
        for reference, entry in locations.items()
    }
    values.update({reference: None for reference in binding.approved_locations if reference not in values})
    total = binding.aggregate(values)
    per_location = {reference: entry["consistency"] for reference, entry in locations.items() if entry["consistency"] is not None}
    return {
        "covered": total["covered"],
        "missingLocations": total["missingLocations"],
        "overall": overall_consistency(per_location, len(binding.approved_locations)),
    }


# ------------------------------------------------------------------------------------------------ proposals
def _with_scope(proposal: dict[str, Any], reference: str | None, approved: list[str] | None = None) -> dict[str, Any]:
    """Every proposal names exactly one location, or the explicit approved set."""
    if reference is not None:
        proposal["locationRef"] = reference
    else:
        proposal["locationRefs"] = list(approved or [])
    return proposal


def _digest(
    kind_name: str, state: str, payload_type: str, key_parts: tuple[str, ...], approved: list[str], **fields: Any
) -> dict[str, Any]:
    proposal = {
        "proposalKey": _key("digest", SKILL_ID, kind_name, *key_parts),
        "kind": "DIGEST",
        "title": kind_name.replace("_", " ").capitalize(),
        "body": "Read from this relationship's own records; a location with no read is listed, never counted as zero.",
        "payload": {"type": payload_type, "state": state, "locationRefs": approved, **fields},
    }
    return _with_scope(proposal, None, approved)


def _unknown_common(missing: int) -> list[dict[str, Any]]:
    unknown = [item("nei.location_google_results")]
    if missing:
        unknown.append(item("nei.missing_locations", {"count": missing}))
    return unknown


# ------------------------------------------------------------------------------------------------ CHECK_LOCATION_FACTS
def _gate_check(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "LOCATION_FACTS"
    refused, _acting_set = _scope(kind, payload)
    if refused is not None:
        return refused
    denied = scope_denied(kind, res)
    if denied is not None:
        return denied
    decision = credit_decision(res.get("credit"))
    return None if decision == "PROCEED" else cost_not_cleared(kind, decision, [])


def _text_check(payload: dict[str, Any], res: Results) -> str:
    return f"operation=CHECK_LOCATION_FACTS locations={len(_acting(payload))}"


def _build_check(payload: dict[str, Any], res: Results) -> Built:
    kind = "LOCATION_FACTS"
    acting = _acting(payload)
    parsed = model_json(res.get("model"))
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    given: set[tuple[str, str]] = set()
    for fact in payload["ownerFacts"]:
        if fact["locationRef"] not in acting:
            withheld.append({"code": "location_not_approved"})
            continue
        given.add((fact["locationRef"], fact["field"]))
        proposal = {
            "proposalKey": _key("profile", SKILL_ID, fact["locationRef"], fact["field"], fact["value"]),
            "kind": "PROFILE_LABEL",
            "title": f"{fact['field']} for {fact['locationRef']}",
            "body": fact["value"],
            "payload": {
                "type": "LOCATION_FACT_LABEL",
                "locationRef": fact["locationRef"],
                "field": fact["field"],
                "value": fact["value"],
                "provenance": "OWNER_SAID",
                "observedAt": payload["asOf"],
            },
        }
        proposals.append(_with_scope(proposal, fact["locationRef"]))
    brand, local = _owner_values(res)
    missing = [
        (reference, field)
        for reference in acting
        for field in ASK_FIELDS
        if (reference, field) not in given and field not in local.get(reference, {}) and field not in brand
    ]
    note = clean_text(parsed.get("note"), 300) if parsed is not None else None
    if note is not None and has_banned_claim(note):
        note = None
    proposals.append(
        _digest(
            "location_facts_check",
            "ASK",
            "LOCATION_CHANGE_REQUEST",
            (payload["asOf"], ",".join(acting)),
            acting,
            request="ANYTHING_CHANGED",
            missingFacts=[{"locationRef": reference, "field": field} for reference, field in missing],
            note=note,
        )
    )
    ask = item("ask.location_fact", {"locationRef": missing[0][0], "field": missing[0][1]}) if missing else None
    message = owner_message(
        observed=[item("facts.recorded", {"count": len(proposals) - 1})] if len(proposals) > 1 else [],
        unknown=[item("nei.location_google_results")],
        ask=ask or item("ask.anything_changed"),
        next_step=item("facts.review") if len(proposals) > 1 else None,
    )
    return result_body(kind, "COMPLETE", proposals, [], message, withheld), []


# ------------------------------------------------------------------------------------------------ BUILD_LOCATION_SCORECARD
def _gate_scorecard(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "LOCATION_SCORECARD"
    refused, _acting_set = _scope(kind, payload)
    if refused is not None:
        return refused
    denied = scope_denied(kind, res)
    if denied is not None:
        return denied
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    locations = _scorecard(payload, res)
    if any(entry["read"] for entry in locations.values()):
        return None
    total = _aggregate(payload, locations)
    digest = _digest(
        "location_scorecard",
        "NOT_ENOUGH_INFORMATION",
        "LOCATION_BRAND_DIGEST",
        ("none",),
        sorted(_binding(payload).approved_locations),
        covered=total["covered"],
        missingLocations=total["missingLocations"],
        overall=total["overall"],
        googleResults=GOOGLE_RESULTS,
        limitations=["no_location_read"],
    )
    message = owner_message(unknown=[item("nei.not_enough_data"), *_unknown_common(len(total["missingLocations"]))])
    return result_body(kind, "PARTIAL", [digest], ["no_location_read"], message)


def _text_scorecard(payload: dict[str, Any], res: Results) -> str:
    locations = _scorecard(payload, res)
    body = {
        reference: [{"field": row["field"], "match": row["match"]} for row in entry["rows"]]
        for reference, entry in locations.items()
        if entry["read"]
    }
    return f"operation=BUILD_LOCATION_SCORECARD\n{json.dumps(body)}"


def _weakest(locations: Mapping[str, Mapping[str, Any]]) -> str | None:
    """The lowest checkable consistency (ties by reference) that has a difference to fix; None when nothing lags."""
    scored = [
        (entry["consistency"]["percent"], reference)
        for reference, entry in sorted(locations.items())
        if entry["consistency"] is not None
        and entry["consistency"]["percent"] is not None
        and entry["consistency"]["matching"] < entry["consistency"]["checkable"]
    ]
    return min(scored)[1] if scored else None


def _build_scorecard(payload: dict[str, Any], res: Results) -> Built:
    kind = "LOCATION_SCORECARD"
    locations = _scorecard(payload, res)
    acting = sorted(locations)
    total = _aggregate(payload, locations)
    approved = sorted(_binding(payload).approved_locations)
    parsed = model_json(res.get("model"))
    weakest = _weakest(locations)
    recommended = clean_text(parsed.get("recommendedChange"), 300) if parsed is not None else None
    if recommended is not None and has_banned_claim(recommended):
        recommended = None
    index = evidence_index(*[entry["observed"] for entry in locations.values()], ledger_group(res.get("ledger"), "results"))
    prior = [
        entry
        for entry in ledger_group(res.get("ledger"), "results")
        if entry.get("metric") == "location_consistency" and entry.get("locationRef") == weakest
    ]
    prediction = None
    if parsed is not None and weakest is not None and prior:
        prediction = checked_prediction(
            parsed.get("prediction"), index, METRICS, UNITS, HORIZON_DAYS, SKILL_ID, _SCORECARD, weakest
        )
    proposals: list[dict[str, Any]] = []
    if prediction is not None and weakest is not None:
        proposals.append(_with_scope(prediction, weakest))
    for reference in acting:
        entry = locations[reference]
        if not entry["read"]:
            continue
        consistency = entry["consistency"]
        finding = finding_proposal(
            "LOCATION_SCORECARD_ROW",
            f"Scorecard for {reference}",
            "Your confirmed facts beside what is public; a difference is shown and left for you to decide.",
            "SCORECARD",
            SKILL_ID,
            reference,
            locationRef=reference,
            rows=entry["rows"],
            consistency={key: consistency[key] for key in ("matching", "checkable", "percent", "consistent")},
            googleResults=GOOGLE_RESULTS,
            recommendedChange=recommended if reference == weakest else None,
            limitations=["results_not_observed", *([] if consistency["checkable"] else ["no_checkable_fact"])],
        )
        proposals.append(_with_scope(finding, reference))
    proposals.append(
        _digest(
            "location_scorecard",
            "SCORECARD",
            "LOCATION_BRAND_DIGEST",
            (",".join(acting), str(total["overall"]["percent"])),
            approved,
            covered=total["covered"],
            missingLocations=total["missingLocations"],
            overall=total["overall"],
            googleResults=GOOGLE_RESULTS,
            limitations=["results_not_observed"],
        )
    )
    unknown = _unknown_common(len(total["missingLocations"]))
    if prediction is None:
        unknown.append(item("nei.not_enough_data"))
    read = sum(1 for entry in locations.values() if entry["read"])
    message = owner_message(
        observed=[item("scorecard.ready", {"locations": len(approved), "read": read})],
        unknown=unknown,
        next_step=item("scorecard.review"),
        evidence_refs=[row["observationId"] for entry in locations.values() for row in entry["rows"] if row["observationId"]],
    )
    status = "COMPLETE" if parsed is not None else "PARTIAL"
    limitations = ["results_not_observed", *(["locations_over_limit"] if len(_acting(payload)) > MAX_READS else [])]
    output = result_body(kind, status, proposals, limitations, message)
    return output, []


# ------------------------------------------------------------------------------------------------ REVIEW_LOCATION_RESULTS
def _scorecard_results(res: Results) -> list[dict[str, Any]]:
    return [entry for entry in ledger_group(res.get("ledger"), "results") if entry.get("metric") == "location_consistency"]


def _earlier_picture(res: Results) -> bool:
    """Movement needs two scorecards: results from at least two different dates."""
    return len({str(entry.get("observedAt")) for entry in _scorecard_results(res)}) >= 2


def _gate_review(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "LOCATION_RESULTS"
    refused, acting = _scope(kind, payload)
    if refused is not None:
        return refused
    denied = scope_denied(kind, res)
    if denied is not None:
        return denied
    if not ledger_ready(res.get("ledger")) or not _earlier_picture(res):
        finding = finding_proposal(
            "LOCATION_REVIEW_FINDING",
            "Not enough data",
            "There is no earlier picture to compare with yet, so no movement is stated.",
            "NOT_ENOUGH_DATA",
            SKILL_ID,
            ",".join(acting),
            locationRefs=acting,
            movement=[],
            evidence=[],
            limitations=["no_earlier_picture"],
        )
        message = owner_message(unknown=[item("nei.not_enough_data"), item("nei.no_earlier_picture")])
        return result_body(kind, "PARTIAL", [_with_scope(finding, None, acting)], ["no_earlier_picture"], message)
    decision = credit_decision(res.get("credit"))
    return None if decision == "PROCEED" else cost_not_cleared(kind, decision, [])


def _movement(res: Results) -> list[dict[str, Any]]:
    """Per location, the earliest and the latest scorecard percent from the ledger, computed by code."""
    by_location: dict[str, list[dict[str, Any]]] = {}
    for entry in _scorecard_results(res):
        if isinstance(entry.get("locationRef"), str) and isinstance(entry.get("value"), (int, float)):
            by_location.setdefault(entry["locationRef"], []).append(entry)
    found = []
    for reference, group in sorted(by_location.items()):
        ordered = sorted(group, key=lambda entry: str(entry.get("observedAt")))
        if len(ordered) < 2:
            continue
        first, last = ordered[0], ordered[-1]
        found.append(
            {
                "locationRef": reference,
                "from": first["value"],
                "to": last["value"],
                "delta": last["value"] - first["value"],
                "fromId": first["id"],
                "toId": last["id"],
            }
        )
    return found


def _text_review(payload: dict[str, Any], res: Results) -> str:
    return f"operation=REVIEW_LOCATION_RESULTS\n{json.dumps(_movement(res))}"


def _build_review(payload: dict[str, Any], res: Results) -> Built:
    kind = "LOCATION_RESULTS"
    acting = _acting(payload)
    parsed = model_json(res.get("model"))
    index = evidence_index(ledger_group(res.get("ledger"), "results"), ledger_group(res.get("ledger"), "lessons"))
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw = parsed.get("finding") if parsed is not None else None
    title = clean_text(raw.get("title"), 160) if isinstance(raw, Mapping) else None
    body = clean_text(raw.get("body"), 400) if isinstance(raw, Mapping) else None
    evidence = cited_ids(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
    if title and body and evidence and not has_banned_claim(title, body):
        finding = finding_proposal(
            "LOCATION_REVIEW_FINDING",
            title,
            body,
            "RESULTS",
            SKILL_ID,
            title,
            locationRefs=acting,
            movement=_movement(res),
            evidence=evidence,
            limitations=["results_not_observed"],
        )
        proposals.append(_with_scope(finding, None, acting))
    elif parsed is not None:
        withheld.append({"code": "evidence_missing"})

    def location_of(lesson: Mapping[str, Any]) -> str | None:
        reference = lesson.get("locationRef")
        return reference if isinstance(reference, str) and reference in acting else None

    lessons, lesson_withheld = lesson_proposals(parsed, res, SKILL_ID, location_of) if parsed is not None else ([], [])
    proposals.extend(lessons)
    message = owner_message(
        observed=[item("results.read", {"count": len(proposals)})] if proposals else [],
        unknown=[item("nei.location_google_results")] if proposals else [item("nei.nothing_to_keep")],
        next_step=item("results.review") if proposals else None,
        evidence_refs=list(index)[:20],
    )
    status = "COMPLETE" if proposals else "PARTIAL"
    return result_body(kind, status, proposals, ["results_not_observed"], message, [*withheld, *lesson_withheld]), []


def _flow(
    operation: str,
    validate: Callable[[dict[str, Any]], dict[str, Any]],
    reads: Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], dict[str, str]]],
    gate: Callable[[dict[str, Any], Results], dict[str, Any] | None],
    model_text: Callable[[dict[str, Any], Results], str],
    build: Callable[[dict[str, Any], Results], Built],
) -> tuple[Direct, Steps]:
    return make_flow(Flow(SKILL_ID, operation, DECLARED[operation], validate, reads, gate, model_text, build))


_CHECK_FLOW = _flow(_CHECK, _validate_check, _reads_check, _gate_check, _text_check, _build_check)
_SCORECARD_FLOW = _flow(_SCORECARD, _validate_scorecard, _reads_scorecard, _gate_scorecard, _text_scorecard, _build_scorecard)
_REVIEW_FLOW = _flow(_REVIEW, _validate_review, _reads_review, _gate_review, _text_review, _build_review)

MULTI = ((_CHECK, _CHECK_FLOW), (_SCORECARD, _SCORECARD_FLOW), (_REVIEW, _REVIEW_FLOW))
OPERATIONS: dict[tuple[str, str], Direct] = {(SKILL_ID, name): flow[0] for name, flow in MULTI}
STEPPED_OPERATIONS: dict[tuple[str, str], Steps] = {(SKILL_ID, name): flow[1] for name, flow in MULTI}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, _CHECK): {"PROFILE_LABEL": "LOCATION_FACT_LABEL", "DIGEST": "LOCATION_CHANGE_REQUEST"},
    (SKILL_ID, _SCORECARD): {
        "FINDING": "LOCATION_SCORECARD_ROW",
        "DIGEST": "LOCATION_BRAND_DIGEST",
        "PREDICTION": "PREDICTION_RANGE",
    },
    (SKILL_ID, _REVIEW): {"FINDING": "LOCATION_REVIEW_FINDING", "LESSON": "LEDGER_LESSON"},
}
