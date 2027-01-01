# Implements: work-contracts/WC-235-native-ai-core-and-ux-unblock.md WC235-R005
# Constitutional basis: C-001, C-059, C-101
"""The trial reply composer: its closed checks, its settings, and its published layer (the file and the init SQL carry the same text)."""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent))

from trial_planner_runtime import COMPOSER_STEP_INDEX, GatedPlannerHook, checked_composed_reply, composer_settings
from wc124_init_chain_lint import lint_sql, update_rule_findings

ROOT = Path(__file__).resolve().parents[2]
LAYER = ROOT / "src/digital-marketing-agent/contracts/prompt-layers/skill_trial_composer.v1.l4.md"
INIT = ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc235-01-trial-composer-layer.sql"


class _Declaration:
    def __init__(self, composer: dict | None = None) -> None:
        self._sections = {"model": {"tier": "mid", "reservePaise": 540}, "composer": composer or {}}

    def section(self, name: str) -> dict:
        return self._sections.get(name, {})


def test_the_composer_is_off_until_a_reserve_is_named() -> None:
    assert composer_settings(_Declaration(), {}) is None
    assert composer_settings(_Declaration({"reservePaise": 70}), {}) == ("skill_trial_composer@1", "mid", 70)
    assert composer_settings(_Declaration({"reservePaise": 70}), {"TRIAL_COMPOSER_RESERVE_PAISE": "x"}) is None
    # a zero reserve switches the composer off without a deployment
    assert composer_settings(_Declaration({"reservePaise": 70}), {"TRIAL_COMPOSER_RESERVE_PAISE": "0"}) is None


def test_a_composed_reply_passes_only_when_it_is_plain_text_and_keeps_the_draft_question() -> None:
    draft = "Thank you. Who are your customers?"
    assert checked_composed_reply({"reply": "Slow afternoons are common for bakeries. Who are your customers?"}, draft)
    assert checked_composed_reply({"reply": "A suggestion: try a lunch-hour offer."}, draft) is None  # lost the question
    assert checked_composed_reply({"reply": "See https://example.com. Who are your customers?"}, draft) is None
    assert checked_composed_reply({"reply": "Send me your password? Who are your customers?"}, draft) is None
    assert checked_composed_reply({"reply": ""}, draft) is None
    assert checked_composed_reply({"reply": "x" * 1300}, draft) is None
    assert checked_composed_reply({"text": "no reply key"}, draft) is None
    assert checked_composed_reply(None, draft) is None
    assert checked_composed_reply({"reply": "Noted, thank you."}, "Noted.") == "Noted, thank you."


def test_with_no_composer_or_an_inactive_relationship_the_declared_wording_stands() -> None:
    hook = GatedPlannerHook(SimpleNamespace(), SimpleNamespace(), {}, _Declaration(), composer=None)
    assert hook.compose_reply("rel", "hello", "draft?", execution_ref="e") is None

    class _Composer:
        def read_words(self, *args: object) -> dict:
            raise AssertionError("the model must not be called for an inactive relationship")

    hook = GatedPlannerHook(SimpleNamespace(), SimpleNamespace(), {}, _Declaration(), composer=_Composer())
    assert hook.compose_reply("rel", "hello", "draft?", execution_ref="e") is None


def test_an_active_relationship_gets_the_models_reply_and_a_slow_model_gets_the_declared_wording() -> None:
    class _Composer:
        def __init__(self, delay: float, reply: str) -> None:
            self.delay, self.reply, self.payload = delay, reply, None

        def read_words(self, relationship_id: str, turn_id: str, payload: str, language: str, step_index: int = 0) -> dict:
            self.step_index = step_index
            time.sleep(self.delay)
            self.payload = payload
            return {"reply": self.reply}

    fast = _Composer(0.0, "Lunch-hour offers often help slow afternoons. Who are your customers?")
    hook = GatedPlannerHook(SimpleNamespace(), SimpleNamespace(), {}, _Declaration(), composer=fast)
    hook._active.add("rel")
    composed = hook.compose_reply(
        "rel", "what should we try first?", "Who are your customers?", execution_ref="e", piece_states={"who": {"state": "TOLD"}}
    )
    assert composed == "Lunch-hour offers often help slow afternoons. Who are your customers?"
    # its own step, so its pass key never equals the reader's (AI Runtime refuses one key bound to two requests)
    assert fast.step_index == COMPOSER_STEP_INDEX != 0
    assert '"who": "TOLD"' in (fast.payload or "")

    slow = _Composer(2.5, "Too late?")
    hook = GatedPlannerHook(
        SimpleNamespace(), SimpleNamespace(), {"TRIAL_READER_TIMEOUT_SECONDS": "1"}, _Declaration(), composer=slow
    )
    hook._active.add("rel")
    assert hook.compose_reply("rel", "hello", "Who?", execution_ref="e") is None


def test_the_published_layer_is_the_text_of_its_file_and_the_init_file_is_idempotent() -> None:
    sql = INIT.read_text(encoding="utf-8")
    assert sql.startswith("-- wc177-apply: update\n")
    assert not re.search(r"^\s*(BEGIN|COMMIT)\b", sql, re.M | re.I)
    texts = re.findall(r"\$layer_text\$(.*?)\$layer_text\$", sql, re.S)
    assert texts == [LAYER.read_text(encoding="utf-8").rstrip("\n")]
    assert "'skill_trial_composer', 1" in sql and "'PUBLISHED'" in sql and "ON CONFLICT (name, version) DO NOTHING" in sql
    assert lint_sql(INIT.name, sql) == [] and update_rule_findings(INIT.name, sql) == []
    text = LAYER.read_text(encoding="utf-8")
    assert '{"reply":' in text and "never include a link" in text.lower()


def test_a_promise_or_personal_data_in_a_composed_reply_is_refused_by_the_declared_guards() -> None:
    import json

    from trial_planner_runtime import violates_declared_guards

    guards = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text(encoding="utf-8"))[
        "guards"
    ]
    assert violates_declared_guards("We guarantee the result for your bakery.", guards)
    assert not violates_declared_guards("A lunch-hour offer is one suggestion to try. Who are your customers?", guards)


def _generate_answer(response):
    import asyncio

    from test_wc220_trial_eyes_and_pass import context, scope_with_turn
    from trial_model_pass import PassGrant, TrialPassGeneration, use_grant

    class Gateway:
        async def generate(self, trusted, key, payload):
            return response

    class Bridge:
        def call(self, coroutine):
            return asyncio.run(coroutine)

    grant = PassGrant(
        "b1f0c9a2-0000-4000-8000-0000000000a1",
        "model:r1:0:0",
        "res_1",
        70,
        1,
        "tr_planner0",
        "22222222-2222-4222-8222-222222222222",
        {"mandateId": "p1"},
        70,
    )
    body = {"promptLayers": {"L4": "x"}, "tier": "MID", "input": {"text": "facts only", "language": "en"}}
    with use_grant(grant):
        return TrialPassGeneration(Gateway(), Bridge(), scope_with_turn().turn).generate(context(), body)


def test_only_the_proven_pre_dispatch_conflict_is_a_refusal_and_every_other_outcome_stays_unresolved() -> None:
    import httpx

    refused = {"state": "REFUSED", "reason": "GENERATION_IDEMPOTENCY_BINDING_CONFLICT"}
    unresolved = {"state": "UNRESOLVED", "reason": "POLICY_OR_DEPENDENCY_UNAVAILABLE"}
    # the durable lookup raised before dispatch: a refusal
    assert _generate_answer(httpx.Response(409, json={"code": "GENERATION_IDEMPOTENCY_BINDING_CONFLICT"})) == refused
    # the broad conflict code can follow a provider call, so it is not proof of non-dispatch
    assert _generate_answer(httpx.Response(409, json={"code": "GENERATION_BINDING_CONFLICT"})) == unresolved
    # a conflict with no readable code, a server error and a timeout-shaped 504 are uncertain
    assert _generate_answer(httpx.Response(409, content=b"not json")) == unresolved
    assert _generate_answer(httpx.Response(500, json={"code": "GENERATION_IDEMPOTENCY_BINDING_CONFLICT"})) == unresolved
    assert _generate_answer(httpx.Response(504)) == unresolved
    # a completed generation passes through untouched
    done = {"state": "COMPLETED", "text": "{}", "inputTokens": 5, "outputTokens": 2}
    assert _generate_answer(httpx.Response(200, json=done)) == done


def _spend_and_model(outcome):
    from test_wc220_trial_eyes_and_pass import Handler, scope_with_turn
    from trial_planner_runtime import ToolHandlerModel
    from trial_replay import InMemorySpendPort

    class Spy(InMemorySpendPort):
        releases = 0

        def release(self, reservation, actual_paise):
            self.releases += 1
            super().release(reservation, actual_paise)

    spend = Spy()
    return spend, ToolHandlerModel(Handler(outcome), spend, scope_with_turn(), "demo", layer="l@1", tier="mid", reserve_paise=70)


def _call(model) -> None:
    from test_wc220_trial_eyes_and_pass import MODEL_CONTEXT

    try:
        model.propose(MODEL_CONTEXT)
    except TimeoutError:
        pass


REFUSED_CONFLICT = SimpleNamespace(status="REFUSED", data={}, error_code="binding_conflict", cost_rupees=0.0)
OK_CALL = SimpleNamespace(
    status="OK", data={"text": "{}", "tokens": {"input": 1935, "output": 70}}, error_code=None, cost_rupees=0.05
)


def test_the_error_codes_carry_only_the_pre_dispatch_conflict_to_a_refusal() -> None:
    from tool_handlers.inference import REASON_CODES

    assert REASON_CODES["GENERATION_IDEMPOTENCY_BINDING_CONFLICT"] == "binding_conflict"
    assert "GENERATION_BINDING_CONFLICT" not in REASON_CODES


def test_a_completed_call_settles_on_what_it_measured() -> None:
    # SETTLEMENT mechanics only: a reported cost of 5 paise is settled as 5. It says nothing about whether the price is right.
    spend, model = _spend_and_model(OK_CALL)
    _call(model)
    assert list(spend.settled.values()) == [5]


def test_conversation_generation_reports_no_cost_so_the_call_is_priced_from_its_tokens_at_the_configured_rates(
    monkeypatch,
) -> None:
    # PRICING: AI Runtime's conversation result carries no costRupees, so the tool outcome reads 0.0 and the settlement falls to the token
    # price. The composer's real call (1,935 in, 70 out) at the configured Demo rates is 6.5 paise, rounded up to 7 (matches the live measure).
    tokens_only = SimpleNamespace(
        status="OK", data={"text": "{}", "tokens": {"input": 1935, "output": 70}}, error_code=None, cost_rupees=0.0
    )
    monkeypatch.setenv("TRIAL_MODEL_INPUT_PAISE_PER_MILLION", "2600")
    monkeypatch.setenv("TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION", "21200")
    spend, model = _spend_and_model(tokens_only)
    _call(model)
    assert list(spend.settled.values()) == [7]
    # With no rate configured the price is the rates file's upper bound (92 paise for the same tokens), capped at the reserve: safe, never zero
    monkeypatch.delenv("TRIAL_MODEL_INPUT_PAISE_PER_MILLION")
    monkeypatch.delenv("TRIAL_MODEL_OUTPUT_PAISE_PER_MILLION")
    spend, model = _spend_and_model(tokens_only)
    _call(model)
    assert list(spend.settled.values()) == [70]


def test_an_uncertain_outcome_keeps_the_reserve_as_a_conservative_upper_bound_and_never_settles_zero() -> None:
    # LIMITATION, not final accounting: an unknown provider outcome settles the whole reserve because nothing measured it. That is the
    # existing conservative fallback (an upper bound, not confirmed consumption); reconciling the real amount needs the ledger lifecycle
    # evidence and the provider's own billing, as the incident record states.
    for code in ("outcome_unknown", "model_unavailable"):
        spend, model = _spend_and_model(SimpleNamespace(status="FAILED", data={}, error_code=code, cost_rupees=0.0))
        _call(model)
        assert list(spend.settled.values()) == [70]


def test_a_conflict_with_no_earlier_dispatch_keeps_the_hold_and_settles_nothing() -> None:
    spend, model = _spend_and_model(REFUSED_CONFLICT)
    _call(model)
    # not released at zero and not settled: billing's own expiry resolves the hold, so the exposure stays until then
    assert spend.releases == 0 and spend.settled == {} and spend.remaining("b1f0c9a2-0000-4000-8000-0000000000a1") < spend.cap


def test_a_conflicting_replay_never_releases_the_reservation_of_an_earlier_dispatched_execution() -> None:
    from test_wc220_trial_eyes_and_pass import Handler

    spend, original = _spend_and_model(OK_CALL)
    _call(original)
    settled_before, releases_before = dict(spend.settled), spend.releases
    assert next(iter(settled_before.values())) > 0
    # the replay carries the same turn, so it shares the original reservation; its conflict must leave it exactly as the original settled it
    original._handler = Handler(REFUSED_CONFLICT)
    _call(original)
    assert spend.settled == settled_before and spend.releases == releases_before


def test_a_conflicting_replay_while_the_original_is_still_unsettled_leaves_it_held() -> None:
    from test_wc220_trial_eyes_and_pass import MODEL_CONTEXT, RELATIONSHIP

    spend, model = _spend_and_model(REFUSED_CONFLICT)
    # the original execution reserved this turn and has not settled yet (it may be mid-call)
    spend.reserve(RELATIONSHIP, f"model:{MODEL_CONTEXT['runId']}:{MODEL_CONTEXT['stepIndex']}:0", 70)
    _call(model)
    assert spend.settled == {} and spend.releases == 0 and spend.remaining(RELATIONSHIP) == spend.cap - 70
