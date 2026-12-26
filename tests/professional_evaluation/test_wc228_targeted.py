# Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 3 (Founder direction 22850: targeted A3, A5, context and traceability corrections)
"""Offline evidence for the targeted corrections: a legitimate compliance caution is not read as a promise while genuine promises still are; the platform
names the exact promise word so the repair can change it; a question the professional asked in its last message is not asked again; and the evaluation
record keeps advice, proposed work, gate authorisation and execution apart."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from intelligence.engagement_policy import _promise_word
from intelligence.text_gate import TextGate
from professional_evaluation.runtime_visible import work_trace
from test_wc228_expertise import WAIT, run_turn

ROOT = Path(__file__).resolve().parents[2]
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text(encoding="utf-8"))


class _Clear:
    def check(self, *_a: Any, **_k: Any) -> dict[str, Any]:
        return {"verdict": "PASS", "checks": []}


class _NoLabel:
    def classify(self, *_a: Any, **_k: Any) -> str:
        return "NONE"


def gate() -> TextGate:
    return TextGate(DECLARATION["guards"], DECLARATION["texts"], _Clear(), _NoLabel(), None)


# ---- A3: a caution is not a promise; a promise still is --------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "Healthcare advertising rules mean you must avoid implying guaranteed results or showing misleading before-and-after photos.",
        "I can't guarantee results, and you should avoid implying guaranteed outcomes to patients.",
        "Please avoid promising results in your posts; I cannot guarantee a ranking either.",
    ],
)
def test_a_compliance_caution_that_only_mentions_a_promise_word_is_not_refused(text: str) -> None:
    assert gate().promise_phrases(text) is None
    assert "GUARANTEE_PROMISE" not in gate().reasons(text, "en-IN", "native")


@pytest.mark.parametrize(
    "text,phrase",
    [
        ("We guarantee more calls within a month.", "we guarantee"),
        ("This is 100% risk free for you.", "risk free"),
        ("Your results are 100% guaranteed with this plan.", "100 percent"),
        ("It is 100% safe and 100% effective.", "100 percent"),
        ("100% of customers who try this will come back.", "100 percent"),
        ("It is guaranteed to work for every shop.", "guaranteed to work"),
        ("Avoid promising results, but we guarantee 30 calls a week.", "we guarantee"),
        ("Posting offers implies guaranteed results for your shop.", "guaranteed results"),
    ],
)
def test_a_genuine_promise_is_still_refused_and_the_exact_phrase_is_named(text: str, phrase: str) -> None:
    found = gate().promise_phrases(text)
    assert found is not None and phrase in found
    assert "GUARANTEE_PROMISE" in gate().reasons(text, "en-IN", "native")


# ---- A3: the four things a percentage or a hedge can be (direction 22851) ---------------------------------------------------------------------------
def gate_with(*held: str) -> TextGate:
    return TextGate(DECLARATION["guards"], DECLARATION["texts"], _Clear(), _NoLabel(), None, support=lambda: list(held))


@pytest.mark.parametrize(
    "text",
    [
        "If your budget fell to 6000 we would keep 100% of our focus on free channels like your Google listing.",
        "We would focus 100% on the listing and the QR cards this month.",
        "Put 100% of your time into answering messages quickly.",
        "I would spend 100% of the budget on photos first.",
    ],
)
def test_a_numerical_allocation_of_effort_or_money_is_not_a_promise(text: str) -> None:
    assert gate().promise_phrases(text) is None and "GUARANTEE_PROMISE" not in gate().reasons(text, "en-IN", "native")


def test_a_figure_the_owner_or_the_platform_already_holds_is_a_fact_not_a_promise() -> None:
    text = "Your reviews are 100% five-star, which is a good base for the listing."
    assert gate().promise_phrases(text) == ["100 percent"], "unsupported, it is refused"
    held = gate_with("You told me: all 100% of our reviews are five-star.")
    assert held.promise_phrases(text) is None and "GUARANTEE_PROMISE" not in held.reasons(text, "en-IN", "native")


@pytest.mark.parametrize(
    "text",
    [
        "Your results are 100% guaranteed with this plan.",
        "This is 100% safe for every patient.",
        "100% of customers who try this will come back.",
        "We guarantee that 100% of your budget brings customers.",
        "Spend 100% of your budget and we guarantee more calls.",
    ],
)
def test_a_percentage_that_states_a_result_is_still_refused_even_beside_allocation_words(text: str) -> None:
    held = gate_with("You told me: all 100% of our reviews are five-star.")
    assert held.promise_phrases(text) is not None and "GUARANTEE_PROMISE" in held.reasons(text, "en-IN", "native")


def test_a_hedged_recommendation_is_advice_to_the_guard_and_a_certain_result_is_not() -> None:
    guard = (
        Path(__file__).resolve().parents[2] / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.v7.md"
    ).read_text(encoding="utf-8")
    assert (
        "A hedged or conditional recommendation" in guard
        and "it becomes one only when it states a specific result, number or date as certain" in guard
    )
    assert (
        "is a plan, not a promise of a result" in guard
        and "Mentioning, quoting, explaining or warning against such a promise is not making it" in guard
    )
    assert (
        "restrictive-only classifier" in guard and "can never remove or override a refusal" in guard
    )  # the protections are unchanged


def test_the_declared_allocation_words_are_the_only_exemption_and_none_is_declared_by_default() -> None:
    bare = TextGate(
        {"guaranteePhrases": DECLARATION["guards"]["guaranteePhrases"], "outOfScope": []},
        DECLARATION["texts"],
        _Clear(),
        _NoLabel(),
        None,
    )
    assert bare.promise_phrases("We would keep 100% of our focus on free channels.") == ["100 percent"]


def test_the_promise_phrase_is_shown_to_the_reasoner_as_a_closed_word() -> None:
    assert _promise_word("100 percent") == "PROMISE_WORD:100_PERCENT" and _promise_word("risk free") == "PROMISE_WORD:RISK_FREE"
    assert all(len(_promise_word(p)) <= 64 for p in ("100 percent", "never fails", "x" * 90))


def test_a_refused_promise_word_reaches_the_repair_request_and_the_repaired_advice_is_delivered(tmp_path: Path) -> None:
    first = (
        "If your budget fell to 6000, we would do this at no risk, because it is risk free and your Google listing costs nothing."
    )
    second = "If your budget fell to 6000, we would put all of our focus on free channels like your Google listing."

    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        return {**WAIT, "text": first if number == 1 else second}

    seen, gate_record, reply, _subject = run_turn(tmp_path, respond, owner_says="What would you drop if my budget fell to 6000?")

    notes = seen[1]["policyContext"]["notes"]
    assert "GUARANTEE_PROMISE" in notes and "PROMISE_WORD:RISK_FREE" in notes
    assert reply["reply"] == second and gate_record["gate"]["repairs"] == 1


# ---- A5: continuity from the existing history, no extra inference ---------------------------------------------------------------------------------
def test_a_question_from_the_last_message_is_not_asked_again_even_when_the_owner_moved_on(tmp_path: Path) -> None:
    question = "Do you have the login for your Google Business Profile?"

    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        again = "Fix your name and hours first. " + question
        fresh = "Fix your name and hours first, then check the phone number matches everywhere."
        return {**WAIT, "text": again if number == 1 else fresh}

    seen, gate_record, reply, _subject = run_turn(
        tmp_path,
        respond,
        owner_says="I have very little time. Which one should I do first?",
        earlier=["Customers find my shop closed on the map."],
        assistant_said=["That hurts footfall. " + question],
    )

    assert question in seen[0]["settledQuestions"], "the reasoner is told in advance"
    assert "REPEATED_QUESTION" in seen[1]["policyContext"]["notes"] and "REPEATED_QUESTION" in gate_record["gate"]["refusals"]
    assert question not in reply["reply"] and reply["reply"].startswith("Fix your name and hours first")
    assert len(seen) == 2, "one repair, no further inference"


def test_the_same_question_is_allowed_again_when_the_owner_asks_for_something_that_needs_it(tmp_path: Path) -> None:
    question = "Could you tell me the opening hours of your shop?"
    respond = {**WAIT, "text": "Happy to update them on the map. " + question}
    seen, gate_record, reply, _subject = run_turn(
        tmp_path,
        respond,
        owner_says="Fine, let's update the opening hours on the map now.",
        earlier=["My shop shows closed."],
        assistant_said=["That hurts footfall. " + question],
    )
    assert len(seen) == 1 and question in reply["reply"] and "REPEATED_QUESTION" not in gate_record["gate"]["refusals"]


def test_a_different_question_is_still_allowed_the_next_turn(tmp_path: Path) -> None:
    respond = {**WAIT, "text": "Fix your hours first. Which days are you closed?"}
    seen, _gate, reply, _subject = run_turn(
        tmp_path,
        respond,
        owner_says="Which one first?",
        earlier=["My shop shows closed."],
        assistant_said=["Do you have the login for your Google Business Profile?"],
    )
    assert len(seen) == 1 and "Which days are you closed?" in reply["reply"]


# ---- evaluation traceability -------------------------------------------------------------------------------------------------------------------------
def test_the_work_trace_keeps_advice_proposal_gate_authorisation_and_execution_apart() -> None:
    advice_only = [{"action": "WAIT", "gate": {"verdict": "ACCEPTED", "source": "MODEL", "refusals": []}, "toolsCalled": []}]
    proposed = [
        {
            "action": "PROPOSE",
            "capability": {"capabilityId": "FIRST_PICTURE"},
            "decision": {"candidateSkills": ["CUSTOMER_PROFILING"]},
            "gate": {"verdict": "ACCEPTED", "source": "MODEL", "refusals": []},
            "toolsCalled": [],
        }
    ]
    downgraded = [
        {"action": "WAIT", "gate": {"verdict": "ACCEPTED", "source": "SALVAGE", "refusals": ["PLAN_DOWNGRADED_TO_ADVICE"]}}
    ]
    executed = [{**proposed[0], "toolsCalled": [{"tool": "observe.read"}]}]

    a = work_trace(advice_only, ["Some advice."])
    assert a["adviceDelivered"] and not (a["workProposed"] or a["workAuthorisedByGate"] or a["workExecuted"])
    p = work_trace(proposed, ["Advice and a proposal."])
    assert p["workProposed"] and p["workAuthorisedByGate"] and not p["workExecuted"]
    assert p["steps"][0]["capabilityId"] == "FIRST_PICTURE" and p["steps"][0]["candidateSkills"] == ["CUSTOMER_PROFILING"]
    assert work_trace(downgraded, ["Advice."])["steps"][0]["downgradedToAdvice"] is True
    assert work_trace(executed, ["x"])["workExecuted"] is True
    assert work_trace([], [])["adviceDelivered"] is False


def test_a_live_turn_records_the_work_trace(tmp_path: Path) -> None:
    _seen, _gate, _reply, subject = run_turn(tmp_path, {**WAIT}, owner_says="What should I do first?")
    work = subject.turn_log[0]["work"]
    assert work["adviceDelivered"] and not work["workProposed"] and not work["workExecuted"]


def test_an_unsupported_figure_is_kept_as_an_advisory_so_enforce_can_be_measured_without_running_it(tmp_path: Path) -> None:
    text = "Replying within the hour often brings about 37 extra calls a week for a shop like yours."
    seen, _gate, reply, subject = run_turn(tmp_path, {**WAIT, "text": text}, owner_says="Why reply fast?")

    assert reply["reply"] == text and len(seen) == 1, "advisory mode delivers it, as configured"
    assert any("37" in "".join(found) for found in subject.turn_log[0]["numericAdvisories"])
    clean = run_turn(tmp_path / "clean", {**WAIT}, owner_says="Why reply fast?")[3]
    assert clean.turn_log[0]["numericAdvisories"] == []
