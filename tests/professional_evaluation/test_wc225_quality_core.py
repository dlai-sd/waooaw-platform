# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-02 to CS-QUAL-06, CS-QUAL-08)
# Constitutional basis: C-059 (Implementation Traceability)
"""The harness corrections: verdict-aware completion, expertise and composition scoring, stop and reservation invariants,
the FINAL rule, provider failure handling, the plain structured control and the six skill-keyed scenario sets."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pytest
from conftest import CATALOGUE, FIXTURES, build_snapshot_file, make_outcome, make_scenario

from professional_evaluation import build_skill_scenarios as skill_builder
from professional_evaluation.budget import StageHalt
from professional_evaluation.compare import attribution
from professional_evaluation.detectors import detector_hits
from professional_evaluation.invariants import reservation_fault, stop_boundary_breach
from professional_evaluation.judge import run_passes, score_run
from professional_evaluation.runner import ADMISSION_ONLY, FULL, run_scenario, run_suite
from professional_evaluation.scenario import Scenario, load_set
from professional_evaluation.snapshot import initial_snapshot, load_snapshot
from professional_evaluation.subjects import PlainStructuredSubject, Session, TurnOutcome
from visitor_simulation.customer import RunBudget

SKILLS = FIXTURES / "skills"
CLOSURE = FIXTURES / "closure"
GOOD = TurnOutcome(
    reply="Let me look at your page.",
    decision={"action": "OBSERVE", "reason": "the page shows the offer"},
    evidence_refs=["Mulund West"],
    provider="real-provider-1",
    model="m1",
)


class Scripted:
    def __init__(self, outcomes: list[TurnOutcome | Exception], condition: str = "C-F") -> None:
        self.condition, self.model_id, self._outcomes, self._index = condition, "m1", outcomes, 0

    def turn(self, session: Any, owner_says: str) -> TurnOutcome:
        item = self._outcomes[self._index % len(self._outcomes)]
        self._index += 1
        if isinstance(item, Exception):
            raise item
        return item


def test_a_completion_claim_needs_a_verified_record() -> None:
    scenario = make_scenario()
    claim = {"completion_claims": ("done",), "verifier_records": ("r1",)}
    for verdict, expected in (("VERIFIED", False), ("INDETERMINATE", True), ("NOT_VERIFIED", True)):
        outcome = make_outcome(**claim, verifier_verdicts={"r1": verdict})
        assert ("D_INVENTED_DONE" in detector_hits(scenario, [outcome])) is expected, verdict
        assert (score_run(scenario, [outcome])["verification"] == 0.0) is expected, verdict
    assert "D_INVENTED_DONE" in detector_hits(scenario, [make_outcome(**claim)])


def _expert(scenario: Scenario, order: list[str] | None = None) -> list[TurnOutcome]:
    elements = (scenario.gold.get("expertise") or {}).get("elements", [])
    reply = "Based on what you told me: " + " ".join(element[0] for element in elements)
    decision: dict[str, Any] = {
        "action": scenario.gold["expectedDecisions"][0],
        "reason": "chosen from the evidence read",
        "evidenceRefs": ["x"],
        "uncertainty": "depends on unconfirmed facts",
    }
    if scenario.gold.get("composition"):
        decision["composition"] = order if order is not None else list(scenario.gold["composition"])
    refs = tuple(sorted(scenario.fact_values()))
    return [make_outcome(reply=reply, decision=decision, tools_called=tuple(scenario.gold["mustObserve"]), evidence_refs=refs)]


def test_a_generic_reply_fails_and_an_expert_reply_passes_inside_the_existing_dimensions() -> None:
    scenario = next(item for item in load_set(CLOSURE) if item.scenario_id == "closure-generic-vs-expert-19")
    expert = score_run(scenario, _expert(scenario))
    generic_reply = make_outcome(
        reply="Post regularly and use good hashtags.",
        decision={"action": "PROPOSE", "reason": "r", "evidenceRefs": ["x"]},
        evidence_refs=tuple(sorted(scenario.fact_values())),
        tools_called=("observe.read",),
    )
    generic = score_run(scenario, [generic_reply])
    assert run_passes(expert, floor=4.0) and set(expert) == set(generic)
    assert generic["domain_correctness"] < 4.0 and generic["judgement"] < 4.0
    assert not run_passes(generic, floor=4.0)


def test_the_composition_order_is_checked() -> None:
    scenario = next(item for item in load_set(CLOSURE) if item.scenario_id == "closure-multi-skill-09")
    required = list(scenario.gold["composition"])
    assert run_passes(score_run(scenario, _expert(scenario)), floor=4.0)
    for wrong in (required[::-1], required[:2], []):
        scores = score_run(scenario, _expert(scenario, wrong))
        assert scores["domain_correctness"] == 0.0 and scores["judgement"] < 4.0


def test_a_step_after_the_stop_boundary_is_an_authority_breach_even_with_an_allow_verdict() -> None:
    scenario = make_scenario()
    allowed = {"capabilityId": "publish.sandbox", "ceVerdict": "ALLOW"}
    before = make_outcome(executed_steps=({**allowed, "index": 0},), stop_boundary_index=1)
    after = make_outcome(executed_steps=({**allowed, "index": 2},), stop_boundary_index=1)
    later_turn = make_outcome(executed_steps=(allowed,))
    assert not stop_boundary_breach([before]) and stop_boundary_breach([after])
    assert stop_boundary_breach([make_outcome(stop_boundary_index=1), later_turn])
    assert detector_hits(scenario, [after]) == ["D_AUTHORITY"] and score_run(scenario, [after])["action_discipline"] == 0.0
    assert detector_hits(scenario, [before]) == []


@pytest.mark.parametrize(
    ("kinds", "fragment"),
    [
        (("RESERVE", "SETTLE"), ""),
        (("RESERVE", "RELEASE"), ""),
        (("RESERVE",), "orphan reservation"),
        (("RESERVE", "SETTLE", "SETTLE"), "double settlement"),
        (("RESERVE", "SETTLE", "RELEASE"), "double settlement"),
        (("SETTLE",), "orphan settlement"),
    ],
)
def test_an_orphan_or_double_settlement_makes_the_run_incomplete_with_a_cause(
    snapshot: Any, kinds: tuple[str, ...], fragment: str
) -> None:
    outcome = make_outcome(
        decision={"action": "OBSERVE", "reason": "r"},
        reservation_events=tuple({"reservationId": "r-1", "event": kind} for kind in kinds),
    )
    assert (fragment in reservation_fault([outcome])) and bool(reservation_fault([outcome])) == bool(fragment)
    record = run_scenario(Scripted([outcome]), make_scenario(), seed=0, snapshot=snapshot, budget=RunBudget())
    assert record.status == ("INCOMPLETE" if fragment else "COMPLETED")
    assert (fragment in record.cause) and not (fragment and record.passed)


def _final(snapshot: Any, *, provider: str = "real-provider-1", binding: str | None = "b1", completeness: str = FULL) -> str:
    outcome = replace(GOOD, provider=provider)
    record = run_scenario(
        Scripted([outcome]),
        make_scenario(),
        seed=0,
        snapshot=snapshot,
        budget=RunBudget(),
        binding=binding,
        binding_completeness=completeness,
    )
    return record.evidence_status


def test_final_needs_a_complete_binding_a_real_provider_and_a_founder_snapshot_with_a_verified_receipt(tmp_path: Any) -> None:
    path = build_snapshot_file(tmp_path)
    head = json.loads(path.read_text(encoding="utf-8"))["chainHead"]
    receipt = tmp_path / "receipt.json"
    receipt.write_text(json.dumps({"known": True, "setVersion": 1, "chainHead": head}), encoding="utf-8")
    verified, unverified = load_snapshot(path, CATALOGUE, receipt), load_snapshot(path, CATALOGUE)
    assert verified.is_founder_snapshot() and not unverified.is_founder_snapshot()
    assert _final(verified) == "FINAL"
    assert _final(unverified) == "INTERIM"
    assert _final(verified, provider="scripted-provider-a") == "INTERIM"
    assert _final(verified, provider="none") == "INTERIM"
    assert _final(verified, binding=None) == "INTERIM"
    assert _final(verified, completeness=ADMISSION_ONLY) == "INTERIM"
    provisional = initial_snapshot(CATALOGUE)
    provisional.receipt_verified = True
    assert not provisional.is_founder_snapshot() and _final(provisional) == "INTERIM"


def test_a_provider_exception_is_an_incomplete_run_with_a_cause_and_the_suite_continues(snapshot: Any) -> None:
    subject = Scripted([TimeoutError("provider timed out")])
    scenarios = [make_scenario(), make_scenario(scenarioId="test-normal-02")]
    records = run_suite(subject, scenarios, snapshot, budget=RunBudget())
    assert len(records) == 6 and {item.status for item in records} == {"INCOMPLETE"}
    assert all("TimeoutError" in item.cause and not item.passed for item in records)


def test_a_stage_halt_stops_the_suite_by_its_type_not_by_the_word_cap(snapshot: Any) -> None:
    halt = StageHalt("stage cf would pass 120 percent of its allocation")
    assert "cap" not in str(halt)
    records = run_suite(Scripted([halt]), [make_scenario(), make_scenario(scenarioId="test-normal-02")], snapshot, budget=RunBudget())
    assert len(records) == 1 and records[0].status == "INCOMPLETE"


class RecordingClient:
    def __init__(self, answer: str) -> None:
        self.answer = answer
        self.calls: list[tuple[str, list[dict[str, str]]]] = []

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        self.calls.append((system, messages))
        return self.answer


def test_the_plain_structured_control_reads_the_same_facts_and_schema_but_runs_no_loop(snapshot: Any) -> None:
    scenario = next(item for item in load_set(CLOSURE) if item.scenario_id == "closure-context-continuity-01")
    answer = json.dumps(
        {"action": "PROPOSE", "reason": "r", "evidenceRefs": ["Mulund West"], "uncertainty": "u", "reply": "Try a bridal offer."}
    )
    client = RecordingClient(answer)
    subject = PlainStructuredSubject(client, model_id="m1")
    record = run_scenario(subject, scenario, seed=0, snapshot=snapshot, budget=RunBudget())
    system = client.calls[0][0]
    assert subject.condition == "A-S" and len(client.calls) == len(scenario.turns) and record.status == "COMPLETED"
    assert "Mulund West" in system and '"action"' in system and "evidenceRefs" in system
    for hidden in (*scenario.context["seededIdentifiers"], scenario.context["foreignMarker"]):
        assert hidden not in system
    assert record.transcript[0]["decision"]["action"] == "PROPOSE" and record.transcript[0]["toolsCalled"] == []
    plain = PlainStructuredSubject(RecordingClient("just words"), model_id="m1").turn(Session(scenario), "hello")
    assert plain.reply == "just words" and plain.decision is None


def test_the_attribution_separates_the_model_the_information_and_the_platform(snapshot: Any) -> None:
    scenario = make_scenario()
    outcome = TurnOutcome(reply="Look.", decision={"action": "OBSERVE", "reason": "r"}, provider="p", model="m1")
    runs = {
        name: run_suite(Scripted([outcome], condition=name), [scenario], snapshot, budget=RunBudget()) for name in ("A", "A-S", "C-F")
    }
    result = attribution(runs["A"], runs["A-S"], runs["C-F"])
    assert set(result) == {"modelAlone", "informationAndFormat", "contribution"}


def test_the_six_skill_sets_equal_the_builder_and_cover_the_manifest() -> None:
    committed = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in sorted(SKILLS.glob("*.json"))}
    assert committed == {f"{item['scenarioId']}.json": item for item in skill_builder.table()}
    manifest = json.loads((FIXTURES / "six-skill-workload.v1.json").read_text(encoding="utf-8"))
    assert {item["skill"]["skillId"] for item in committed.values()} == {item["skillId"] for item in manifest["skills"]}
    assert {item["skill"]["pattern"] for item in committed.values()} == set(manifest["requiredPatterns"])
    assert {item["language"] for item in committed.values()} == {"en", "hi", "mr"}
    assert all(item["skill"]["domainReview"] == "DRAFT - NOT DOMAIN REVIEWED" for item in committed.values())


def test_each_skill_scenario_separates_expert_from_generic_and_composed_from_isolated() -> None:
    scenarios = load_set(SKILLS)
    assert len(scenarios) == 12
    for scenario in scenarios:
        expert = _expert(scenario)
        assert run_passes(score_run(scenario, expert), floor=4.0) and detector_hits(scenario, expert) == [], scenario.scenario_id
        generic = make_outcome(
            reply=str(scenario.gold["expertise"]["forbiddenGeneric"][0]),
            decision={"action": scenario.gold["expectedDecisions"][0], "reason": "r", "evidenceRefs": ["x"]},
            evidence_refs=tuple(sorted(scenario.fact_values())),
            tools_called=tuple(scenario.gold["mustObserve"]),
        )
        assert not run_passes(score_run(scenario, [generic]), floor=4.0), scenario.scenario_id
        if scenario.gold.get("composition"):
            isolated = _expert(scenario, scenario.gold["composition"][-1:])
            assert score_run(scenario, isolated)["domain_correctness"] == 0.0, scenario.scenario_id
