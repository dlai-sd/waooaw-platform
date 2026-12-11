"""WC217 skill AVL (availability and travel planner): the three operations, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §10 of Skill AVL (SK-AVL-R001 to SK-AVL-R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R187 to WC217-R199
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
import inspect
import json
import re
from datetime import date
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from wave4f_replay import Wave4F, build_wave4f, codes, kinds, load, schema_path, walk

from digital_marketing import skill_availability
from digital_marketing.owner_message import OwnerMessageInvalidError, find_owner_prose, item, validate_owner_message
from digital_marketing.skill_availability import DAYS, OPERATIONS, SKILL_ID
from digital_marketing.skill_wave4f_common import checked_message
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

CAPTURE = "skill-avl-avl-day-1-capture.json"
WEEK = "skill-avl-avl-week-1-slots.json"
NO_BUFFER = "skill-avl-avl-area-without-buffer.json"
ALLOWED = {"PROFILE_LABEL", "FINDING", "PREDICTION", "LESSON"}
OPERATION_NAMES = {"CAPTURE_AVAILABILITY", "PROPOSE_SLOTS", "REVIEW_SLOT_RESULTS"}
THIN = {"status": "OK", "data": {"status": "not_enough_data"}}
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_slot_1", "provenance": "OBSERVED", "observedAt": "2026-12-01", "metric": "slots_kept", "value": 6}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_slot_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}
PREDICTION = {
    "metric": "slots_kept",
    "low": 5,
    "high": 8,
    "unit": "count",
    "confidence": "low",
    "horizonDays": 30,
    "basisIds": ["ledger_slot_1"],
}
# The slots the week 1 fixture must give: its hours, breaks, buffers, bookings and holds worked out by hand.
EXPECTED_SLOTS = [
    ("2026-12-14", "14:00", "15:00", "andheri"),
    ("2026-12-14", "15:30", "16:30", "andheri"),
    ("2026-12-14", "17:00", "18:00", "andheri"),
    ("2026-12-15", "10:00", "11:00", "andheri"),
    ("2026-12-15", "11:30", "12:30", "andheri"),
    ("2026-12-15", "16:30", "17:30", "andheri"),
    ("2026-12-16", "11:45", "12:45", "bandra"),
]
# Intervals that block time in the fixture (an expired hold is not one of them).
BLOCKS = [
    ("2026-12-14", "11:00", "12:00", "andheri"),
    ("2026-12-15", "15:00", "16:00", "andheri"),
    ("2026-12-16", "10:00", "11:00", "bandra"),
]


@pytest.fixture
def wave4f(monkeypatch: pytest.MonkeyPatch) -> Wave4F:
    return build_wave4f(monkeypatch)


def review_fixture(ledger: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "skillId": SKILL_ID,
        "operation": "REVIEW_SLOT_RESULTS",
        "payload": {"language": "en-IN", "domain": "beauty artist"},
        "toolResults": {
            "ledger.read": ledger or THIN,
            "context.read": {
                "status": "OK",
                "data": {
                    "goals": [
                        {
                            "id": "goal_slots",
                            "key": "goal",
                            "value": "no double bookings",
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-01",
                        }
                    ],
                    "facts": [
                        {
                            "id": "fact_len",
                            "key": "slot_length",
                            "minutes": 60,
                            "provenance": "OWNER_SAID",
                            "observedAt": "2026-12-01",
                        }
                    ],
                },
            },
            "credit.estimate": {"status": "OK", "data": {"decision": "PROCEED"}},
            "llm.complete": {
                "status": "OK",
                "data": {
                    "modelUsed": "mid-1",
                    "json": {
                        "finding": {"title": "Slots kept", "body": "Most slots were kept.", "evidenceIds": ["ledger_slot_1"]},
                        "lessons": [],
                    },
                },
            },
        },
    }


def everything() -> list[dict[str, Any]]:
    return [load(CAPTURE), load(WEEK), review_fixture()]


def facts_of(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = fixture["toolResults"]["context.read"]["data"]["facts"]
    return result


def model_json(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def plan(output: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = next(
        proposal["payload"] for proposal in output["proposals"] if proposal["payload"]["type"] == "SLOT_PLAN"
    )
    return payload


def slot_tuples(output: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    return [(slot["date"], slot["start"], slot["end"], slot["area"]) for slot in plan(output)["slots"]]


def denied(wave4f: Wave4F, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave4f.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def minutes(clock: str) -> int:
    hours, rest = clock.split(":")
    return int(hours) * 60 + int(rest)


def check_hard_limits(
    slots: list[dict[str, Any]], facts: list[dict[str, Any]], blocks: list[tuple[str, str, str, str]] = BLOCKS
) -> None:
    """An independent check of the plan: inside the hours, outside every break and booking, the area's buffer on every slot."""
    hours = {fact["day"]: (minutes(fact["start"]), minutes(fact["end"])) for fact in facts if fact["key"] == "weekly_hours"}
    breaks = [(fact["day"], minutes(fact["start"]), minutes(fact["end"])) for fact in facts if fact["key"] == "break"]
    buffers = {fact["area"]: fact["minutes"] for fact in facts if fact["key"] == "travel_buffer"}
    for slot in slots:
        day = DAYS[date.fromisoformat(slot["date"]).weekday()]
        start, end = minutes(slot["start"]), minutes(slot["end"])
        assert hours[day][0] <= start < end <= hours[day][1]
        assert all(end <= first or start >= last for when, first, last in breaks if when in (day, "daily"))
        assert slot["bufferMinutes"] == buffers[slot["area"]]
        for when, first, last, area in blocks:
            pad = max(buffers[slot["area"]], buffers.get(area, 0))
            if when == slot["date"]:
                assert end <= minutes(first) - pad or start >= minutes(last) + pad


def test_operations_declared(wave4f: Wave4F) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == OPERATION_NAMES
    for operation in OPERATION_NAMES:
        tools = set(wave4f.declarations.tools_for(SKILL_ID, "1.0.0", operation))
        assert "context.read" in tools and not {"observe.read", "contact.read"} & tools
        assert not {tool for tool in tools if tool.startswith("media.")}
        builder = ToolRequestBuilder(wave4f.declarations, SKILL_ID, "1.0.0", operation)
        for undeclared in ("observe.read", "media.render", "contact.read"):
            with pytest.raises(ToolNotDeclaredError):
                builder(undeclared, {}, "read", "not declared", False, "x")
    source = inspect.getsource(skill_availability)
    assert "SlotPlanner" not in source and "schedule_bookings" not in source
    assert not hasattr(skill_availability, "SlotPlanner")
    for fixture in everything():
        wave4f.run(fixture)
        assert "observe.read" not in wave4f.tools()


def test_unobservable_calendar_and_travel_say_nei(wave4f: Wave4F) -> None:
    named = [{"source": "calendar.google", "target": {"calendar": "x"}, "question": "busy_times"}]
    for fixture in everything():
        output = wave4f.run(fixture, observations=named)
        assert "observe.read" not in wave4f.tools()
        assert {"nei.calendar", "nei.travel_time"} <= set(codes(output, "unknown"))
    output = wave4f.run(load(WEEK))
    assert "limit.only_told_bookings" in codes(output, "unknown")
    assert {"calendar_not_visible", "travel_time_unmeasured"} <= set(plan(output)["limitations"])


def test_evidence_and_proposal_shape(wave4f: Wave4F) -> None:
    for fixture in everything():
        output = wave4f.run(fixture)
        assert output["sideEffects"] == [] and set(kinds(output)) <= ALLOWED
        assert not any(proposal.get("sideEffects") for proposal in output["proposals"])
    output = wave4f.run(load(WEEK))
    payload = plan(output)
    known = {entry["id"]: entry for entry in payload["evidence"]}
    assert payload["slots"] and all(entry["provenance"] and entry["observedAt"] for entry in known.values())
    for slot in payload["slots"]:
        assert slot["evidenceIds"] and set(slot["evidenceIds"]) <= set(known)
        assert any(known[ident]["provenance"] == "OWNER_SAID" for ident in slot["evidenceIds"])
    fixture = load(WEEK)
    next(entry for entry in facts_of(fixture) if entry["id"] == "fact_len").pop("provenance")
    output = wave4f.run(fixture)
    assert output["status"] == "NOT_READY" and output["limitations"] == ["slot_length_missing"] and output["proposals"] == []
    with pytest.raises(AdapterContractError) as error:
        wave4f.guard(
            Wave4F.envelope(SKILL_ID), {**wave4f.run(load(WEEK)), "proposals": [{"kind": "FINDING", "sideEffects": ["offer"]}]}
        )
    assert error.value.code == "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"


def test_prompt_layers_pinned_and_slots_deterministic(wave4f: Wave4F) -> None:
    fixture = load(WEEK)
    baseline = slot_tuples(wave4f.run(fixture))
    model = next(request for request in wave4f.requests if request["tool"] == "llm.complete")
    assert model["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_availability_planner@1"}
    assert denied(wave4f, fixture, promptLayers={"L4": "skill_availability_planner"}) == "prompt_version_unknown"
    assert denied(wave4f, fixture, promptLayers={"L1": "platform@1"}) == "prompt_layer_not_skill_owned"
    assert denied(wave4f, fixture, promptLayers={"L2": "platform@1"}) == "prompt_layer_not_skill_owned"
    variants = []
    louder = load(WEEK)
    model_json(louder)["wording"] = "Open until nine every night, every day."
    model_json(louder)["slots"] = [{"date": "2026-12-14", "start": "06:00", "end": "07:00", "area": "andheri"}]
    variants.append(louder)
    down = load(WEEK)
    down["toolResults"]["llm.complete"] = {"status": "FAILED", "errorCode": "model_down", "data": {}}
    variants.append(down)
    costly = load(WEEK)
    costly["toolResults"]["credit.estimate"] = {"status": "OK", "data": {"decision": "NEEDS_OWNER_YES"}}
    variants.append(costly)
    for variant in variants:
        assert slot_tuples(wave4f.run(variant)) == baseline
    assert baseline == EXPECTED_SLOTS


def test_prediction_only_with_baseline(wave4f: Wave4F) -> None:
    def slots(raw: dict[str, Any] | None, ledger: bool = True) -> dict[str, Any]:
        fixture = load(WEEK)
        if ledger:
            fixture["toolResults"]["ledger.read"] = LEDGER_READY
        model_json(fixture)["prediction"] = raw
        return wave4f.run(fixture)

    output = slots(PREDICTION)
    assert kinds(output) == ["PREDICTION", "FINDING"]
    payload = output["proposals"][0]["payload"]
    assert (payload["low"], payload["high"], payload["confidence"], payload["horizonDays"], payload["basis"]) == (
        5,
        8,
        "low",
        30,
        ["ledger_slot_1"],
    )
    for refused in ({**PREDICTION, "high": 5}, {**PREDICTION, "basisIds": []}, {**PREDICTION, "basisIds": ["fact_nobody_said"]}):
        output = slots(refused)
        assert "PREDICTION" not in kinds(output) and {"code": "prediction_refused"} in output["withheld"]
    output = slots(PREDICTION, ledger=False)
    assert kinds(output) == ["FINDING"]
    assert {"code": "nei.prediction", "params": {"reason": "no_baseline"}} in output["ownerMessage"]["unknown"]


def test_owner_message_closed_structure(wave4f: Wave4F) -> None:
    for fixture in everything():
        output = wave4f.run(fixture)
        message = output["ownerMessage"]
        assert validate_owner_message(message) == message
        assert message["nextStep"] is not None and (message["ask"] is None or isinstance(message["ask"], dict))
        assert find_owner_prose(output) == []
        said = [entry["code"] for group in ("observed", "unknown", "options") for entry in message[group]] + [
            message["nextStep"]["code"]
        ]
        assert not [code for code in said if re.search(r"offered|held|booked", code) and "nothing_offered" not in code]
    slots = wave4f.run(load(WEEK))
    assert codes(slots, "nextStep") == ["slots.confirm_nothing_offered"] and codes(slots, "ask") == ["ask.bookings_not_told"]
    assert codes(wave4f.run(load(CAPTURE)), "ask") == ["ask.slot_length"] and codes(wave4f.run(review_fixture()), "ask") == [
        "ask.slots_kept_count"
    ]
    with pytest.raises(OwnerMessageInvalidError):
        validate_owner_message({**slots["ownerMessage"], "ask": [item("ask.one_thing"), item("ask.another_thing")]})
    with pytest.raises(OwnerMessageInvalidError):
        checked_message({"slot_length"}, ask=item("ask.slot_length"), next_step=item("availability.confirm"))
    known = load(CAPTURE)
    facts_of(known).append(
        {"id": "fact_len", "key": "slot_length", "minutes": 45, "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}
    )
    assert wave4f.run(known)["ownerMessage"]["ask"] is None
    kept = review_fixture()
    facts_of(kept).append(
        {"id": "fact_kept", "key": "slots_kept_count", "value": 5, "provenance": "OWNER_SAID", "observedAt": "2026-12-08"}
    )
    assert wave4f.run(kept)["ownerMessage"]["ask"] is None


def test_review_not_enough_data(wave4f: Wave4F) -> None:
    output = wave4f.run(review_fixture())
    assert wave4f.steps[0][0]["tool"] == "ledger.read"
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "NOT_ENOUGH_DATA"
    assert "LESSON" not in kinds(output) and "nei.not_enough_data" in codes(output, "unknown")
    assert {"improved", "movement", "improvement"}.isdisjoint({key for key, _ in walk(output)})
    output = wave4f.run(review_fixture(LEDGER_READY))
    assert kinds(output) == ["FINDING"] and output["proposals"][0]["payload"]["state"] == "RESULTS"


def test_week_1_slots_replay(wave4f: Wave4F) -> None:
    fixture = load(WEEK)
    output = wave4f.run(fixture)
    payload = plan(output)
    assert slot_tuples(output) == EXPECTED_SLOTS and payload["bufferApplied"] is True
    check_hard_limits(payload["slots"], facts_of(fixture))
    assert output["status"] == "PARTIAL" and {"code": "hold_without_expiry"} in output["withheld"]
    assert "20:00" not in json.dumps(payload["slots"]) and "21:00" not in json.dumps(payload["slots"])
    assert payload["executorNeeded"]["operation"] == "booking.hold"
    assert {"calendar_not_visible", "nothing_offered"} <= set(output["limitations"])
    assert {"nei.prediction"} <= set(codes(output, "unknown")) and "PREDICTION" not in kinds(output)


def test_holds_carry_expiry(wave4f: Wave4F) -> None:
    output = wave4f.run(load(WEEK))
    holds = plan(output)["holds"]
    assert holds == [
        {
            "ref": "fact_hold_tue",
            "date": "2026-12-15",
            "start": "15:00",
            "end": "16:00",
            "area": "andheri",
            "expiresAt": "2026-12-16T10:00:00+05:30",
        }
    ]
    assert all(entry["expiresAt"] for entry in holds)
    assert {"code": "hold_without_expiry"} in output["withheld"] and {"code": "hold_expired"} in output["withheld"]
    assert ("2026-12-14", "15:30", "16:30", "andheri") in slot_tuples(output)
    assert not any(slot["date"] == "2026-12-16" and slot["start"] < "11:45" for slot in plan(output)["slots"])
    later = wave4f.run(load(WEEK), asOf="2026-12-17T00:00:00+05:30")
    assert plan(later)["holds"] == [] and later["withheld"].count({"code": "hold_expired"}) == 2
    assert ("2026-12-15", "14:00", "15:00", "andheri") in slot_tuples(later)
    vague = load(WEEK)
    next(entry for entry in facts_of(vague) if entry["id"] == "fact_hold_tue")["expiresAt"] = "soon"
    output = wave4f.run(vague)
    assert plan(output)["holds"] == [] and output["withheld"].count({"code": "hold_without_expiry"}) == 2
    assert denied(wave4f, load(WEEK), asOf="2026-12-09T10:00:00") == "DMA_AVL_AS_OF_INVALID"


def test_area_without_buffer_replay(wave4f: Wave4F) -> None:
    fixture = load(NO_BUFFER)
    output = wave4f.run(fixture)
    payload = plan(output)
    assert payload["areasWithoutBuffer"] == ["bandra"] and output["status"] == "PARTIAL"
    assert payload["slots"] and {slot["area"] for slot in payload["slots"]} == {"andheri"}
    assert all(slot["bufferMinutes"] == 30 for slot in payload["slots"])
    assert codes(output, "ask") == ["ask.travel_buffer_area"] and output["ownerMessage"]["ask"]["params"] == {"area": "bandra"}
    check_hard_limits(payload["slots"], facts_of(fixture), [])
    none = load(NO_BUFFER)
    facts_of(none)[:] = [entry for entry in facts_of(none) if entry["id"] != "fact_buf_andheri"]
    output = wave4f.run(none)
    assert output["status"] == "NOT_READY" and output["limitations"] == ["buffer_area_missing"] and output["proposals"] == []
    assert codes(output, "ask") == ["ask.travel_buffer_area"]


def test_not_a_publish_slot(wave4f: Wave4F) -> None:
    for fixture in everything():
        output = wave4f.run(fixture)
        assert "SLOT" not in kinds(output)
        assert not {key for key, _ in walk(output)} & {
            "SLOT",
            "preferredAt",
            "latestAcceptableAt",
            "channel",
            "platformId",
            "schedule",
        }
    assert "SlotPlanner" not in inspect.getsource(skill_availability)


def test_day_1_capture_replay(wave4f: Wave4F) -> None:
    output = wave4f.run(load(CAPTURE))
    assert set(kinds(output)) == {"PROFILE_LABEL"} and output["status"] == "PARTIAL" and output["sideEffects"] == []
    fields = [proposal["payload"]["field"] for proposal in output["proposals"]]
    assert (
        fields.count("weeklyHours") == 2
        and fields.count("breaks") == 1
        and fields.count("travelBuffer") == 2
        and fields.count("places") == 2
    )
    assert all(
        proposal["payload"]["provenance"] == "OWNER_SAID" and proposal["payload"]["observedAt"]
        for proposal in output["proposals"]
    )
    assert codes(output, "ask") == ["ask.slot_length"] and output["status"] != "NOT_READY"
    empty = load(CAPTURE)
    facts_of(empty).clear()
    output = wave4f.run(empty)
    assert output["status"] == "PARTIAL" and codes(output, "ask") == ["ask.weekly_hours"] and output["proposals"] == []
    gates = (
        ("fact_h_mon", "weekly_hours_missing", "ask.weekly_hours", ("fact_h_tue", "fact_h_wed")),
        ("fact_pl_andheri", "place_missing", "ask.place", ("fact_pl_bandra",)),
        ("fact_len", "slot_length_missing", "ask.slot_length", ()),
    )
    for ident, reason, question, extra in gates:
        fixture = load(WEEK)
        facts_of(fixture)[:] = [entry for entry in facts_of(fixture) if entry["id"] not in (ident, *extra)]
        output = wave4f.run(fixture)
        assert output["status"] == "NOT_READY" and output["limitations"] == [reason] and codes(output, "ask") == [question]
        assert output["proposals"] == []


def test_payloads_validate_against_schemas(wave4f: Wave4F) -> None:
    fixtures = [*everything(), load(NO_BUFFER), review_fixture(LEDGER_READY)]
    predicted = load(WEEK)
    predicted["toolResults"]["ledger.read"] = LEDGER_READY
    model_json(predicted)["prediction"] = PREDICTION
    fixtures.append(predicted)
    for fixture in fixtures:
        for proposal in wave4f.run(copy.deepcopy(fixture))["proposals"]:
            schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(proposal["payload"])
