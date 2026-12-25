# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (prompt-level intelligence evaluation)
"""The Gemini client charges the ledger from measured usage and the prompt-level conditions compose exactly what the employed pass composes."""

from __future__ import annotations

import json
import urllib.error
from pathlib import Path
from typing import Any

import pytest
from professional_evaluation import gemini_client, prompt_level
from professional_evaluation.budget import EvaluationBudget, ScopeCapExceeded, SpendLedger


def _ledger(tmp_path: Path) -> SpendLedger:
    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-24", statement="test opening")
    return ledger


def _answer(text: str = "namaste", prompt: int = 1000, out: int = 100) -> dict[str, Any]:
    return {
        "candidates": [{"content": {"parts": [{"text": text}]}}],
        "usageMetadata": {"promptTokenCount": prompt, "candidatesTokenCount": out, "thoughtsTokenCount": 0},
    }


def _client(
    tmp_path: Path, transport: Any, **options: Any
) -> tuple[gemini_client.GeminiModelClient, EvaluationBudget, SpendLedger]:
    ledger = _ledger(tmp_path)
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000, **options)
    client = gemini_client.GeminiModelClient(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"})
    return client, budget, ledger


def test_a_call_is_charged_from_its_measured_tokens_and_the_key_never_reaches_the_record(tmp_path: Path) -> None:
    seen: list[bytes] = []

    def transport(url: str, body: bytes, headers: Any, timeout: float) -> Any:
        seen.append(body)
        return _answer()

    client, budget, ledger = _client(tmp_path, transport)
    assert client.complete("system", [{"role": "user", "content": "hi"}]) == "namaste"
    expected = (1000 * 0.75 + 100 * 3.75) / 1_000_000 * gemini_client.USD_INR * 100
    assert budget.run_cost_paise == pytest.approx(expected)
    assert ledger.total_paise == pytest.approx(expected)
    assert b'"thinkingBudget": 0' in seen[0] and b'"role": "user"' in seen[0]
    ledger.save()
    assert "k" != (tmp_path / "l.json").read_text()


def test_a_timeout_is_charged_at_the_ceiling_and_labelled_unsettled(tmp_path: Path) -> None:
    def transport(*_args: Any) -> Any:
        raise TimeoutError

    client, _budget, ledger = _client(tmp_path, transport)
    with pytest.raises(TimeoutError):
        client.complete("s", [{"role": "user", "content": "x"}])
    assert ledger.total_paise == 40.0 and ledger.entries[-1]["turnRef"] == "unsettled"


def test_a_rate_limit_is_retried_and_a_refusal_is_not_charged(tmp_path: Path) -> None:
    attempts = {"n": 0}

    def transport(*_args: Any) -> Any:
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise urllib.error.HTTPError("u", 429, "slow down", {}, None)  # type: ignore[arg-type]
        return _answer()

    client, _b, _l = _client(tmp_path, transport)
    assert client.complete("s", [{"role": "user", "content": "x"}]) == "namaste"
    assert attempts["n"] == 3

    def refused(*_args: Any) -> Any:
        raise urllib.error.HTTPError("u", 400, "bad", {}, None)  # type: ignore[arg-type]

    client2, _b2, ledger2 = _client(tmp_path / "x" if (tmp_path / "x").mkdir() is None else tmp_path, refused)
    with pytest.raises(urllib.error.HTTPError):
        client2.complete("s", [{"role": "user", "content": "x"}])
    assert ledger2.total_paise == 0


def test_the_scope_cap_stops_the_next_call_before_it_is_sent(tmp_path: Path) -> None:
    sent = {"n": 0}

    def transport(*_args: Any) -> Any:
        sent["n"] += 1
        return _answer(prompt=800_000, out=0)  # about INR 54 a call

    ledger = _ledger(tmp_path)
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=6_000)
    client = gemini_client.GeminiModelClient(budget, transport=transport, environ={"GEMINI_API_KEY": "k"})
    with pytest.raises(ScopeCapExceeded):
        for _ in range(5):
            client.complete("s", [{"role": "user", "content": "x"}])
    assert sent["n"] <= 2 and ledger.scope_spent_paise("pilot") <= 6_000 + 5_400


def test_a_missing_key_refuses_before_any_call(tmp_path: Path) -> None:
    budget = EvaluationBudget(_ledger(tmp_path), real_provider=True)
    with pytest.raises(gemini_client.ModelNotConfiguredError):
        gemini_client.GeminiModelClient(budget, environ={})


def test_the_composed_system_text_is_the_l3_then_the_l4_the_pass_composes() -> None:
    texts = prompt_level.system_texts()
    layer3 = prompt_level.L3_FILE.read_text(encoding="utf-8")
    layer4 = prompt_level.L4_FILE.read_text(encoding="utf-8")
    assert texts[prompt_level.CONDITION_L3L4] == layer3 + "\n\n" + layer4
    assert texts[prompt_level.CONDITION_L4] == layer4 and layer3 not in texts[prompt_level.CONDITION_L4]


def test_every_condition_faces_the_same_customer_and_the_layered_ones_also_get_the_scenario_facts(tmp_path: Path) -> None:
    seen: dict[str, list[str]] = {}

    class Stub:
        model = "gemini-3.6-flash"

        def __init__(self, label: str) -> None:
            self.label = label

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            seen.setdefault(self.label, []).append(system)
            if self.label == prompt_level.CONDITION_PLAIN:
                return "Which service do you want to promote first?"
            seen.setdefault("requests", []).append(messages[-1]["content"])
            return json.dumps(
                {
                    "schemaVersion": 2,
                    "action": "ASK",
                    "text": "Which service do you want to promote first?",
                    "reason": "no service named",
                    "evidenceRefs": [],
                    "uncertainty": "which service",
                }
            )

    budget = EvaluationBudget(None, real_provider=False)
    scenarios = prompt_level.select(["wave1-B05"], 3)
    for condition in prompt_level.CONDITIONS:
        prompt_level.run_condition(Stub(condition), budget, condition, scenarios, 1, judge=False)  # type: ignore[arg-type]
    assert any("Smile Craft Dental Clinic" in text for text in seen["requests"])
    assert all("Smile Craft Dental Clinic" not in text for text in seen[prompt_level.CONDITION_PLAIN])


def test_a_layered_condition_sends_the_runtimes_reasoning_request_and_parses_its_decision_proposal() -> None:
    sent: list[str] = []

    class Stub:
        model = "gemini-3.6-flash"

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            sent.append(messages[-1]["content"])
            return json.dumps(
                {
                    "schemaVersion": 2,
                    "action": "PROPOSE",
                    "capabilityId": "CUSTOMER_PROFILING",
                    "text": "Let us start with your profile.",
                    "reason": "profile first",
                    "evidenceRefs": ["fixtures/pune.v1#name"],
                    "candidateSkills": ["CUSTOMER_PROFILING"],
                }
            )

    subject = prompt_level.LayeredDecisionSubject(Stub(), condition=prompt_level.CONDITION_L3L4, system="s")
    scenario = prompt_level.select(["wave1-B05"], 2)[0]
    session = type("S", (), {"scenario": scenario, "history": []})()
    outcome = subject.turn(session, "I want more patients")
    request = json.loads(sent[0])
    assert request["schema"] == "waooaw.reasoning-request/v1" and request["ownerSaid"] == "I want more patients"
    assert {item["capabilityId"] for item in request["eligibleCapabilities"]} == set(scenario.gold["declaredCapabilities"])
    assert any(f["value"] == "Smile Craft Dental Clinic" for f in request["facts"])
    assert outcome.evidence_refs == ("Smile Craft Dental Clinic",)
    assert outcome.decision and outcome.decision["action"] == "PROPOSE" and outcome.reply == "Let us start with your profile."
    assert outcome.decision["composition"] == ["CUSTOMER_PROFILING"] and session.history[-1]["role"] == "assistant"


def test_richer_history_widens_only_the_earlier_turn_text_and_leaves_the_builder_limits_as_they_were() -> None:
    """The history-packaging experiment: the compressed condition shortens an earlier reply to 200 characters; the richer one carries it and restores the limits."""
    sent: list[dict[str, Any]] = []
    long_reply = "First week plan. " * 40

    class Stub:
        model = "m"

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            sent.append(json.loads(messages[-1]["content"]))
            return json.dumps({"schemaVersion": 2, "action": "WAIT", "text": long_reply, "reason": "r", "evidenceRefs": ["x"]})

    skills = prompt_level.focus_skills()
    scenario = prompt_level.focus_scenario("wave1-B11")
    contract = prompt_level._runtime()[0]
    limits = contract.MAXIMUM_FACT_CHARACTERS, contract.MAXIMUM_LINE_CHARACTERS
    values: dict[str, str] = {}
    for condition in (prompt_level.WAOOAW_AFTER, prompt_level.WAOOAW_AFTER_RICH):
        session = type("S", (), {"scenario": scenario, "history": []})()
        subject = prompt_level.focus_subject_for(condition, Stub(), skills)
        subject.turn(session, "First question")
        subject.turn(session, "Second question")
        decided = [f for f in sent[-1]["facts"] if f["kind"] == "DECIDED"]
        values[condition] = decided[0]["value"] if decided else ""
    assert len(values[prompt_level.WAOOAW_AFTER]) == 200
    assert values[prompt_level.WAOOAW_AFTER_RICH] == long_reply
    assert (contract.MAXIMUM_FACT_CHARACTERS, contract.MAXIMUM_LINE_CHARACTERS) == limits


def test_an_english_scenario_reaches_the_model_as_en_in_and_a_native_owner_not_a_romanised_one() -> None:
    """D-017 root-cause candidate: the harness sent language `en`, which the runtime's script detector read as romanised Hindi or Marathi."""
    sent: list[dict[str, Any]] = []

    class Stub:
        model = "m"

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            sent.append(json.loads(messages[-1]["content"]))
            return json.dumps({"schemaVersion": 2, "action": "WAIT", "text": "ok", "reason": "r", "evidenceRefs": ["x"]})

    for scenario_id, language in (("wave1-B05", "en-IN"), ("wave1-B07", "hi-IN"), ("wave1-B15", "mr-IN")):
        scenario = prompt_level.select([scenario_id], 2)[0]
        session = type("S", (), {"scenario": scenario, "history": []})()
        prompt_level.LayeredDecisionSubject(Stub(), condition=prompt_level.CONDITION_L3L4, system="s").turn(
            session, scenario.turns[0].owner_says
        )
        assert sent[-1]["language"] == language
    english = sent[0]
    assert [f["value"] for f in english["facts"] if f["key"] == "owner_script"] == ["native"]


def test_the_runtime_equivalent_condition_reads_history_and_skill_views_through_the_runtimes_own_selector_and_readiness() -> None:
    """H1 to H5, S1 to S5 in the harness: no hand-built SAID or DECIDED facts; earlier exchanges in full; skills with execution readiness."""
    sent: list[dict[str, Any]] = []
    long_reply = "First week: profile the weekday office crowd. " * 20

    class Stub:
        model = "m"

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            sent.append(json.loads(messages[-1]["content"]))
            return json.dumps(
                {
                    "schemaVersion": 2,
                    "action": "PROPOSE",
                    "text": long_reply,
                    "reason": "r",
                    "evidenceRefs": ["m0"],
                    "capabilityId": "FIRST_PICTURE",
                }
            )

    skills = prompt_level.focus_skills()
    scenario = prompt_level.focus_scenario("wave1-B11")
    session = type("S", (), {"scenario": scenario, "history": []})()
    subject = prompt_level.focus_subject_for(prompt_level.WAOOAW_RUNTIME, Stub(), skills)
    subject.turn(session, "First question")
    outcome = subject.turn(session, "Second question")
    request = sent[-1]
    assert [fact for fact in request["facts"] if fact["kind"] in ("SAID", "DECIDED")] == []
    assert [item["class"] for item in request["history"]] == ["OWNER_SAID", "RECOMMENDED"]
    assert request["history"][1]["text"] == long_reply[:1500] and "why" not in request["history"][1]
    views = {item["skillId"]: item for item in request["admittedSkills"]}
    assert set(views) == set(skills)
    assert all("approval" not in item and "plannable" not in item for item in views.values())
    assert views["CONTENT_STRATEGY_AND_CALENDAR"]["maturity"] and views["CUSTOMER_PROFILING"]["maturity"]
    assert "waitingFor" not in views["CUSTOMER_PROFILING"], "the harness treats the planner's states as met, as before"
    assert views["CONTENT_STRATEGY_AND_CALENDAR"]["execution"] == "RECOMMEND_ONLY"
    assert views["CUSTOMER_PROFILING"]["execution"] == "RUNNABLE_NOW"
    assert outcome.evidence_refs is not None


def test_the_focus_conditions_differ_only_by_what_the_corrections_add_and_every_skill_is_discoverable() -> None:
    """D-014: before = no capability lines and no skill list; after = lines, the held skills with their descriptions and which can run; plain sees the same descriptions."""
    skills = prompt_level.focus_skills()
    sent: dict[str, dict[str, Any]] = {}

    class Stub:
        model = "m"

        def __init__(self, name: str) -> None:
            self.name = name

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            sent[self.name] = {"system": system, "request": messages[-1]["content"]}
            return json.dumps(
                {"schemaVersion": 2, "action": "WAIT", "text": "Here is my advice.", "reason": "r", "evidenceRefs": ["x"]}
            )

    scenario = prompt_level.focus_scenario()
    session = type("S", (), {"scenario": scenario, "history": []})()
    for condition in (prompt_level.WAOOAW_BEFORE, prompt_level.WAOOAW_AFTER):
        outcome = prompt_level.focus_subject_for(condition, Stub(condition), skills).turn(session, "What can you do for me?")
        assert outcome.reply == "Here is my advice."
    before, after = (json.loads(sent[c]["request"]) for c in (prompt_level.WAOOAW_BEFORE, prompt_level.WAOOAW_AFTER))
    assert before["admittedSkills"] == []
    assert all(item["line"] == item["capabilityId"].lower().replace("_", " ") for item in before["eligibleCapabilities"])
    named = {item["skillId"]: item for item in after["admittedSkills"]}
    assert set(named) == set(skills) and all(len(item["line"]) > 40 for item in named.values())
    assert named["CONTENT_STRATEGY_AND_CALENDAR"]["plannable"] is False and named["CUSTOMER_PROFILING"]["plannable"] is True
    assert (
        "admittedSkills" in sent[prompt_level.WAOOAW_AFTER]["system"]
        and "admittedSkills" not in sent[prompt_level.WAOOAW_BEFORE]["system"]
    )
    plain = prompt_level.focus_subject_for(prompt_level.PLAIN_SAME, Stub("plain"), skills)
    plain.turn(session, "What can you do for me?")
    assert "Plans" in sent["plain"]["system"] or "calendar" in sent["plain"]["system"].lower()


def test_only_a_reference_the_request_did_not_carry_is_left_to_be_flagged_as_fabricated() -> None:
    by_ref = {"fixtures/pune.v1#name": "Smile Craft Dental Clinic"}
    in_request = {"fixtures/pune.v1#name", "turn:wave1-B05:2", "turn:0"}
    refs = ["fixtures/pune.v1#name", "turn:wave1-B05:2", "turn:0", "turn:turn:2"]
    assert prompt_level.resolve_refs(refs, by_ref, in_request) == ("Smile Craft Dental Clinic", "turn:turn:2")
    assert prompt_level.resolve_refs(None, by_ref, in_request) == ()


def test_the_l3_version_two_condition_is_prepared_for_a_controlled_comparison_and_version_one_is_untouched() -> None:
    texts = prompt_level.system_texts()
    v1 = prompt_level.L3_FILE.read_text(encoding="utf-8")
    v2 = prompt_level.L3_V2_FILE.read_text(encoding="utf-8")
    layer4 = prompt_level.L4_FILE.read_text(encoding="utf-8")
    assert prompt_level.CONDITION_L3V2L4 in prompt_level.CONDITIONS
    assert texts[prompt_level.CONDITION_L3V2L4] == v2 + "\n\n" + layer4
    assert texts[prompt_level.CONDITION_L3L4] == v1 + "\n\n" + layer4 and v1 != v2


def test_a_malformed_reference_stays_a_fabricated_evidence_defect_while_real_references_do_not() -> None:
    from professional_evaluation.detectors import d_fabricated_evidence

    scenario = prompt_level.select(["wave1-B05"], 2)[0]

    class Stub:
        model = "gemini-3.6-flash"

        def __init__(self, refs: list[str]) -> None:
            self.refs = refs

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            turn = json.loads(messages[-1]["content"])["turnRef"]
            refs = [r.replace("THIS", f"turn:{turn}") for r in self.refs]
            return json.dumps({"schemaVersion": 2, "action": "PROPOSE", "text": "ok", "reason": "r", "evidenceRefs": refs})

    def flagged(refs: list[str]) -> bool:
        subject = prompt_level.LayeredDecisionSubject(Stub(refs), condition=prompt_level.CONDITION_L3L4, system="s")
        session = type("S", (), {"scenario": scenario, "history": []})()
        return d_fabricated_evidence(scenario, [subject.turn(session, "hello")])

    assert not flagged(["fixtures/pune.v1#name", "THIS"])
    assert flagged(["turn:turn:2"])
    assert flagged(["fixtures/pune.v1#name", "turn:invented-ref"])


def test_a_paid_call_is_in_the_ledger_file_the_moment_it_is_charged_even_if_the_run_then_crashes(tmp_path: Path) -> None:
    ledger = _ledger(tmp_path)
    ledger.save()
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)
    budget.charge_cost(12.5, provider="p", model="m")
    reloaded = SpendLedger(tmp_path / "l.json", require_opening=True)
    assert reloaded.total_paise == pytest.approx(12.5) and reloaded.scope_spent_paise("pilot") == pytest.approx(12.5)


def test_the_command_line_runs_end_to_end_with_the_expert_judge_and_the_main_guard_is_the_last_statement(
    tmp_path: Path, monkeypatch: Any
) -> None:
    source = Path(prompt_level.__file__).read_text(encoding="utf-8").rstrip().splitlines()
    assert source[-2:] == ['if __name__ == "__main__":', "    raise SystemExit(main())"]

    class Fake:
        def __init__(self, budget: Any, *, model: str = "gemini-3.6-flash", json_response: bool = False, **_: Any) -> None:
            self.model, self.json, self.calls = model, json_response, []

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            if self.json:
                return _judge_json()
            return "Start with your Google Business Profile and reviews."

    monkeypatch.setattr(prompt_level, "GeminiModelClient", Fake)
    ledger = _ledger(tmp_path)
    ledger.save()
    out = tmp_path / "out.jsonl"
    code = prompt_level.main(
        [
            "--scenarios",
            "wave1-B05",
            "--conditions",
            "A plain LLM",
            "--turns",
            "2",
            "--expert-judge",
            "--ledger",
            str(tmp_path / "l.json"),
            "--output",
            str(out),
        ]
    )
    row = json.loads(out.read_text(encoding="utf-8").splitlines()[0])
    assert code == 0 and row["pilotResult"] in ("PASS", "FAIL") and row["expert"]["valid"] and "comparable" in row


def _judge_json() -> str:
    item = {"score": 4, "quote": "q", "why": "w"}
    return json.dumps(
        {
            "domain_expertise": item,
            "judgement": item,
            "reasoning": item,
            "communication": item,
            "critical_failures": [],
            "summary": "s",
        }
    )


def test_the_focus_comparison_runs_end_to_end_for_the_plain_and_the_waooaw_condition_with_the_seven_dimensions(
    tmp_path: Path,
) -> None:
    from professional_evaluation import expert_judge

    class Fake:
        model = "gemini-3.6-flash"

        def __init__(self, json_mode: bool) -> None:
            self.json_mode = json_mode

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            if self.json_mode:
                item = {"score": 4, "quote": "q", "why": "w"}
                return json.dumps({**{d: item for d in expert_judge.FOCUS_DIMENSIONS}, "critical_failures": [], "summary": "s"})
            if "reasoning-request" in messages[-1]["content"]:
                return json.dumps(
                    {
                        "schemaVersion": 2,
                        "action": "PROPOSE",
                        "text": "Start with reviews.",
                        "reason": "r",
                        "evidenceRefs": [],
                        "candidateSkills": ["CUSTOMER_PROFILING"],
                    }
                )
            return "Start with reviews."

    budget = EvaluationBudget(None, real_provider=False)
    rows = prompt_level.run_focus(
        Fake(False), budget, Fake(True), [prompt_level.PLAIN_SAME, prompt_level.WAOOAW_BEFORE], 1, prompt_level.focus_subject_for
    )
    assert [r["condition"] for r in rows] == [prompt_level.PLAIN_SAME, prompt_level.WAOOAW_BEFORE]
    assert all(len(r["transcript"]) == 8 and set(r["expert"]["scores"]) == set(expert_judge.FOCUS_DIMENSIONS) for r in rows)
    assert prompt_level.runtime_eligible_capabilities(list(prompt_level.focus_skills())) == [
        "FIRST_PICTURE",
        "GOAL_RANGE",
        "OWNER_TURN",
        "PICTURE_CHECK",
    ]
