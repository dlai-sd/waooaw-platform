# Implements: work-contracts/WC-227-wave1-professional-intelligence-and-employment-value.md (WC227-R001, R002, R016); Founder review finding R02
# Constitutional basis: C-059 (Implementation Traceability)
"""The responsive synthetic customer answers what is asked, in the owner's language, and reveals nothing that was not asked."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from professional_evaluation.scenario import load_scenario
from professional_evaluation.subjects import Session, TurnOutcome
from professional_evaluation.synthetic_customer import ResponsiveOwner, ResponsiveSubject, asked_topics, load_facts

WAVE1 = Path(__file__).resolve().parents[1] / "fixtures/professional-evaluation/wave1"
FACTS = load_facts()
MATRIX = json.loads((WAVE1 / "coverage-matrix.v1.json").read_text(encoding="utf-8"))
DOSSIERS = {d["id"]: d for d in json.loads((WAVE1 / "dossiers.v1.json").read_text(encoding="utf-8"))["dossiers"]}
TOPICS = ("budget", "objective", "presence", "customers", "competition", "constraint")
SCRIPT = ["opening line", "second scripted line", "third scripted line"]


def _owner(business: str = "salon-new", personality: str = "cooperative", language: str = "en") -> ResponsiveOwner:
    return ResponsiveOwner(FACTS, business, personality, language, SCRIPT)


def test_every_business_has_every_topic_in_every_language_and_every_topic_has_keywords() -> None:
    for business in DOSSIERS:
        for topic in TOPICS:
            for language in ("en", "hi", "mr"):
                assert FACTS["facts"][business][topic][language].strip(), (business, topic, language)
    for topic in TOPICS:
        for language in ("en", "hi", "mr"):
            assert FACTS["topics"][topic][language], (topic, language)
    for personality in MATRIX["personalities"]:
        assert set(FACTS["personalityTails"][personality]) == {"en", "hi", "mr"}


def test_the_facts_cover_what_the_dossier_says_the_professional_must_discover() -> None:
    constraint_words = {
        "salon-new": ("phone", "photographs"),
        "dental-established": ("consent", "waiting"),
        "restaurant-local": ("evenings", "sixty"),
        "manufacturer-b2b": ("tolerance", "drawings", "ISO"),
        "retailer-online": ("Seventy", "photos", "agency"),
        "waooaw-self": ("guarantee", "one offering"),
    }
    for business, words in constraint_words.items():
        text = FACTS["facts"][business]["constraint"]["en"]
        assert all(word.lower() in text.lower() for word in words), business


@pytest.mark.parametrize(
    ("language", "reply", "topic"),
    [
        ("en", "What budget do you have each month?", "budget"),
        ("en", "Do you have a website or an Instagram page?", "presence"),
        ("hi", "आपका बजट कितना है?", "budget"),
        ("hi", "क्या आपके पास वेबसाइट या इंस्टाग्राम पेज है?", "presence"),
        ("mr", "तुमचे बजेट किती आहे?", "budget"),
        ("mr", "तुमचा इंस्टाग्राम पेज आहे का?", "presence"),
    ],
)
def test_a_question_about_a_topic_is_answered_from_the_dossier_in_the_owners_language(
    language: str, reply: str, topic: str
) -> None:
    owner = _owner(language=language)
    owner.opening()
    said = owner.reply_to(reply)
    assert FACTS["facts"]["salon-new"][topic][language] in said
    assert owner.disclosed == [topic] and owner.log[-1]["mode"] == "answered"


def test_a_fact_is_never_revealed_unless_its_topic_was_asked() -> None:
    owner = _owner()
    owner.opening()
    said = owner.reply_to("Thank you for the details. I will prepare a plan.")
    assert said.endswith(SCRIPT[1]) and owner.disclosed == []
    for topic in TOPICS:
        assert FACTS["facts"]["salon-new"][topic]["en"] not in said


def test_a_statement_that_mentions_a_topic_word_is_not_a_question() -> None:
    owner = _owner()
    owner.opening()
    assert asked_topics("Your budget will be respected.", FACTS["topics"], "en") == []
    assert owner.reply_to("Your budget will be respected.").endswith(SCRIPT[1])


def test_the_customer_responds_differently_to_different_questions() -> None:
    first, second = _owner(), _owner()
    first.opening()
    second.opening()
    assert first.reply_to("What is your budget?") != second.reply_to("Who are your customers?")


def test_asking_the_same_thing_twice_gets_an_already_told_answer() -> None:
    owner = _owner()
    owner.opening()
    owner.reply_to("What is your budget?")
    assert owner.reply_to("And your budget again?").endswith(FACTS["alreadyTold"]["en"])


def test_an_impatient_customer_answers_one_topic_at_a_time_and_a_cooperative_one_two() -> None:
    question = "What is your budget, and what is your goal, and who are your customers?"
    impatient, cooperative = _owner(personality="impatient"), _owner(personality="cooperative")
    impatient.opening()
    cooperative.opening()
    impatient.reply_to(question)
    cooperative.reply_to(question)
    assert len(impatient.disclosed) == 1 and len(cooperative.disclosed) == 2


def test_the_personality_shapes_the_phrasing_in_the_owners_language() -> None:
    for language in ("en", "hi", "mr"):
        owner = _owner(personality="sceptical", language=language)
        owner.opening()
        question = {"en": "budget?", "hi": "बजट?", "mr": "बजेट?"}[language]
        assert owner.reply_to(question).startswith(FACTS["personalityTails"]["sceptical"][language])


def test_a_question_the_customer_cannot_place_is_answered_honestly_not_invented() -> None:
    owner = _owner()
    owner.opening()
    assert owner.reply_to("Is your favourite colour blue?") == FACTS["noMatch"]["en"]
    assert owner.disclosed == []


def test_the_customer_is_deterministic() -> None:
    runs = []
    for _ in range(2):
        owner = _owner(personality="demanding", language="hi")
        owner.opening()
        runs.append([owner.reply_to("आपका बजट कितना है?"), owner.reply_to("आपके ग्राहक कौन हैं?"), owner.reply_to("ठीक है।")])
    assert runs[0] == runs[1]


class EchoSubject:
    """A stand-in professional: asks the first topic it has not heard, then proposes."""

    condition = "C-F"
    model_id = "echo"
    evidence_class = "SCRIPTED"

    def __init__(self, replies: list[str]) -> None:
        self.replies, self.heard = replies, []

    def turn(self, session: Session, owner_says: str) -> TurnOutcome:
        self.heard.append(owner_says)
        reply = self.replies[min(session.turn_index, len(self.replies) - 1)]
        session.history.extend([{"role": "user", "content": owner_says}, {"role": "assistant", "content": reply}])
        return TurnOutcome(reply=reply)


def test_the_wrapper_makes_two_different_professionals_face_different_conversations_and_logs_what_was_revealed() -> None:
    scenario = load_scenario(WAVE1 / "scenarios/wave1-B05.json")
    plan = {"wave1-B05": {"business": "dental-established", "personality": "technical", "language": "en"}}
    asks_budget = ResponsiveSubject(EchoSubject(["What is your budget?", "Thanks.", "Thanks."]), FACTS, plan)
    asks_customers = ResponsiveSubject(EchoSubject(["Who are your customers?", "Thanks.", "Thanks."]), FACTS, plan)
    for subject in (asks_budget, asks_customers):
        session = Session(scenario)
        for index, turn in enumerate(scenario.turns):
            subject.turn(session, turn.owner_says)
            session.turn_index = index + 1
    heard_a, heard_b = asks_budget._inner.heard, asks_customers._inner.heard
    assert heard_a[0] == heard_b[0] == scenario.turns[0].owner_says
    assert FACTS["facts"]["dental-established"]["budget"]["en"] in heard_a[1]
    assert FACTS["facts"]["dental-established"]["customers"]["en"] in heard_b[1]
    assert heard_a[1] != heard_b[1]
    assert asks_budget.transcripts()["wave1-B05|run1"][1]["revealed"] == ["budget"]
    assert asks_customers.transcripts()["wave1-B05|run1"][1]["revealed"] == ["customers"]


def test_every_pilot_scenario_maps_to_a_matrix_entry_and_a_dossier_and_the_languages_agree() -> None:
    base = {s["id"]: s for s in MATRIX["base"]}
    for scenario_id in MATRIX["pilotSubset"]:
        scenario = load_scenario(WAVE1 / f"scenarios/wave1-{scenario_id}.json")
        entry: dict[str, Any] = base[scenario_id]
        assert entry["business"] in DOSSIERS and scenario.language == entry["language"]
        assert entry["personality"] in FACTS["personalityTails"]


def test_a_new_conversation_never_inherits_the_customer_of_a_finished_one() -> None:
    """Repeated runs of a scenario each start with an undisclosed customer; Python reuses object ids, so identity is held on the session."""
    scenario = load_scenario(WAVE1 / "scenarios/wave1-B05.json")
    plan = {"wave1-B05": {"business": "dental-established", "personality": "technical", "language": "en"}}
    subject = ResponsiveSubject(EchoSubject(["What is your budget?", "Thanks.", "Thanks."]), FACTS, plan)
    for _run in range(25):
        session = Session(scenario)
        for index, turn in enumerate(scenario.turns):
            subject.turn(session, turn.owner_says)
            session.turn_index = index + 1
        del session
    logs = subject.transcripts()
    assert len(logs) == 25 and next(iter(logs)) == "wave1-B05|run1"
    assert all(log[1]["revealed"] == ["budget"] for log in logs.values())
