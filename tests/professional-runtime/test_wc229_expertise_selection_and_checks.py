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
    payload: dict[str, Any] = {
        "type": "OFFER_STRUCTURE",
        "heldForOwner": False,
        "ready": True,
        "limitations": [],
        "evidence": [{"id": "e1"}],
    }
    if price is not None:
        payload["priceRef"] = {"ref": "f1", "value": price}
    payload.update(extra)
    return {"kind": "OFFER", "title": "Festival offer", "payload": payload}


UNITS = {"variable_cost": "INR", "capacity_per_period": "COUNT", "approved_discount": "INR", "customer_spend_cap": "INR"}


def facts(unit_of: dict[str, str] | None = None, **values: float) -> list[dict[str, Any]]:
    """Owner figures in the custody form: key `figure.<name>`, {value, unit}, said by the owner."""
    units = {**UNITS, **(unit_of or {})}
    return [
        {
            "key": f"figure.{key}",
            "kind": "SAID",
            "observedAt": "2026-12-27T10:00:00Z",
            "value": {"value": value, "unit": units[key]},
        }
        for key, value in values.items()
    ]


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
    assert (
        unknown is not None
        and unknown["payload"]["limitations"] == ["contribution_unchecked"]
        and unknown["payload"]["heldForOwner"] is False
    )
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
        async def apply(self, tenant_id: Any, relationship_id: Any, invocation_id: str, proposals: Any, **keys: Any) -> list[Any]:
            registered.extend(proposals)
            return [SimpleNamespace(artifact_id=f"a{i}") for i, _ in enumerate(proposals)]

    class Call:
        def run(self, capability: Any, payload: dict[str, Any], reference: str) -> dict[str, Any]:
            bad = {
                "kind": "CONTENT",
                "payload": {"type": "CALENDAR_POST_DRAFT", "text": "guaranteed painless, see before and after"},
            }
            return {"proposals": [bad, offer(100.0)]}

    capability = SimpleNamespace(actions=("PROPOSE",), capability_id="X")
    executor = ProposalExecutor(
        SimpleNamespace(capabilities={"X": capability}), Call(), Applier(), "00000000-0000-0000-0000-000000000001"
    )  # type: ignore[arg-type]
    checks = checks_for("dental_clinic")
    executor.use_checks(lambda proposal: checks.review(proposal, facts(variable_cost=150)))
    step = SimpleNamespace(action="PROPOSE", capability_id="X", purpose="p", target=None)
    run = SimpleNamespace(ref="w", relationship_id="00000000-0000-0000-0000-000000000002")

    result = asyncio.run(executor.execute(step, run, None, ()))

    assert (
        len(registered) == 1
        and registered[0]["payload"]["type"] == "OFFER_STRUCTURE"
        and registered[0]["payload"]["heldForOwner"] is True
    )
    assert any(note.startswith("refuse:") for note in result.notes) and any(
        "contribution_not_positive" in note for note in result.notes
    )


# ---- commercial logic: effective price, units, capacity, spend, consent; unknown stays unknown ------------------------------------------------
def review(
    proposal: dict[str, Any], owner_facts: list[dict[str, Any]], business_type: str = "restaurant"
) -> tuple[Any, list[str]]:
    return checks_for(business_type).review(proposal, owner_facts)


def test_a_percentage_discount_is_applied_as_a_percentage_and_an_amount_as_an_amount() -> None:
    percent = facts({"approved_discount": "PERCENT"}, variable_cost=90, approved_discount=40)
    amount = facts(variable_cost=90, approved_discount=40)
    kept, _ = review(offer(100.0, discountValue=40), percent)  # 60 left, above the cost of 90? no: 60 < 90, so held
    assert kept["payload"]["heldForOwner"] is True and "contribution_not_positive" in kept["payload"]["limitations"]
    kept_amount, _ = review(offer(200.0, discountValue=40), amount)  # 160 after an amount off, above the cost
    assert kept_amount["payload"]["heldForOwner"] is False
    kept_percent_ok, _ = review(
        offer(200.0, discountValue=10), facts({"approved_discount": "PERCENT"}, variable_cost=90, approved_discount=10)
    )
    assert kept_percent_ok["payload"]["heldForOwner"] is False


def test_a_discount_whose_unit_the_owner_has_not_given_is_held_not_assumed() -> None:
    bare = [
        *facts(variable_cost=90),
        {"key": "figure.approved_discount", "kind": "SAID", "observedAt": "2026-12-27T10:00:00Z", "value": {"value": 10}},
    ]
    kept, notes = review(offer(100.0, discountValue=10), bare)
    assert kept["payload"]["heldForOwner"] is True and "discount_unit_unknown" in kept["payload"]["limitations"] and notes


def test_a_figure_that_is_inferred_contradictory_or_in_the_wrong_unit_is_unknown() -> None:
    inferred = [{**facts(variable_cost=200)[0], "kind": "INFERRED"}]
    kept, _ = review(offer(100.0), inferred)
    assert "contribution_unchecked" in kept["payload"]["limitations"] and kept["payload"]["heldForOwner"] is False
    clash = [*facts(variable_cost=200), *facts(variable_cost=50)]
    kept2, _ = review(offer(100.0), clash)
    assert "contribution_unchecked" in kept2["payload"]["limitations"]
    wrong_unit = facts({"variable_cost": "PERCENT"}, variable_cost=200)
    kept3, _ = review(offer(100.0), wrong_unit)
    assert "contribution_unchecked" in kept3["payload"]["limitations"]
    later = [*facts(variable_cost=200), {**facts(variable_cost=50)[0], "observedAt": "2026-12-28T10:00:00Z"}]
    kept4, _ = review(offer(100.0), later)
    assert kept4["payload"]["heldForOwner"] is False


def test_an_offer_larger_than_the_stated_capacity_is_held_and_an_unknown_capacity_is_not_assumed() -> None:
    held, _ = review(offer(300.0, limit=50), facts(variable_cost=100, capacity_per_period=30))
    assert held["payload"]["heldForOwner"] is True and "offer_limit_exceeds_capacity" in held["payload"]["limitations"]
    fine, _ = review(offer(300.0, limit=20), facts(variable_cost=100, capacity_per_period=30))
    assert fine["payload"]["heldForOwner"] is False
    unknown, _ = review(offer(300.0, limit=500), facts(variable_cost=100))
    assert unknown["payload"]["heldForOwner"] is False


def test_spend_beyond_the_owners_cap_and_a_message_without_consent_are_refused_not_noted() -> None:
    brief = {
        "kind": "CAMPAIGN_BRIEF",
        "payload": {"type": "CAMPAIGN_BRIEF_PLAN", "budgetFromOwner": {"value": 9000, "evidenceId": "e"}, "limitations": []},
    }
    assert review(brief, facts(customer_spend_cap=5000))[0] is None
    assert review(brief, facts(customer_spend_cap=20000))[0] is not None
    assert review(brief, [])[0] is None  # no cap stated: spend waits (a hold the brief cannot carry is a refusal)
    reminder = {
        "kind": "MESSAGE_OUTBOUND",
        "payload": {"type": "CUSTOMER_MESSAGE_DRAFT", "consentPurpose": "reminder", "consentRef": None},
    }
    assert review(reminder, [])[0] is None
    reply = {
        "kind": "MESSAGE_REPLY",
        "payload": {"type": "CUSTOMER_MESSAGE_DRAFT", "consentPurpose": "reply_to_enquiry", "consentRef": None},
    }
    assert review(reply, [])[0] is not None
    lifecycle = {"kind": "MESSAGE_OUTBOUND", "payload": {"type": "LIFECYCLE_MESSAGE_DRAFT", "consent": {"ref": ""}}}
    assert review(lifecycle, [])[0] is None


# ---- one meaning for every restriction ------------------------------------------------------------------------------------------------------
def test_a_hold_that_the_proposal_cannot_carry_is_a_refusal_and_never_a_note() -> None:
    check = {
        "id": "H",
        "kind": "arithmetic",
        "payloadType": "T",
        "expression": [["+", {"const": 1}]],
        "fails": {"op": ">", "value": 0},
        "outcome": "HOLD",
        "code": "held_thing",
    }
    engine = WorkProductChecks([check])
    assert engine.review({"kind": "X", "payload": {"type": "T", "limitations": []}}, [])[0] is None
    kept, _ = engine.review({"kind": "X", "payload": {"type": "T", "heldForOwner": False, "limitations": []}}, [])
    assert kept["payload"]["heldForOwner"] is True


def test_a_restriction_cannot_be_declared_advisory_and_one_that_cannot_run_refuses() -> None:
    advisory = {
        "id": "A",
        "kind": "arithmetic",
        "payloadType": "T",
        "expression": [["+", {"const": 1}]],
        "fails": {"op": ">", "value": 0},
        "outcome": "NOTE",
        "code": "advisory_only",
    }
    assert WorkProductChecks([advisory])._checks == [] and WorkProductChecks([advisory]).malformed
    broken = {
        "id": "B",
        "kind": "arithmetic",
        "payloadType": "T",
        "expression": "not a list",
        "fails": {"op": ">", "value": 0},
        "outcome": "REFUSE",
        "code": "never_runs",
    }
    assert WorkProductChecks([broken]).review({"kind": "X", "payload": {"type": "T"}}, [])[0] is None


# ---- figures enter through the existing owner-statement custody ----------------------------------------------------------------------------
def test_an_owner_figure_point_must_be_declared_unit_correct_and_written_in_the_owners_own_words() -> None:
    from intelligence.owner_points import validate_owner_points

    said = "Each haircut costs me about 120 rupees in products and time."
    declared = {"figure.variable_cost": ["INR"]}
    good = {"kind": "FIGURE", "quote": "costs me about 120 rupees", "figureKey": "variable_cost", "value": 120, "unit": "INR"}
    assert validate_owner_points([good], owner_said=said, known_keys=[], figures=declared)[0]["value"] == 120
    for bad in (
        {**good, "value": 150},  # a number the owner did not say
        {**good, "unit": "PERCENT"},  # a unit the key does not allow
        {**good, "figureKey": "secret_margin"},  # a key the professional does not declare
        {**good, "quote": "costs me about 150 rupees"},  # words the owner did not say
        {**good, "value": -5},
    ):
        assert validate_owner_points([bad], owner_said=said, known_keys=[], figures=declared) == []
    assert validate_owner_points([good], owner_said=said, known_keys=[]) == []


# ---- ambiguity and truncation ---------------------------------------------------------------------------------------------------------------------
def test_an_unclear_business_gets_no_kinds_knowledge_but_every_possible_kinds_restrictions_and_is_flagged_for_clarification() -> (
    None
):
    applied = INDEX.for_relationship(RelationshipContext("IN", "dental clinic and gym"), TODAY)
    assert set(applied.unclear_business_types) == {"dental_clinic", "fitness_chain"}
    assert not [p for p in applied.packs if p.startswith("APX-")]
    refused = applied.refusals()
    assert "before and after" in refused and "guaranteed weight loss" in refused
    item = applied._consulted(
        applied.assets["LEAD_MANAGEMENT"], {"skillId": "LEAD_MANAGEMENT", "execution": "RECOMMEND_ONLY"}, "t", DRAFT
    )
    assert any(note.startswith("BUSINESS_TYPE_UNCLEAR:") for note in item.disclosures)
    clear = INDEX.for_relationship(RelationshipContext("IN", "fitness studio"), TODAY)
    assert not clear.unclear_business_types and "before and after" not in clear.refusals()


def test_truncation_never_drops_the_mandatory_compliance_guidance_even_under_a_tiny_budget() -> None:
    for budget in (400, 700, 1200, 2000):
        tight = INDEX.for_relationship(RelationshipContext("IN", "dental_clinic"), TODAY)
        tight = type(tight)(**{**tight.__dict__, "maximum_pack_characters": budget})
        item = tight._consulted(
            tight.assets["LEAD_MANAGEMENT"], {"skillId": "LEAD_MANAGEMENT", "execution": "RECOMMEND_ONLY"}, "t", DRAFT
        )
        carried = [pack[0] for pack in item.packs]
        assert carried and carried[0] == "SH-COMPLIANCE-IN", budget
        section = item.text.split("[SH-COMPLIANCE-IN]\n", 1)[1].split("\n\n[", 1)[0]
        assert "source and freshness" in section.lower() and len(section) <= max(budget, 1000), budget


# ---- mandatory prerequisites versus optional information; malformed rules; contradictory facts -----------------------------------------------------
def test_a_discounted_offer_and_a_budget_wait_for_the_facts_they_cannot_be_judged_without_but_an_undiscounted_offer_only_discloses() -> (
    None
):
    held, _ = review(offer(100.0, discountValue=10), [])
    assert held["payload"]["heldForOwner"] is True and "discount_without_known_cost" in held["payload"]["limitations"]
    plain, _ = review(offer(100.0), [])
    assert plain["payload"]["heldForOwner"] is False and plain["payload"]["limitations"] == ["contribution_unchecked"]
    brief = {
        "kind": "CAMPAIGN_BRIEF",
        "payload": {
            "type": "CAMPAIGN_BRIEF_PLAN",
            "heldForOwner": False,
            "budgetFromOwner": {"value": 900, "evidenceId": "e"},
            "limitations": [],
        },
    }
    waiting, _ = review(brief, [])
    assert waiting["payload"]["heldForOwner"] is True and "budget_without_known_spend_cap" in waiting["payload"]["limitations"]
    # a cap that is contradictory (two statements at once) is as unknown as none
    clash = [*facts(customer_spend_cap=5000), *facts(customer_spend_cap=50000)]
    still, _ = review(brief, clash)
    assert still["payload"]["heldForOwner"] is True


def test_a_declared_need_must_say_whether_it_is_mandatory_and_a_malformed_rule_stops_all_registration_rather_than_vanishing() -> (
    None
):
    optional_hold = {
        "id": "O",
        "kind": "requiresFact",
        "necessity": "OPTIONAL",
        "fact": "figure.x",
        "outcome": "HOLD",
        "code": "bad_combo",
    }
    unsaid = {"id": "U", "kind": "requiresFact", "fact": "figure.x", "outcome": "NOTE", "code": "no_necessity"}
    mandatory_note = {
        "id": "M",
        "kind": "requiresFact",
        "necessity": "MANDATORY",
        "fact": "figure.x",
        "outcome": "NOTE",
        "code": "weak_mandatory",
    }
    for bad in (optional_hold, unsaid, mandatory_note):
        engine = WorkProductChecks([bad])
        assert engine.malformed and engine._checks == []
        assert engine.review({"kind": "X", "payload": {"type": "T"}}, [])[0] is None
    assert not WorkProductChecks([]).malformed
    assert CHECKS is not None and not CHECKS.malformed
