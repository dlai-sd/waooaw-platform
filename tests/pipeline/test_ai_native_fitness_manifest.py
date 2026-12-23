"""T8-04: the fitness manifest resolves every enforcedBy to an existing test, and a story cannot close with a PLANNED entry."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.1 and §7 T8-04 (WC220-R044)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import ai_native_manifest as manifest_mod  # noqa: E402

CONTRACT = ROOT / "work-contracts/WC-220-ai-native-trial.md"
WC225_CONTRACT = ROOT / "work-contracts/WC-225-common-professional-intelligence-engine.md"


@pytest.fixture(scope="module")
def manifest() -> dict[str, Any]:
    return manifest_mod.load_manifest()


def check(fitness_id: str, enforced_by: str, status: str = "ACTIVE", story: str = "0B") -> dict[str, Any]:
    return {
        "fitnessId": fitness_id,
        "rule": 10,
        "requirements": ["WC220-R044"],
        "statement": "A statement",
        "enforcedBy": enforced_by,
        "story": story,
        "status": status,
    }


def document(*checks: dict[str, Any]) -> dict[str, Any]:
    return {"schema": manifest_mod.SCHEMA, "manifestVersion": "1.0.0", "checks": list(checks)}


@pytest.fixture()
def tree(tmp_path: Path) -> Path:
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_present.py").write_text(
        "def test_here():\n    pass\n\n\nclass TestGroup:\n    def test_in_class(self):\n        pass\n", encoding="utf-8"
    )
    (tests / "PresentTests.cs").write_text("public void TheQuietHoursTest() {}\n", encoding="utf-8")
    return tmp_path


def test_manifest_resolves_the_shipped_manifest_is_valid_and_every_active_check_resolves(manifest: dict[str, Any]) -> None:
    known = manifest_mod.contract_requirement_ids(CONTRACT.read_text(encoding="utf-8"))
    known |= manifest_mod.contract_requirement_ids(WC225_CONTRACT.read_text(encoding="utf-8"))
    assert manifest_mod.validate_manifest(manifest, known) == []
    assert manifest_mod.unresolved_active(manifest, ROOT) == []


def test_manifest_resolves_a_planned_entry_is_flipped_once_its_test_exists(manifest: dict[str, Any]) -> None:
    assert manifest_mod.planned_that_now_resolve(manifest, ROOT) == []


def test_manifest_resolves_the_story_0b_checks_are_all_active_and_later_stories_stay_planned(manifest: dict[str, Any]) -> None:
    assert manifest_mod.planned_open_for_story(manifest, "0B") == []
    later = {item["story"] for item in manifest["checks"] if item["status"] == "PLANNED"}
    assert later and later <= {"2", "3", "4", "5", "6"}


def test_manifest_resolves_the_pack_8_checks_for_the_requirements_this_story_builds(manifest: dict[str, Any]) -> None:
    ids = {item["fitnessId"] for item in manifest["checks"]}
    assert {"FIT-VOCABULARY", "FIT-REUSE-CITATION", "FIT-RATCHET", "FIT-COVERAGE-PROXY", "FIT-MANIFEST-RESOLVES"} <= ids
    assert (
        manifest_mod.uncovered_requirements(manifest, {"WC220-R014", "WC220-R037", "WC220-R042", "WC220-R044", "WC220-R045"})
        == []
    )


def test_manifest_resolves_every_enforced_by_in_the_shipped_manifest_names_a_test_file_with_a_known_suffix(
    manifest: dict[str, Any],
) -> None:
    for item in manifest["checks"]:
        path = item["enforcedBy"].partition("::")[0]
        assert path.endswith((".py", ".cs", ".ts", ".tsx", ".js")), item["fitnessId"]


def test_manifest_resolves_a_function_in_a_file_and_a_whole_file(tree: Path) -> None:
    assert manifest_mod.resolve_enforced_by(tree, "tests/test_present.py") is None
    assert manifest_mod.resolve_enforced_by(tree, "tests/test_present.py::test_here") is None
    assert manifest_mod.resolve_enforced_by(tree, "tests/test_present.py::TestGroup::test_in_class") is None
    assert manifest_mod.resolve_enforced_by(tree, "tests/PresentTests.cs::TheQuietHoursTest") is None


@pytest.mark.parametrize(
    ("enforced_by", "reason"),
    [
        ("tests/test_missing.py", "FILE_MISSING"),
        ("tests/test_present.py::test_gone", "TEST_MISSING"),
        ("tests/PresentTests.cs::Nothing", "TEST_MISSING"),
        ("../outside.py", "PATH_OUTSIDE_REPOSITORY"),
        ("/etc/passwd", "PATH_OUTSIDE_REPOSITORY"),
    ],
)
def test_manifest_resolves_fixture_an_enforced_by_that_does_not_resolve_fails(tree: Path, enforced_by: str, reason: str) -> None:
    found = manifest_mod.unresolved_active(document(check("FIT-X", enforced_by)), tree)
    assert found == [f"FIT-X:{reason}:{enforced_by}"]


def test_manifest_resolves_fixture_a_planned_entry_with_a_missing_test_is_not_an_error_yet(tree: Path) -> None:
    planned = document(check("FIT-LATER", "tests/test_later.py", status="PLANNED", story="3"))
    assert manifest_mod.unresolved_active(planned, tree) == []
    assert manifest_mod.planned_that_now_resolve(planned, tree) == []


def test_manifest_planned_fails_a_story_closing_with_a_planned_entry(tree: Path) -> None:
    planned = document(
        check("FIT-LATER", "tests/test_later.py", status="PLANNED", story="3"), check("FIT-OK", "tests/test_present.py")
    )
    assert manifest_mod.planned_open_for_story(planned, "3") == ["FIT-LATER"]
    assert manifest_mod.planned_open_for_story(planned, "4") == []


def test_manifest_planned_fails_a_planned_entry_whose_test_now_exists_must_flip_to_active(tree: Path) -> None:
    planned = document(check("FIT-BUILT", "tests/test_present.py", status="PLANNED", story="3"))
    assert manifest_mod.planned_that_now_resolve(planned, tree) == ["FIT-BUILT"]


def test_manifest_validation_names_each_defect() -> None:
    bad = document(
        check("FIT-A", "tests/x.py"),
        check("FIT-A", "tests/x.py"),
        {**check("FIT-B", "tests/x.py"), "status": "DONE", "rule": 11, "requirements": ["R1"]},
        {**check("fit-c", "tests/x.py"), "statement": ""},
    )
    problems = manifest_mod.validate_manifest(bad, {"WC220-R044"})
    assert "FITNESS_ID_DUPLICATE:FIT-A" in problems
    assert "STATUS_INVALID:FIT-B:DONE" in problems
    assert "RULE_INVALID:FIT-B:11" in problems
    assert "REQUIREMENT_INVALID:FIT-B:R1" in problems
    assert "FIELD_MISSING:fit-c:statement" in problems
    assert manifest_mod.validate_manifest({"schema": "other", "checks": []}) == ["SCHEMA_WRONG:other", "CHECKS_EMPTY"]


def test_manifest_validation_refuses_a_requirement_that_the_contract_does_not_have() -> None:
    problems = manifest_mod.validate_manifest(document(check("FIT-A", "tests/x.py")), {"WC220-R001"})
    assert problems == ["REQUIREMENT_UNKNOWN:FIT-A:WC220-R044"]


def test_a_story_requirement_with_a_fitness_rule_and_no_entry_is_reported(manifest: dict[str, Any]) -> None:
    trimmed = copy.deepcopy(manifest)
    trimmed["checks"] = [item for item in trimmed["checks"] if "WC220-R014" not in item["requirements"]]
    assert manifest_mod.uncovered_requirements(trimmed, {"WC220-R014", "WC220-R044"}) == ["WC220-R014"]
