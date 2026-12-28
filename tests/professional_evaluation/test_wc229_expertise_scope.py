"""WC-229 P1.9: the approved expertise scope (seven shared packs, six archetypes, twenty appendices), how packs reach skills, and what the phrase refusals do and do not do."""

from datetime import date
from pathlib import Path

from intelligence.expertise_applicability import RelationshipContext
from intelligence.skill_expertise import ExpertiseIndex
from intelligence.text_gate import CLAIM_NOT_ALLOWED, TextGate
from professional_evaluation import wc229_expertise_index

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
INDEX = ExpertiseIndex.from_directory(CONTRACTS / "skill-expertise.v1.json", CONTRACTS / "prompt-layers")
TODAY = date(2026, 12, 28)
DRAFT = ["DRAFT_NOT_REVIEWED"]


def consult(business_type: str, skill: str = "LEAD_MANAGEMENT") -> tuple[list[str], str]:
    applied = INDEX.for_relationship(RelationshipContext("IN", business_type), TODAY)
    item = applied._consulted(applied.assets[skill], {"skillId": skill, "execution": "RECOMMEND_ONLY"}, "test", DRAFT)
    return [pack[0] for pack in item.packs], item.text


def refusals_for(business_type: str) -> list[str]:
    return INDEX.for_relationship(RelationshipContext("IN", business_type), TODAY).refusals()


def reasons(text: str, business_type: str) -> list[str]:
    terms = refusals_for(business_type)
    return TextGate({}, {}, None, None, expertise_claims=lambda: terms).reasons(text, "en-IN", "native")


def test_the_approved_scope_is_present_as_drafts_only() -> None:
    shared = {p for p in INDEX.packs if p.startswith("SH-")}
    archetypes = {p for p in INDEX.packs if p.startswith("ARCH-")}
    appendices = {p for p in INDEX.packs if p.startswith("APX-")}
    assert len(shared) == 7 and len(archetypes) == 6 and len(appendices) == 20
    assert {pack.status for pack in INDEX.packs.values()} == {"DRAFT_NOT_REVIEWED"}
    assert {asset.status for asset in INDEX.assets.values()} == {"DRAFT_NOT_REVIEWED"}


def test_every_appendix_business_type_belongs_to_exactly_one_archetype() -> None:
    types = {pack.scope.business_types[0] for pid, pack in INDEX.packs.items() if pid.startswith("APX-")}
    assert len(types) == 20
    homes: dict[str, list[str]] = {}
    for pid, pack in INDEX.packs.items():
        if pid.startswith("ARCH-"):
            for business_type in pack.scope.business_types:
                homes.setdefault(business_type, []).append(pid)
    assert all(len(homes.get(t, [])) == 1 for t in types)


def test_a_business_types_appendix_and_archetype_travel_with_the_work_skills_most_specific_first() -> None:
    carried, text = consult("dental_clinic")
    # a regulated business type's compliance and appendix packs fill the pack budget, so the general ones are left out for it: the most specific comes first
    assert carried[:2] == ["SH-COMPLIANCE-IN", "APX-DENTAL-CLINIC"]
    salon, _ = consult("beauty_artist")
    assert salon.index("SH-COMPLIANCE-IN") < salon.index("APX-BEAUTY-ARTIST") < salon.index("ARCH-APPOINTMENT-SERVICES")
    assert "SH-CONVERSATION" in consult("general_local_business")[0]
    manufacturer, _ = consult("manufacturer")
    assert "APX-MANUFACTURER" in manufacturer
    assert "APX-DENTAL-CLINIC" not in manufacturer and "ARCH-APPOINTMENT-SERVICES" not in manufacturer
    assert text


def test_an_unknown_or_unmatched_business_type_gets_no_business_specific_pack() -> None:
    for business_type in ("general_local_business", "", "space_agency"):
        carried, _ = consult(business_type)
        assert not [p for p in carried if p.startswith(("APX-", "ARCH-"))]


def test_a_phrase_that_only_mentions_a_refused_claim_beside_a_prohibition_is_not_a_claim() -> None:
    assert CLAIM_NOT_ALLOWED not in reasons(
        "We do not claim best dentist status, we only describe our services.", "dental_clinic"
    )
    assert CLAIM_NOT_ALLOWED in reasons("We are the best dentist in the area.", "dental_clinic")
    assert CLAIM_NOT_ALLOWED in reasons("Come and see our before and after photos.", "dental_clinic")


def test_a_listed_alternative_wording_is_refused_and_an_unlisted_paraphrase_is_left_to_the_semantic_layer() -> None:
    assert CLAIM_NOT_ALLOWED in reasons("Look at these transformation photos from our patients.", "dental_clinic")
    # Known limit, recorded on purpose: a phrase list cannot read meaning. A paraphrase it does not list passes this layer; the restrictive semantic
    # classifier and the owner approval stay the controls for it.
    assert CLAIM_NOT_ALLOWED not in reasons("See how her smile changed after treatment with us.", "dental_clinic")


def test_a_refusal_belongs_to_its_own_business_type_only() -> None:
    assert CLAIM_NOT_ALLOWED in reasons("Guaranteed selection for every student.", "coaching_institute")
    assert CLAIM_NOT_ALLOWED not in reasons("Guaranteed selection for every student.", "restaurant")
    assert CLAIM_NOT_ALLOWED in reasons("Chemical free treatment for your home.", "pest_control")
    assert CLAIM_NOT_ALLOWED not in reasons("Chemical free treatment for your home.", "dental_clinic")


def test_the_committed_index_is_what_the_declarative_table_and_the_authored_files_produce() -> None:
    assert wc229_expertise_index.main(["--check"]) == 0
