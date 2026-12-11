"""Skill AVL, availability and travel planner: the owner's hours and buffers as facts, and a week of appointment slots worked out in code, not by a model."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §6 Skill AVL (SK-AVL-R001 to SK-AVL-R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R187 to WC217-R199
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_wave3_common import (
    Results,
    clean_text,
    context_refs,
    context_request,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    evidence_of,
    finding_proposal,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    payload_language,
    pinned_layers,
    result_body,
)
from .skill_wave4f_common import (
    E4_PACK,
    ask_unless_known,
    build_index,
    checked_message,
    claim_hit,
    executor_needed,
    fact_keys,
    gate_result,
    guard_payload,
    owner_numbers,
    prediction_for,
    review_result,
    stepped_checked,
    text_figures,
    tool_ids,
)
from .skills import SkillInputDenied

SKILL_ID = "AVAILABILITY_AND_TRAVEL_PLANNER"
L4_LAYER = "skill_availability_planner@1"
HORIZON_DAYS = 30
METRICS = ("slots_kept", "double_bookings_avoided")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
GRID_MINUTES = 15
MAX_SLOTS = 40
MAX_BUFFER_MINUTES = 240
_KEEP = ("toolResults",)
_CLOCK = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
Interval = tuple[int, int]


def _minutes(value: Any) -> int | None:
    match = _CLOCK.fullmatch(value) if isinstance(value, str) else None
    return int(match.group(1)) * 60 + int(match.group(2)) if match else None


def _clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def _whole(value: Any, low: int, high: int) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else None


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_AVL_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        if operation == "PROPOSE_SLOTS":
            try:
                clean["weekStart"] = date.fromisoformat(str(payload.get("weekStart"))).isoformat()
            except ValueError as error:
                raise SkillInputDenied("DMA_AVL_WEEK_INVALID") from error
            if _instant(payload.get("asOf")) is None:
                raise SkillInputDenied("DMA_AVL_AS_OF_INVALID")
            clean["asOf"] = payload["asOf"]
        return clean

    return validate


def _model_fields(info: dict[str, str]) -> dict[str, str]:
    return {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}


def _no_texts(payload: dict[str, Any], pending: dict[str, Any]) -> dict[str, str]:
    return {}


def _no_finalize(payload: dict[str, Any], pending: dict[str, Any], checked: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    raise AssertionError("this operation has no second step")


# ------------------------------------------------------------------------------------------------ the owner's facts
def owner_availability(res: Results) -> dict[str, Any]:
    """The availability facts the owner gave, checked: hours per day, breaks, a buffer per area, places, slot length, told bookings.

    A fact without provenance and a date, or with a malformed value, is listed as invalid and never used.
    """
    found: dict[str, Any] = {
        "hours": {}, "breaks": [], "buffers": {}, "places": {}, "length": None, "bookings": [], "invalid": [],
        "noBreaks": False, "evidence": {}, "keys": set(),
    }  # fmt: skip
    for entry in entries(res.get("context"), "facts"):
        key, evidence = entry.get("key"), evidence_of(entry)
        if evidence is None or not isinstance(key, str):
            continue
        ident, valid = str(entry["id"]), True
        start, end = _minutes(entry.get("start")), _minutes(entry.get("end"))
        area = clean_text(entry.get("area"), 80) if entry.get("area") is not None else None
        if key == "weekly_hours":
            valid = entry.get("day") in DAYS and start is not None and end is not None and start < end
            if valid:
                found["hours"].setdefault(entry["day"], []).append((start, end, ident))
        elif key == "break":
            valid = entry.get("day") in (*DAYS, "daily") and start is not None and end is not None and start < end
            if valid:
                found["breaks"].append((entry["day"], start, end, ident))
        elif key == "travel_buffer":
            minutes = _whole(entry.get("minutes"), 0, MAX_BUFFER_MINUTES)
            valid = area is not None and minutes is not None
            if valid and area not in found["buffers"]:
                found["buffers"][area] = (minutes, ident)
        elif key == "place":
            days = entry.get("days")
            valid = area is not None and (days is None or (isinstance(days, list) and all(day in DAYS for day in days)))
            if valid and area not in found["places"]:
                found["places"][area] = (list(days) if days else None, ident)
        elif key == "slot_length":
            minutes = _whole(entry.get("minutes"), 5, 480)
            valid = minutes is not None
            if valid and found["length"] is None:
                found["length"] = (minutes, ident)
        elif key == "booking":
            booking = _booking(entry, ident, area)
            valid = booking is not None
            if booking is not None:
                found["bookings"].append(booking)
        elif key == "no_breaks":
            found["noBreaks"] = entry.get("value") in (True, "yes", "true")
        else:
            continue
        found["evidence"][ident] = evidence
        if valid:
            found["keys"].add(key)
        else:
            found["invalid"].append(ident)
    return found


def _booking(entry: Mapping[str, Any], ident: str, area: str | None) -> dict[str, Any] | None:
    try:
        day = date.fromisoformat(str(entry.get("date")))
    except ValueError:
        return None
    start, end = _minutes(entry.get("start")), _minutes(entry.get("end"))
    status = entry.get("status", "booked")
    if start is None or end is None or start >= end or status not in ("booked", "hold"):
        return None
    return {
        "id": ident,
        "date": day.isoformat(),
        "start": start,
        "end": end,
        "area": area,
        "status": status,
        "expiresAt": entry.get("expiresAt"),
    }


def classify_holds(
    bookings: list[dict[str, Any]], as_of: datetime
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, str]]]:
    """Blocking intervals, the holds to show and what is withheld: a hold with no expiry is never shown, an expired hold is no hold."""
    blocks: list[dict[str, Any]] = []
    holds: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for entry in bookings:
        if entry["status"] == "booked":
            blocks.append(entry)
            continue
        expiry = _instant(entry["expiresAt"])
        if expiry is None:
            withheld.append({"code": "hold_without_expiry"})
            blocks.append(entry)
        elif expiry <= as_of:
            withheld.append({"code": "hold_expired"})
        else:
            blocks.append(entry)
            holds.append(entry)
    return blocks, holds, withheld


def _clash(start: int, end: int, others: list[Interval], pad: int) -> bool:
    return any(start < other_end + pad and end > other_start - pad for other_start, other_end in others)


def build_slots(
    week_start: date, found: Mapping[str, Any], blocks: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[str]]:
    """The week's slots by plain arithmetic: inside the hours, outside breaks and told bookings, the area's buffer always added.

    Returns the slots and the areas left without a slot because the owner gave no buffer for them. A model is never consulted.
    """
    length = found["length"][0]
    slots: list[dict[str, Any]] = []
    without = [area for area in sorted(found["places"]) if area not in found["buffers"]]
    for offset in range(7):
        day = week_start + timedelta(days=offset)
        name = DAYS[day.weekday()]
        for start, end, _ in sorted(found["hours"].get(name, [])):
            for area in sorted(found["places"]):
                days, _place = found["places"][area]
                if area in without or (days is not None and name not in days):
                    continue
                buffer = found["buffers"][area][0]
                breaks = [(first, last) for when, first, last, _ in found["breaks"] if when in (name, "daily")]
                told = [(block["start"], block["end"], block["area"]) for block in blocks if block["date"] == day.isoformat()]
                chosen = [
                    (slot["_start"], slot["_end"], slot["bufferMinutes"]) for slot in slots if slot["date"] == day.isoformat()
                ]
                cursor = start
                while cursor + length <= end and len(slots) < MAX_SLOTS:
                    stop = cursor + length
                    others = [
                        _clash(cursor, stop, [(first, last)], max(buffer, found["buffers"].get(where, (0,))[0] if where else 0))
                        for first, last, where in told
                    ]
                    nearby = [_clash(cursor, stop, [(first, last)], max(buffer, pad)) for first, last, pad in chosen]
                    if not _clash(cursor, stop, breaks, 0) and not any(others) and not any(nearby):
                        slots.append(
                            {
                                "date": day.isoformat(), "start": _clock(cursor), "end": _clock(stop), "area": area,
                                "bufferMinutes": buffer, "_start": cursor, "_end": stop,
                                "evidenceIds": _slot_evidence(found, name, start, end, area),
                            }
                        )  # fmt: skip
                        chosen.append((cursor, stop, buffer))
                        cursor = stop + buffer
                    else:
                        cursor += GRID_MINUTES
    clean = [{name: value for name, value in slot.items() if not name.startswith("_")} for slot in slots]
    return clean, without


def _slot_evidence(found: Mapping[str, Any], day: str, start: int, end: int, area: str) -> list[str]:
    hours = next(ident for first, last, ident in found["hours"][day] if (first, last) == (start, end))
    return list(dict.fromkeys([hours, found["places"][area][1], found["buffers"][area][1], found["length"][1]]))


# ------------------------------------------------------------------------------------------------ CAPTURE_AVAILABILITY
def _plan_capture(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, ["facts", "profile"])]
    return requests, tool_ids(requests)


def _standing_unknown() -> list[dict[str, Any]]:
    return [item("nei.calendar"), item("nei.travel_time")]


def _first_missing(found: Mapping[str, Any], for_slots: bool) -> tuple[str, dict[str, Any]] | None:
    """The first thing still needed, in the order the owner is asked: hours, places, a buffer per area, slot length, breaks."""
    if not found["hours"]:
        return "weekly_hours", {}
    if not found["places"]:
        return "place", {}
    open_areas = [area for area in sorted(found["places"]) if area not in found["buffers"]]
    if open_areas and (not for_slots or len(open_areas) == len(found["places"])):
        return "travel_buffer_area", {"area": open_areas[0]}
    if found["length"] is None:
        return "slot_length", {}
    if not for_slots and not found["breaks"] and not found["noBreaks"]:
        return "break", {}
    return None


def _label(field: str, value: dict[str, Any], evidence: Mapping[str, str], ident: str) -> dict[str, Any]:
    return {
        "proposalKey": _key("availability", field, ident),
        "kind": "PROFILE_LABEL",
        "title": field,
        "body": field,
        "payload": {
            "type": "AVAILABILITY_FACT_LABEL",
            "field": field,
            "value": value,
            "provenance": evidence["provenance"],
            "observedAt": evidence["observedAt"],
            "evidenceRefs": [ident],
        },
    }


def _assemble_capture(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "AVAILABILITY_CAPTURE"
    found = owner_availability(res)
    known = set(found["keys"])
    evidence = found["evidence"]
    labels: list[dict[str, Any]] = []
    for day, windows in sorted(found["hours"].items()):
        labels.extend(
            _label("weeklyHours", {"day": day, "start": _clock(s), "end": _clock(e)}, evidence[i], i) for s, e, i in windows
        )
    labels.extend(
        _label("breaks", {"day": d, "start": _clock(s), "end": _clock(e)}, evidence[i], i) for d, s, e, i in found["breaks"]
    )
    labels.extend(
        _label("travelBuffer", {"area": a, "minutes": m}, evidence[i], i) for a, (m, i) in sorted(found["buffers"].items())
    )
    labels.extend(_label("places", {"area": a}, evidence[i], i) for a, (_, i) in sorted(found["places"].items()))
    if found["length"] is not None:
        labels.append(_label("slotLength", {"minutes": found["length"][0]}, evidence[found["length"][1]], found["length"][1]))
    missing = _first_missing(found, False)
    refs = [label["payload"]["evidenceRefs"][0] for label in labels]
    unknown = [*_standing_unknown(), *([item("nei.availability_field", {"field": missing[0]})] if missing else [])]
    message = checked_message(
        known,
        observed=[item("availability.facts_read", {"count": len(labels)}, refs[:6])] if labels else [],
        unknown=unknown,
        ask=item(f"ask.{missing[0]}", missing[1]) if missing else None,
        next_step=item("availability.confirm") if labels else item("availability.tell_first_fact"),
        options=[item("option.confirm"), item("option.change")] if labels else [],
        evidence_refs=refs,
    )
    withheld = [{"code": "fact_invalid"} for _ in found["invalid"]]
    return result_body(
        kind, "PARTIAL" if missing or withheld else "COMPLETE", labels, ["calendar_not_visible"], message, withheld
    )


# ------------------------------------------------------------------------------------------------ PROPOSE_SLOTS
def _plan_slots(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        context_request(request, ["facts"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", f"operation=PROPOSE_SLOTS; weekStart={payload['weekStart']}"),
    ]
    return requests, tool_ids(requests)


def _assemble_slots(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "SLOT_PROPOSALS"
    found = owner_availability(res)
    known = set(found["keys"])
    missing = _first_missing(found, True)
    if missing is not None:
        reason = "buffer_area" if missing[0] == "travel_buffer_area" else missing[0]
        return gate_result(kind, f"{reason}_missing", item(f"ask.{missing[0]}", missing[1]), known)
    as_of = _instant(payload["asOf"])
    assert as_of is not None
    blocks, holds, withheld = classify_holds(found["bookings"], as_of)
    slots, without = build_slots(date.fromisoformat(payload["weekStart"]), found, blocks)
    # The model only words the plan; the slots above are already fixed and no model output can add or move one.
    parsed = model_json(res.get("model")) if credit_decision(res.get("credit")) == "PROCEED" else None
    info = model_info(res.get("model"))
    index = build_index(res, ("facts",))
    body = f"Slots for the week of {payload['weekStart']}."
    if parsed is not None:
        wording = clean_text(parsed.get("wording"), 300) if parsed.get("wording") is not None else None
        owned = owner_numbers(entries(res.get("context"), "facts"))
        if wording and not claim_hit(wording) and not any(figure not in owned for figure in text_figures(wording)):
            body = wording
    used = list(dict.fromkeys(ident for slot in slots for ident in slot["evidenceIds"]))
    used.extend(entry["id"] for entry in holds)
    evidence = [found["evidence"][ident] for ident in dict.fromkeys(used) if ident in found["evidence"]]
    prediction, why = prediction_for(
        parsed.get("prediction") if parsed else None, index, METRICS, HORIZON_DAYS, SKILL_ID, "PROPOSE_SLOTS",
        ledger_ready(res.get("ledger")), payload["weekStart"],
    )  # fmt: skip
    if why == "prediction_refused":
        withheld.append({"code": why})
    proposals: list[dict[str, Any]] = [prediction] if prediction else []
    limits = ["calendar_not_visible", "travel_time_unmeasured", "nothing_offered"]
    shown = [
        {
            "ref": e["id"],
            "date": e["date"],
            "start": _clock(e["start"]),
            "end": _clock(e["end"]),
            "area": e["area"],
            "expiresAt": e["expiresAt"],
        }
        for e in holds
    ]
    if slots:
        proposals.append(
            finding_proposal(
                "SLOT_PLAN", "Next week's slots", body, "PLAN", payload["weekStart"],
                weekStart=payload["weekStart"], slots=slots, holds=shown, bufferApplied=True, evidence=evidence,
                areasWithoutBuffer=without, limitations=limits, executorNeeded=executor_needed("booking.hold", E4_PACK),
                **_model_fields(info),
            )
        )  # fmt: skip
    else:
        proposals.append(
            finding_proposal(
                "AVAILABILITY_FINDING", "No slot fits", "No slot fits inside the hours, breaks and bookings given.", "NO_SLOTS",
                payload["weekStart"], evidence=evidence, limitations=limits, **_model_fields(info),
            )
        )  # fmt: skip
    ask = item("ask.travel_buffer_area", {"area": without[0]}) if without else ask_unless_known(known, "bookings_not_told")
    unknown = [*_standing_unknown(), item("limit.only_told_bookings")]
    if prediction is None:
        unknown.append(item("nei.prediction", {"reason": why}))
    refs = [entry["id"] for entry in evidence]
    observed = [item("availability.hours_known", {"days": len(found["hours"])}, refs[:3])] if refs else []
    if slots:
        observed.append(item("slots.planned", {"count": len(slots)}, refs[:3]))
    if found["bookings"]:
        observed.append(
            item("bookings.told", {"count": len(found["bookings"])}, [entry["id"] for entry in found["bookings"]][:6])
        )
    message = checked_message(
        known,
        observed=observed,
        unknown=unknown,
        ask=ask,
        next_step=item("slots.confirm_nothing_offered"),
        options=[item("option.confirm"), item("option.change"), item("option.skip")],
        evidence_refs=[*refs, *[entry["id"] for entry in found["bookings"]]],
    )
    return result_body(
        kind, "COMPLETE" if slots and not without and not withheld else "PARTIAL", proposals, limits, message, withheld
    )


# ------------------------------------------------------------------------------------------------ REVIEW_SLOT_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_SLOT_RESULTS"),
    ]
    return requests, tool_ids(requests)


def _assemble_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    return review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind="SLOT_RESULTS_REVIEW",
        finding_type="AVAILABILITY_FINDING",
        known=fact_keys(res.get("context")),
        ask_key="slots_kept_count",
        nei=["nei.calendar", "nei.travel_time", "nei.slot_events"],
    )


_CAPTURE, _CAPTURE_STEPS = stepped_checked(
    "CAPTURE_AVAILABILITY", _validate("CAPTURE_AVAILABILITY"), _plan_capture, _assemble_capture, _no_texts, _no_finalize
)
_SLOTS, _SLOTS_STEPS = stepped_checked(
    "PROPOSE_SLOTS", _validate("PROPOSE_SLOTS"), _plan_slots, _assemble_slots, _no_texts, _no_finalize
)
_REVIEW, _REVIEW_STEPS = stepped_checked(
    "REVIEW_SLOT_RESULTS", _validate("REVIEW_SLOT_RESULTS"), _plan_review, _assemble_review, _no_texts, _no_finalize
)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "CAPTURE_AVAILABILITY"): _CAPTURE,
    (SKILL_ID, "PROPOSE_SLOTS"): _SLOTS,
    (SKILL_ID, "REVIEW_SLOT_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "CAPTURE_AVAILABILITY"): _CAPTURE_STEPS,
    (SKILL_ID, "PROPOSE_SLOTS"): _SLOTS_STEPS,
    (SKILL_ID, "REVIEW_SLOT_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "CAPTURE_AVAILABILITY"): {"PROFILE_LABEL": "AVAILABILITY_FACT_LABEL"},
    (SKILL_ID, "PROPOSE_SLOTS"): {"FINDING": "SLOT_PLAN", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, "REVIEW_SLOT_RESULTS"): {"FINDING": "AVAILABILITY_FINDING", "LESSON": "LEDGER_LESSON"},
}
