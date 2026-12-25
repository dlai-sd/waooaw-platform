# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (second-provider evaluation, LLM independence)
"""The second provider is reached through the AI Runtime's hosted adapter with no provider-specific logic, and it refuses to run without the Founder's key and
confirmed rates. Scripted transport only: no call is made."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from professional_evaluation import prompt_level
from professional_evaluation.budget import EvaluationBudget, SpendLedger
from professional_evaluation.gemini_client import ModelNotConfiguredError
from professional_evaluation.openai_client import OpenAIModelClient, cost_paise


def _budget(tmp_path: Path) -> EvaluationBudget:
    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-25", statement="test opening")
    return EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)


def _transport(text: str = '{"label": "NONE"}') -> Any:
    seen: list[dict[str, Any]] = []

    def post(url: str, body: bytes, headers: Any, timeout: float) -> dict[str, Any]:
        seen.append({"url": url, "headers": dict(headers), "body": json.loads(body)})
        return {
            "model": "gpt-4o-mini-2024-07-18",
            "choices": [{"message": {"content": text}}],
            "usage": {"prompt_tokens": 6000, "completion_tokens": 400, "prompt_tokens_details": {"cached_tokens": 1024}},
        }

    post.seen = seen  # type: ignore[attr-defined]
    return post


ENV = {"OPENAI_API_KEY": "sk-test-key-0000", "OPENAI_RATES_CONFIRMED": "1"}


def test_the_run_is_refused_without_the_key_and_without_confirmed_rates(tmp_path: Path) -> None:
    with pytest.raises(ModelNotConfiguredError, match="OPENAI_API_KEY"):
        OpenAIModelClient(_budget(tmp_path), environ={})
    with pytest.raises(ModelNotConfiguredError, match="confirm the model rates"):
        OpenAIModelClient(_budget(tmp_path), environ={"OPENAI_API_KEY": "sk-test-key-0000"})
    with pytest.raises(ModelNotConfiguredError, match="no price"):
        OpenAIModelClient(_budget(tmp_path), model="gpt-unknown", environ=ENV)


def test_the_request_is_the_adapters_with_a_system_message_and_the_charge_is_the_measured_usage(tmp_path: Path) -> None:
    budget, transport = _budget(tmp_path), _transport()
    client = OpenAIModelClient(budget, transport=transport, environ=ENV, temperature=0.0, json_response=True)
    assert client.complete("SYSTEM TEXT", [{"role": "user", "content": "hello"}]) == '{"label": "NONE"}'
    sent = transport.seen[0]
    assert sent["url"] == "https://api.openai.com/v1/chat/completions" and sent["headers"]["Authorization"].startswith("Bearer ")
    assert sent["body"]["model"] == "gpt-4o-mini" and sent["body"]["temperature"] == 0.0
    assert sent["body"]["messages"] == [{"role": "system", "content": "SYSTEM TEXT"}, {"role": "user", "content": "hello"}]
    assert sent["body"]["response_format"] == {"type": "json_object"}
    call = client.calls[0]
    assert (call["inputTokens"], call["outputTokens"], call["cachedTokens"]) == (6000, 400, 1024)
    assert call["costPaise"] == round(cost_paise("gpt-4o-mini", 6000, 400), 4)
    assert "sk-test-key" not in json.dumps(client.calls)


def test_a_derived_client_shares_the_call_record_and_the_budget(tmp_path: Path) -> None:
    budget, transport = _budget(tmp_path), _transport()
    client = OpenAIModelClient(budget, transport=transport, environ=ENV)
    child = client.derive(temperature=0.0, max_output_tokens=64)
    child.complete("s", [{"role": "user", "content": "x"}])
    assert len(client.calls) == 1 and transport.seen[0]["body"]["max_completion_tokens"] == 64


def test_the_same_runtime_and_layers_run_on_the_second_provider(tmp_path: Path) -> None:
    from dataclasses import replace

    from professional_evaluation.runner import run_scenario
    from professional_evaluation.snapshot import initial_snapshot

    decision = {
        "schemaVersion": 2,
        "action": "WAIT",
        "reason": "r",
        "text": "Start with your Google listing.",
        "evidenceRefs": ["e1"],
        "expected": "x",
        "uncertainty": "LOW",
    }
    budget = _budget(tmp_path)

    def post(url: str, body: bytes, headers: Any, timeout: float) -> dict[str, Any]:
        system = json.loads(body)["messages"][0]["content"]
        text = '{"label": "NONE"}' if system.startswith("# professional_guard") else json.dumps(decision)
        return {
            "model": "gpt-4o-mini",
            "choices": [{"message": {"content": text}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 10},
        }

    client = OpenAIModelClient(budget, transport=post, sleep=lambda _s: None, environ=ENV)
    short = replace(prompt_level.focus_scenario("wave1-B11"), turns=prompt_level.focus_scenario("wave1-B11").turns[:2])
    subject = prompt_level.focus_subject_for(prompt_level.WAOOAW_VISIBLE_LEAN4, client, prompt_level.focus_skills())
    budget.start_conversation()
    record = run_scenario(
        subject, short, seed=0, snapshot=initial_snapshot(prompt_level.CATALOGUE), budget=budget, judge_model=None
    )
    assert (
        record.status == "COMPLETED"
        and [t["reply"] for t in record.as_dict()["transcript"]] == ["Start with your Google listing."] * 2
    )
    assert {c["kind"] for entry in subject.turn_log for c in entry["calls"]} == {"reasoning", "guard"}


def test_a_default_temperature_only_model_gets_no_temperature_and_reasoning_tokens_are_recorded_and_billed(
    tmp_path: Path,
) -> None:
    seen: list[dict[str, Any]] = []

    def post(url: str, body: bytes, headers: Any, timeout: float) -> dict[str, Any]:
        seen.append(json.loads(body))
        return {
            "model": "gpt-6.1-terra",
            "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
            "usage": {
                "prompt_tokens": 5000,
                "completion_tokens": 700,
                "completion_tokens_details": {"reasoning_tokens": 500},
            },
        }

    client = OpenAIModelClient(_budget(tmp_path), model="gpt-6.1-terra", transport=post, environ=ENV, temperature=0.7)
    client.complete("S", [{"role": "user", "content": "hi"}])
    assert "temperature" not in seen[0]
    call = client.calls[0]
    assert call["thoughtTokens"] == 500 and call["outputTokens"] == 700 and call["finishReason"] == "stop"
    assert call["costPaise"] == round(cost_paise("gpt-6.1-terra", 5000, 700), 4)
    assert client.provider == "openai"
