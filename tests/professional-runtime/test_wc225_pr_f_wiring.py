# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-21, SD-22, SD-24
# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §5 SD-13
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 PR F wiring: the full admitted skill set, the per-turn spend path, the employed stop port, the localised verdict lines, the context
snapshot of the envelope and the reasoning spend of the terminal event."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_f_support import Executor, Verifier, body, build, declaration, propose_then_wait, run
from wc225_support import NOW, TOOLS, FakeDeclarations, synthetic_document

from intelligence.discovery import NOT_ADMITTED, discover, eligible_ids
from intelligence.employed_runtime import EmployedStopPort
from intelligence.employed_spend import EstimateUnavailableError, TurnAllowanceSpend
from intelligence.verification_gate import MEANINGS, VERDICT_SCHEMA, VERDICTS
from intelligence.verification_loop import VERDICT_LINE_KEYS, verdict_line
from intelligence.wiring import RuntimeKillSwitch, SnapshotContextPort, admitted_from_descriptor, admitted_from_mandate
from planner_declaration import PlannerDeclaration
from tool_loop import KillSwitchUnknownError
from trial_planner_runtime import TenantScope

ROOT = Path(__file__).resolve().parents[2]
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text(encoding="utf-8"))


# GAP 5: the full skill set of the pinned admission.


class Gateway:
    def __init__(self, skills: dict[str, str] | Exception) -> None:
        self.skills = skills

    def resolve_and_verify(self, environment: str, activation: Any) -> Any:
        if isinstance(self.skills, Exception):
            raise self.skills
        return SimpleNamespace(client=SimpleNamespace(describe=lambda: SimpleNamespace(skill_versions=self.skills)))


def two_skill_declaration() -> PlannerDeclaration:
    document = synthetic_document("ALPHA")
    for entry in document["capabilities"]:
        if entry["capabilityId"] == "ALPHA_READ":
            entry["skillId"], entry["skillVersion"] = "ALPHA_OTHER", "2.0.0"
    return PlannerDeclaration.from_document(document, FakeDeclarations(TOOLS))


def pinned_mandate() -> SimpleNamespace:
    return SimpleNamespace(skill_id="ALPHA_SKILL", skill_version="1.0.0")


def test_the_whole_admission_is_admitted_not_only_the_mandates_single_pin() -> None:
    decl = two_skill_declaration()
    listed = {"ALPHA_SKILL": "1.0.0", "ALPHA_OTHER": "2.0.0"}
    admitted = admitted_from_descriptor(Gateway(listed), "demo", lambda mandate: "activation")(pinned_mandate())

    assert admitted == listed
    assert "ALPHA_READ" in eligible_ids(discover(decl, admitted=admitted))
    assert "ALPHA_READ" not in eligible_ids(discover(decl, admitted=admitted_from_mandate(pinned_mandate())))


@pytest.mark.parametrize(
    "gateway",
    [Gateway(RuntimeError("not accessible")), Gateway({"ALPHA_SKILL": "9.9.9"}), Gateway({"ALPHA_OTHER": "2.0.0"})],
    ids=["resolution-fails", "pinned-version-differs", "pinned-skill-missing"],
)
def test_a_resolution_that_cannot_confirm_the_pin_admits_nothing(gateway: Gateway) -> None:
    admitted = admitted_from_descriptor(gateway, "demo", lambda mandate: "activation")(pinned_mandate())
    assert admitted == {}
    assert {item.reasons for item in discover(two_skill_declaration(), admitted=admitted)} == {(NOT_ADMITTED,)}


def test_the_kill_switch_and_the_version_pin_still_apply_to_the_wider_set() -> None:
    decl = two_skill_declaration()
    admitted = {"ALPHA_SKILL": "1.0.0", "ALPHA_OTHER": "3.0.0"}
    found = discover(decl, admitted=admitted, skill_held=lambda skill: skill == "ALPHA_SKILL")
    assert eligible_ids(found) == []
    assert {item.capability_id: item.reasons for item in found}["ALPHA_READ"] == (NOT_ADMITTED,)


# GAP 7: the per-turn spend path.


class Allowance:
    def __init__(self, remaining: int) -> None:
        self.remaining_paise, self.held, self.settled = remaining, [], []

    def hold_tool(self, paise: int) -> bool:
        if paise > self.remaining_paise:
            return False
        self.remaining_paise -= paise
        self.held.append(paise)
        return True

    def settle_tool(self, held_paise: int, actual_paise: int) -> None:
        self.settled.append((held_paise, actual_paise))


def components(step: Any) -> list[tuple[str, int]]:
    return [("model.mid", 1)]


def test_a_costed_step_is_priced_from_the_rates_and_an_unrated_one_has_no_estimate() -> None:
    assert TurnAllowanceSpend(Allowance(100), {"model.mid": 40}, components).estimate(object()) == 40
    for rates in ({}, {"model.mid": 0}, {"model.mid": True}):
        with pytest.raises(EstimateUnavailableError):
            TurnAllowanceSpend(Allowance(100), rates, components).estimate(object())
    with pytest.raises(EstimateUnavailableError):
        TurnAllowanceSpend(Allowance(100), {"model.mid": 40}, lambda step: []).estimate(object())


def test_the_credit_guard_must_say_proceed_before_a_step_is_priced() -> None:
    seen: list[tuple[str, Any]] = []

    def guard(relationship: str, items: Any) -> dict[str, str]:
        seen.append((relationship, items))
        return {"decision": "NEEDS_OWNER_YES"}

    spend = TurnAllowanceSpend(Allowance(100), {"model.mid": 40}, components, guard)
    spend.bind("rel-1")
    with pytest.raises(EstimateUnavailableError):
        spend.estimate(object())
    assert seen == [("rel-1", [("model.mid", 1)])]


def test_a_hold_is_made_once_inside_the_allowance_and_settled_once() -> None:
    allowance = Allowance(100)
    spend = TurnAllowanceSpend(allowance, {"model.mid": 40}, components)
    first = spend.reserve("rel", "turn-1", 40)
    assert spend.reserve("rel", "turn-1", 40) is first and allowance.held == [40]
    spend.release(first, 25)
    spend.release(first, 25)
    assert allowance.settled == [(40, 25)] and spend.settled_count == 1
    assert spend.reserve("rel", "turn-2", 70).__class__.__name__ == "CapReached"


def costed_runtime(rates: dict[str, int], settled: int = 40) -> tuple[Any, Executor]:
    executor = Executor(settled=settled)
    return build(
        declaration(verifier=False, costed=True),
        propose_then_wait(),
        executor=executor,
        step_rates=rates,
        step_components=components,
    ), executor


def reasons_of(outcome: Any) -> list[str | None]:
    """Every reason the first step was refused or stopped for."""
    record = outcome.result.records[0]
    return [*record["gate"]["refusals"], (record["stop"] or {}).get("reason")]


def test_a_costed_tool_step_spends_inside_the_turn_allowance_and_is_reported() -> None:
    runtime, executor = costed_runtime({"model.mid": 40})

    outcome = run(runtime)

    assert executor.calls == 1
    assert 40 <= outcome.spent_paise <= 500
    assert outcome.reasoning_spend["estimatedPaise"] == outcome.spent_paise
    assert outcome.reasoning_spend["units"] == outcome.reasoning_spend["modelCalls"] + 1
    assert set(outcome.reasoning_spend) == {"units", "estimatedPaise", "modelCalls", "turnRef"}


def test_a_costed_step_with_no_rate_stops_with_no_estimate_and_runs_no_tool() -> None:
    runtime, executor = costed_runtime({})
    outcome = run(runtime)
    assert executor.calls == 0 and "ESTIMATE_UNAVAILABLE" in reasons_of(outcome)


def test_a_costed_step_dearer_than_the_allowance_stops_with_budget_spent() -> None:
    runtime, executor = costed_runtime({"model.mid": 5000})
    outcome = run(runtime)
    assert executor.calls == 0 and "BUDGET_SPENT" in reasons_of(outcome)


def test_with_no_spend_path_wired_a_costed_step_is_still_refused() -> None:
    runtime = build(declaration(verifier=False, costed=True), propose_then_wait(), executor=Executor())
    assert "ESTIMATE_UNAVAILABLE" in reasons_of(run(runtime))


# GAP 8: the employed stop port reads the runtime's own state.


class Barrier:
    def __init__(self, stopped: bool = False) -> None:
        self.stopped = stopped

    def is_relationship_stopped(self, tenant: str, relationship: str) -> bool:
        return self.stopped


class NoTrialClient:
    def state(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        raise AssertionError("the Trial SKILL_HELD route must not be read")


def bound_scope() -> TenantScope:
    scope = TenantScope()
    mandate = SimpleNamespace(
        tenant_id="t-1",
        relationship_id="r-1",
        agent_instance_id="a-1",
        skill_id="ALPHA_SKILL",
        skill_version="1.0.0",
        stopped=False,
        relationship_lifecycle="ACTIVE",
        engagement_mode="LIVE",
        constitutional_decision_ref="ce",
        constitutional_evidence_ref="ev",
    )
    scope.bind(mandate, "exec-1")
    return scope


def test_the_employed_stop_port_reads_the_runtimes_own_state_and_no_trial_route() -> None:
    scope, gateway = bound_scope(), Barrier()
    port = EmployedStopPort(NoTrialClient(), scope, lambda: True, gateway, kill_switch=RuntimeKillSwitch(scope.turn, gateway))
    assert port.skill_held("ALPHA_SKILL", "r-1") is False and port.emergency_stop("r-1") is False
    gateway.stopped = True
    assert port.skill_held("ALPHA_SKILL", "r-1") is True and port.emergency_stop("r-1") is True


def test_an_unreadable_runtime_state_fails_closed() -> None:
    scope = bound_scope()
    unbound = EmployedStopPort(None, scope, lambda: True, kill_switch=RuntimeKillSwitch(scope.turn, None))
    with pytest.raises(RuntimeError, match="KILL_SWITCH_UNKNOWN"):
        unbound.skill_held("ALPHA_SKILL", "never-bound")
    with pytest.raises(KillSwitchUnknownError):
        RuntimeKillSwitch(scope.turn, None).held("ALPHA_SKILL", "never-bound")
    with pytest.raises(RuntimeError, match="KILL_SWITCH_UNKNOWN"):
        EmployedStopPort(None, scope, lambda: True).skill_held("ALPHA_SKILL", "r-1")

    class Answers:
        def held(self, skill: str, relationship: str) -> Any:
            return "yes"

    with pytest.raises(RuntimeError, match="KILL_SWITCH_UNKNOWN"):
        EmployedStopPort(None, scope, lambda: True, kill_switch=Answers()).skill_held("ALPHA_SKILL", "r-1")


# GAP 9: the verdict lines in the owner's language.


def test_every_verdict_has_a_line_in_each_language_and_a_romanised_one_for_hindi_and_marathi() -> None:
    assert set(VERDICT_LINE_KEYS) == set(VERDICTS)
    for key in VERDICT_LINE_KEYS.values():
        assert set(DECLARATION["texts"][key]) == {"en-IN", "hi-IN", "mr-IN"}
        assert set(DECLARATION["guards"]["romanisedLines"][key]) == {"hi-IN", "mr-IN"}


def test_the_english_lines_are_the_plain_meanings_of_the_gate() -> None:
    decl = declaration()
    assert {verdict: verdict_line(decl, verdict) for verdict in VERDICTS} == MEANINGS


def test_the_line_is_read_in_the_owners_language_and_script() -> None:
    decl = declaration()
    for verdict in VERDICTS:
        key = VERDICT_LINE_KEYS[verdict]
        assert verdict_line(decl, verdict, "hi-IN") == DECLARATION["texts"][key]["hi-IN"]
        assert verdict_line(decl, verdict, "mr-IN", "native") == DECLARATION["texts"][key]["mr-IN"]
        assert verdict_line(decl, verdict, "hi-IN", "romanised") == DECLARATION["guards"]["romanisedLines"][key]["hi-IN"]
        assert verdict_line(decl, verdict, "mr-IN", "romanised") == DECLARATION["guards"]["romanisedLines"][key]["mr-IN"]
        assert verdict_line(decl, verdict, "ta-IN") == MEANINGS[verdict]
    assert verdict_line(decl, "SOMETHING_ELSE", "hi-IN") == DECLARATION["texts"][VERDICT_LINE_KEYS["INDETERMINATE"]]["hi-IN"]


def test_a_turn_in_hindi_tells_the_owner_the_verdict_in_hindi() -> None:
    decl = declaration()
    verdict = {
        "schema": VERDICT_SCHEMA,
        "verdict": "NOT_VERIFIED",
        "observedAt": "2026-12-22T09:00:00Z",
        "evidenceRefs": [],
        "note": "",
    }
    owner_words = "मुझे इस हफ़्ते मदद चाहिए।"
    outcome = run(
        build(decl, propose_then_wait(), executor=Executor(), verify=Verifier(verdict)), body(owner_words, language="hi")
    )
    assert DECLARATION["texts"][VERDICT_LINE_KEYS["NOT_VERIFIED"]]["hi-IN"] in outcome.lines


# The context snapshot of the envelope.


def snapshot(**kinds: list[dict[str, Any]]) -> dict[str, Any]:
    base = {"facts": [], "profile": [], "goals": [], "approved_offers": [], "workstreams": []}
    return {"generatedAt": "2026-12-22T09:00:00Z", "truncated": False, "kinds": {**base, **kinds}}


def production_context(scope_runtime_environment: str = "demo") -> Any:
    """The context reader as production builds it: the snapshot of the envelope, and 'not available' when there is none."""
    from dataclasses import replace

    from intelligence.wiring import EMPLOYED_OPERATION, context_reader

    scope = TenantScope()
    return context_reader(
        SnapshotContextPort(None),
        lambda rid: replace(scope.tool_context(rid, scope_runtime_environment), operation=EMPLOYED_OPERATION, mode="LIVE"),
        enabled=True,
    )


def asked_text(snapshot_of_envelope: dict[str, Any] | None) -> str:
    from test_wc225_dispatch_loop import Generation

    generation = Generation(propose_then_wait())
    runtime = build(declaration(verifier=False), [], generation=generation, context_entries=production_context())
    run(runtime, body(context_snapshot=snapshot_of_envelope))
    return generation.bodies[0]


def test_the_snapshot_of_the_envelope_is_the_context_the_turn_reads() -> None:
    fact = {"key": "business.name", "provenance": "SAID", "value": "Synthetic Shop", "observedAt": "2026-12-22T08:00:00Z"}
    served = asked_text(snapshot(facts=[fact]))
    assert "UNAVAILABLE:FACTS" not in served and "UNAVAILABLE:GOALS" not in served and "UNAVAILABLE:WORKSTREAMS" not in served


def test_without_a_snapshot_the_turn_says_the_context_is_not_available() -> None:
    said = asked_text(None)
    assert "UNAVAILABLE:FACTS" in said and "UNAVAILABLE:WORKSTREAMS" in said


def test_a_missing_snapshot_is_not_available_and_nothing_is_invented() -> None:
    port = SnapshotContextPort(None)
    with pytest.raises(RuntimeError, match="CONTEXT_NOT_IN_ENVELOPE"):
        port.read(SimpleNamespace(), ["facts"])
    partial = SnapshotContextPort({"kinds": {"facts": []}})
    assert partial.read(SimpleNamespace(), ["facts"]) == {"facts": []}
    with pytest.raises(RuntimeError):
        partial.read(SimpleNamespace(), ["facts", "goals"])
    assert SnapshotContextPort({"kinds": {"goals": [{"id": "g1"}, "junk"]}}).read(SimpleNamespace(), ["goals"]) == {
        "goals": [{"id": "g1"}]
    }


def test_the_terminal_event_reports_the_reasoning_spend_and_only_counts_and_a_reference() -> None:
    outcome = run(build(declaration(verifier=False), propose_then_wait()))
    spend = outcome.reasoning_spend
    assert spend is not None and spend["modelCalls"] >= 1 and spend["units"] == spend["modelCalls"]
    assert spend["estimatedPaise"] == outcome.spent_paise > 0
    assert isinstance(spend["turnRef"], str) and spend["turnRef"]
    assert all(type(spend[key]) is int for key in ("units", "estimatedPaise", "modelCalls"))


# The held-skill list of the envelope (employed path only, no Trial route).


def held_runtime() -> Any:
    from wc225_f_support import Executor

    class Switch:
        def held(self, skill: str, relationship: str) -> bool:
            return False

    class NoTrial:
        def state(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
            raise AssertionError("no Trial route in the employed path")

    return build(
        declaration(verifier=False),
        propose_then_wait(),
        executor=Executor(),
        client=NoTrial(),
        kill_switch=Switch(),
        employed_hold=True,
    )


def stop_of(outcome: Any) -> str | None:
    return (outcome.result.records[0].get("stop") or {}).get("reason")


def test_a_listed_held_skill_holds_its_capabilities() -> None:
    outcome = run(held_runtime(), body(held_skills=[{"skillId": "ALPHA_SKILL"}], held_skills_at=NOW.isoformat()))
    assert stop_of(outcome) == "KILL_SWITCH"


@pytest.mark.parametrize("extra", [{}, {"held_skills_unavailable": True, "held_skills": []}], ids=["absent", "unavailable"])
def test_an_absent_or_unavailable_held_list_fails_closed(extra: dict[str, Any]) -> None:
    assert stop_of(run(held_runtime(), body(**extra))) == "STOP_UNKNOWN"


def test_an_empty_held_list_lets_the_turn_run_without_a_trial_route() -> None:
    outcome = run(
        held_runtime(), body(held_skills=[{"skillId": "OTHER", "skillVersion": "1.0.0"}], held_skills_at=NOW.isoformat())
    )
    assert stop_of(outcome) in (None, "GATE_MET") and outcome.turn_records[0]["action"] == "PROPOSE"


def test_the_envelope_model_keeps_the_canonical_form_without_the_held_fields() -> None:
    from test_conversation_execution import _body

    from routers.conversation_models import StartExecutionRequestV1

    plain = StartExecutionRequestV1.model_validate(_body()).model_dump(by_alias=True, mode="json")
    assert "heldSkills" not in plain and "heldSkillsUnavailable" not in plain
    held = StartExecutionRequestV1.model_validate({**_body(), "heldSkills": [{"skillId": "S"}], "heldSkillsUnavailable": False})
    assert held.model_dump(by_alias=True, mode="json")["heldSkills"] == [{"skillId": "S"}]
