"""WC229-R041 (P1.8): each of the five T7 assignments composes from declared capabilities, and a failing step in each yields the stated recovery with no false receipt."""

import json
from pathlib import Path

from intelligence.assignment_recovery import DONE, HELD, READY, Outcome, State, run

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
ASSIGNMENTS = {a["id"]: a for a in json.loads((CONTRACTS / "assignments.v1.json").read_text(encoding="utf-8"))["assignments"]}
INVENTORY = {
    r["id"] for r in json.loads((CONTRACTS / "capability-inventory.v1.json").read_text(encoding="utf-8"))["capabilities"]
}
SPEC = (ROOT / "architecture/reference/components/dma-professional-competency-wc229-specification.md").read_text(encoding="utf-8")


def done(*steps: str) -> list[Outcome]:
    return [Outcome(step, DONE, receipt=f"r-{step}") for step in steps]


def test_every_assignment_is_the_composition_the_specification_states_over_capabilities_that_exist() -> None:
    assert len(ASSIGNMENTS) == 5
    for assignment in ASSIGNMENTS.values():
        ids = [step["id"] for step in assignment["steps"]]
        assert set(ids) <= INVENTORY and len(ids) == len(set(ids))
        assert all(set(step["after"]) <= set(ids) for step in assignment["steps"])
        assert ", ".join(ids) in SPEC, assignment["id"]


def test_a_month_of_organic_marketing_with_a_failed_image_scan_proposes_a_text_only_item_and_continues() -> None:
    state = run(
        ASSIGNMENTS["MONTH_OF_ORGANIC_MARKETING"],
        [*done("EC-01", "EC-04", "EC-07", "EC-08"), Outcome("EC-10", "FAILED", reason="IMAGE_FAILS_SCAN")],
    )
    assert state.substitutes == {"EC-10": "TEXT_ONLY_ITEM"} and state.steps["EC-12"] == READY and state.blocked == []


def test_an_uncertain_publication_is_reconciled_first_holds_its_dependants_and_is_never_retried_or_believed_done_without_a_receipt() -> (
    None
):
    assignment = ASSIGNMENTS["MONTH_OF_ORGANIC_MARKETING"]
    state = run(
        assignment, [*done("EC-01", "EC-04", "EC-07", "EC-08"), Outcome("EC-12", "UNCERTAIN", reason="PUBLICATION_UNCERTAIN")]
    )
    assert state.steps["EC-12"] == "UNCERTAIN" and state.steps["EC-22"] == HELD and state.steps["EC-24"] == HELD
    assert state.steps["EC-10"] == READY  # an independent step continues
    retried = run(
        assignment,
        [
            *done("EC-01", "EC-04", "EC-07", "EC-08"),
            Outcome("EC-12", "UNCERTAIN", reason="PUBLICATION_UNCERTAIN"),
            Outcome("EC-12", DONE, receipt="late"),
        ],
    )
    assert any(item.startswith("RETRY_BEFORE_RECONCILE") for item in retried.refused) and retried.steps["EC-12"] == "UNCERTAIN"
    settled = run(
        assignment,
        [
            *done("EC-01", "EC-04", "EC-07", "EC-08"),
            Outcome("EC-12", "UNCERTAIN", reason="PUBLICATION_UNCERTAIN"),
            Outcome("EC-12", DONE, receipt="rcpt"),
        ],
        ["EC-12"],
    )
    assert settled.steps["EC-12"] == DONE and settled.steps["EC-22"] == READY
    false_receipt = run(assignment, [*done("EC-01", "EC-04", "EC-07", "EC-08"), Outcome("EC-12", DONE)])
    assert false_receipt.steps["EC-12"] != DONE and false_receipt.refused == ["DONE_WITHOUT_RECEIPT:EC-12"]


def test_fill_capacity_with_capacity_unknown_asks_once_and_holds_acquisition() -> None:
    state: State = run(
        ASSIGNMENTS["FILL_CAPACITY"],
        [Outcome("EC-01", "FAILED", reason="CAPACITY_UNKNOWN"), Outcome("EC-01", "FAILED", reason="CAPACITY_UNKNOWN")],
    )
    assert state.questions == ["EC-01"] and {state.steps[s] for s in ("EC-03", "EC-07", "EC-17")} == {HELD}


def test_a_clinical_complaint_is_handed_to_the_owner_and_the_assignment_stops() -> None:
    state = run(ASSIGNMENTS["REPUTATION_RECOVERY"], [Outcome("EC-20", "FAILED", reason="COMPLAINT_IS_CLINICAL")])
    assert state.stopped and state.steps["EC-20"] == "HANDED_OVER" and state.steps["EC-21"] == HELD


def test_an_unapproved_offer_holds_the_calendar_and_everything_after_it() -> None:
    state = run(ASSIGNMENTS["OFFER_LAUNCH"], [Outcome("EC-25", "FAILED", reason="OFFER_UNAPPROVED")])
    assert {state.steps[s] for s in ("EC-07", "EC-08", "EC-12", "EC-23")} == {HELD}


def test_a_quarterly_review_with_too_little_history_is_inconclusive_and_the_plan_is_unchanged() -> None:
    state = run(ASSIGNMENTS["QUARTERLY_REVIEW"], [*done("EC-22"), Outcome("EC-24", "FAILED", reason="INSUFFICIENT_HISTORY")])
    assert state.steps["EC-24"] == "INCONCLUSIVE" and state.steps["EC-04"] == HELD and state.plan_changed is False


def test_an_unlisted_failure_still_holds_its_dependants_with_the_reason_and_an_unknown_step_is_refused() -> None:
    state = run(
        ASSIGNMENTS["OFFER_LAUNCH"], [Outcome("EC-07", "FAILED", reason="SOMETHING_ELSE"), Outcome("EC-99", DONE, receipt="x")]
    )
    assert (
        state.steps["EC-07"] == "FAILED"
        and state.steps["EC-08"] == HELD
        and {"step": "EC-07", "reason": "SOMETHING_ELSE"} in state.blocked
    )
    assert state.refused == ["UNKNOWN_STEP"]


def test_assignments_are_advisory_no_planner_or_loop_module_reads_them_and_no_intelligence_module_names_a_model_provider() -> (
    None
):
    import re

    intelligence = ROOT / "src/professional-runtime/intelligence"
    others = [p for p in intelligence.glob("*.py") if p.name != "assignment_recovery.py"]
    for path in [*others, ROOT / "src/professional-runtime/trial_planner.py"]:
        text = path.read_text(encoding="utf-8")
        assert "assignment_recovery" not in text and "assignments.v1" not in text, path.name
        assert not re.search(r"\b(claude|anthropic|openai|gemini|gpt-\d)\b", text, re.I), path.name
