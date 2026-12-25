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
    tmp_path: Path, reasoning: dict[str, Any], label: str = "NONE", condition: str = prompt_level.WAOOAW_VISIBLE
) -> tuple[dict[str, Any], Any]:
    from professional_evaluation import gemini_client

    ledger = SpendLedger(tmp_path / "l.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-25", statement="test opening")
    budget = EvaluationBudget(ledger, real_provider=True, scope="pilot", scope_cap_paise=60_000)
    transport = _transport(reasoning, label)
    client = gemini_client.GeminiModelClient(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"})
    scenario = prompt_level.focus_scenario("wave1-B11")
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
