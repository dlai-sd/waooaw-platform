"""WC-229 P1.9: business-type resolution from what the owner says, task-relevant pack excerpts, and expertise-derived checks on structured proposals."""

import asyncio
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from intelligence.expertise_applicability import RelationshipContext
from intelligence.proposal_executor import ProposalExecutor
from intelligence.skill_expertise import ExpertiseIndex, Signals
from intelligence.work_product_checks import WorkProductChecks

CONTRACTS = Path(__file__).resolve().parents[2] / "src" / "digital-marketing-agent" / "contracts"
INDEX = ExpertiseIndex.from_directory(CONTRACTS / "skill-expertise.v1.json", CONTRACTS / "prompt-layers")
CHECKS = WorkProductChecks.from_file(CONTRACTS / "work-product-checks.v1.json")
TODAY = date(2026, 12, 28)
DRAFT = ["DRAFT_NOT_REVIEWED"]


# ---- business type: what the owner says resolves through the index's own vocabulary ---------------------------------------------------------
def test_what_owners_say_resolves_to_a_business_type_and_an_unclear_business_to_none() -> None:
    assert INDEX.resolve_business_type("Dental clinic in Mulund") == "dental_clinic"
    assert INDEX.resolve_business_type("Bridal makeup studio") == "beauty_artist"
    assert INDEX.resolve_business_type("pest control company") == "pest_control"
    assert INDEX.resolve_business_type("coaching classes for NEET") == "coaching_institute"
    assert INDEX.resolve_business_type("pest_control") == "pest_control"
    for unclear in ("space agency", "restaurant and sweets and gym", ""):
        assert INDEX.resolve_business_type(unclear) == unclear


def test_every_one_of_the_twenty_business_types_can_be_reached_by_its_own_words() -> None:
    assert len(INDEX.business_types) == 20
    for business_type, terms in INDEX.business_types.items():
        for term in terms:
            assert INDEX.resolve_business_type(f"{term} business") == business_type, (business_type, term)


def test_a_free_text_business_type_brings_its_appendix_with_no_platform_domain() -> None:
    applied = INDEX.for_relationship(RelationshipContext("IN", "Real estate builder in Pune"), TODAY)
    assert "APX-REAL-ESTATE" in applied.packs and "APX-DENTAL-CLINIC" not in applied.packs
    other = INDEX.for_relationship(RelationshipContext("IN", "space agency"), TODAY)
    assert not [p for p in other.packs if p.startswith("APX-")]


# ---- selection: a regulated business keeps compliance and its own knowledge inside the same budget ---------------------------------------
def consult(business_type: str, owner_said: str = "") -> Any:
    applied = INDEX.for_relationship(RelationshipContext("IN", business_type), TODAY)
    skill = "LEAD_MANAGEMENT"
    views = [{"skillId": skill, "execution": "RECOMMEND_ONLY"}]
    return applied.shortlist(Signals(latest=owner_said or "enquiry follow up"), views, DRAFT)[0]


def test_a_regulated_business_keeps_compliance_appendix_and_the_general_packs_without_a_larger_request() -> None:
    item = consult("dental_clinic")
    carried = [pack[0] for pack in item.packs]
    assert carried[:2] == ["SH-COMPLIANCE-IN", "APX-DENTAL-CLINIC"]
    assert "SH-CONVERSATION" in carried and "ARCH-APPOINTMENT-SERVICES" in carried
    assert len(item.text) <= INDEX.maximum_characters + INDEX.maximum_pack_characters + 200 * len(carried)


def test_a_cut_pack_still_says_where_it_came_from_and_what_is_unknown_and_is_recorded_as_a_cut() -> None:
    item = consult("dental_clinic")
    assert item.excerpted
    for pack_id in item.excerpted:
        section = item.text.split(f"[{pack_id}]\n", 1)[1].split("\n\n[", 1)[0]
        assert "source and freshness" in section.lower() and "unknown" in section.lower()
    assert all("excerpt" in pack for pack in item.for_record()["packs"])
    digests = {pack[0]: pack[1] for pack in item.packs}
    assert digests["APX-DENTAL-CLINIC"] == INDEX.packs["APX-DENTAL-CLINIC"].digest


def test_the_bullets_kept_follow_what_the_task_is_about_and_the_opening_and_source_bullets_always_stay() -> None:
    from intelligence.skill_expertise import _excerpt

    text = INDEX.packs["SH-COMPLIANCE-IN"].text
    about_price, cut_a = _excerpt(text, 1700, {"price", "braces", "quoted"})
    about_data, cut_b = _excerpt(text, 1700, {"consent", "privacy", "number", "collected"})
    assert cut_a and cut_b and about_price != about_data
    assert "Prices and offers" in about_price and "People's data" in about_data
    for kept in (about_price, about_data):
        assert kept.startswith(text.split("\n")[0]) and "Source and freshness" in kept and len(kept) <= 1700
    whole, cut = _excerpt(text, 10_000, {"price"})
    assert whole == text and cut is False


# ---- checks on structured proposals ------------------------------------------------------------------------------------------------------
def offer(price: float | None, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {"type": "OFFER_STRUCTURE", "heldForOwner": False, "ready": True, "limitations": [], "evidence": [{"id": "e1"}]}
    if price is not None:
        payload["priceRef"] = {"ref": "f1", "value": price}
    payload.update(extra)
    return {"kind": "OFFER", "title": "Festival offer", "payload": payload}


def facts(**values: float) -> list[dict[str, Any]]:
    return [{"key": key, "value": str(value)} for key, value in values.items()]


def checks_for(business_type: str) -> WorkProductChecks:
    terms = INDEX.for_relationship(RelationshipContext("IN", business_type), TODAY).refusals()
    return CHECKS.with_refused(lambda: terms)  # type: ignore[union-attr]


def test_an_offer_whose_base_price_does_not_cover_the_variable_cost_is_held_for_the_owner_not_edited() -> None:
    original = offer(100.0)
    kept, notes = checks_for("restaurant").review(original, facts(variable_cost=120))
    assert kept is not None and kept["payload"]["heldForOwner"] is True and kept["payload"]["ready"] is False
    assert "contribution_not_positive" in kept["payload"]["limitations"] and original["payload"]["heldForOwner"] is False
    assert kept["payload"]["priceRef"] == original["payload"]["priceRef"] and notes


def test_a_positive_contribution_passes_and_a_missing_cost_is_disclosed_not_guessed() -> None:
    kept, _ = checks_for("restaurant").review(offer(300.0), facts(variable_cost=120))
    assert kept is not None and kept["payload"]["heldForOwner"] is False and kept["payload"]["limitations"] == []
    unknown, _ = checks_for("restaurant").review(offer(300.0), [])
    assert unknown is not None and unknown["payload"]["limitations"] == ["contribution_unchecked"] and unknown["payload"]["heldForOwner"] is False
    no_price, _ = checks_for("restaurant").review(offer(None), facts(variable_cost=120))
    assert no_price is not None and "contribution_not_positive" not in no_price["payload"]["limitations"]


def test_a_refused_claim_anywhere_in_a_proposal_keeps_it_from_being_registered_but_only_for_that_business_type() -> None:
    draft = {"kind": "CONTENT", "payload": {"type": "CALENDAR_POST_DRAFT", "text": "Come see our before and after photos"}}
    assert checks_for("dental_clinic").review(draft, [])[0] is None
    assert checks_for("restaurant").review(draft, [])[0] is not None
    mention = {"kind": "CONTENT", "payload": {"type": "CALENDAR_POST_DRAFT", "text": "We do not claim best dentist status"}}
    assert checks_for("dental_clinic").review(mention, [])[0] is not None


def test_the_executor_registers_only_what_the_checks_leave_and_never_what_the_capability_did_not_return() -> None:
    registered: list[Any] = []

    class Applier:
        async def apply(self, tenant_id: Any, relationship_id: Any, invocation_id: str, proposals: Any) -> list[Any]:
            registered.extend(proposals)
            return [SimpleNamespace(artifact_id=f"a{i}") for i, _ in enumerate(proposals)]

    class Call:
        def run(self, capability: Any, payload: dict[str, Any], reference: str) -> dict[str, Any]:
            bad = {"kind": "CONTENT", "payload": {"type": "CALENDAR_POST_DRAFT", "text": "guaranteed painless, see before and after"}}
            return {"proposals": [bad, offer(100.0)]}

    capability = SimpleNamespace(actions=("PROPOSE",), capability_id="X")
    executor = ProposalExecutor(SimpleNamespace(capabilities={"X": capability}), Call(), Applier(), "00000000-0000-0000-0000-000000000001")  # type: ignore[arg-type]
    checks = checks_for("dental_clinic")
    executor.use_checks(lambda proposal: checks.review(proposal, facts(variable_cost=150)))
    step = SimpleNamespace(action="PROPOSE", capability_id="X", purpose="p", target=None)
    run = SimpleNamespace(ref="w", relationship_id="00000000-0000-0000-0000-000000000002")

    result = asyncio.run(executor.execute(step, run, None, ()))

    assert len(registered) == 1 and registered[0]["payload"]["type"] == "OFFER_STRUCTURE" and registered[0]["payload"]["heldForOwner"] is True
    assert any(note.startswith("refuse:") for note in result.notes) and any("contribution_not_positive" in note for note in result.notes)
