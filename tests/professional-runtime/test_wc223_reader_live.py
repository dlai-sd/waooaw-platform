# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R002
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R003
# Constitutional basis: C-001, C-059, C-101
"""The model reads every owner message on Demo: the published reader layer, what the model is given, what the agent gets back, and the fallback."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parent))

import wid_pr_cloud_fixture as fx
from trial_induction import AdapterTrialInductionClient, TrialInductionError
from trial_model_pass import TrialPassSource
from trial_planner_runtime import GatedPlannerHook, load_agent_data, reader_timeout
from trial_reader import (
    MAXIMUM_READER_MESSAGE_CHARACTERS,
    parse_json_object,
    piece_catalogue,
    reader_input,
    sanitise_reading,
    split_reading,
)
from wc124_init_chain_lint import lint_sql, update_rule_findings

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "src/digital-marketing-agent/contracts"
LAYERS = DATA / "prompt-layers"
INIT = ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc223-01-trial-prompt-layers.sql"
INIT_V2 = ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc223-03-trial-reader-layer-v2.sql"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000a1"
TENANT = "7d0c1b6e-0000-4000-8000-000000000001"

CONCERN = {"pieceId": "where", "kind": "CONFLICT", "reason": "Viman Nagar is in Pune, not Mumbai", "suggestion": "Pune"}
READING = {
    "schemaVersion": "1.0",
    "facts": [
        {"pieceId": "where", "status": "STATED", "value": "Viman Nagar, Mumbai", "evidence": {"quote": "Viman Nagar, Mumbai"}}
    ],
    "concerns": [CONCERN],
    "answeredPieceId": "where",
}


# -- the published layers ---------------------------------------------------------------------------------------------------------------


def test_the_init_file_publishes_exactly_the_text_of_both_layer_files_and_follows_the_update_rules() -> None:
    sql = INIT.read_text(encoding="utf-8")
    assert sql.startswith("-- wc177-apply: update\n")
    assert not re.search(r"^\s*(BEGIN|COMMIT)\b", sql, re.M | re.I)
    texts = re.findall(r"\$layer_text\$(.*?)\$layer_text\$", sql, re.S)
    planner, reader = (
        (LAYERS / "skill_trial_planner.l4.md").read_text(encoding="utf-8").rstrip("\n"),
        (LAYERS / "skill_trial_reader.l4.md").read_text(encoding="utf-8").rstrip("\n"),
    )
    assert texts == [planner, reader]
    assert "'skill_trial_planner', 1" in sql and "'skill_trial_reader', 1" in sql and "'PUBLISHED'" in sql
    assert lint_sql(INIT.name, sql) == [] and update_rule_findings(INIT.name, sql) == []


def test_the_version_2_init_file_publishes_exactly_the_text_of_its_layer_file_and_keeps_version_1() -> None:
    sql = INIT_V2.read_text(encoding="utf-8")
    assert sql.startswith("-- wc177-apply: update\n")
    assert not re.search(r"^\s*(BEGIN|COMMIT)\b", sql, re.M | re.I)
    texts = re.findall(r"\$layer_text\$(.*?)\$layer_text\$", sql, re.S)
    assert texts == [(LAYERS / "skill_trial_reader.v2.l4.md").read_text(encoding="utf-8").rstrip("\n")]
    assert "'skill_trial_reader', 2" in sql and "'PUBLISHED'" in sql and "ON CONFLICT (name, version) DO NOTHING" in sql
    assert lint_sql(INIT_V2.name, sql) == [] and update_rule_findings(INIT_V2.name, sql) == []
    # Version 1 is never edited: its file still names version 1 and does not mention the new key as an instruction.
    version_1 = (LAYERS / "skill_trial_reader.l4.md").read_text(encoding="utf-8")
    assert version_1.startswith("# skill_trial_reader@1") and "nextPieceId" not in version_1


def test_the_version_2_layer_asks_for_the_next_piece_the_runtime_validates() -> None:
    text = (LAYERS / "skill_trial_reader.v2.l4.md").read_text(encoding="utf-8")
    assert '"nextPieceId": "<listed id or null>"' in text and "## NEXT PIECE" in text
    assert "state in `pieceStates` is `WAIT`" in text and "the platform decides whether that piece may be asked" in text


def test_the_pick_travels_beside_the_reading_and_a_pick_alone_leaves_the_words_to_the_rules() -> None:
    from trial_reader import split_reading

    with_both = split_reading({**READING, "nextPieceId": "fee"})
    assert with_both[1] == "fee" and "nextPieceId" not in with_both[0] and with_both[0]["facts"] == READING["facts"]
    assert split_reading({"schemaVersion": "1.0", "facts": [], "nextPieceId": "serv"}) == (None, "serv")
    assert split_reading(READING) == (dict(READING), None)
    assert split_reading({"schemaVersion": "1.0", "facts": [], "nextPieceId": 5}) == (None, None)


def test_a_call_that_reports_tokens_and_no_rupees_is_charged_what_those_tokens_cost_not_the_whole_hold(monkeypatch) -> None:
    from trial_measure import RateUnavailable, paise_from_tokens

    # WC236-R008: no approved rate is a visible refusal to price, never an upper-bound charge
    monkeypatch.delenv("TRIAL_MODEL_INPUT_PAISE_PER_MILLION", raising=False)
    monkeypatch.delenv("TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION", raising=False)
    with pytest.raises(RateUnavailable):
        paise_from_tokens(1000, 300)
    # With the configured model rates (the Business Platform binding's) the same call costs what that model costs, each component rounded up.
    monkeypatch.setenv("TRIAL_MODEL_INPUT_PAISE_PER_MILLION", "2600")
    monkeypatch.setenv("TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION", "21200")
    assert paise_from_tokens(1000, 300) == 10 and paise_from_tokens(4377, 81) == 14 and paise_from_tokens(0, 0) == 0
    monkeypatch.setenv("TRIAL_MODEL_INPUT_PAISE_PER_MILLION", "0")
    monkeypatch.setenv("TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION", "many")
    with pytest.raises(RateUnavailable):
        paise_from_tokens(1000, 300)


def test_a_whole_number_float_is_signed_as_the_integer_business_platform_hashes() -> None:
    from owner_notifications import canonical_numbers

    body = {"value": 1.0, "nested": [{"weight": 2.0, "share": 0.5}], "text": "x"}
    assert (
        json.dumps(canonical_numbers(body), sort_keys=True, separators=(",", ":"))
        == '{"nested":[{"share":0.5,"weight":2}],"text":"x","value":1}'
    )
    assert canonical_numbers(True) is True


def test_the_reader_layer_asks_for_the_closed_result_the_runtime_forwards_and_the_three_concern_kinds() -> None:
    text = (LAYERS / "skill_trial_reader.l4.md").read_text(encoding="utf-8")
    for word in (
        "concerns",
        "answeredPieceId",
        "CONFLICT",
        "UNVERIFIABLE",
        "AMBIGUOUS",
        "openQuestion",
        "known",
        "Hindi",
        "Marathi",
    ):
        assert word in text
    assert "Viman Nagar" in text and "never invent" in text.lower()


# -- what the model is given ------------------------------------------------------------------------------------------------------------


def test_the_model_is_given_a_bounded_message_short_states_and_the_piece_just_asked_about() -> None:
    states = {"where": {"state": "ASKING", "value": "Pune", "basis": "STATED"}, "name": "WAIT", "serv": {"state": "MISSING"}}
    text, question = reader_input("आशा केक्स " * 400, "hi", None, states, [{"pieceId": "where", "label": "Where we are"}])
    given = json.loads(text)
    assert len(given["message"]) == MAXIMUM_READER_MESSAGE_CHARACTERS and given["message"].startswith("आशा केक्स")
    assert given["pieceStates"] == {"where": "ASKING", "name": "WAIT", "serv": "MISSING"}
    assert given["known"] == {"where": "Pune"} and given["language"] == "hi"
    assert question == given["openQuestion"] == "where"
    # Two pieces being asked is not certain, so nothing is claimed; a pointed piece always is.
    assert reader_input("x", "en", None, {"a": "ASKING", "b": "ASKING"}, [])[1] is None
    assert reader_input("x", "en", "name", {"a": "ASKING"}, [])[1] == "name"


def test_the_catalogue_of_a_business_type_includes_the_general_pieces_under_its_own() -> None:
    general = {piece["pieceId"] for piece in piece_catalogue(DATA, None)}
    restaurant = {piece["pieceId"] for piece in piece_catalogue(DATA, "Restaurant")}
    assert {"name", "kind", "where", "serv", "who", "why", "rival", "fee"} <= restaurant
    assert general <= restaurant


def test_a_model_answer_in_a_fence_is_still_read() -> None:
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('Here it is: {"a": 1}') == {"a": 1}
    assert parse_json_object("not json") is None and parse_json_object("[1]") is None


# -- what the agent gets back -----------------------------------------------------------------------------------------------------------


def test_the_reading_is_rebuilt_closed_and_the_two_additions_are_kept_only_when_they_hold() -> None:
    noisy = {
        **READING,
        "facts": [
            {**READING["facts"][0], "extra": "dropped", "evidence": {"quote": "Viman Nagar, Mumbai", "span": [0, 3]}},
            {"pieceId": "serv", "status": "MADE_UP"},
        ],
        "concerns": [CONCERN, {"pieceId": "where", "kind": "NOISE", "reason": "x"}, "x", *[CONCERN] * 5],
    }
    assert sanitise_reading(noisy, "where") == {
        "schemaVersion": "1.0",
        "facts": [
            {"pieceId": "where", "status": "STATED", "value": "Viman Nagar, Mumbai", "evidence": {"quote": "Viman Nagar, Mumbai"}}
        ],
        "concerns": [CONCERN] * 3,
        "answeredPieceId": "where",
    }
    # An unexpected key, or a fact with no piece, means it is not an UnderstandingResult at all.
    assert sanitise_reading({**READING, "action": None}, "where") is None
    assert sanitise_reading({**READING, "facts": [{"pieceId": 5, "status": "STATED"}]}, "where") is None
    # A bare reply cannot be moved onto another piece than the one the owner was asked about.
    assert "answeredPieceId" not in (sanitise_reading(READING, "name") or {})
    assert "answeredPieceId" not in (sanitise_reading(READING, None) or {})


def test_a_reading_that_read_nothing_and_flagged_nothing_is_dropped() -> None:
    assert sanitise_reading({"schemaVersion": "1.0", "facts": [], "concerns": [], "answeredPieceId": None}, "where") is None
    only_a_concern = sanitise_reading({"schemaVersion": "1.0", "facts": [], "concerns": [CONCERN]}, None)
    assert only_a_concern == {"schemaVersion": "1.0", "facts": [], "concerns": [CONCERN]}


def test_the_models_nothing_here_fits_on_a_longer_message_is_its_verdict_and_is_passed_on() -> None:
    nothing = {"schemaVersion": "1.0", "facts": [], "concerns": [], "answeredPieceId": None, "nextPieceId": "serv"}
    known = frozenset({"serv"})
    # A short reply keeps the rules as a second chance: nothing is trusted.
    assert sanitise_reading(nothing, "why", known, trust_empty=False) == {
        "schemaVersion": "1.0",
        "facts": [],
        "nextPieceId": "serv",
    }
    assert split_reading(sanitise_reading(nothing, "why", known, trust_empty=False)) == (None, "serv")
    # A message of several words: the model's verdict goes to the agent, so the whole message is not put on the tile just asked about.
    trusted = sanitise_reading(nothing, "why", known, trust_empty=True)
    assert trusted is not None and trusted["trustedEmpty"] is True
    result, hint = split_reading(trusted)
    assert result == {"schemaVersion": "1.0", "facts": []} and hint == "serv"
    # A malformed answer is still not a verdict.
    assert sanitise_reading({"schemaVersion": "1.0", "facts": "none"}, "why", known, trust_empty=True) is None
    assert sanitise_reading({"facts": []}, "why", known, trust_empty=True) is None


def test_the_models_pick_of_the_next_piece_is_kept_only_when_it_is_a_piece_it_was_given() -> None:
    known = frozenset({"where", "serv", "fee"})
    quiet = {"schemaVersion": "1.0", "facts": [], "concerns": [], "answeredPieceId": None}
    # A pick on its own is a usable reading (a plain "hi" still lets the model choose a better first question).
    assert sanitise_reading({**quiet, "nextPieceId": "serv"}, None, known) == {
        "schemaVersion": "1.0",
        "facts": [],
        "nextPieceId": "serv",
    }
    assert sanitise_reading({**READING, "nextPieceId": "fee"}, "where", known)["nextPieceId"] == "fee"
    # A piece it was not given, a non-string, or no list of pieces at all is not kept, and with nothing else read the answer is dropped.
    assert sanitise_reading({**quiet, "nextPieceId": "made_up"}, None, known) is None
    assert sanitise_reading({**quiet, "nextPieceId": 7}, None, known) is None
    assert sanitise_reading({**quiet, "nextPieceId": "serv"}, None) is None
    assert "nextPieceId" not in (sanitise_reading({**READING, "nextPieceId": "made_up"}, "where", known) or {})


def _mandate() -> SimpleNamespace:
    return SimpleNamespace(
        tenant_id=TENANT,
        relationship_id=RELATIONSHIP,
        agent_instance_id=str(uuid.uuid4()),
        professional_type="DIGITAL_MARKETING_LOCAL_SERVICE",
        professional_version="1.0.0",
        skill_id="CUSTOMER_PROFILING",
        skill_version="1.0.0",
        admission_content_digest="sha256:" + "cd" * 32,
        artifact_digest="sha256:" + "ab" * 32,
        customer_contract_digest="sha256:" + "88" * 32,
        decision_space_revision=1,
        configuration_revision=1,
        goal_revision=1,
        constitutional_decision_ref="d",
        constitutional_evidence_ref="e",
        deadline=datetime.now(timezone.utc),
    )


async def test_the_concerns_and_the_answered_piece_reach_the_agent_inside_the_reader_result() -> None:
    sent: list[dict[str, Any]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content)["payload"])
        return httpx.Response(500)

    client = AdapterTrialInductionClient(
        "http://dma-adapter", "secret", fx.PR_URI, httpx.AsyncClient(transport=httpx.MockTransport(handle))
    )
    with pytest.raises(TrialInductionError):
        await client.induction_turn(
            mandate=_mandate(),
            execution_id=uuid.uuid4(),
            idempotency_key=uuid.uuid4(),
            correlation_id=uuid.uuid4(),
            customer_text="Viman Nagar, Mumbai",
            piece_states={},
            reader_result=READING,
            language="mr-IN",
            preferred_piece_id="fee",
        )
    assert sent[0]["readerResult"] == READING
    assert sent[0]["language"] == "mr-IN"
    assert sent[0]["preferredPieceId"] == "fee" and "nextPieceId" not in sent[0]["readerResult"]


# -- the hook: every message, any language, never blocking ------------------------------------------------------------------------------


def _hook(
    answer: Any, environ: dict[str, str] | None = None, delay: float = 0.0
) -> tuple[GatedPlannerHook, list[tuple[str, str, str]]]:
    asked: list[tuple[str, str, str]] = []
    release = threading.Event()

    class Reader:
        def read_words(self, relationship_id: str, turn_id: str, text: str, language: str) -> Any:
            asked.append((turn_id, text, language))
            if delay:
                release.wait(delay)
            if isinstance(answer, Exception):
                raise answer
            return answer

    declaration, _ = load_agent_data(DATA)
    hook = GatedPlannerHook(SimpleNamespace(), None, environ or {}, declaration, reader=Reader(), data_directory=DATA)  # type: ignore[arg-type]
    hook._active.add(RELATIONSHIP)
    return hook, asked


@pytest.mark.parametrize(
    "message",
    [
        "Asha Cakes, Viman Nagar, Mumbai " + "we bake cakes " * 200,
        "मेरी दुकान का नाम आशा केक्स है, पुणे में",
        "माझ्या दुकानाचे नाव आशा केक्स आहे",
    ],
    ids=["long-first-message", "hindi", "marathi"],
)
def test_the_reader_is_called_for_every_message_in_any_language_and_its_additions_are_passed_on(message: str) -> None:
    hook, asked = _hook(READING)
    reading = hook.read_words(
        RELATIONSHIP, message, execution_ref="e1", pointed_piece_id="where", language="hi-IN", business_type="restaurant"
    )
    assert reading is not None and reading["concerns"] == [CONCERN] and reading["answeredPieceId"] == "where"
    assert len(asked) == 1
    turn_id, text, language = asked[0]
    given = json.loads(text)
    assert turn_id == "reader:e1" and language == "hi" and given["message"] == message[:MAXIMUM_READER_MESSAGE_CHARACTERS]
    assert {"name", "where", "serv"} <= {piece["pieceId"] for piece in given["pieces"]}


def test_a_slow_model_waits_a_few_seconds_at_most_and_the_rules_answer() -> None:
    hook, asked = _hook(READING, {"TRIAL_READER_TIMEOUT_SECONDS": "1"}, delay=3.0)
    started = time.monotonic()
    assert hook.read_words(RELATIONSHIP, "Asha Cakes", execution_ref="e1", pointed_piece_id="name") is None
    assert time.monotonic() - started < 2.5 and len(asked) == 1


@pytest.mark.parametrize(
    "answer",
    [RuntimeError("down"), None, {"action": "WAIT"}, {"schemaVersion": "1.0", "facts": []}],
    ids=["raises", "no-answer", "not-a-reading", "read-nothing"],
)
def test_any_failure_sends_nothing_so_the_agent_reads_the_words(answer: Any) -> None:
    hook, _ = _hook(answer)
    assert hook.read_words(RELATIONSHIP, "we sell cakes", execution_ref="e1") is None


def test_the_timeout_is_a_few_seconds_by_default_and_kept_within_bounds() -> None:
    assert reader_timeout({}) == 8.0
    assert reader_timeout({"TRIAL_READER_TIMEOUT_SECONDS": "0"}) == 1.0
    assert reader_timeout({"TRIAL_READER_TIMEOUT_SECONDS": "500"}) == 20.0
    assert reader_timeout({"TRIAL_READER_TIMEOUT_SECONDS": "soon"}) == 8.0


# -- the pass names the reader's own operation ------------------------------------------------------------------------------------------


def test_a_reader_generation_is_labelled_as_a_read_and_the_planner_keeps_its_own_label() -> None:
    turn = SimpleNamespace(tenant_id=TENANT, mandate_id="m1", mandate_digest="sha256:" + "ab" * 32)
    answer = {"status": "MINTED", "ceilingPaise": 40, "mandate": {"mandateId": "p1"}}
    environ = {"TRIAL_MODEL_PASS_ENABLED": "true"}
    reader = TrialPassSource(
        lambda _r, _b: answer, lambda _r: turn, None, environ, layer="skill_trial_reader@1", operation="TRIAL_READER"
    )
    planner = TrialPassSource(lambda _r, _b: answer, lambda _r: turn, None, environ, layer="skill_trial_planner@1")
    read, plan = (
        reader.grant_for(RELATIONSHIP, "reader:e1", 0, 0, "res_1", 40),
        planner.grant_for(RELATIONSHIP, "model:r1:0:0", 0, 0, "res_2", 40),
    )
    assert read is not None and read.operation == "TRIAL_READER"
    assert plan is not None and plan.operation == "TRIAL_PLANNER"
