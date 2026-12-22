# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §7 (failure modes)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 section 7: the six failure rows of the loop that the common core owns; none ends in a silent failure or an invented fact."""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import NOW, FakeExecutor, FakeMint, Rig, v2

from intelligence.loop import reservation_of
from trial_planner import ProposedStep
from trial_ports import AskCandidate, PlannerContext
from trial_replay import ScriptedModel

ASKING = PlannerContext(asks=(AskCandidate("ask_who", True, False, 4.0, 2, label="Who they are"),))


class BrokenContexts:
    def snapshot(self, relationship_id: str, now: object) -> PlannerContext:
        raise RuntimeError("context unavailable")


# --- row 1: invalid model output -----------------------------------------------------------------------------------------------
def test_invalid_output_gets_one_repair_then_the_code_default_and_the_shape_refusal_is_recorded() -> None:
    bad = {"schemaVersion": 2, "action": "ASK", "askId": "ask_who", "surprise": True}
    rig = Rig(context=ASKING, answers=[bad, bad])
    result = rig.run()
    record = result.records[0]
    assert rig.port.calls == 2 and record["gate"]["repairs"] == 1 and record["gate"]["source"] == "SCORER"
    assert "PROPOSAL_SHAPE" in record["gate"]["refusals"] and record["action"] == "ASK" and result.ask_card is not None


def test_an_answer_that_is_not_json_at_all_falls_back_to_the_code_default_with_no_invented_fact() -> None:
    rig = Rig(context=ASKING, answers=["I think we should ask them!"])
    result = rig.run()
    assert result.records[0]["gate"]["source"] == "SCORER" and result.facts == () and rig.facts.values == {}


def test_a_missing_reason_is_a_shape_refusal_that_the_repair_can_fix() -> None:
    rig = Rig(context=ASKING, answers=[{"schemaVersion": 2, "action": "ASK", "askId": "ask_who"}, v2("ASK", askId="ask_who")])
    first = rig.run().records[0]
    assert (
        first["gate"]["refusals"] == ["REASON_REQUIRED"] and first["gate"]["repairs"] == 1 and first["gate"]["source"] == "MODEL"
    )


# --- row 2: provider failure or timeout ----------------------------------------------------------------------------------------
def test_a_provider_failure_is_a_wait_with_a_plain_line_and_the_estimate_is_charged() -> None:
    rig = Rig(context=ASKING, answers=[RuntimeError("provider down")], estimate=50)
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": "TIMEOUT"}
    assert [line["kind"] for line in result.owner_lines] == ["WAIT"] and result.facts == ()
    assert rig.port.calls == 1 and rig.port.spent_paise == 50


def test_a_timeout_from_any_model_port_is_a_wait_and_the_turn_is_not_retried() -> None:
    model = ScriptedModel(timeout=True)
    rig = Rig(context=ASKING, model=model)
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": "TIMEOUT"} and model.proposed == 1


def test_an_unresolved_answer_is_treated_as_a_provider_failure() -> None:
    rig = Rig(context=ASKING, answers=[{"state": "UNRESOLVED"}])
    rig.generation.generate = lambda grant, text, language: {"state": "UNRESOLVED", "reason": "POLICY_OR_DEPENDENCY_UNAVAILABLE"}  # type: ignore[method-assign]
    assert rig.run().records[0]["stop"] == {"reason": "TIMEOUT"}


def test_a_pass_that_is_not_issued_means_no_model_call_and_the_code_default_chooses() -> None:
    rig = Rig(context=ASKING, mint=FakeMint(refuse=True), answers=[v2("WAIT")])
    result = rig.run()
    assert rig.port.calls == 0 and rig.generation.texts == [] and result.records[0]["gate"]["source"] == "SCORER"


# --- row 3: allowance exhausted or estimate unavailable ------------------------------------------------------------------------
def test_an_estimate_above_the_allowance_stops_the_turn_with_budget_spent_and_no_model_call() -> None:
    rig = Rig(context=ASKING, reservation_paise=40, estimate=50, answers=[v2("WAIT")])
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": "BUDGET_SPENT"}
    assert [line["kind"] for line in result.owner_lines] == ["CAP"] and rig.mint.bodies == [] and rig.port.calls == 0


def test_the_repair_call_cannot_spend_what_the_first_call_left_so_there_is_no_further_model_call() -> None:
    bad = {"schemaVersion": 2, "action": "ASK", "bogus": 1}
    rig = Rig(context=ASKING, reservation_paise=60, estimate=50, cost_paise=50, answers=[bad, v2("WAIT")])
    result = rig.run()
    assert result.records[0]["stop"] == {"reason": "BUDGET_SPENT"} and rig.port.calls == 1 and rig.port.remaining_paise == 10


def test_no_estimate_means_no_model_call_and_a_plain_line() -> None:
    def broken(_text: str) -> int:
        raise RuntimeError("no price")

    for estimator in (broken, lambda _text: 0, lambda _text: -5):
        rig = Rig(context=ASKING, estimator=estimator, answers=[v2("WAIT")])
        result = rig.run()
        assert result.records[0]["stop"] == {"reason": "ESTIMATE_UNAVAILABLE"} and rig.port.calls == 0
        assert [line["kind"] for line in result.owner_lines] == ["WAIT"]


def test_an_expired_reservation_is_an_exhausted_allowance() -> None:
    rig = Rig(context=ASKING, expires_at=NOW - timedelta(seconds=1), answers=[v2("WAIT")])
    assert rig.run().records[0]["stop"] == {"reason": "BUDGET_SPENT"} and rig.mint.bodies == []


def test_a_reported_cost_never_exceeds_the_estimate_and_the_spend_never_exceeds_the_reservation() -> None:
    rig = Rig(answers=[v2("WAIT")], estimate=50, cost_paise=9999, reservation_paise=100)
    rig.run()
    assert rig.port.spent_paise == 50 <= 100


# --- row 4: context unavailable ------------------------------------------------------------------------------------------------
def test_an_unreadable_context_is_a_wait_tool_failed_and_the_model_is_not_asked() -> None:
    rig = Rig(contexts=BrokenContexts(), answers=[v2("WAIT")])
    result = rig.run()
    assert result.actions == ["WAIT"] and result.records[0]["stop"] == {"reason": "TOOL_FAILED"}
    assert rig.port.calls == 0 and [line["kind"] for line in result.owner_lines] == ["WAIT"]


# --- row 5: unknown action, undeclared tool, ineligible skill ------------------------------------------------------------------
def test_an_unknown_action_is_refused_and_no_tool_runs() -> None:
    executor = FakeExecutor()
    answer = {"schemaVersion": 2, "action": "PUBLISH", "reason": "go", "capabilityId": "ALPHA_DRAFT"}
    rig = Rig(answers=[answer, answer], executor=executor)
    result = rig.run()
    assert "PROPOSAL_SHAPE" in result.records[0]["gate"]["refusals"] and executor.calls == 0


def test_an_action_the_declaration_does_not_list_is_refused_at_the_gate() -> None:
    rig = Rig()
    gate = rig.planner.gate
    gate._declaration = replace(rig.declaration, actions=("WAIT", "PROPOSE"))
    verdict = gate.check(
        ProposedStep("ESCALATE", escalate_to="OWNER", reason="r", schema_version=2),
        step_index=0,
        cap=6,
        wake=rig.wake(),
        context=PlannerContext(),
    )
    assert verdict.refused and verdict.reasons[0] == "ACTION_NOT_DECLARED"


def test_an_undeclared_tool_is_refused_and_the_executor_never_runs() -> None:
    executor = FakeExecutor()
    answer = v2("PROPOSE", capabilityId="ALPHA_DRAFT")
    rig = Rig(answers=[answer, answer], executor=executor, declared_tools={"context.read"})
    result = rig.run()
    assert "TOOL_NOT_DECLARED" in result.records[0]["gate"]["refusals"] and executor.calls == 0
    assert result.records[0]["gate"]["source"] == "SCORER"


def test_a_capability_that_is_not_in_the_declaration_is_refused() -> None:
    executor = FakeExecutor()
    answer = v2("PROPOSE", capabilityId="NOT_DECLARED_ANYWHERE")
    rig = Rig(answers=[answer, answer], executor=executor)
    result = rig.run()
    assert "CAPABILITY_NOT_DECLARED" in result.records[0]["gate"]["refusals"] and executor.calls == 0


def test_an_ineligible_skill_is_refused_and_the_model_is_not_told_about_it() -> None:
    executor = FakeExecutor()
    answer = v2("PROPOSE", capabilityId="ALPHA_DRAFT")
    rig = Rig(
        answers=[answer, answer], executor=executor, skill_eligible=lambda capability: capability.capability_id != "ALPHA_DRAFT"
    )
    result = rig.run()
    assert "SKILL_INELIGIBLE" in result.records[0]["gate"]["refusals"] and executor.calls == 0
    assert "ALPHA_DRAFT" not in rig.generation.texts[0] and "ALPHA_LOOKUP" in rig.generation.texts[0]


# --- row 6: reservation reference missing --------------------------------------------------------------------------------------
def test_a_missing_or_malformed_reservation_reference_leaves_the_loop_off_for_the_turn() -> None:
    now = "2027-01-01T00:00:00Z"
    good = "d3b2e1c4-0000-4000-8000-000000000003"
    assert reservation_of({"reasoningReservation": {"id": good, "paise": 10, "expiresAt": now}}) is not None
    for bad in (
        {},
        {"reasoningReservation": {}},
        {"reasoningReservation": {"id": good, "paise": 0, "expiresAt": now}},
        {"reasoningReservation": {"id": good, "paise": True, "expiresAt": now}},
        {"reasoningReservation": {"id": good, "paise": "10", "expiresAt": now}},
        {"reasoningReservation": {"id": "not-a-uuid", "paise": 10, "expiresAt": now}},
        {"reasoningReservation": {"id": "00000000-0000-0000-0000-000000000000", "paise": 10, "expiresAt": now}},
        {"reasoningReservation": {"id": good, "paise": 10, "expiresAt": "tomorrow"}},
        {"reasoningReservation": "d3b2e1c4"},
    ):
        assert reservation_of(bad) is None, bad
