# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R014 to R019
# Constitutional basis: C-059, C-063
"""Knowledge gaps, source admission, risk-based verification, applicability and use, on the DMA knowledge policy and on a different synthetic policy."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from intelligence import domain_knowledge as dk

ROOT = Path(__file__).resolve().parents[2]
POLICY = dk.Policy.from_document(
    json.loads((ROOT / "src/digital-marketing-agent/contracts/knowledge-policy.v1.json").read_text("utf-8"))
)
TODAY = date(2026, 12, 26)


def claim(
    kind: str = "TERMINOLOGY",
    url: str = "https://tradeassociation.org/glossary",
    quote: str = "a removable appliance",
    **extra: object,
) -> dk.Claim:
    return dk.Claim(
        text="x",
        quote=quote,
        url=url,
        retrieved_on=TODAY,
        kind=kind,
        source_date=extra.pop("source_date", date(2026, 1, 1)),
        **extra,  # type: ignore[arg-type]
    )


PAGE = "An aligner is a removable   appliance used to straighten teeth."


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://dentalcouncil.gov.in/rules", "REGULATOR"),
        ("https://tradeassociation.org/x", "TRADE_ASSOCIATION"),
        ("https://reddit.com/r/x", "SOCIAL_OR_FORUM"),
        ("https://glamsalon.com/blog", "COMPETITOR_MARKETING"),
        ("https://random-site.xyz/page", "UNCLASSIFIED"),
    ],
)
def test_a_source_is_classified_from_the_supplied_policys_host_rules(url: str, expected: str) -> None:
    assert dk.classify_source(url, POLICY) == expected


@pytest.mark.parametrize(
    ("url", "kind", "properties", "reason"),
    [
        ("http://tradeassociation.org/x", "TERMINOLOGY", (), "NOT_HTTPS"),
        ("https://tradeassociation.org/x", "TERMINOLOGY", ("login_required",), "PAGE_LOGIN_REQUIRED"),
        ("https://tradeassociation.org/x", "TERMINOLOGY", ("paywalled",), "PAGE_PAYWALLED"),
        ("https://reddit.com/r/x", "TERMINOLOGY", (), "CLASS_NOT_ADMITTED:SOCIAL_OR_FORUM"),
        ("https://random-site.xyz/p", "TERMINOLOGY", (), "CLASS_NOT_ADMITTED:UNCLASSIFIED"),
        ("https://tradeassociation.org/x", "REGULATORY", (), "CLASS_NOT_AUTHORITY_FOR:REGULATORY"),
    ],
)
def test_a_source_outside_the_policy_is_refused_with_its_reason(
    url: str, kind: str, properties: tuple[str, ...], reason: str
) -> None:
    assert dk.admit_source(url, kind, POLICY, page_properties=properties) == (False, reason)


def test_an_admitted_source_of_the_right_class_is_admitted() -> None:
    assert dk.admit_source("https://dentalcouncil.gov.in/rules", "REGULATORY", POLICY) == (True, "REGULATOR")


def test_level_1_checks_the_exact_quote_ignoring_spacing_and_case() -> None:
    assert dk.verify(claim(quote="A REMOVABLE appliance"), PAGE, POLICY, today=TODAY).level == 1
    result = dk.verify(claim(quote="a removable orthodontic appliance"), PAGE, POLICY, today=TODAY)
    assert result.level == 0 and result.failures == ("QUOTE_NOT_IN_PAGE",)


def test_a_stale_undated_or_contradicted_claim_fails_level_1() -> None:
    assert dk.verify(claim(source_date=date(2020, 1, 1)), PAGE, POLICY, today=TODAY).failures == ("STALE_SOURCE",)
    assert dk.verify(claim(source_date=None), PAGE, POLICY, today=TODAY).failures == ("PAGE_UNDATED",)
    contradicted = dk.verify(claim(), PAGE, POLICY, today=TODAY, contradicting=["https://tradeassociation.org/other"])
    assert contradicted.level == 0 and contradicted.risk == dk.HIGHER


def test_only_a_higher_risk_claim_is_checked_at_level_2_and_it_needs_another_host() -> None:
    financial = claim(kind="FINANCIAL", url="https://newsreview.in/a", quote="a removable appliance")
    other = ("https://tradeassociation.org/b", PAGE)
    same_host = ("https://newsreview.in/other", PAGE)

    assert dk.verify(financial, PAGE, POLICY, today=TODAY).level == 1
    assert dk.verify(financial, PAGE, POLICY, today=TODAY, corroborating=[same_host]).level == 1
    assert dk.verify(financial, PAGE, POLICY, today=TODAY, corroborating=[other]).level == 2
    assert dk.verify(claim(), PAGE, POLICY, today=TODAY, corroborating=[other]).level == 1  # lower risk stays at level 1


def test_an_unknown_kind_is_higher_risk_never_lower_and_costly_steps_raise_risk() -> None:
    assert dk.risk_of(claim(kind="MYSTERY"), POLICY) == dk.HIGHER
    assert dk.risk_of(claim(kind="TERMINOLOGY", drives_costly_step=True), POLICY) == dk.HIGHER
    assert dk.risk_of(claim(kind="TERMINOLOGY"), POLICY) == dk.LOWER


def test_levels_are_reported_side_by_side_and_never_merged() -> None:
    counts = dk.tally(
        [dk.Verification(0, "LOWER"), dk.Verification(1, "LOWER"), dk.Verification(1, "HIGHER"), dk.Verification(2, "HIGHER")]
    )

    assert counts == {"failed": 1, "level1": 2, "level2": 1}


def test_applicability_names_the_attribute_that_differs_or_is_unknown() -> None:
    scoped = claim(scope={"city": "Mumbai", "size": "chain"})

    assert dk.applicability(scoped, {"city": "Pune"})[0] == "NOT_APPLICABLE"
    assert dk.applicability(scoped, {"city": "mumbai"}) == ("UNKNOWN", "not yet known: size")
    assert dk.applicability(scoped, {"city": "Mumbai", "size": "chain"})[0] == "APPLIES"
    assert dk.applicability(claim(), {})[0] == "APPLIES"


@pytest.mark.parametrize(
    ("verification", "fit", "mode"),
    [
        (dk.Verification(1, "LOWER"), "APPLIES", dk.STATE_AS_FACT),
        (dk.Verification(1, "HIGHER"), "APPLIES", dk.HEDGE),
        (dk.Verification(2, "HIGHER"), "APPLIES", dk.STATE_AS_FACT),
        (dk.Verification(1, "HIGHER", (), True), "APPLIES", dk.STATE_AS_FACT),
        (dk.Verification(0, "HIGHER", ("CLASS_NOT_AUTHORITY_FOR:HEALTH",), True), "APPLIES", dk.REFER),
        (dk.Verification(0, "LOWER", ("QUOTE_NOT_IN_PAGE",)), "APPLIES", dk.DO_NOT_USE),
        (dk.Verification(2, "HIGHER"), "NOT_APPLICABLE", dk.DO_NOT_USE),
        (dk.Verification(1, "LOWER"), "UNKNOWN", dk.ASK),
    ],
)
def test_a_claim_is_stated_as_fact_only_at_the_level_its_risk_requires(
    verification: dk.Verification, fit: str, mode: str
) -> None:
    assert dk.statement_mode(verification, fit) == mode


def test_gaps_are_ranked_by_weight_lifted_by_the_business_signals_and_never_list_what_is_covered() -> None:
    plain = dk.rank_gaps(POLICY, covered=[], signals=[])
    lifted = dk.rank_gaps(POLICY, covered=["REGULATION"], signals=["SEASONALITY"])

    assert plain[0]["dimension"] == "REGULATION" and all(g["reason"] and g["question"] for g in plain)
    assert next(g["dimension"] for g in lifted) == "SEASONALITY" and "REGULATION" not in [g["dimension"] for g in lifted]


def test_an_acquired_claim_is_stored_as_a_platform_observed_fact_in_the_public_class_never_as_owner_words() -> None:
    result = dk.verify(claim(), PAGE, POLICY, today=TODAY)
    fact = dk.as_observed_fact(claim(), result, relationship_ref="rel-1")

    assert fact["provenance"] == "OBSERVED" and str(fact["key"]).startswith("industry.terminology.")
    evidence = fact["evidence"]
    assert evidence["knowledgeClass"] == dk.PUBLIC_INDUSTRY and evidence["verificationLevel"] == 1  # type: ignore[index]
    assert not str(fact["key"]).startswith("owner.")
    assert dk.as_observed_fact(claim(), result)["key"] == fact["key"]


def test_a_different_policy_gives_a_different_judgement_with_no_change_of_code() -> None:
    other = dk.Policy.from_document(
        {
            "sourceClasses": [{"id": "GUILD", "rank": 1, "hostSuffixes": [".guild"], "admitted": True}],
            "claimKinds": {"SAFETY": {"risk": "HIGHER", "requiredClass": ["GUILD"]}},
            "knowledgeDimensions": [{"id": "SAFETY", "weight": 9, "question": "what is safe"}],
            "freshnessWindowDays": 30,
        }
    )
    guild_claim = claim(kind="SAFETY", url="https://masons.guild/rules", quote="a removable appliance")

    assert dk.admit_source("https://masons.guild/rules", "SAFETY", other) == (True, "GUILD")
    assert dk.admit_source("https://masons.guild/rules", "SAFETY", POLICY)[0] is False
    assert dk.verify(guild_claim, PAGE, other, today=TODAY).failures == ("STALE_SOURCE",)
    assert dk.rank_gaps(other, [])[0]["dimension"] == "SAFETY"
