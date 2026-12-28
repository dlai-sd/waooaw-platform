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
    consulted = applied._consulted(
        applied.assets["PAID_MEDIA_MANAGEMENT"],
        {"skillId": "PAID_MEDIA_MANAGEMENT", "execution": "RECOMMEND_ONLY"},
        "test",
        DRAFT,
    )
    assert len(consulted.text) <= applied.maximum_characters + applied.maximum_pack_characters + 200
    assert [pack[0] for pack in consulted.packs][:1] == ["SH-COMPLIANCE-IN"]
    assert all(pack[1].removeprefix("sha256:") and len(pack[1].removeprefix("sha256:")) == 64 for pack in consulted.packs)
    assert "packs" in consulted.for_record()


def test_a_regulated_pack_past_its_review_date_is_refused() -> None:
    assert "SH-COMPLIANCE-IN" in packs_for("dental_clinic", date(2027, 3, 1), "PAID_MEDIA_MANAGEMENT")
    assert "SH-COMPLIANCE-IN" not in packs_for("dental_clinic", date(2027, 6, 1), "PAID_MEDIA_MANAGEMENT")


def test_a_business_type_appendix_is_carried_only_for_its_own_business_type() -> None:
    assert "APX-DENTAL-CLINIC" in packs_for("dental_clinic", skill="LEAD_MANAGEMENT")
    assert "APX-DENTAL-CLINIC" not in packs_for("beauty_artist", skill="LEAD_MANAGEMENT")
    assert "APX-BEAUTY-ARTIST" in packs_for("beauty_artist", skill="LEAD_MANAGEMENT")
    assert "APX-RESTAURANT" in packs_for("restaurant", skill="LEAD_MANAGEMENT")
    assert not [pack for pack in packs_for("general_local_business", skill="LEAD_MANAGEMENT") if pack.startswith("APX-")]


def test_the_most_specific_applicable_pack_is_never_crowded_out_by_the_general_one() -> None:
    carried = packs_for("dental_clinic", skill="CUSTOMER_PROFILING")
    assert (
        carried.index("APX-DENTAL-CLINIC") < carried.index("ARCH-APPOINTMENT-SERVICES")
        if "ARCH-APPOINTMENT-SERVICES" in carried
        else True
    )


def test_every_skill_in_the_index_can_be_reached_with_its_packs_present_in_the_index() -> None:
    for skill, asset in INDEX.assets.items():
        assert set(asset.packs) <= set(INDEX.packs), skill
    assert len(INDEX.assets) == 41


def test_a_proposal_that_names_skills_for_work_asks_for_their_expertise_and_a_wait_asks_for_nothing() -> None:
    from intelligence.employed_model_port import _skills_in_work

    assert _skills_in_work({"action": "WAIT", "candidateSkills": ["LEAD_MANAGEMENT"]}) == []
    assert _skills_in_work({"action": "PLAN", "candidateSkills": ["LEAD_MANAGEMENT"]}) == []
    assert _skills_in_work({"action": "ASK"}) == []
    assert _skills_in_work({"action": "PROPOSE", "candidateSkills": ["LEAD_MANAGEMENT", "LEAD_MANAGEMENT"]}) == [
        "LEAD_MANAGEMENT"
    ]


def test_a_pack_already_sent_this_turn_is_not_sent_again_with_the_next_skill() -> None:
    applied = INDEX.for_relationship(RelationshipContext("IN", "dental_clinic"), TODAY)
    skills = [
        {"skillId": s, "execution": "RECOMMEND_ONLY"}
        for s in ("LEAD_MANAGEMENT", "REPUTATION_AND_RESPONSE", "BOOKING_PAYMENT_AND_CATALOGUE")
    ]
    first, second, third = applied.fetch([s["skillId"] for s in skills], skills, DRAFT)
    assert first.packs and "SH-COMPLIANCE-IN" in [p[0] for p in first.packs]
    assert "SH-COMPLIANCE-IN" in [p[0] for p in first.packs]
    assert "SH-COMPLIANCE-IN" not in [p[0] for p in second.packs] and "APX-DENTAL-CLINIC" not in [p[0] for p in second.packs]
    assert "[SH-COMPLIANCE-IN]" not in second.text and "SH-COMPLIANCE-IN" not in [p[0] for p in third.packs]
    alone = applied.fetch(["REPUTATION_AND_RESPONSE"], skills, DRAFT)[0]
    assert len(second.text) < len(alone.text)


def test_a_pack_refusal_applies_only_to_the_business_type_it_belongs_to_and_is_restrictive() -> None:
    dental = INDEX.for_relationship(RelationshipContext("IN", "dental_clinic"), TODAY).refusals()
    salon = INDEX.for_relationship(RelationshipContext("IN", "beauty_artist"), TODAY).refusals()
    assert "before and after" in dental and "before and after" not in salon
    assert "risk free" in dental and "risk free" in salon


def test_the_text_gate_refuses_a_claim_the_applicable_packs_refuse_and_nothing_else() -> None:
    from intelligence.text_gate import CLAIM_NOT_ALLOWED, TextGate

    refused = INDEX.for_relationship(RelationshipContext("IN", "dental_clinic"), TODAY).refusals()
    gate = TextGate({}, {}, None, None, expertise_claims=lambda: refused)
    assert CLAIM_NOT_ALLOWED in gate.reasons("See our before and after photos this week.", "en-IN", "native")
    assert CLAIM_NOT_ALLOWED not in gate.reasons("Come in for a check-up this week.", "en-IN", "native")
    broken = TextGate({}, {}, None, None, expertise_claims=lambda: (_ for _ in ()).throw(RuntimeError("x")))
    assert CLAIM_NOT_ALLOWED not in broken.reasons("See our before and after photos.", "en-IN", "native")
