# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R042 (P1.9)
# Constitutional basis: C-059, C-101
"""P1.9 expertise applicability, precedence, freshness and refusal (cases CS-P19-04, CS-P19-05, CS-P19-06, CS-P19-10 and EM1-P1.9-2)."""

from __future__ import annotations

from datetime import date

from intelligence.expertise_applicability import AssetScope, RelationshipContext, resolve

TODAY = date(2026, 6, 1)
SALON = RelationshipContext("IN", "SALON")


def _asset(asset_id: str, level: str, position: str = "A", **kw) -> AssetScope:
    return AssetScope(asset_id, level, kw.pop("status", "ADMITTED"), "pricing_claims", position, **kw)


def test_compliance_governs_over_appendix_archetype_and_shared() -> None:
    result = resolve(
        [
            _asset("s", "SHARED", "A"),
            _asset("ar", "ARCHETYPE", "B"),
            _asset("ap", "APPENDIX", "C"),
            _asset("c", "COMPLIANCE", "D"),
        ],
        SALON,
        TODAY,
        "pricing_claims",
    )
    assert (result.outcome, result.asset_id) == ("APPLIED", "c")


def test_appendix_governs_over_archetype_and_shared_when_no_compliance_asset_applies() -> None:
    result = resolve(
        [_asset("s", "SHARED", "A"), _asset("ar", "ARCHETYPE", "B"), _asset("ap", "APPENDIX", "C")],
        SALON,
        TODAY,
        "pricing_claims",
    )
    assert result.asset_id == "ap"


def test_cs_p19_04_an_equal_level_conflict_is_refused_not_silently_chosen() -> None:
    result = resolve([_asset("a1", "ARCHETYPE", "yes"), _asset("a2", "ARCHETYPE", "no")], SALON, TODAY, "pricing_claims")
    assert (result.outcome, result.asset_id) == ("CONFLICT_REFUSED", None)
    assert result.disclosures == ("EQUAL_LEVEL_CONFLICT",)


def test_cs_p19_05_a_stale_asset_is_disclosed_for_ordinary_claims_and_refused_for_regulated_ones() -> None:
    stale = _asset("a", "APPENDIX", review_by=date(2026, 1, 1))
    ordinary = resolve([stale], SALON, TODAY, "pricing_claims")
    assert (ordinary.outcome, ordinary.asset_id, ordinary.disclosures) == ("APPLIED", "a", ("STALE_DISCLOSED",))
    regulated = resolve([stale], SALON, TODAY, "pricing_claims", regulated_claim=True)
    assert (regulated.outcome, regulated.asset_id) == ("STALE_REFUSED", None)


def test_cs_p19_06_scope_jurisdiction_business_type_and_dates_decide_applicability() -> None:
    assets = [
        _asset("wrong-country", "APPENDIX", jurisdictions=("US",)),
        _asset("wrong-trade", "APPENDIX", business_types=("DENTAL",)),
        _asset("future", "APPENDIX", effective_from=date(2027, 1, 1)),
        _asset("expired", "APPENDIX", effective_until=date(2026, 1, 1)),
    ]
    result = resolve(assets, SALON, TODAY, "pricing_claims")
    assert result.outcome == "NONE_APPLICABLE"
    assert dict(result.rejected) == {
        "wrong-country": "JURISDICTION_MISMATCH",
        "wrong-trade": "BUSINESS_TYPE_MISMATCH",
        "future": "NOT_YET_EFFECTIVE",
        "expired": "NO_LONGER_EFFECTIVE",
    }


def test_cs_p19_10_and_em1_p1_9_2_skeleton_and_unreviewed_assets_are_never_consulted_and_a_mismatch_is_not_silently_used() -> (
    None
):
    result = resolve(
        [_asset("draft", "APPENDIX", status="DRAFT_NOT_REVIEWED"), _asset("tmp", "SHARED", status="REVIEWED")],
        SALON,
        TODAY,
        "pricing_claims",
    )
    assert result.outcome == "NONE_APPLICABLE"
    assert dict(result.rejected) == {"draft": "NOT_ADMITTED", "tmp": "NOT_ADMITTED"}


def test_a_topic_with_no_asset_resolves_to_none_applicable() -> None:
    assert resolve([_asset("a", "SHARED")], SALON, TODAY, "other_topic").outcome == "NONE_APPLICABLE"


def _skill_asset(skill: str, level: str, position: str, **kw):
    from intelligence.skill_expertise import ExpertiseAsset

    regulated = kw.pop("regulated", False)
    return ExpertiseAsset(
        skill, "L", "REVIEWED", "d", f"guidance {skill}", (), "", _asset(skill, level, position, **kw), regulated
    )


def _views(*skills: str) -> list[dict[str, str]]:
    return [{"skillId": s, "execution": "RECOMMEND_ONLY", "line": s} for s in skills]


def test_the_index_serves_only_the_asset_that_applies_to_this_relationship_and_date() -> None:
    from intelligence.skill_expertise import ExpertiseAsset, ExpertiseIndex

    plain = ExpertiseAsset("plain", "L", "REVIEWED", "d", "plain", ())
    index = ExpertiseIndex(
        {
            "plain": plain,
            "sh": _skill_asset("sh", "SHARED", "A"),
            "ap": _skill_asset("ap", "APPENDIX", "B", business_types=("SALON",)),
            "uk": _skill_asset("uk", "COMPLIANCE", "C", jurisdictions=("UK",)),
        }
    )
    served = index.for_relationship(SALON, TODAY)
    assert set(served.assets) == {"plain", "ap"}  # unscoped kept; appendix outranks shared; the UK rule does not apply in IN
    assert {"skillId": "uk", "why": "JURISDICTION_MISMATCH"} in served.rejected
    usable = served.consultable(_views("plain", "sh", "ap", "uk"), ["REVIEWED"])
    assert set(usable) == {"plain", "ap"}


def test_an_unknown_context_fails_closed_for_scoped_assets_and_a_conflict_or_regulated_stale_asset_is_withheld() -> None:
    from intelligence.skill_expertise import ExpertiseIndex

    scoped = ExpertiseIndex({"ap": _skill_asset("ap", "APPENDIX", "B", business_types=("SALON",))})
    assert scoped.for_relationship(None, TODAY).assets == {}
    conflict = ExpertiseIndex({"x": _skill_asset("x", "APPENDIX", "A"), "y": _skill_asset("y", "APPENDIX", "B")})
    assert conflict.for_relationship(SALON, TODAY).assets == {}
    stale = date(2026, 1, 1)
    regulated = ExpertiseIndex({"r": _skill_asset("r", "COMPLIANCE", "A", review_by=stale, regulated=True)})
    assert regulated.for_relationship(SALON, TODAY).assets == {}


def test_a_stale_ordinary_asset_is_served_with_its_disclosure_in_the_request_and_the_record() -> None:
    from intelligence.skill_expertise import ExpertiseIndex

    index = ExpertiseIndex({"s": _skill_asset("s", "SHARED", "A", review_by=date(2026, 1, 1))}).for_relationship(SALON, TODAY)
    consulted = index.fetch(["s"], _views("s"), ["REVIEWED"])
    assert consulted[0].for_request()["disclosures"] == ["STALE_DISCLOSED"]
    assert consulted[0].for_record()["disclosures"] == ["STALE_DISCLOSED"]
