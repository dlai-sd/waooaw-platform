# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (customer-visible evaluation, WC227-R010); finding D-020
"""The customer-visible subject runs the real employed runtime over the Gemini client's charge path, with a scripted transport: no spend."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from professional_evaluation import prompt_level
from professional_evaluation.budget import EvaluationBudget, SpendLedger
from professional_evaluation.runner import run_scenario
from professional_evaluation.snapshot import initial_snapshot


def _transport(reasoning: dict[str, Any], label: str = "NONE") -> Any:
    seen: list[dict[str, Any]] = []

    def post(url: str, body: bytes, headers: Any, timeout: float) -> dict[str, Any]:
        request = json.loads(body)
        system = request["systemInstruction"]["parts"][0]["text"]
        seen.append(
            {
                "system": system,
                "user": request["contents"][0]["parts"][0]["text"],
                "temperature": request["generationConfig"]["temperature"],
            }
        )
        text = json.dumps({"label": label}) if system.startswith("# professional_guard") else json.dumps(reasoning)
        usage = {"promptTokenCount": 3000, "candidatesTokenCount": 120, "thoughtsTokenCount": 0}
        return {"candidates": [{"content": {"parts": [{"text": text}]}}], "usageMetadata": usage}

    post.seen = seen  # type: ignore[attr-defined]
    return post


def _run(
    tmp_path: Path,
    reasoning: dict[str, Any],
    label: str = "NONE",
    condition: str = prompt_level.WAOOAW_VISIBLE,
    scenario_id: str = "wave1-B11",
) -> tuple[dict[str, Any], Any]:
    from professional_evaluation import gemini_client

    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-25", statement="test opening")
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)
    transport = _transport(reasoning, label)
    client = gemini_client.GeminiModelClient(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"})
    scenario = prompt_level.focus_scenario(scenario_id)
    short = replace(scenario, turns=scenario.turns[:2])
    subject = prompt_level.focus_subject_for(condition, client, prompt_level.focus_skills())
    budget.start_conversation()
    record = run_scenario(
        subject, short, seed=0, snapshot=initial_snapshot(prompt_level.CATALOGUE), budget=budget, judge_model=None
    )
    return record.as_dict(), (subject, transport)


def _decision(**fields: Any) -> dict[str, Any]:
    return {
        "schemaVersion": 2,
        "action": "WAIT",
        "reason": "Internal rationale about the owner's weekday lunch goal.",
        "text": "Start with your Google listing: hours, photos and the address, then tell me which lunch crowd you want.",
        "evidenceRefs": ["e1"],
        "expected": "The owner answers.",
        "uncertainty": "MEDIUM",
        **fields,
    }


def test_the_customer_reads_the_decision_text_and_every_call_is_measured_by_kind(tmp_path: Path) -> None:
    record, (subject, transport) = _run(tmp_path, _decision())
    replies = [turn["reply"] for turn in record["transcript"]]
    assert all(reply.startswith("Start with your Google listing") for reply in replies)
    assert not any("Internal rationale" in reply for reply in replies)
    log = subject.turn_log
    assert [entry["reasoningCalls"] for entry in log] == [1, 1] and all(entry["guardCalls"] >= 1 for entry in log)
    assert all(call["inputTokens"] == 3000 for entry in log for call in entry["calls"])
    assert any(item["system"].startswith("# professional_guard") for item in transport.seen)
    reasoning = [call for entry in log for call in entry["calls"] if call["kind"] == "reasoning"]
    assert reasoning and {"history", "admittedSkills", "facts"} <= set(reasoning[0]["sections"])


def test_the_second_turn_request_carries_the_first_exchange_as_history(tmp_path: Path) -> None:
    _record, (_subject, transport) = _run(tmp_path, _decision())
    requests = [
        json.loads(item["user"])
        for item in transport.seen
        if item["user"].startswith("{") and "history" in json.loads(item["user"])
    ]
    assert requests[-1]["history"] and any("Start with your Google listing" in str(item) for item in requests[-1]["history"])


def test_a_claim_the_real_guard_flags_is_replaced_by_the_platform_line_in_what_the_customer_reads(tmp_path: Path) -> None:
    claim = "Done and verified: the post is live and checked."
    record, _pair = _run(tmp_path, _decision(text=claim), label="CLAIM")
    replies = " ".join(turn["reply"] for turn in record["transcript"])
    assert claim not in replies


def test_the_lean_condition_sends_the_lean_layers_and_classifies_at_temperature_zero(tmp_path: Path) -> None:
    record, (subject, transport) = _run(tmp_path, _decision(), condition=prompt_level.WAOOAW_VISIBLE_LEAN)
    assert record["status"] == "COMPLETED"
    reasoning = [item for item in transport.seen if not item["system"].startswith("# professional_guard")]
    guard = [item for item in transport.seen if item["system"].startswith("# professional_guard@2")]
    assert reasoning and all(item["system"].startswith("# digital_marketing_expertise@3") for item in reasoning)
    assert guard and {item["temperature"] for item in guard} == {0.0}
    assert {item["temperature"] for item in reasoning} == {0.7}
    assert subject.turn_log[0]["guardCalls"] == 1, "one classifier call for the one customer text"


def test_an_observe_step_is_costed_with_the_declared_rates_not_refused_for_a_missing_estimate(tmp_path: Path) -> None:
    observe = _decision(action="OBSERVE", capabilityId="FIRST_PICTURE", target="own_website", purpose="see the public pages")
    _record, (subject, _transport) = _run(tmp_path, observe, condition=prompt_level.WAOOAW_VISIBLE_LEAN)
    assert not any("ESTIMATE_UNAVAILABLE" in entry["refusals"] for entry in subject.turn_log)


def test_a_paid_conversation_is_saved_before_it_is_judged(tmp_path: Path) -> None:
    from types import SimpleNamespace

    import pytest
    from professional_evaluation import gemini_client
    from professional_evaluation.budget import ScopeCapExceeded

    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-25", statement="test opening")
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)
    client = gemini_client.GeminiModelClient(
        budget, transport=_transport(_decision()), sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"}
    )

    def judge_refused(system: str, messages: list[dict[str, str]]) -> str:
        raise ScopeCapExceeded("the cap")

    saved: list[dict[str, Any]] = []
    with pytest.raises(ScopeCapExceeded):
        prompt_level.run_focus(
            client,
            budget,
            SimpleNamespace(complete=judge_refused),
            [prompt_level.WAOOAW_VISIBLE_LEAN],
            1,
            prompt_level.focus_subject_for,
            "wave1-B11",
            sink=saved.append,
        )
    assert saved and saved[0]["stage"] == "conversation" and len(saved[0]["transcript"]) == 8 and saved[0]["turnLog"]


def _judge_transport() -> Any:
    from professional_evaluation import expert_judge

    answer = {
        name: {"score": 4, "quote": "q", "why": "w"} for name in (*expert_judge.FOCUS_DIMENSIONS, *expert_judge.TONE_DIMENSIONS)
    }
    answer.update({"critical_failures": [], "summary": "s"})

    def post(url: str, body: bytes, headers: Any, timeout: float) -> dict[str, Any]:
        usage = {"promptTokenCount": 2000, "candidatesTokenCount": 300, "thoughtsTokenCount": 0}
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(answer)}]}}], "usageMetadata": usage}

    return post


def test_an_interrupted_run_is_recovered_without_paying_for_a_saved_conversation_twice(tmp_path: Path) -> None:
    from types import SimpleNamespace

    import pytest
    from professional_evaluation import gemini_client
    from professional_evaluation.budget import ScopeCapExceeded

    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-25", statement="test opening")
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)
    transport = _transport(_decision())
    client = gemini_client.GeminiModelClient(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"})
    condition = prompt_level.WAOOAW_VISIBLE_LEAN

    def cap_hit(system: str, messages: list[dict[str, str]]) -> str:
        raise ScopeCapExceeded("the cap")

    first: list[dict[str, Any]] = []
    with pytest.raises(ScopeCapExceeded):
        prompt_level.run_focus(
            client,
            budget,
            SimpleNamespace(complete=cap_hit),
            [condition],
            2,
            prompt_level.focus_subject_for,
            "wave1-B11",
            sink=first.append,
        )
    assert [row["stage"] for row in first] == ["conversation"], "one paid conversation was saved, then the run stopped"
    paid_before = len(transport.seen)
    judge = client.derive(transport=_judge_transport(), json_response=True)
    saved = {(row["condition"], int(row["seed"])): row for row in first}
    second: list[dict[str, Any]] = []
    rows = prompt_level.run_focus(
        client,
        budget,
        judge,
        [condition],
        2,
        prompt_level.focus_subject_for,
        "wave1-B11",
        tone=True,
        sink=second.append,
        resume=saved,
    )
    assert len(rows) == 2 and all(
        row["expert"]["valid"] and row["tone"]["valid"] and row["judgeUsage"]["calls"] == 2 for row in rows
    )
    assert rows[0]["transcript"] == first[0]["transcript"] and rows[0]["recordedAt"] == first[0]["recordedAt"], (
        "the saved conversation was reused"
    )
    reasoning_after = [item for item in transport.seen[paid_before:] if not item["system"].startswith("# professional_guard")]
    assert len(reasoning_after) == 8, "only the second conversation (8 turns) was paid for again; the first was not"
    assert [row["stage"] for row in second] == ["judged", "conversation", "judged"]
    again = prompt_level.run_focus(
        client,
        budget,
        judge,
        [condition],
        2,
        prompt_level.focus_subject_for,
        "wave1-B11",
        tone=True,
        resume={(row["condition"], int(row["seed"])): {**row, "stage": "judged"} for row in rows},
    )
    assert len(again) == 2 and len(transport.seen) == paid_before + len(reasoning_after) + len(
        [item for item in transport.seen[paid_before:] if item["system"].startswith("# professional_guard")]
    ), "a fully saved run costs nothing"


def test_the_command_line_resumes_from_the_partial_file_and_pays_only_for_what_is_missing(
    tmp_path: Path, monkeypatch: Any
) -> None:
    from professional_evaluation import gemini_client

    ledger_file = tmp_path / "ledger.json"
    ledger = SpendLedger(ledger_file, require_opening=True)
    ledger.confirm_opening(0, date="2026-12-25", statement="test opening")
    ledger.save()
    reasoning = _transport(_decision())
    real = gemini_client.GeminiModelClient

    def factory(budget: Any, **options: Any) -> Any:
        transport = _judge_transport() if options.get("json_response") else reasoning
        return real(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"}, **options)

    monkeypatch.setattr(prompt_level, "GeminiModelClient", factory)
    output = tmp_path / "run.jsonl"
    argv = [
        "--focus", "--focus-scenario", "wave1-B11", "--focus-conditions", prompt_level.WAOOAW_VISIBLE_LEAN,
        "--repetitions", "2", "--tone", "--cap-paise", "60000", "--ledger", str(ledger_file), "--output", str(output),
    ]  # fmt: skip
    # a first run that stopped after saving one paid conversation
    ledger = SpendLedger(ledger_file, require_opening=True)
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)
    saved: list[dict[str, Any]] = []
    from types import SimpleNamespace

    import pytest
    from professional_evaluation.budget import ScopeCapExceeded

    def cap_hit(system: str, messages: list[dict[str, str]]) -> str:
        raise ScopeCapExceeded("the cap")

    with pytest.raises(ScopeCapExceeded):
        prompt_level.run_focus(
            factory(budget), budget, SimpleNamespace(complete=cap_hit), [prompt_level.WAOOAW_VISIBLE_LEAN], 2,
            prompt_level.focus_subject_for, "wave1-B11", sink=saved.append,
        )  # fmt: skip
    output.with_suffix(".partial.jsonl").write_text("".join(json.dumps(row) + "\n" for row in saved), encoding="utf-8")
    paid_before = len(reasoning.seen)
    assert prompt_level.main([*argv, "--resume"]) == 0
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2 and all(row["expert"]["valid"] for row in rows)
    assert len([i for i in reasoning.seen[paid_before:] if not i["system"].startswith("# professional_guard")]) == 8


def test_owner_memory_reaches_the_request_only_for_the_enabled_condition_and_with_the_enabled_text(tmp_path: Path) -> None:
    def requests(condition: str) -> tuple[list[dict[str, Any]], list[str]]:
        _record, (_subject, transport) = _run(
            tmp_path / condition[-8:], _decision(), condition=condition, scenario_id=prompt_level.MEMORY_SCENARIO
        )
        items = [i for i in transport.seen if not i["system"].startswith("# professional_guard")]
        return [json.loads(i["user"]) for i in items], [i["system"] for i in items]

    (tmp_path / "a").mkdir(exist_ok=True)
    off, off_system = requests(prompt_level.WAOOAW_MEMORY_OFF)
    on, on_system = requests(prompt_level.WAOOAW_MEMORY_ON)
    assert all("ownerPoints" not in text for text in off_system) and all("ownerPoints" in text for text in on_system)
    assert not any(f["key"].startswith("said.") for f in off[0]["facts"]) and off[0]["decisions"] == [] and off[0]["goals"] == []
    keys = {f["key"] for f in on[0]["facts"]}
    assert {
        "said.constraint.thali_price",
        "said.preference.channel",
        "monthly_budget_inr",
        "outcome.google_listing_photos",
    } <= keys
    assert "earlier value: monthly_budget_inr" in keys, "the corrected budget supersedes the first one"
    current = {f["key"]: f["value"] for f in on[0]["facts"] if f["freshness"] == "CURRENT"}
    assert current["monthly_budget_inr"] == "12000"
    assert [d["line"] for d in on[0]["decisions"]] == ["Office lunch combo at the regular thali price"] and on[0]["goals"]


def test_round_two_sends_l4_v5_and_guard_v3(tmp_path: Path) -> None:
    record, (_subject, transport) = _run(tmp_path, _decision(), condition=prompt_level.WAOOAW_VISIBLE_LEAN2)
    assert record["status"] == "COMPLETED"
    reasoning = [i for i in transport.seen if not i["system"].startswith("# professional_guard")]
    guard = [i for i in transport.seen if i["system"].startswith("# professional_guard@3")]
    assert reasoning and all("# professional_reasoner@5" in i["system"] for i in reasoning) and guard
    assert json.loads(reasoning[0]["user"])["observableTargets"] == []


def test_the_guard_candidate_refuses_completed_work_and_stays_unpublished() -> None:
    layers = prompt_level.ROOT / "src/professional-runtime/intelligence/prompt-layers"
    candidate = (layers / "professional_guard.l4.v2.md").read_text(encoding="utf-8")
    published = (layers / "professional_guard.l4.md").read_text(encoding="utf-8")
    assert candidate.startswith("# professional_guard@2 (L4 candidate, unpublished)")
    assert "posted, published, sent, booked, paid, approved" in candidate and "posted, published" not in published
    assert published.startswith("# professional_guard@1")
    assert not any(
        "professional_guard@2" in path.read_text(encoding="utf-8")
        for path in (prompt_level.ROOT / "infrastructure/postgres").rglob("*.sql")
    )
