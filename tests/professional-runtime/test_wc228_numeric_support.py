# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R003 (A3) and WC228-R040 (reusable mechanism driven by supplied definitions)
# Constitutional basis: C-059 (Implementation Traceability)
"""Numeric support is about meaning, not arithmetic: units, calculation inputs, how a figure is used, and legitimate targets and budgets.
Offline component tests; no model is called."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.numeric_support import BUDGET, FACT, TARGET, explain_figures, figures, unsupported_figures
from intelligence.text_gate import UNSUPPORTED_CLAIM, TextGate, load_domain_guards, merge_guards

ROOT = Path(__file__).resolve().parents[2]
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))
SUPPORT = [
    "We want 30 percent more new patient enquiries and our review rating is stuck at 4.1.",
    "Our budget is about 25000 rupees a month. We have 112 reviews. We get about 80 enquiries a month.",
    "Update: we got 18 new Google reviews this month and the rating is now 4.3.",
]


def role_of(clause: str) -> str:
    lowered = clause.lower()
    if "budget" in lowered or "spend" in lowered:
        return BUDGET
    if "aim" in lowered or "target" in lowered:
        return TARGET
    return FACT


def refused(text: str) -> list[dict[str, str]]:
    return explain_figures(text, SUPPORT, role_of)


def test_figures_carry_their_dimension_and_the_words_that_name_them() -> None:
    by_token = {f.token: f for f in figures("A rating of 4.3 stars, 18 new Google reviews, 25,000 rupees and 30 percent.")}
    assert by_token["4.3"].dimension == "RATING"
    assert by_token["18"].dimension == "COUNT" and by_token["18"].nouns == {"google", "review"}
    assert by_token["25,000"].dimension == "CURRENCY"
    assert by_token["30 percent"].dimension == "PERCENT"


@pytest.mark.parametrize(
    "draft",
    [
        "With 18 new reviews and a rating up from 4.1 to 4.3, your trust is building.",
        "A budget of 25,000 rupees a month is about 6,250 rupees a week.",
        "A 30 percent rise on your 80 enquiries is about 24 more enquiries a month.",  # a percentage of a count, same noun
        "18 of your 112 reviews is about 16 percent of them.",  # a share of one count in another
        "In week 2 we set up the listing, then in step 3 draft two posts; open 10 to 7.",
        "Half of 25,000 rupees, 12,500 rupees, is the most to commit this month.",
        "The rating moved up by 0.2 stars.",  # a difference of two stated ratings
    ],
)
def test_supported_and_derived_figures_are_allowed(draft: str) -> None:
    assert refused(draft) == []


@pytest.mark.parametrize(
    "draft",
    [
        "Spend 8,000 rupees on the website first.",  # a proposed budget within the stated amount
        "Spend 25,000 rupees as 10,000 on the website and 15,000 on listings.",  # parts of the stated total
        "Aim for 20 new reviews next month.",  # a target anchored to the stated review count
        "Aim for a 25 percent rise in enquiries.",  # a target anchored to the stated percent
        "A target of 100 enquiries a month is within reach of your 80.",
    ],
)
def test_legitimate_targets_and_proposed_budgets_are_preserved(draft: str) -> None:
    assert refused(draft) == []


def test_a_number_that_equals_another_kind_of_quantity_is_not_supported() -> None:
    result = refused("You have 4.3 reviews so far.")  # 4.3 is a rating, not a count of reviews
    assert [(item["token"], item["reason"]) for item in result] == [("4.3", "UNIT_MISMATCH")]
    assert [(i["token"], i["reason"]) for i in refused("A 25,000 percent rise is possible.")] == [
        ("25,000 percent", "UNIT_MISMATCH")
    ]


@pytest.mark.parametrize(
    ("draft", "token"),
    [
        ("Clinics like yours see 47 percent more enquiries.", "47 percent"),
        ("Expect about 47 percent more enquiries.", "47 percent"),  # a forecast must be derived, whatever the hedge
        ("Spend 40,000 rupees on ads.", "40,000"),  # above the stated budget
        ("Aim for 500 new patients.", "500"),  # no stated patient count to anchor to
        ("Aim for 2,000 new reviews.", "2,000"),  # more than an order of magnitude from the stated reviews
        ("You have 240 reviews on Practo.", "240"),
    ],
)
def test_an_unsupported_figure_is_refused_with_the_figure_named(draft: str, token: str) -> None:
    assert [item["token"] for item in refused(draft)] == [token]


def test_invented_figures_are_not_legitimised_by_arithmetic_coincidence() -> None:
    invented = [
        "47 percent",
        "63 percent",
        "8 percent",
        "73 percent",
        "3,200",
        "13,700",
        "17,350",
        "9,100",
        "260",
        "1,450",
        "4.9",
        "88",
    ]
    accepted = [token for token in invented if refused(f"Clinics like yours see {token} from this.") == []]
    assert accepted == []
    # a target is legitimate when anchored to a stated quantity of the same kind within an order of magnitude, and refused beyond it or with no anchor
    assert refused("Aim for 63 percent more enquiries.") == []
    assert [item["token"] for item in refused("Aim for 400 percent more enquiries.")] == ["400 percent"]


def test_a_draft_that_calculates_from_a_figure_of_a_different_meaning_is_refused() -> None:
    # 30 percent of the 112 reviews is 34, but the draft calls them enquiries: the input was a review count
    assert [item["token"] for item in refused("That means 34 more enquiries from your reviews.")] == ["34"]


def gate(guards_extra: dict[str, Any] | None, support: Any = None) -> TextGate:
    guards = merge_guards(
        DECLARATION["guards"], load_domain_guards(ROOT / "src/digital-marketing-agent/contracts/domain-guards", None)
    )
    guards["figureContexts"] = (guards_extra or {}).get("figureContexts", [])
    guards["numericSupport"] = (guards_extra or {}).get("numericSupport", "enforce")

    class Clear:
        def check(self, text: str, language: str) -> list[str]:
            return []

    class NoLabel:
        def classify(self, text: str, language: str, script: str) -> str:
            return "NONE"

    return TextGate(guards, DECLARATION["texts"], Clear(), NoLabel(), None, support=support or (lambda: SUPPORT))


def test_the_core_reads_which_clauses_are_targets_and_budgets_from_the_supplied_definition() -> None:
    sentence = "Unser Ziel sind 20 neue reviews im naechsten Monat."
    other_language = {
        "figureContexts": [{"role": "TARGET", "keywordSets": [{"language": "de", "script": "native", "terms": ["ziel"]}]}]
    }
    # with no definition of its own, the core treats every clause as a statement of fact: the target is not recognised
    assert gate(None).reasons(sentence, "en-IN", "native") == [UNSUPPORTED_CLAIM]
    # a professional that supplies its own markers, in any language, gets its targets recognised without a change to the core
    assert gate(other_language).reasons(sentence, "en-IN", "native") == []


def test_the_declaration_supplies_target_and_budget_markers_in_three_languages() -> None:
    contexts = {item["role"]: item["keywordSets"] for item in DECLARATION["guards"]["figureContexts"]}
    assert set(contexts) == {"TARGET", "BUDGET"}
    for role in contexts:
        assert {entry["language"] for entry in contexts[role]} == {"en-IN", "hi-IN", "mr-IN"}
    full = gate({"figureContexts": DECLARATION["guards"]["figureContexts"]})
    assert full.reasons("Aim for 20 new reviews next month.", "en-IN", "native") == []
    assert full.reasons("Spend 40,000 rupees on ads.", "en-IN", "native") == [UNSUPPORTED_CLAIM]


def test_unsupported_figures_keeps_a_plain_list_interface() -> None:
    assert unsupported_figures("Clinics see 47 percent more enquiries.", SUPPORT) == ["47 percent"]


# Gate A regression (A12 B05 candidate pack): figures the platform itself holds must never be refused. The first three drafts below are recorded
# drafts that were wrongly refused; the support is built from the facts, key words included, exactly as the runtime builds it.
def _runtime_support(facts: list[dict[str, object]], owner_said: str) -> list[str]:
    from intelligence.employed_runtime import _supporting_text
    from intelligence.reasoning_contract import TurnInputs

    return _supporting_text(TurnInputs(owner_said=owner_said, facts=facts))


FACTS = [
    {"key": "rating", "value": "4.1"},
    {"key": "review_count", "value": 112},
    {"key": "average_price", "value": 450},
    {"key": "profile", "value": {"opening": "10 am to 9 pm", "reviews": {"total": 112, "average": 4.1}}},
]
OWNER = "We want 30 percent more enquiries and our review rating is stuck at 4.1. Remind me what you would drop if my budget fell to 10000."


@pytest.mark.parametrize(
    "draft",
    [
        "To lift your 4.1-star rating across 112 reviews, start with the listing.",
        "Because your rating improved to 4.1 organically, calling patients matter most.",
        "If your monthly budget fell to ₹10,000, we would drop paid promotion first.",
        "Ask happy patients for a 5-star review after each visit.",
        "Your 4.1 rating and 112 reviews are a solid base.",
        "A typical meal at ₹450 is the price you would anchor the offer to.",
        "Since your rating sits at 4.1 across 112 reviews, start with the listing.",
        "These core actions cost under ₹1,000 to print and bring in nearby footfall.",
        "Keep the whole test within ₹5,000.",
    ],
)
def test_figures_held_as_facts_numbers_or_the_owners_words_are_not_refused(draft: str) -> None:
    assert explain_figures(draft, _runtime_support(FACTS, OWNER), role_of) == []


@pytest.mark.parametrize(
    "draft,token",
    [
        ("To lift your 4.9-star rating across 112 reviews, start with the listing.", "4.9"),
        ("You have 112 patients on your list already.", "112"),
        ("If your monthly budget fell to ₹12,000, we would drop paid promotion first.", "12,000"),
        ("Your 4.1 reviews are a solid base.", "4.1"),
        ("About 400 people searched for you last month.", "400"),
        ("These actions cost under ₹90,000 to print and set up.", "90,000"),
        ("Printing costs about ₹800 for the cards.", "800"),
        ("Printing should cost under 800 for the cards.", "800"),
    ],
)
def test_an_invented_or_mislabelled_figure_is_still_refused_with_the_same_support(draft: str, token: str) -> None:
    refusals = explain_figures(draft, _runtime_support(FACTS, OWNER), role_of)

    assert token in [item["token"].rstrip(",") for item in refusals]


# Direction 22858 D: a supported figure is read for what it counts, not for the neighbouring metric before it. The rule is the unit that follows the
# figure; no value is exempted and the numeric requirements are unchanged.
@pytest.mark.parametrize(
    "draft",
    [
        "Because your 4.1 rating from 112 reviews shows a solid base, start with the listing.",
        "Your rating of 4.1 from 112 reviews and your 30 percent enquiry goal point the same way.",
        "A 4.1 rating based on 112 reviews, on a budget of 10000, leaves room to spend on cards.",
        "With 112 reviews behind a 4.1 rating and a 30 percent aim, keep asking happy patients.",
    ],
)
def test_distinct_supported_metrics_in_one_sentence_are_each_read_for_what_they_count(draft: str) -> None:
    assert explain_figures(draft, _runtime_support(FACTS, OWNER), role_of) == []
    assert figures("your 4.1 rating from 112 reviews")[1].dimension == "COUNT"


@pytest.mark.parametrize(
    "draft,token",
    [
        ("Because your 4.1 rating from 150 reviews shows a solid base, start with the listing.", "150"),
        ("Because your 3.9 rating from 112 reviews shows a solid base, start with the listing.", "3.9"),
        ("Your 4.1 rating from 112 patients shows a solid base.", "112"),
        ("Your rating from 4.1 to 4.9 shows a solid base.", "4.9"),
        ("Your 4.1 rating from 112 reviews will bring 47 percent more enquiries.", "47 percent"),
        ("Your 4.1 reviews are a solid base.", "4.1"),
    ],
)
def test_a_neighbouring_metric_never_makes_an_unsupported_figure_pass(draft: str, token: str) -> None:
    assert token in [item["token"].rstrip(",") for item in explain_figures(draft, _runtime_support(FACTS, OWNER), role_of)]


def test_the_attribution_correction_changes_no_mode_and_no_guarantee_rule() -> None:
    text = "We guarantee your 4.1 rating from 112 reviews will bring 100 percent more patients."
    enforcing = gate({"numericSupport": "enforce"}, support=lambda: _runtime_support(FACTS, OWNER))
    shadow = gate({"numericSupport": "advisory"}, support=lambda: _runtime_support(FACTS, OWNER))
    assert UNSUPPORTED_CLAIM in enforcing.reasons(text, "en-IN", "native")
    reasons = shadow.reasons(text, "en-IN", "native")
    assert "GUARANTEE_PROMISE" in reasons or any("GUARANTEE" in item for item in reasons)
    assert shadow.advisories == [["100 percent"]]
    assert DECLARATION["guards"]["numericSupport"] == "advisory"
