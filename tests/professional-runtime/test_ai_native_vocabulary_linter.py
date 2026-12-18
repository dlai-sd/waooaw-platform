"""T2-11: the vocabulary linter bans each jargon term, lets the owner's own words through, refuses likelihood numbers and adapts to the domain."""

# Implements: architecture/reference/components/ai-native-trial-workspace-and-output-renderer-build-pack.md §6.7 and §7 T2-11 (WC220-R014)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from vocabulary_linter import (
    BASE_BANNED,
    RULE_BANNED_TERM,
    RULE_DOMAIN_WORD,
    RULE_LANGUAGE_NOT_DECLARED,
    RULE_LIKELIHOOD_NUMBER,
    RULE_UNRESOLVED_TOKEN,
    RulesError,
    VocabularyLinter,
    VocabularyRules,
    guard,
)

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "src/digital-marketing-agent/contracts/vocabulary-rules.v1.json"
DOMAIN = ROOT / "src/digital-marketing-agent/contracts/domain-vocabulary.v1.json"
FIXTURES = ROOT / "tests/fixtures/ai-native/vocabulary"
BANNED_BY_THE_CONTRACT = {
    "swot",
    "ctr",
    "cpv",
    "roas",
    "impressions",
    "regression",
    "negative keywords",
    "oauth",
    "scope",
}


def fixtures() -> list[dict[str, Any]]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(FIXTURES.glob("vocab-*.json"))]


def banned_fixtures() -> list[dict[str, Any]]:
    return [item for item in fixtures() if item["fixtureId"].startswith("vocab-ban-")]


@pytest.fixture(scope="module")
def linter() -> VocabularyLinter:
    return VocabularyLinter.from_files(RULES, DOMAIN)


def rules_data() -> dict[str, Any]:
    return json.loads(RULES.read_text(encoding="utf-8"))


def run(linter: VocabularyLinter, fixture: dict[str, Any]):
    return linter.lint(fixture["text"], language=fixture["language"], domain=fixture["domain"], owner_text=fixture["ownerText"])


def test_the_rules_ban_exactly_the_terms_the_contract_names(linter: VocabularyLinter) -> None:
    assert {item.term.casefold() for item in linter.rules.banned} == BANNED_BY_THE_CONTRACT


def test_every_banned_term_has_a_failing_fixture() -> None:
    covered = {item["term"].casefold() for item in banned_fixtures()}
    assert BANNED_BY_THE_CONTRACT <= covered
    assert all(item["expect"] == "FAIL" for item in banned_fixtures())


@pytest.mark.parametrize("fixture", banned_fixtures(), ids=lambda item: item["fixtureId"])
def test_each_failing_fixture_is_refused_for_its_banned_term(linter: VocabularyLinter, fixture: dict[str, Any]) -> None:
    result = run(linter, fixture)

    assert not result.ok
    assert any(
        violation.rule_id == RULE_BANNED_TERM and violation.term.casefold() == fixture["term"].casefold()
        for violation in result.violations
    )
    first = result.violations[0]
    assert (
        " ".join(fixture["text"][first.span[0] : first.span[1]].casefold().split()) == fixture["term"].casefold()
        or len(result.violations) > 1
    )


@pytest.mark.parametrize("fixture", [item for item in fixtures() if item["expect"] == "PASS"], ids=lambda item: item["fixtureId"])
def test_each_passing_fixture_passes(linter: VocabularyLinter, fixture: dict[str, Any]) -> None:
    assert run(linter, fixture).ok


def test_the_likelihood_fixture_and_the_domain_fixture_fail_for_their_own_rule(linter: VocabularyLinter) -> None:
    by_id = {item["fixtureId"]: item for item in fixtures()}

    assert RULE_LIKELIHOOD_NUMBER in run(linter, by_id["vocab-likelihood-number"]).rules
    domain = run(linter, by_id["vocab-domain-word"])
    assert domain.rules == [RULE_DOMAIN_WORD]
    assert domain.violations[0].detail == by_id["vocab-domain-word"]["expectedWord"]


def test_a_term_matches_whole_words_and_phrases_in_any_case_only(linter: VocabularyLinter) -> None:
    assert linter.lint("Look through the telescope at the scoped plan, an impression of two regressions.").ok
    assert not linter.lint("What is the Scope?").ok
    assert not linter.lint("Add NEGATIVE\nKEYWORDS today").ok
    assert linter.lint("Add negative words and keywords today").ok


@pytest.mark.parametrize(
    "text",
    [
        "There is a 90% chance",
        "I am 90 sure about it",
        "A 70 per cent chance this works",
        "The chance of 70 for you",
        "Fifty percent of them say painless",
        "It is likely 8 in 10",
    ],
)
def test_a_number_with_a_likelihood_word_fails_in_any_owner_text(linter: VocabularyLinter, text: str) -> None:
    assert RULE_LIKELIHOOD_NUMBER in linter.lint(text).rules


@pytest.mark.parametrize(
    "text",
    [
        "I am not sure yet what brings them in.",
        "I found 62 reviews and many say painless.",
        "We start with 3 things. Sure, let us begin.",
        "Possible, but not sure yet.",
    ],
)
def test_ordinary_words_and_numbers_apart_are_not_a_likelihood(linter: VocabularyLinter, text: str) -> None:
    assert linter.lint(text).ok


def test_a_likelihood_number_in_hindi_text_fails_and_the_result_says_the_indic_list_is_not_reviewed(
    linter: VocabularyLinter,
) -> None:
    result = linter.lint("७० प्रतिशत संभावना है।", language="hi-IN")

    assert RULE_LIKELIHOOD_NUMBER in result.rules
    assert result.language_review == "NOT_REVIEWED"
    assert linter.lint("hello", language="en-IN").language_review == "REVIEWED"


def test_a_language_the_rules_do_not_declare_fails_closed(linter: VocabularyLinter) -> None:
    assert linter.lint("hello", language="fr-FR").rules == [RULE_LANGUAGE_NOT_DECLARED]


def test_a_term_the_owner_used_may_be_echoed_but_only_that_owner_term(linter: VocabularyLinter) -> None:
    assert not linter.lint("Your CTR is fine.").ok
    assert linter.lint("Your CTR is fine.", owner_text=["What is my CTR?"]).ok
    assert not linter.lint("Your CTR and ROAS are fine.", owner_text=["What is my CTR?"]).ok


def test_a_quoted_owner_sentence_passes_only_when_the_owner_said_it() -> None:
    data = rules_data()
    data["ownerEcho"]["applies"] = "LISTED_TERMS_ONLY"
    strict = VocabularyLinter(VocabularyRules.from_mapping(data))
    owner = ["I read that SWOT is useful"]

    assert strict.lint('You said "SWOT is useful", so here is what is working.', owner_text=owner).ok
    assert not strict.lint('You said "SWOT is useful", so here is what is working.', owner_text=["hello"]).ok
    assert not strict.lint('You said "SWOT is useful" and my SWOT agrees.', owner_text=owner).ok
    assert strict.lint("The scope is two things.", owner_text=["is the scope big?"]).ok


def test_the_neutral_domain_word_is_refused_and_the_domain_word_passes(linter: VocabularyLinter) -> None:
    refused = linter.lint("More customers will find your clinic.", domain="dental_clinic")

    assert refused.rules == [RULE_DOMAIN_WORD]
    assert refused.violations[0].detail == "patients"
    assert linter.lint("More patients will find your clinic.", domain="dental_clinic").ok
    assert linter.lint("Each patient gets a reminder.", domain="dental_clinic").ok
    assert linter.lint("More customers will find your shop.", domain="default").ok
    assert linter.lint("More customers will find your shop.", domain="a_domain_nobody_declared").ok
    assert linter.lint("More customers will find your shop.").ok
    assert not linter.lint("More customers will come to eat.", domain="restaurant").ok


def test_an_unresolved_domain_token_is_never_sent(linter: VocabularyLinter) -> None:
    assert linter.lint("More {DVE.CUSTOMER_PLURAL} will come.").rules == [RULE_UNRESOLVED_TOKEN]


def test_the_shared_base_list_applies_to_every_agent() -> None:
    assert BASE_BANNED
    bare = VocabularyLinter(VocabularyRules.from_mapping({**rules_data(), "banned": []}))

    assert not bare.lint("I called the API").ok
    assert bare.lint("I called the shop").ok


def test_a_document_is_linted_string_by_string_and_ids_are_not_copy(linter: VocabularyLinter) -> None:
    declaration = {
        "outputId": "out_SWOT",
        "hintKey": "vocab.hint.CTR",
        "title": {"key": "output.title", "text": "Our business at a glance"},
        "data": {"groups": [{"items": [{"text": "The ROAS is up"}, {"text": "Painless, honest dentistry"}]}]},
    }

    found = linter.lint_document(declaration)

    assert [(path, violation.term) for path, violation in found] == [("$.data.groups[0].items[0].text", "ROAS")]


def test_a_failing_text_is_rewritten_once_then_replaced_and_banned_text_is_never_returned(linter: VocabularyLinter) -> None:
    calls: list[str] = []

    def good_rewrite(text: str, result: Any) -> str:
        calls.append(text)
        return "Here is what is working for us."

    def bad_rewrite(text: str, result: Any) -> str:
        calls.append(text)
        return "Still a SWOT."

    fixed = guard(linter, "Here is a SWOT.", fallback="Let me put that in plain words.", rewrite=good_rewrite)
    fell_back = guard(linter, "Here is a SWOT.", fallback="Let me put that in plain words.", rewrite=bad_rewrite)
    no_rewrite = guard(linter, "Here is a SWOT.", fallback="Let me put that in plain words.")
    clean = guard(linter, "Here is what is working.", fallback="unused", rewrite=bad_rewrite)

    assert (fixed.text, fixed.rewritten, fixed.fell_back) == ("Here is what is working for us.", True, False)
    assert (fell_back.text, fell_back.rewritten, fell_back.fell_back) == ("Let me put that in plain words.", True, True)
    assert no_rewrite.fell_back and not no_rewrite.rewritten
    assert clean.text == "Here is what is working." and len(calls) == 2


@pytest.mark.parametrize(
    "broken",
    [
        {"schemaVersion": "2.0"},
        {"banned": [{"term": "x", "match": "REGEX"}]},
        {"banned": [{"term": "x", "match": "WORD", "exceptWhen": ["ALWAYS"]}]},
        {"banned": [{"term": " ", "match": "WORD"}]},
        {"ownerEcho": {"applies": "SOMETIMES"}},
        {"languages": []},
    ],
)
def test_a_rules_file_that_is_not_valid_is_refused(broken: dict[str, Any]) -> None:
    with pytest.raises(RulesError):
        VocabularyRules.from_mapping({**rules_data(), **broken})
