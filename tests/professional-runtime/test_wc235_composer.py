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


def test_a_generation_refused_for_a_binding_conflict_settles_nothing() -> None:
    import asyncio

    import httpx
    from test_wc220_trial_eyes_and_pass import RELATIONSHIP, context, scope_with_turn
    from tool_handlers.inference import REASON_CODES
    from trial_model_pass import PassGrant, TrialPassGeneration, use_grant

    class Gateway:
        async def generate(self, trusted, key, payload):
            return httpx.Response(409, json={"code": "GENERATION_BINDING_CONFLICT"})

    class Bridge:
        def call(self, coroutine):
            return asyncio.run(coroutine)

    grant = PassGrant(
        RELATIONSHIP,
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
        answer = TrialPassGeneration(Gateway(), Bridge(), scope_with_turn().turn).generate(context(), body)
    # AI Runtime raises this before it dispatches, so it is a refusal (settled at 0), not an unknown outcome (settled at the reserve)
    assert answer == {"state": "REFUSED", "reason": "GENERATION_BINDING_CONFLICT"}
    assert REASON_CODES["GENERATION_BINDING_CONFLICT"] == "binding_conflict"
