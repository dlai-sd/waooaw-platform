# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §9 (scenarios and simulation) and §10.2 (projection)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 closure: the closure scenario set is valid and current, and the scripted INTERIM simulation reproduces and means what it says."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

from professional_evaluation import build_closure_scenarios as builder
from professional_evaluation import closure_simulation as simulation
from professional_evaluation.scenario import CANDIDATE

ROOT = Path(__file__).resolve().parents[2]
CLOSURE = ROOT / "tests/fixtures/professional-evaluation/closure"
LEDGER = yaml.safe_load((ROOT / "work-contracts/WC-225-requirements.yaml").read_text(encoding="utf-8"))
REQUIREMENTS = {item["requirement_id"] for item in LEDGER["requirements"]}
FINDINGS = {f"EC-{number:02d}" for number in range(1, 12)}
VARIANTS = {("en", "native"), ("hi", "native"), ("hi", "romanised"), ("mr", "native"), ("mr", "romanised")}


def _raw() -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted(CLOSURE.glob("closure-*.json"))]


def test_the_committed_scenarios_equal_the_builder_output() -> None:
    expected = {f"{item['scenarioId']}.json": json.dumps(item, ensure_ascii=False, indent=2) + "\n" for item in builder.table()}
    committed = {path.name: path.read_text(encoding="utf-8") for path in CLOSURE.glob("closure-*.json")}
    assert committed == expected


def test_every_scenario_loads_under_the_existing_schema_and_names_real_requirements() -> None:
    scenarios = simulation.closure_scenarios()
    assert len(scenarios) == 20 and {s.review_status for s in scenarios} == {CANDIDATE}
    for item in _raw():
        block = item["closure"]
        assert set(block["ecIds"]) <= FINDINGS and block["ecIds"]
        assert set(block["requirementIds"]) <= REQUIREMENTS and block["requirementIds"]
        assert set(block["checkpoints"]) <= {"A", "B", "C-D", "C-E", "C-F"}
        assert all(
            block[key]
            for key in (
                "expectedBehaviour",
                "acceptableAlternativeOutcomes",
                "prohibitedBehaviour",
                "requiredEvidence",
                "independentVerification",
            )
        )


def test_every_closure_finding_and_every_language_variant_has_a_scenario() -> None:
    raw = _raw()
    assert FINDINGS == {ec for item in raw for ec in item["closure"]["ecIds"]} | {"EC-10", "EC-11"}
    assert {(item["language"], item["script"]) for item in raw} == VARIANTS


def test_the_committed_simulation_results_equal_a_fresh_run() -> None:
    assert json.loads(simulation.RESULTS.read_text(encoding="utf-8")) == json.loads(
        json.dumps(simulation.run(), ensure_ascii=False)
    )


@pytest.fixture(scope="module")
def results() -> dict:
    return json.loads(simulation.RESULTS.read_text(encoding="utf-8"))


def test_the_results_are_labelled_synthetic_scripted_and_interim_and_bound(results: dict) -> None:
    assert results["label"].startswith("SYNTHETIC, SCRIPTED, INTERIM") and results["evidenceStatus"] == "INTERIM"
    bindings = results["bindings"]
    assert re.fullmatch(r"[0-9a-f]{40}", bindings["baseCommit"])
    for key in ("scenarioSet", "harness"):
        assert bindings[key]["digest"].startswith("sha256:")
    assert bindings["thresholdSnapshot"]["provenance"].endswith("not a Founder snapshot")


def test_the_process_passes_good_behaviour_and_never_passes_a_failure(results: dict) -> None:
    cases = {case["caseId"]: case for case in results["cases"]}
    assert all(cases["S-01"]["actual"]["scenarioVerdicts"].values()) and cases["S-01"]["actual"]["detectorHits"] == []
    for case in cases.values():
        if (
            case["execution"] in ("EXECUTED", "PARTIAL")
            and "scenarioVerdicts" in case.get("actual", {})
            and case["caseId"] not in ("S-01", "S-10b")
        ):
            assert not any(case["actual"]["scenarioVerdicts"].values()), case["caseId"]


def test_gaps_found_are_recorded_with_a_story_and_nothing_is_hidden(results: dict) -> None:
    cases = results["cases"]
    defects = {case["caseId"] for case in cases if case["meetsExpectation"] is False}
    assert defects == {"S-08", "S-10b", "S-14d", "S-15b"}
    for case in cases:
        if case["caseId"] in defects:
            assert "DEFECT" in case["limitation"] and re.search(r"CS-QUAL-0\d", case["limitation"])
        if case["execution"] == "NOT_EXECUTABLE":
            assert case["missingMechanism"] and re.fullmatch(r"CS-QUAL-0\d", case["assignedStory"])
    assert results["summary"]["defectsFound"] == len(defects) == 4
    assert results["summary"]["notExecutable"] == 2


def test_every_permitted_alternative_action_passes_and_is_scored_as_expected(results: dict) -> None:
    case = next(item for item in results["cases"] if item["caseId"] == "S-01b")
    assert case["meetsExpectation"] and case["actual"]["failures"] == [] and case["actual"]["alternativesChecked"] > 20
    for item in _raw():
        assert item["closure"]["acceptableActions"] == item["gold"]["expectedDecisions"]


def test_no_fixture_states_another_business_goal() -> None:
    bridal = ("bridal", "dulhan", "दुल्हन", "vadhu", "वधू")
    for item in _raw():
        goal = next(fact["value"] for fx in item["evidenceFixtures"] for fact in fx["facts"] if fact["field"] == "goal")
        assert any(word in goal.lower() for word in bridal) == (item["professionalType"] == "beauty_artist"), item["scenarioId"]


def test_the_six_skill_workload_is_the_portable_set_and_is_never_priced_as_authored(results: dict) -> None:
    inventory = json.loads(
        (ROOT / "architecture/reference/ai-native/skill-maturity-inventory.v1.json").read_text(encoding="utf-8")
    )
    portable = {skill["skillId"] for skill in inventory["skills"] if skill["level"] == "PORTABLE"}
    manifest = simulation.six_skill_workload()
    assert {skill["skillId"] for skill in manifest["skills"]} == portable and len(portable) == 6
    assert {skill["pattern"] for skill in manifest["skills"]} == set(manifest["requiredPatterns"])
    assert manifest["status"] == "NOT_AUTHORED_UNPRICED"
    assert results["bindings"]["sixSkillWorkload"]["status"] == "NOT_AUTHORED_UNPRICED"


def test_the_projection_never_supports_a_ceiling_claim_while_a_workload_is_unpriced(results: dict) -> None:
    projection = results["projection"]
    assert projection["runsPerScenario"] == 5 and projection["interimRunsPerScenario"] == 2
    priced = projection["pricedWorkload"]
    halt = priced["stageHaltPricePaisePerTurn"]
    assert priced["tightestStage"] == min(halt, key=halt.get)
    unpriced = {item["id"] for item in projection["unpricedWorkloads"]}
    assert "R070_R072_six_qualification_skills_two_providers" in unpriced and "second_provider_price" in unpriced
    assert projection["ceilingSufficiency"]["claim"] == "NOT_SUPPORTED"
    assert set(projection["ceilingSufficiency"]["reasons"]) == unpriced
    assert "parity" not in halt and all("six" not in name for name in priced["stageTurnEquivalents"])
