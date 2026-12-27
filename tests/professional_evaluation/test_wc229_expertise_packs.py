"""WC-229 P1.9: shared and archetype packs travel with a skill's guidance only where they apply, within one budget, and are recorded by digest."""

from datetime import date
from pathlib import Path

from intelligence.expertise_applicability import RelationshipContext
from intelligence.skill_expertise import ExpertiseIndex

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
INDEX = ExpertiseIndex.from_directory(CONTRACTS / "skill-expertise.v1.json", CONTRACTS / "prompt-layers")
TODAY = date(2026, 12, 28)
DRAFT = ["DRAFT_NOT_REVIEWED"]
VIEW = {"skillId": "CUSTOMER_PROFILING", "execution": "RECOMMEND_ONLY"}


def packs_for(business_type: str, on: date = TODAY, skill: str = "CUSTOMER_PROFILING") -> list[str]:
    applied = INDEX.for_relationship(RelationshipContext("IN", business_type), on)
    consulted = applied._consulted(applied.assets[skill], {"skillId": skill, "execution": "RECOMMEND_ONLY"}, "test", DRAFT)
    return [pack_id for pack_id, _, _ in consulted.packs]


def test_an_archetype_pack_is_carried_only_for_the_business_types_it_names() -> None:
    assert "ARCH-APPOINTMENT-SERVICES" in packs_for("beauty_artist")
    assert "ARCH-APPOINTMENT-SERVICES" in packs_for("dental_clinic")
    assert "ARCH-APPOINTMENT-SERVICES" not in packs_for("restaurant")


def test_the_shared_strategy_pack_is_carried_for_every_business_type() -> None:
    assert "SH-STRATEGY" in packs_for("restaurant") and "SH-STRATEGY" in packs_for("beauty_artist")


def test_an_unknown_context_gets_no_archetype_pack_and_a_pack_is_never_carried_unreviewed_when_review_is_required() -> None:
    applied = INDEX.for_relationship(None, TODAY)
    consulted = applied._consulted(applied.assets["CUSTOMER_PROFILING"], VIEW, "test", DRAFT)
    assert "ARCH-APPOINTMENT-SERVICES" not in [pack_id for pack_id, _, _ in consulted.packs]
    withheld = applied._consulted(applied.assets["CUSTOMER_PROFILING"], VIEW, "test", ["REVIEWED"])
    assert withheld.packs == ()


def test_the_carried_text_stays_within_the_skill_and_pack_budgets_and_records_each_pack_digest() -> None:
    applied = INDEX.for_relationship(RelationshipContext("IN", "dental_clinic"), TODAY)
    consulted = applied._consulted(applied.assets["PAID_MEDIA_MANAGEMENT"], {"skillId": "PAID_MEDIA_MANAGEMENT", "execution": "RECOMMEND_ONLY"}, "test", DRAFT)
    assert len(consulted.text) <= applied.maximum_characters + applied.maximum_pack_characters + 200
    assert [pack[0] for pack in consulted.packs][:1] == ["SH-COMPLIANCE-IN"]
    assert all(pack[1].removeprefix("sha256:") and len(pack[1].removeprefix("sha256:")) == 64 for pack in consulted.packs)
    assert "packs" in consulted.for_record()


def test_a_regulated_pack_past_its_review_date_is_refused() -> None:
    assert "SH-COMPLIANCE-IN" in packs_for("dental_clinic", date(2027, 3, 1), "PAID_MEDIA_MANAGEMENT")
    assert "SH-COMPLIANCE-IN" not in packs_for("dental_clinic", date(2027, 6, 1), "PAID_MEDIA_MANAGEMENT")
