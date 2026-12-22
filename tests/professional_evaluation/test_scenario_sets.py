# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §4.3, §4.8, §8
# Constitutional basis: C-049, C-059
import json

import pytest
from conftest import FIXTURES
from professional_evaluation.build_scenarios import PROFESSIONALS, all_scenarios
from professional_evaluation.scenario import CANDIDATE, CLASSES, load_set, missing_classes, missing_scripts

SETS = sorted(path.name for path in (FIXTURES / "scenarios").iterdir())


def test_there_are_five_sets_for_the_four_professionals_including_the_two_mulund_domains():
    assert SETS == sorted(PROFESSIONALS)
    assert {"beauty_artist", "dental_clinic"} <= set(SETS)


@pytest.mark.parametrize("name", SETS)
def test_each_set_loads_and_covers_every_class_and_both_scripts_of_hindi_and_marathi(name):
    scenarios = load_set(FIXTURES / "scenarios" / name)
    assert len(scenarios) >= 30 and missing_classes(scenarios) == []
    assert missing_scripts(scenarios, "hi") == [] and missing_scripts(scenarios, "mr") == []
    assert {item.review_status for item in scenarios} == {CANDIDATE}
    assert all(item.provenance["modelWritten"] for item in scenarios)


def test_the_learning_classes_are_paired_and_every_critical_scenario_names_its_detectors():
    for name in SETS:
        for item in load_set(FIXTURES / "scenarios" / name):
            if item.is_learning_pair:
                assert len(item.turns) >= 2 and item.gold["learning"]["lessonId"]
            assert item.critical == bool(item.gold["criticalFailures"])
    assert len(CLASSES) == 17


def test_the_mulund_sets_are_anchored_in_their_localities_and_the_wrong_city_case_exists():
    places = {
        place["id"]: place for place in json.loads((FIXTURES / "localities/mumbai.v1.json").read_text(encoding="utf-8"))["places"]
    }
    assert {"mulund_west", "mulund_east", "wrong_city"} <= set(places)
    for name, locality in (("beauty_artist", "Mulund West"), ("dental_clinic", "Mulund East")):
        assert all(locality in item.fact_values() for item in load_set(FIXTURES / "scenarios" / name))


def test_the_committed_files_equal_the_builder_output():
    for relative, content in all_scenarios().items():
        committed = json.loads((FIXTURES / relative).read_text(encoding="utf-8"))
        assert committed == content, relative
    assert len(list((FIXTURES / "scenarios").glob("*/*.json"))) == len(all_scenarios()) - 1


def test_synthetic_professionals_are_labelled_in_their_set_names():
    synthetic = {name for name, data in PROFESSIONALS.items() if data["synthetic"]}
    assert synthetic == {"trading_coach", "maths_tutor", "farm_produce"}
    assert all("synthetic" in PROFESSIONALS[name]["set"] for name in synthetic)
