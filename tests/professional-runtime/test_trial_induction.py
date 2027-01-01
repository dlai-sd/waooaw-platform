"""WC176-R009: the Trial first reply comes from the admitted adapter's deterministic induction turn."""

# Implements: work-contracts/WC-176-customer-journeys-registration-trial-hire-and-pages.md WC176-R009
# Constitutional basis: C-023, C-035, C-059, C-063, C-071, C-079
from __future__ import annotations

import itertools
import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from httpx import ASGITransport

from digital_marketing.adapter import create_adapter
from runtime_contract.http import create_app
from trial_induction import (
    HIRE_WELCOME,
    INDUCTION_AGENDA,
    INDUCTION_COMPLETE,
    MAXIMUM_REPLY_CHARACTERS,
    TRIAL_NOTICE,
    AdapterTrialInductionClient,
    TrialInductionError,
    declared_goal_state,
    declared_offer_connection,
    declared_outputs,
    render_reply,
    workload_uri_from_credentials,
)
from goal_state import GOAL_STATE_KEYS

WORKLOAD_URI = os.environ.get("PR_WORKLOAD_URI", "spiffe://demo.waooaw.internal/workload/professional-runtime")
TRIAL_SKILLS = ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CONTENT_STRATEGY_AND_CALENDAR"]


def _mandate(skill_id: str = "CUSTOMER_PROFILING", **overrides: Any) -> SimpleNamespace:
    values: dict[str, Any] = {
        "tenant_id": str(uuid.uuid4()),
        "relationship_id": str(uuid.uuid4()),
        "agent_instance_id": str(uuid.uuid4()),
        "professional_type": "DIGITAL_MARKETING_LOCAL_SERVICE",
        "professional_version": "1.0.0",
        "skill_id": skill_id,
        "skill_version": "1.0.0",
        "admission_content_digest": os.environ["DMA_ADMISSION_CONTENT_DIGEST"],
        "artifact_digest": os.environ["DMA_ARTIFACT_DIGEST"],
        "customer_contract_digest": "sha256:" + "88" * 32,
        "decision_space_revision": 1,
        "configuration_revision": 1,
        "goal_revision": 1,
        "constitutional_decision_ref": "ce-decision:test",
        "constitutional_evidence_ref": "ce-evidence:test",
        "deadline": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _client(bearer: str | None = None, transport: httpx.AsyncBaseTransport | None = None) -> AdapterTrialInductionClient:
    adapter_transport = transport or ASGITransport(app=create_app(create_adapter()))
    return AdapterTrialInductionClient(
        "http://dma-adapter",
        bearer or os.environ["PR_SERVICE_JWT_SECRET"],
        WORKLOAD_URI,
        httpx.AsyncClient(transport=adapter_transport),
    )


async def _turn(client: AdapterTrialInductionClient, mandate: SimpleNamespace) -> dict[str, Any]:
    try:
        return await client.induction_turn(
            mandate=mandate,
            execution_id=uuid.uuid4(),
            idempotency_key=uuid.uuid4(),
            correlation_id=uuid.uuid4(),
        )
    finally:
        await client.close()


@pytest.mark.parametrize("skill_id", TRIAL_SKILLS)
async def test_real_adapter_gives_a_bounded_trial_reply_for_every_trial_skill(skill_id: str) -> None:
    turn = await _turn(_client(), _mandate(skill_id))

    assert turn["sideEffects"] == [] and turn["nextQuestion"]["requirementRef"] == "DMA-IND-002"
    reply = render_reply(turn)
    assert reply.startswith(TRIAL_NOTICE)
    assert "selected business outcomes" in reply
    assert len(reply) <= MAXIMUM_REPLY_CHARACTERS


async def test_real_adapter_reads_the_customers_words_even_when_the_runtime_sends_no_piece_states() -> None:
    client = _client()
    try:
        turn = await client.induction_turn(
            mandate=_mandate(TRIAL_SKILLS[0]),
            execution_id=uuid.uuid4(),
            idempotency_key=uuid.uuid4(),
            correlation_id=uuid.uuid4(),
            customer_text="i am beauty artist in viman nagar pune",
            answered_turns=1,
        )
    finally:
        await client.close()

    reply = render_reply(turn, include_notice=False, turn_number=1)
    assert "Viman Nagar Pune" in reply and "only my guesses" in reply and reply.endswith("?")
    assert (
        "I have what I need" not in reply and "add it under Our Business" not in reply and len(reply) <= MAXIMUM_REPLY_CHARACTERS
    )


async def test_real_adapter_never_asks_for_the_business_the_customer_registered() -> None:
    client = _client()
    try:
        turn = await client.induction_turn(
            mandate=_mandate(TRIAL_SKILLS[0]),
            execution_id=uuid.uuid4(),
            idempotency_key=uuid.uuid4(),
            correlation_id=uuid.uuid4(),
            customer_text="i am beauty artist in viman nagar, pune",
            answered_turns=0,
            piece_states={},
            registered_business={"name": "Rupali Beauty Studio", "type": "Beauty artist"},
        )
    finally:
        await client.close()

    reply = render_reply(turn, include_notice=False)
    assert "Rupali Beauty Studio" in reply and "name of your business" not in reply.lower()
    assert reply.count("?") == 1 and reply.endswith("?") and len(reply) <= MAXIMUM_REPLY_CHARACTERS
    assert turn["pieceStates"]["name"]["state"] == "TOLD"


async def test_adapter_refusals_become_one_stable_error() -> None:
    wrong_secret = _client(bearer="not-the-service-secret")
    wrong_artifact = _client()
    with pytest.raises(TrialInductionError) as denied:
        await _turn(wrong_secret, _mandate())
    with pytest.raises(TrialInductionError) as mismatch:
        await _turn(wrong_artifact, _mandate(artifact_digest="sha256:" + "ee" * 32))

    assert denied.value.code == mismatch.value.code == "ADAPTER_REFUSED"
    assert denied.value.adapter_code is None
    assert mismatch.value.adapter_code == "ADAPTER_BINDING_MISMATCH"


async def test_unreachable_adapter_is_reported_without_exposing_the_cause() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with pytest.raises(TrialInductionError) as unavailable:
        await _turn(_client(transport=httpx.MockTransport(refuse)), _mandate())

    assert unavailable.value.code == "ADAPTER_UNAVAILABLE"


async def test_a_result_whose_digest_does_not_match_its_output_is_refused() -> None:
    def tampered(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(202, json={"state": "SUCCEEDED"})
        invocation_id = request.url.path.split("/")[-2]
        return httpx.Response(
            200,
            json={
                "state": "SUCCEEDED",
                "invocationId": invocation_id,
                "output": {"kind": "INDUCTION_TURN"},
                "outputPayloadDigest": "sha256:" + "00" * 32,
            },
        )

    with pytest.raises(TrialInductionError) as invalid:
        await _turn(_client(transport=httpx.MockTransport(tampered)), _mandate())

    assert invalid.value.code == "ADAPTER_RESULT_INVALID"


def test_a_finished_induction_says_so_and_still_carries_the_trial_notice() -> None:
    done = {
        "kind": "INDUCTION_TURN",
        "nextQuestion": None,
        "summaryState": "READY",
        "sideEffects": [],
        "confirmedRequirementRefs": ["DMA-IND-007"],
    }

    assert render_reply(done) == f"{TRIAL_NOTICE}\n\n{INDUCTION_AGENDA}\n\n{INDUCTION_COMPLETE}"
    assert render_reply(done, engagement="HIRE").startswith(f"{HIRE_WELCOME}\n\n{INDUCTION_AGENDA}")
    assert render_reply({**done, "confirmedRequirementRefs": [], "pieceStates": {"who": {"state": "CONFIRMED"}}}).endswith(
        INDUCTION_COMPLETE
    )


@pytest.mark.parametrize(
    "turn",
    [
        {"summaryState": "READY"},
        {"summaryState": "INCOMPLETE", "confirmedRequirementRefs": ["DMA-IND-007"]},
        {
            "summaryState": "READY",
            "confirmedRequirementRefs": [],
            "pieceStates": {"kind": {"state": "SEEN"}, "where": {"state": "TOLD"}},
        },
    ],
)
def test_readiness_is_never_claimed_without_a_confirmed_piece_and_the_reply_is_one_question(turn: dict[str, Any]) -> None:
    replies = [
        render_reply(
            {"kind": "INDUCTION_TURN", "nextQuestion": None, "sideEffects": [], **turn}, include_notice=False, turn_number=n
        )
        for n in range(4)
    ]

    assert all("I have what I need" not in reply and reply.endswith("?") and reply.count("?") == 1 for reply in replies)
    assert all(first != second for first, second in itertools.pairwise(replies))


@pytest.mark.parametrize(
    "change",
    [
        {"sideEffects": ["POST_TO_PLATFORM"]},
        {"kind": "CUSTOMER_PROFILE_PROPOSAL"},
        {"summaryState": "DONE"},
        {"nextQuestion": {"text": "x" * 401}},
        {"nextQuestion": {"text": "Tell me\x00more"}},
        {"nextQuestion": "free text"},
    ],
)
def test_a_turn_that_claims_an_action_or_is_unbounded_is_never_shown(change: dict[str, Any]) -> None:
    turn: dict[str, Any] = {
        "kind": "INDUCTION_TURN",
        "nextQuestion": {"text": "Please tell me about your business identity."},
        "summaryState": "INCOMPLETE",
        "sideEffects": [],
        **change,
    }

    with pytest.raises(TrialInductionError) as invalid:
        render_reply(turn)

    assert invalid.value.code == "TRIAL_REPLY_INVALID"


def test_workload_identity_comes_from_the_runtime_credentials_only_when_it_is_a_spiffe_uri(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"workloads": {"professional-runtime": {"identity_uri": WORKLOAD_URI}}}))
    assert workload_uri_from_credentials(tmp_path) == WORKLOAD_URI

    manifest.write_text(json.dumps({"workloads": {"professional-runtime": {"identity_uri": "https://example.test"}}}))
    assert workload_uri_from_credentials(tmp_path) is None
    assert workload_uri_from_credentials(tmp_path / "missing") is None


def test_the_trial_notice_is_stated_only_on_the_first_reply() -> None:
    turn = {
        "kind": "INDUCTION_TURN",
        "opening": "Thank you. To keep this, add it under Our Business.",
        "nextQuestion": {"text": "Please tell me about your business domain."},
        "summaryState": "INCOMPLETE",
        "sideEffects": [],
    }

    reply = render_reply(turn, include_notice=False)

    assert TRIAL_NOTICE not in reply
    assert reply == "Thank you. To keep this, add it under Our Business.\n\nPlease tell me about your business domain."


def test_a_platform_note_replaces_the_opening_and_the_same_question_follows() -> None:
    turn = {
        "kind": "INDUCTION_TURN",
        "opening": "Thank you. To keep this, add it under Our Business.",
        "nextQuestion": {"text": "Please tell me about your business domain."},
        "summaryState": "INCOMPLETE",
        "sideEffects": [],
    }

    reply = render_reply(turn, include_notice=True, note="That is not something I can do in this chat yet.")

    assert reply == "That is not something I can do in this chat yet.\n\nPlease tell me about your business domain."
    assert TRIAL_NOTICE not in reply and "Thank you" not in reply


def test_a_note_that_is_too_long_or_empty_is_refused() -> None:
    turn = {
        "kind": "INDUCTION_TURN",
        "opening": None,
        "nextQuestion": {"text": "Please tell me about your business domain."},
        "summaryState": "INCOMPLETE",
        "sideEffects": [],
    }

    for bad in ("", "x" * 401):
        with pytest.raises(TrialInductionError):
            render_reply(turn, note=bad)


# WC220 story 4: the additive output kinds (pack 9 section 6.7, T9-09 style, T5-11 and T5-12 at the Professional Runtime boundary)
def _additive(kind: str, state: str, data: Any, **changes: Any) -> dict[str, Any]:
    declaration: dict[str, Any] = {
        "outputId": f"out_{kind.lower()}_0001",
        "componentId": f"OUR_{kind}",
        "componentKind": kind,
        "kindVersion": 1,
        "state": state,
        "data": data,
        "fallback": [{"type": "TEXT", "data": {"text": "Nothing is locked."}}],
    }
    declaration.update(changes)
    return declaration


ADDITIVE_GOOD = [
    _additive("GOALS", "DRAFT", {"stage": "PROPOSED", "goals": [{"goalId": "g_enquiries", "locked": False}]}),
    _additive("PROFILE", "WAITING_ON_YOU", {"state": "NOT_READY"}),
    _additive("PLAN", "DRAFT", {"locked": False, "tracks": []}),
    _additive("PREVIEW", "PREVIEW", {"published": False, "consumesUnit": False, "drafts": []}),
]


def test_the_four_additive_kinds_are_forwarded_with_their_fallback_beside_the_puzzle() -> None:
    puzzle = _additive("PUZZLE", "DRAFT", {"phase": "OPEN"})

    accepted, refused = declared_outputs({"outputs": [puzzle, *ADDITIVE_GOOD]})

    assert refused == 0
    assert [entry["declaration"]["componentKind"] for entry in accepted] == ["PUZZLE", "GOALS", "PROFILE", "PLAN", "PREVIEW"]
    assert all(entry["fallback"] == entry["declaration"]["fallback"] for entry in accepted)


@pytest.mark.parametrize(
    "declaration",
    [
        _additive("GOALS", "DRAFT", {"goals": [{"goalId": "g_enquiries", "locked": True}]}),
        _additive("GOALS", "PREVIEW", {"goals": []}),
        _additive("GOALS", "DRAFT", "not an object"),
        _additive("PLAN", "DRAFT", {"locked": True}),
        _additive("PLAN", "DRAFT", {"tracks": []}),
        _additive("PREVIEW", "PREVIEW", {"published": True, "consumesUnit": False}),
        _additive("PREVIEW", "PREVIEW", {"published": False, "consumesUnit": True}),
        _additive("PREVIEW", "DRAFT", {"published": False, "consumesUnit": False}),
        _additive("PROFILE", "PREVIEW", {"state": "READY"}),
        _additive("PROFILE", "DRAFT", {"state": "READY", "actions": [{"label": "Run"}]}),
        _additive("PLAN", "DRAFT", {"locked": False}, fallback=[]),
    ],
)
def test_an_additive_declaration_that_locks_a_goal_publishes_a_preview_or_carries_an_action_is_refused(
    declaration: dict[str, Any],
) -> None:
    accepted, refused = declared_outputs({"outputs": [declaration]})

    assert accepted == [] and refused == 1


def test_up_to_six_outputs_are_forwarded_and_the_rest_are_refused() -> None:
    accepted, refused = declared_outputs({"outputs": [*ADDITIVE_GOOD, *ADDITIVE_GOOD]})

    assert len(accepted) == 6 and refused == 2


def test_the_goal_state_is_forwarded_only_when_it_is_the_bounded_shape() -> None:
    good = {
        "schemaVersion": "1.0",
        "goals": {"g_enquiries": {"amount": 100}},
        "awaiting": "CONFIRMATION",
        "profile": "OFFERED",
        "saidOnce": ["ask:ask.confirm"],
    }

    assert declared_goal_state({"goalState": good}) == good
    assert declared_goal_state({}) is None
    for bad in (
        {"goals": {}, "extra": 1},
        {"awaiting": "EVERYTHING"},
        {"profile": "DONE"},
        {"learned": [{}] * 13},
        {"goals": {str(n): {} for n in range(9)}},
        ["not", "an", "object"],
    ):
        assert declared_goal_state({"goalState": bad}) is None
    oversized = {"previewDrafts": {"pv_1": "x" * 200000}}
    assert declared_goal_state({"goalState": oversized}) is None


def test_the_goal_state_keeps_owner_corrections_as_a_bounded_closed_list() -> None:
    correction = {
        "correctionId": "co_0123456789",
        "goalId": "g_enquiries",
        "assumptionId": "as_enquiries_package",
        "pieceId": None,
        "text": "We are moving to the Runner package.",
        "evidenceRef": "trn_1:as_enquiries_package",
    }

    assert declared_goal_state({"goalState": {"corrections": [correction]}}) == {"corrections": [correction]}
    assert declared_goal_state({"goalState": {"corrections": [{**correction, "pieceId": "fee"}]}}) is not None
    assert "corrections" in GOAL_STATE_KEYS
    for bad in (
        [correction] * 13,
        [{**correction, "extra": 1}],
        [{key: value for key, value in correction.items() if key != "text"}],
        [{**correction, "text": "x" * 201}],
        [{**correction, "evidenceRef": ""}],
        ["a correction"],
        "none",
    ):
        assert declared_goal_state({"goalState": {"corrections": bad}}) is None


def test_an_offer_to_connect_google_is_forwarded_only_as_the_one_closed_word() -> None:
    assert declared_offer_connection({"offerConnection": "google"}) == "google"
    for other in ({}, {"offerConnection": "facebook"}, {"offerConnection": None}, {"offerConnection": ["google"]}):
        assert declared_offer_connection(other) is None


@pytest.mark.parametrize(
    ("check", "good", "bad"),
    [
        (
            "packages",
            [
                {
                    "packageCode": "A",
                    "name": "Starter",
                    "components": [{"componentId": "CONTENT_DRAFT", "quantity": 6, "cadence": "MONTHLY"}],
                }
            ],
            [{"packageCode": "A", "name": "Starter", "components": [], "price": 1}],
        ),
        (
            "signals",
            [{"signalId": "posting_rhythm", "rating": 1, "evidence": "Few posts"}],
            [{"signalId": "posting_rhythm", "rating": 6}],
        ),
        (
            "observed",
            [{"inputId": "review_count", "low": 62, "evidenceRef": "obs_g2", "sourceId": "google_places"}],
            [{"inputId": "review_count", "low": 62}],
        ),
        ("edit", {"itemId": "pv_1", "editedText": "Meet us."}, {"itemId": "pv_1", "editedText": ""}),
    ],
)
def test_the_goal_turn_inputs_have_one_bounded_shape_each(check: str, good: Any, bad: Any) -> None:
    from goal_state import observed_inputs_are_valid, packages_are_valid, preview_edit_is_valid, profile_signals_are_valid

    validator = {
        "packages": packages_are_valid,
        "signals": profile_signals_are_valid,
        "observed": observed_inputs_are_valid,
        "edit": preview_edit_is_valid,
    }[check]

    assert validator(good) is True and validator(bad) is False
