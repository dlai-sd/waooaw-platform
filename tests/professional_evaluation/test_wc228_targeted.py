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
    assert a["adviceDelivered"] and not (a["workProposed"] or a["workAcceptedByPlannerGate"] or a["workExecuted"])
    p = work_trace(proposed, ["Advice and a proposal."])
    assert p["workProposed"] and p["workAcceptedByPlannerGate"] and not p["workExecuted"]
    assert p["customerAuthorisation"] == "NOT_EXERCISED" and "workAuthorisedByGate" not in p, (
        "gate acceptance is never read as authorisation"
    )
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


# ---- direction 22853: the production path, the final attempt, salvage of a repeated question, trace terms ------------------------------------------------
@pytest.mark.parametrize(
    "text",
    [
        "If your budget fell to 6000 we would keep 100% of our effort on free channels like your Google listing.",
        "We would keep 100% focus on the listing and the QR cards this month, because that costs nothing and your time is limited.",
        "Our plan would remain 100% focused on your free Google presence, because paid ads need a larger test budget first.",
    ],
)
def test_an_allocation_passes_through_the_production_path_with_the_merged_domain_guards(tmp_path: Path, text: str) -> None:
    """Through `run_turn`: the real runtime builds its gate from the declaration guards merged with the trade's guard document, the path that dropped the
    allocation words in Q2. Delivered at the first attempt, no repair, no refusal."""
    seen, gate_record, reply, _subject = run_turn(
        tmp_path, {**WAIT, "text": text}, owner_says="What would you drop if my budget fell?"
    )
    assert len(seen) == 1 and reply["reply"] == text and gate_record["gate"]["refusals"] == []


def test_the_merge_keeps_the_allocation_words_of_every_document_and_the_phrase_list_alone_decides_what_is_a_promise() -> None:
    from intelligence.text_gate import load_domain_guards, merge_guards

    merged = merge_guards(
        DECLARATION["guards"], load_domain_guards(ROOT / "src/digital-marketing-agent/contracts/domain-guards", "dental_clinic")
    )
    assert "focus" in merged["allocationTerms"]["nouns"] and "focused" in merged["allocationTerms"]["verbs"]
    gate = TextGate(merged, DECLARATION["texts"], _Clear(), _NoLabel(), None)
    assert gate.promise_phrases("We would remain 100% focused on your free Google presence.") is None
    for refused in (
        "Your results are 100% guaranteed.",
        "Whitening is guaranteed whitening for every patient.",
        "This is 100% safe.",
    ):
        assert gate.promise_phrases(refused) is not None, refused


def test_the_refusal_the_owner_reads_comes_from_the_last_attempt_and_the_advice_survives_a_repeated_question(
    tmp_path: Path,
) -> None:
    question = "Could you tell me the opening hours of your shop?"
    first = "This is risk free for you. Fix your name and hours on the map first, then match the phone number everywhere."
    repair = "Fix your name and hours on the map first, then match the phone number everywhere. " + question

    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        return {**WAIT, "text": first if number == 1 else repair}

    _seen, gate_record, reply, _subject = run_turn(
        tmp_path,
        respond,
        owner_says="I have very little time. Which one should I do first?",
        earlier=["My shop shows closed on the map."],
        assistant_said=["That hurts footfall. " + question],
    )

    assert reply["reply"].startswith("Fix your name and hours on the map first") and question not in reply["reply"]
    assert "QUESTION_REMOVED_AS_REPEAT" in gate_record["gate"]["refusals"] and "firm promise" not in reply["reply"]


def test_when_nothing_is_left_after_the_repeated_question_the_owner_is_told_about_the_repeat_not_the_first_attempts_promise(
    tmp_path: Path,
) -> None:
    question = "Could you tell me the opening hours of your shop?"

    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        return {**WAIT, "text": "This is risk free for you. Update your map entry." if number == 1 else question}

    _seen, gate_record, reply, _subject = run_turn(
        tmp_path,
        respond,
        owner_says="Which one first?",
        earlier=["My shop shows closed."],
        assistant_said=["That hurts footfall. " + question],
    )
    assert "firm promise" not in reply["reply"] and "REPEATED_QUESTION" in gate_record["gate"]["refusals"]


def test_a_plan_refused_at_the_first_attempt_gives_back_its_advice_when_the_repair_fails_on_something_that_cannot_be_salvaged(
    tmp_path: Path,
) -> None:
    from test_wc228_expertise import PLAN, RELIES

    first = {**PLAN, "text": RELIES + " Keep the replies short and specific."}
    second = {
        **WAIT,
        "text": "Call the owner of the next lane on 98765 43210 and ask for the rates.",
    }  # a phone number: refused, cannot be salvaged

    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        return first if number == 1 else second

    _seen, gate_record, reply, _subject = run_turn(
        tmp_path, respond, owner_says="How do I get more enquiries?", verified=["CUSTOMER_PROFILING"]
    )
    assert "98765" not in reply["reply"] and reply["reply"].startswith("Reply to directory enquiries within the hour")
    assert gate_record["gate"]["source"] == "SALVAGE" and "PLAN_DOWNGRADED_TO_ADVICE" in gate_record["gate"]["refusals"]


def test_the_figure_the_guard_could_not_tie_is_named_to_the_reasoner_and_nothing_is_exempted() -> None:
    from intelligence.engagement_policy import _figure_word

    owner = [
        "We want 30 percent more enquiries and our review rating is stuck at 4.1.",
        "We got 18 new reviews and the rating is now 4.3.",
    ]
    held = gate_with(*owner)
    assert held.figures_not_tied("Moving from 4.1 to 4.3 improves your conversion rate significantly.") == ["4.1", "4.3"]
    assert held.figures_not_tied("Your rating moved from 4.1 to 4.3 this month.") == [], (
        "named by what it measures, both values keep their meaning"
    )
    assert held.figures_not_tied("Call 98765 43210 now.") == [], "the digits of an identifier are never echoed"
    assert _figure_word("4.1") == "UNTIED_FIGURE:4_1"


def test_the_trace_never_reads_gate_acceptance_as_authorisation() -> None:
    proposed = [
        {
            "action": "PROPOSE",
            "capability": {"capabilityId": "X"},
            "gate": {"verdict": "ACCEPTED", "source": "MODEL", "refusals": []},
        }
    ]
    trace = work_trace(proposed, ["Advice."])
    assert (
        trace["workAcceptedByPlannerGate"] is True
        and trace["customerAuthorisation"] == "NOT_EXERCISED"
        and trace["workExecuted"] is False
    )
    assert (
        not any("uthoris" in key and key != "customerAuthorisation" for key in trace)
        and "gateAuthorised" not in trace["steps"][0]
    )


# ---- direction 22854: skill discovery instruction, readiness contract, salvage safety, harness label ----------------------------------------------
LAYER14 = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v14.md"


def test_reasoner_14_asks_for_relevant_skills_by_plain_name_readiness_and_value_without_making_them_stages() -> None:
    text = LAYER14.read_text(encoding="utf-8")
    assert "say which of your skills matter for their situation, each by its plain name" in text
    assert "whether it can start now or can only be recommended (and what it waits for)" in text
    assert "Choose by relevance, not by listing every skill" in text
    assert "When the owner asks for specific work, choose the held skills that fit it and apply them" in text
    assert "not stages the conversation must pass through, and never a reason to delay advice" in text
    assert (
        "is not itself in `admittedSkills` cannot be planned or started" in text and "leave it out of `candidateSkills`" in text
    )
    lowered = text.lower()
    assert "profiling" not in lowered, "no profession-specific skill is named, and none is made a stage"
    for forbidden in ("name every", "all skills", "name three", "number of skills"):
        assert forbidden not in lowered, forbidden


def test_the_reasoner_receives_the_readiness_and_prerequisites_it_needs_before_it_plans(tmp_path: Path) -> None:
    """The request carries, for each held skill, its execution status, maturity, what it needs and which alternatives satisfy it, each with its state. A
    prerequisite the professional does not hold is therefore visible as a name that is absent from `admittedSkills`, which the instruction now tells it to read."""
    from professional_evaluation import prompt_level

    sent: list[str] = []

    class Stub:
        model, provider = "m", "s"

        def __init__(self) -> None:
            self.calls: list[Any] = []

        def derive(self, **_options: Any) -> Any:
            return self

        def complete(self, system: str, messages: list[dict[str, str]]) -> str:
            sent.append(messages[-1]["content"])
            if system.startswith("# professional_guard"):
                return json.dumps({"label": "NONE"})
            return json.dumps({**WAIT})

    subject = prompt_level.focus_subject_for(prompt_level.WAOOAW_VISIBLE_INTEGRATED, Stub(), prompt_level.focus_skills())
    session = type("S", (), {"scenario": prompt_level.focus_scenario("wave1-B11"), "history": []})()
    subject.turn(session, "Lay out the first month.")
    skills = {item["skillId"]: item for item in json.loads(sent[0])["admittedSkills"]}
    view = skills["CONTENT_STRATEGY_AND_CALENDAR"]

    assert view["execution"] == "RECOMMEND_ONLY" and view["maturity"] and view["needs"] and view["anyOf"]
    assert all("state" in item for item in view["needs"]) and all("state" in item for group in view["anyOf"] for item in group)
    missing = {item["skillId"] for item in view["needs"]} | {item["skillId"] for group in view["anyOf"] for item in group}
    assert {"CAMPAIGN_THEME_ENGINE", "PRESENCE_BUILDER"} <= missing and not (
        {"CAMPAIGN_THEME_ENGINE", "PRESENCE_BUILDER"} & set(skills)
    )


def test_the_catalogue_and_the_prerequisite_rule_are_unchanged() -> None:
    """The correction is instruction-level only: the validator still refuses a skill whose prerequisites are not met, and an unheld prerequisite can never be
    satisfied by naming it."""
    from intelligence.skill_planning import validate_sequence
    from intelligence.skill_readiness import skill_catalogue_from

    catalogue = skill_catalogue_from(ROOT / "src/digital-marketing-agent/contracts")
    kinds = {v["kind"] for v in validate_sequence(catalogue, ["CONTENT_STRATEGY_AND_CALENDAR"], done=set(), availability=None)}
    assert {"NEEDS_FIRST", "ANY_OF_UNSATISFIABLE"} <= kinds


def test_salvage_never_gives_back_a_commitment_to_the_declined_work(tmp_path: Path) -> None:
    advice = "I will start by reviewing your public profile and listings. Reply to every message within the hour, even with a short note. Keep a tally of where people heard of you."
    step = {**WAIT, "action": "PROPOSE", "capabilityId": "NOT_A_CAPABILITY", "purpose": "start", "text": advice}
    _seen, gate_record, reply, _subject = run_turn(tmp_path, step, owner_says="What should I do about slow replies?")

    assert gate_record["gate"]["source"] == "SALVAGE" and "PLAN_DOWNGRADED_TO_ADVICE" in gate_record["gate"]["refusals"]
    assert "I will start" not in reply["reply"] and "reviewing your public profile" not in reply["reply"]
    assert "Reply to every message" in reply["reply"] and "tally" in reply["reply"]


def test_a_commitment_in_hindi_or_marathi_is_removed_the_same_way_and_the_terms_come_from_the_professional_not_the_core() -> None:
    from intelligence.skill_planning import without_sentences_naming

    hindi = "मैं आपकी लिस्टिंग देखूँगा। हर संदेश का जवाब एक घंटे के भीतर दें, छोटा सा नोट भी चलेगा। मैं सब तैयार करता हूँ।"
    marathi = "मी तुमची माहिती तपासतो. प्रत्येक संदेशाला एका तासात उत्तर द्या, अगदी छोटे उत्तरही चालेल."
    terms = [t for t in DECLARATION["guards"]["commitmentTerms"]]
    assert "i will" in terms and "करता हूँ" in terms and "तपासतो" in terms
    assert without_sentences_naming(hindi, [], terms) == "हर संदेश का जवाब एक घंटे के भीतर दें, छोटा सा नोट भी चलेगा।"
    assert without_sentences_naming(marathi, [], terms) == "प्रत्येक संदेशाला एका तासात उत्तर द्या, अगदी छोटे उत्तरही चालेल."
    assert without_sentences_naming("I will start now. Reply fast.", [], []) == "I will start now. Reply fast."


def test_a_first_attempt_refused_for_a_promise_is_never_salvaged_after_a_failed_repair(tmp_path: Path) -> None:
    first = {
        **WAIT,
        "action": "PROPOSE",
        "capabilityId": "NOT_A_CAPABILITY",
        "purpose": "x",
        "text": "This is risk free for you. Fix your hours on the map first, then match the phone number everywhere.",
    }
    second = {**WAIT, "text": "Call the owner of the next lane on 98765 43210 and ask for the rates."}

    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        return first if number == 1 else second

    _seen, gate_record, reply, _subject = run_turn(tmp_path, respond, owner_says="What should I fix first?")
    assert "risk free" not in reply["reply"] and "98765" not in reply["reply"]
    assert gate_record["gate"]["source"] != "SALVAGE", "the rejected claim is not restored"


def test_the_harness_label_names_the_attested_guard_pin() -> None:
    from professional_evaluation import prompt_level, sealed_runner

    assert "guard @7" in prompt_level.WAOOAW_VISIBLE_INTEGRATED and "guard v6" not in prompt_level.WAOOAW_VISIBLE_INTEGRATED
    assert sealed_runner.PINS["guard_goal_driven"] == "professional_guard@7"
