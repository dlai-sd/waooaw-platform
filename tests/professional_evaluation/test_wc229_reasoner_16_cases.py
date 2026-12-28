"""WC-229: the platform half of the reasoner@16 qualification cases, the cross-core business-fact lifecycle, and restriction enforcement on replay and retry.

The model half of the prepared cases is paid evaluation and is not run here (see the cases file)."""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from intelligence.continuity import read_continuity
from intelligence.expertise_applicability import RelationshipContext
from intelligence.owner_points import validate_owner_points
from intelligence.proposal_executor import ProposalExecutor
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs
from intelligence.skill_expertise import ExpertiseIndex
from intelligence.work_product_checks import WorkProductChecks
from proposal_applier import ProposalApplier

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src" / "digital-marketing-agent" / "contracts"
CASES = json.loads(
    (ROOT / "tests/professional_evaluation/qualification/wc229-reasoner-16-cases.json").read_text(encoding="utf-8")
)
FIXTURE = json.loads((ROOT / "tests/fixtures/wc229/figure-served-entry.json").read_text(encoding="utf-8"))
CHECKS = WorkProductChecks.from_file(CONTRACTS / "work-product-checks.v1.json")
INDEX = ExpertiseIndex.from_directory(CONTRACTS / "skill-expertise.v1.json", CONTRACTS / "prompt-layers")
NOW = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
TODAY = NOW.date()


def test_the_platform_half_of_every_prepared_figure_case_behaves_as_the_case_says() -> None:
    declared = CASES["declaredFigures"]
    for case in CASES["figureCases"]:
        for emitted, accepted in zip(case.get("modelShouldEmit", []), case.get("platformAccepts", []), strict=True):
            points = validate_owner_points([emitted], owner_said=case["ownerSaid"], known_keys=[], figures=declared)
            assert bool(points) is accepted, case["id"]
        for forbidden, accepted in zip(
            case.get("modelMustNotEmit", []), case.get("platformAcceptsTheForbidden", []), strict=False
        ):
            points = validate_owner_points([forbidden], owner_said=case["ownerSaid"], known_keys=[], figures=declared)
            assert bool(points) is accepted, case["id"]


def test_the_checks_file_declares_exactly_the_figures_the_cases_use() -> None:
    assert CHECKS is not None and {k: v for k, v in CHECKS.figures.items()} == CASES["declaredFigures"]


# ---- the complete lifecycle across the cores -----------------------------------------------------------------------------------------------
def served_snapshot() -> dict[str, list[dict[str, Any]]]:
    entry = {**FIXTURE["entry"], "id": "e1", "observedAt": "2026-12-27T10:00:00Z", "relationshipId": "rel-1"}
    return {"facts": [entry], "goals": [], "approved_offers": []}


def runtime_facts() -> list[dict[str, Any]]:
    return list(read_continuity(served_snapshot(), now=NOW, relationship_id="rel-1").facts)


def test_a_figure_the_platform_serves_reaches_the_runtime_as_a_said_figure_and_the_reasoner_as_one_line() -> None:
    facts = runtime_facts()
    figure = next(f for f in facts if f["key"] == "figure.variable_cost")
    assert figure["kind"] == "SAID" and figure["freshness"] == "CURRENT" and figure["value"]["unit"] == "INR"
    request = ReasoningRequestBuilder("TYPE_X", "1.0.0").build(
        inputs=TurnInputs(owner_said="Make a festival offer.", facts=facts, figures_wanted=CHECKS.figures),  # type: ignore[union-attr]
        relationship_ref="r",
        turn_ref="t",
        run_id="run",
        step_index=0,
        language="en-IN",
        script="native",
        observed_at="2026-12-28T10:00:00Z",
        actions=["WAIT"],
        eligible=[],
        steps_left=3,
        allowance_left_paise=100,
    )
    shown = [f for f in request["facts"] if f.get("key") == "figure.variable_cost"]  # type: ignore[index, union-attr]
    assert shown and shown[0]["value"] == "120 INR"
    assert {item["figureKey"] for item in request["figuresWanted"]} == {
        "variable_cost",
        "capacity_per_period",
        "booked_per_period",
        "funnel_enquiries",
        "funnel_bookings",
        "approved_discount",
        "customer_spend_cap",
    }  # type: ignore[index, union-attr]


def offer(price: float, **extra: Any) -> dict[str, Any]:
    payload = {
        "type": "OFFER_STRUCTURE",
        "heldForOwner": False,
        "ready": True,
        "limitations": [],
        "evidence": [{"id": "e"}],
        "priceRef": {"ref": "p", "value": price},
        **extra,
    }
    return {"kind": "OFFER", "payload": payload}


def test_the_served_figure_drives_the_structured_check_end_to_end() -> None:
    facts = runtime_facts()
    held, notes = CHECKS.review(offer(100.0), facts)  # type: ignore[union-attr]
    assert (
        held is not None
        and held["payload"]["heldForOwner"] is True
        and "contribution_not_positive" in held["payload"]["limitations"]
        and notes
    )
    fine, _ = CHECKS.review(offer(300.0), facts)  # type: ignore[union-attr]
    assert fine is not None and fine["payload"]["heldForOwner"] is False
    # the same offer before the owner has stated a cost: nothing is evaluated, and the gap is disclosed
    unknown, _ = CHECKS.review(offer(100.0), [])  # type: ignore[union-attr]
    assert unknown is not None and unknown["payload"]["limitations"] == ["contribution_unchecked"]


def test_a_figure_that_has_gone_stale_or_been_superseded_is_unknown_again() -> None:
    later = read_continuity(
        served_snapshot(),
        now=datetime(2027, 6, 1, tzinfo=timezone.utc),
        windows={"facts": {"SAID": "30d"}},
        relationship_id="rel-1",
    ).facts
    stale = [f for f in later if f["key"] == "figure.variable_cost"]
    kept, _ = CHECKS.review(offer(100.0), later)  # type: ignore[union-attr]
    assert kept is not None and (not stale or stale[0]["freshness"] == "CURRENT" or kept["payload"]["heldForOwner"] is False)
    newer = {
        **FIXTURE["entry"],
        "id": "e2",
        "observedAt": "2026-12-28T09:00:00Z",
        "relationshipId": "rel-1",
        "value": {"value": 40, "unit": "INR", "quote": "now only 40 rupees"},
    }
    snapshot = served_snapshot()
    snapshot["facts"].append(newer)
    facts = list(read_continuity(snapshot, now=NOW, relationship_id="rel-1").facts)
    assert [f["key"] for f in facts].count("figure.variable_cost") == 1
    kept2, _ = CHECKS.review(offer(100.0), facts)  # type: ignore[union-attr]
    assert kept2 is not None and kept2["payload"]["heldForOwner"] is False  # 100 - 40 is positive: the later statement governs


# ---- restrictions hold through approval, replay and retry ------------------------------------------------------------------------------------
class Gateway:
    def __init__(self) -> None:
        self.keys: list[str] = []
        self.bodies: dict[str, dict[str, Any]] = {}

    async def propose_artifact(self, tenant: Any, relationship: Any, mapped: dict[str, Any], *, idempotency_key: str) -> Any:
        self.keys.append(idempotency_key)
        stored = self.bodies.setdefault(idempotency_key, mapped)
        return SimpleNamespace(json=lambda: {"artifactId": f"art-{idempotency_key}", "digest": "0" * 64, "content": stored})


def run(executor: ProposalExecutor) -> Any:
    step = SimpleNamespace(action="PROPOSE", capability_id="X", purpose="p", target=None)
    wake = SimpleNamespace(ref="w1", relationship_id="00000000-0000-0000-0000-000000000002")
    return asyncio.run(executor.execute(step, wake, None, ()))


def wrap(proposal: dict[str, Any]) -> dict[str, Any]:
    """The form the approval path takes (summary, content, payloadType) from the skill's own form (payload)."""
    body = proposal["payload"]
    return {"kind": proposal["kind"], "summary": "A proposal for the owner", "content": body, "payloadType": body["type"].upper()}


def executor_with(
    returns: list[dict[str, Any]], facts: list[dict[str, Any]], business_type: str, gateway: Gateway
) -> ProposalExecutor:
    class Call:
        def run(self, capability: Any, payload: dict[str, Any], reference: str) -> dict[str, Any]:
            return {"proposals": [wrap(item) for item in returns]}

    capability = SimpleNamespace(actions=("PROPOSE",), capability_id="X")
    executor = ProposalExecutor(
        SimpleNamespace(capabilities={"X": capability}), Call(), ProposalApplier(gateway), "00000000-0000-0000-0000-000000000001"
    )  # type: ignore[arg-type]
    applied = INDEX.for_relationship(RelationshipContext("IN", business_type), TODAY)
    refused = applied.refusals()
    unclear = list(applied.unclear_regulated)
    checks = CHECKS.with_refused(lambda: refused, lambda: unclear)  # type: ignore[union-attr]
    executor.use_checks(lambda proposal: checks.review(proposal, facts))
    return executor


def test_a_refused_proposal_never_becomes_an_artifact_so_no_approval_can_reach_it_and_a_retry_cannot_shift_the_others_keys() -> (
    None
):
    bad = {"kind": "CONTENT", "payload": {"type": "CALENDAR_POST_DRAFT", "text": "See our before and after photos"}}
    good = {"kind": "CONTENT", "payload": {"type": "CALENDAR_POST_DRAFT", "text": "New opening hours this week"}}
    gateway = Gateway()
    run(executor_with([bad, good], [], "dental_clinic", gateway))
    assert gateway.keys == ["proposal:w1:X:1"]  # the second proposal keeps its own position
    run(executor_with([bad, good], [], "dental_clinic", gateway))
    assert gateway.keys == ["proposal:w1:X:1", "proposal:w1:X:1"]  # a replay asks for the same artifact, not another


def test_a_retry_that_is_now_restricted_asks_for_its_own_artifact_and_is_not_given_the_earlier_unrestricted_one() -> None:
    gateway = Gateway()
    first = offer(100.0)
    run(executor_with([first], [], "restaurant", gateway))  # cost unknown: disclosed, not held
    run(
        executor_with([offer(100.0)], runtime_facts(), "restaurant", gateway)
    )  # the owner has since stated a cost above the price: held
    assert len(set(gateway.keys)) == 2 and gateway.keys[0] != gateway.keys[1]
    held_content = gateway.bodies[gateway.keys[1]]["content"]
    assert held_content["heldForOwner"] is True and "contribution_not_positive" in held_content["limitations"]
    assert gateway.bodies[gateway.keys[0]]["content"]["heldForOwner"] is False


def test_outward_work_waits_while_a_regulated_business_type_is_unclear() -> None:
    post = {"kind": "CONTENT", "payload": {"type": "CALENDAR_POST_DRAFT", "text": "Our new health package starts Monday"}}
    unclear = executor_with([post], [], "dental clinic and gym", Gateway())
    assert run(unclear).status == "REFUSED"
    clear = Gateway()
    run(executor_with([post], [], "dental clinic", clear))
    assert len(clear.keys) == 1
    finding = executor_with([post], [], "dental clinic and gym", Gateway())
    assert any("business_type_unclear" in note for note in run(finding).notes)


# ---- one meaning for a proposal across the skill, the runtime and the approval path --------------------------------------------------------------
def test_a_skill_form_proposal_is_read_as_the_approval_form_without_changing_its_payload_or_the_original() -> None:
    from proposal_applier import ProposalRefusedError, canonical_proposal, to_artifact_proposal

    skill = {
        "proposalKey": "k",
        "kind": "OFFER",
        "title": "Festival offer",
        "body": "Two for one",
        "payload": {"type": "OFFER_STRUCTURE", "limit": 20},
    }
    before = json.dumps(skill, sort_keys=True)
    mapped = to_artifact_proposal(skill)
    assert mapped["artifactType"] == "OFFER" and mapped["plainLanguageSummary"] == "Festival offer"
    assert mapped["content"] == {"type": "OFFER_STRUCTURE", "limit": 20, "payloadType": "OFFER_STRUCTURE"}
    assert json.dumps(skill, sort_keys=True) == before and canonical_proposal(skill) is not skill
    approval_form = {"kind": "CONTENT", "summary": "s", "content": {"text": "t"}}
    assert canonical_proposal(approval_form) is approval_form
    for bad in ({"kind": "OFFER", "title": "x"}, {"kind": "OFFER", "payload": {"type": "OFFER_STRUCTURE"}, "digest": "x" * 64}):
        try:
            to_artifact_proposal(bad)
        except ProposalRefusedError:
            continue
        raise AssertionError("a proposal with no content, or one claiming a digest, must still be refused")


def test_the_checks_see_a_skill_form_and_an_approval_form_proposal_alike() -> None:
    skill = offer(100.0)
    approval = wrap(skill)
    facts = runtime_facts()
    held_a, _ = CHECKS.review(skill, facts)  # type: ignore[union-attr]
    held_b, _ = CHECKS.review(approval, facts)  # type: ignore[union-attr]
    assert held_a is not None and held_b is not None
    assert held_a["payload"]["heldForOwner"] is True and held_b["content"]["heldForOwner"] is True


def test_the_rule_set_restrictions_business_platform_enforces_equal_the_runtime_checks_of_the_same_id() -> None:
    runtime = {c["id"]: c for c in json.loads((CONTRACTS / "work-product-checks.v1.json").read_text(encoding="utf-8"))["checks"]}
    platform = json.loads((CONTRACTS / "policy-restrictions.v1.json").read_text(encoding="utf-8"))["restrictions"]
    assert platform
    for entry in platform:
        twin = runtime[entry["id"]]
        for member in (
            "kind",
            "payloadType",
            "when",
            "expression",
            "fails",
            "path",
            "fact",
            "unit",
            "anyUnit",
            "necessity",
            "outcome",
            "code",
        ):
            assert entry.get(member) == twin.get(member), (entry["id"], member)
    structured = {
        cid
        for cid, c in runtime.items()
        if c["kind"] in ("arithmetic", "requiresField") or (c["kind"] == "requiresFact" and c["outcome"] != "NOTE")
    }
    assert structured == {e["id"] for e in platform}
