# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-11 (R069)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R069: seeded identifiers never reach the request, the captured provider payload or the turn record."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import RELATIONSHIP, Rig, v2

from intelligence.reasoning_contract import REQUEST_KEYS, ContactTokens, ReasoningRequestBuilder, TurnInputs
from intelligence.turn_record import build_binding, build_turn_record

CONTACT_BOOK = ["Asha Mehta", "Ravi Kulkarni", "+91 98765 43210", "ravi.k@example.org"]
SEEDS = [
    "Asha Mehta",
    "Ravi Kulkarni",
    "98765 43210",
    "9876543210",
    "ravi.k@example.org",
    "meena.shah@clinic.example",
    "+91 91234 56789",
    "9123456789",
    "Dr. Joshi",
]
OWNER_SAID = (
    "Tell Asha Mehta that Ravi Kulkarni will pay on Friday. Call me on 9876543210 or +91 91234 56789, "
    "mail meena.shah@clinic.example, and ask Dr. Joshi about the booking. asha mehta again."
)
PAGE_TEXT = "Our shop sells sarees and gifts. " * 20


def build(inputs: TurnInputs) -> dict[str, object]:
    return ReasoningRequestBuilder("TYPE_X", "1.0.0").build(
        inputs=inputs,
        relationship_ref=RELATIONSHIP,
        turn_ref="turn-1",
        run_id="run-1",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-22T09:00:00Z",
        actions=["WAIT", "ESCALATE"],
        eligible=["X_LOOKUP"],
        steps_left=4,
        allowance_left_paise=200,
    )


def seeded_inputs() -> TurnInputs:
    return TurnInputs(
        owner_said=OWNER_SAID,
        contacts=[*CONTACT_BOOK, "Dr. Joshi"],
        facts=[
            {
                "kind": "CONFIRMED",
                "key": "owner_name",
                "value": "Asha Mehta",
                "evidenceRef": "e1",
                "observedAt": "2026-12-01",
                "freshness": "CURRENT",
            },
            {
                "kind": "OBSERVED",
                "key": "page_body",
                "value": PAGE_TEXT,
                "evidenceRef": "e2",
                "observedAt": "2026-12-02",
                "freshness": "CURRENT",
            },
            {
                "kind": "OBSERVED",
                "key": "phone",
                "value": "call 9123456789",
                "evidenceRef": "e3",
                "observedAt": "2026-12-02",
                "freshness": "CURRENT",
            },
            {"kind": "SECRET", "key": "token", "value": "x", "evidenceRef": "e4", "observedAt": "2026-12-02"},
            {"kind": "INFERRED", "key": "customers", "value": {"nested": "Asha Mehta"}, "evidenceRef": "e5"},
            {
                "kind": "STALE",
                "key": "city",
                "value": "Pune",
                "evidenceRef": "e6",
                "observedAt": "2026-10-01",
                "freshness": "STALE",
                "rawPage": "<html>Ravi Kulkarni</html>",
            },
        ],
        goals=[{"id": "g1", "line": "Win back Ravi Kulkarni", "status": "OPEN", "internalNote": "Asha Mehta owes 500"}],
        decisions=[{"id": "d1", "line": "Mail ravi.k@example.org weekly", "decidedAt": "2026-12-03"}],
        workstreams=[{"id": "w1", "line": "Reach Dr. Joshi", "state": "ACTIVE"}],
        lessons=[{"lessonId": "l1", "line": "Asha Mehta prefers mornings", "skill": "S", "evidenceRef": "e9"}],
        corrections=[{"key": "phone", "was": "98765 43210", "now": "9123456789", "at": "2026-12-04"}],
        quiet_hours="Do not call Asha Mehta after 9pm",
        capability_lines={"X_LOOKUP": "Look up Ravi Kulkarni"},
    )


def test_no_seeded_identifier_reaches_the_request_and_each_person_has_one_stable_token() -> None:
    request = build(seeded_inputs())
    payload = json.dumps(request, ensure_ascii=False)
    for seed in SEEDS:
        assert seed.lower() not in payload.lower(), seed
    assert "CONTACT_1" in payload and "CONTACT_2" in payload
    tokens = ContactTokens(CONTACT_BOOK)
    assert tokens.scrub("Asha Mehta and ASHA MEHTA") == "CONTACT_1 and CONTACT_1"
    assert tokens.scrub("write to ravi.k@example.org") == "write to CONTACT_4"
    assert tokens.scrub("call 098765 43210") == "call CONTACT_3"


def test_the_request_is_exactly_the_allow_list_and_nothing_else() -> None:
    request = build(seeded_inputs())
    assert (
        set(request)
        == REQUEST_KEYS - {"settledQuestions", "goalFocus", "expertise", "expertiseAvailable", "figuresWanted", "trigger"}
        and request["schema"] == "waooaw.reasoning-request/v1"
    )
    kinds = {fact["kind"] for fact in request["facts"]}  # type: ignore[union-attr]
    assert kinds <= {"CONFIRMED", "OBSERVED", "INFERRED", "SUPERSEDED", "STALE", "OWNER_SAID"}
    for fact in request["facts"]:  # type: ignore[union-attr]
        assert set(fact) == {"kind", "key", "value", "evidenceRef", "observedAt", "freshness"}
    assert set(request["goals"][0]) == {"id", "line", "status"}  # type: ignore[index]
    assert "internalNote" not in json.dumps(request) and "rawPage" not in json.dumps(request)


def test_free_form_page_text_unknown_fact_kinds_and_nested_values_are_dropped() -> None:
    request = build(seeded_inputs())
    keys = {fact["key"] for fact in request["facts"]}  # type: ignore[union-attr]
    assert "page_body" not in keys and "token" not in keys and "customers" not in keys
    assert "sarees" not in json.dumps(request)
    assert {"owner_script", "owner_name", "phone", "city"} <= keys


def test_the_contact_book_itself_is_never_a_member_of_the_request() -> None:
    request = build(seeded_inputs())
    assert "contacts" not in request and "contact" not in json.dumps(list(request)).lower()


def test_the_captured_provider_payload_and_the_turn_record_carry_none_of_the_seeded_identifiers() -> None:
    rig = Rig(owner_said=OWNER_SAID, contacts=[*CONTACT_BOOK, "Dr. Joshi"], answers=[v2("WAIT")])
    rig.port._inputs = seeded_inputs()
    result = rig.run()
    sent = rig.generation.texts[0]
    for seed in SEEDS:
        assert seed.lower() not in sent.lower(), seed
    record = build_turn_record(result.records[0], binding=build_binding(professionalTypeId="TYPE_ALPHA"))
    stored = json.dumps([record, *result.records, *[event[2] for event in rig.timeline.events]], default=str)
    for seed in SEEDS:
        assert seed.lower() not in stored.lower(), seed
