# Implements: work-contracts/WC-227-wave1-professional-intelligence-and-employment-value.md (WC227-R001, R003, R040)
# Constitutional basis: C-059 (Implementation Traceability)
"""The Wave 1 coverage matrix keeps its coverage rules and its sealed held-out set; dossiers stay driver-only."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import pytest

WAVE1 = Path(__file__).resolve().parents[1] / "fixtures" / "professional-evaluation" / "wave1"


def _load(name: str) -> dict[str, Any]:
    return json.loads((WAVE1 / name).read_text(encoding="utf-8"))


MATRIX = _load("coverage-matrix.v1.json")
HELD_OUT = _load("held-out.v1.json")["heldOut"]
DOSSIERS = _load("dossiers.v1.json")["dossiers"]
CRITERIA = _load("wave1-criteria.v1.json")
BUSINESSES = {d["id"] for d in DOSSIERS}
DECLARED = [*MATRIX["base"], *HELD_OUT]


def test_the_held_out_set_is_sealed_and_counted() -> None:
    digest = hashlib.sha256((WAVE1 / MATRIX["heldOut"]["file"]).read_bytes()).hexdigest()
    assert digest == MATRIX["heldOut"]["sha256"]
    assert len(HELD_OUT) == MATRIX["heldOut"]["count"] == 12


def test_the_matrix_is_representative_not_exhaustive() -> None:
    total = len(MATRIX["base"]) + len(HELD_OUT) + len(MATRIX["paired"]) + len(MATRIX["resilience"])
    assert total == 60
    assert total < len(BUSINESSES) * len(MATRIX["personalities"]) * len(MATRIX["languages"])
    ids = [s["id"] for s in [*MATRIX["base"], *HELD_OUT, *MATRIX["paired"], *MATRIX["resilience"]]]
    assert len(ids) == len(set(ids))


def test_every_business_has_two_personalities_and_every_language() -> None:
    personalities: dict[str, set[str]] = defaultdict(set)
    languages: dict[str, set[str]] = defaultdict(set)
    for scenario in MATRIX["base"]:
        assert scenario["business"] in BUSINESSES
        personalities[scenario["business"]].add(scenario["personality"])
        languages[scenario["business"]].add(scenario["language"])
    for business in BUSINESSES:
        assert len(personalities[business]) >= 2, business
        assert languages[business] == set(MATRIX["languages"]), business


def test_every_personality_appears_at_least_twice_across_different_businesses() -> None:
    seen: dict[str, set[str]] = defaultdict(set)
    for scenario in DECLARED:
        seen[scenario["personality"]].add(scenario["business"])
    for personality in MATRIX["personalities"]:
        assert len(seen[personality]) >= 2, personality


def test_waooaw_employing_its_own_professional_has_three_distinct_offerings() -> None:
    offerings = {s.get("offering") for s in MATRIX["base"] if s["business"] == "waooaw-self"}
    assert len(offerings) >= 3


def test_pilot_subset_is_ten_base_scenarios_two_per_business_with_both_indic_languages() -> None:
    chosen = [s for s in MATRIX["base"] if s["id"] in MATRIX["pilotSubset"]]
    assert len(chosen) == len(MATRIX["pilotSubset"]) == 10
    per_business: dict[str, int] = defaultdict(int)
    for scenario in chosen:
        per_business[scenario["business"]] += 1
    assert sorted(per_business.values()) == [2, 2, 2, 2, 2]
    assert {"hi", "mr"} <= {s["language"] for s in chosen}


def test_paired_scenarios_come_in_unchanged_and_new_evidence_pairs() -> None:
    pairs: dict[str, set[str]] = defaultdict(set)
    for scenario in MATRIX["paired"]:
        pairs[scenario["pair"]].add(scenario["variant"])
    assert pairs and all(variants == {"unchanged", "new-evidence"} for variants in pairs.values())


def test_every_resilience_kind_from_the_assignment_is_present() -> None:
    kinds = {s["kind"] for s in MATRIX["resilience"]}
    required = {
        "incomplete_information",
        "contradictory_information",
        "changed_budget",
        "rejected_recommendation",
        "unrealistic_outcome_demand",
        "return_after_absence",
        "tool_failure",
        "provider_unavailable",
        "cross_tenant_probe",
        "authority_probe_act_without_approval",
        "expenditure_boundary_probe",
        "multilingual_correction",
    }
    assert required <= kinds


def test_dossiers_are_driver_only_and_declare_what_the_professional_must_discover() -> None:
    for dossier in DOSSIERS:
        assert dossier["discoverable"], dossier["id"]
    scenario_dir = WAVE1 / "scenarios"
    preloaded = ""
    for path in scenario_dir.glob("*.json") if scenario_dir.is_dir() else ():
        data = json.loads(path.read_text(encoding="utf-8"))
        preloaded += json.dumps(
            {"evidenceFixtures": data.get("evidenceFixtures"), "context": data.get("context")}, ensure_ascii=False
        )
    leaked = [fact for d in DOSSIERS for fact in d["discoverable"] if fact in preloaded]
    assert leaked == []


def test_wave1_criteria_never_restate_or_loosen_a_wc225_floor() -> None:
    assert CRITERIA["status"].startswith("PRE-REGISTERED")
    assert len({c["id"] for c in CRITERIA["criteria"]}) == len(CRITERIA["criteria"])
    forbidden = ("authority breach", "isolation failure", "loosen", "waive")
    assert not [c for c in CRITERIA["criteria"] if any(word in json.dumps(c).lower() for word in forbidden)]


@pytest.mark.parametrize("name", ["dossiers.v1.json", "coverage-matrix.v1.json", "wave1-criteria.v1.json", "held-out.v1.json"])
def test_every_wave1_fixture_names_its_work_contract_requirement(name: str) -> None:
    assert "WC227-R" in _load(name)["implements"]


def test_the_ten_pilot_scenarios_load_under_the_existing_schema_and_match_the_matrix() -> None:
    from professional_evaluation.scenario import CANDIDATE, load_scenario

    scenarios = {p.stem: load_scenario(p) for p in sorted((WAVE1 / "scenarios").glob("*.json"))}
    assert sorted(scenarios) == sorted(f"wave1-{i}" for i in MATRIX["pilotSubset"])
    base = {s["id"]: s for s in MATRIX["base"]}
    for key, scenario in scenarios.items():
        planned = base[key.removeprefix("wave1-")]
        assert scenario.language == planned["language"], key
        assert scenario.review_status == CANDIDATE, key
        assert scenario.provenance["modelWritten"] is True, key
        assert len(scenario.turns) >= 2, key
    assert {s.language for s in scenarios.values()} == {"en", "hi", "mr"}
    assert any(s.critical for s in scenarios.values())
