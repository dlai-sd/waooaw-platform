# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md (WC236-R018: D1 to D7 register and the check that fails on any new disagreement)
# Constitutional basis: C-059 (Implementation Traceability)
"""The admission consistency register agrees with the sources, and the check fails when any source drifts."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import check_admission_register as check  # noqa: E402

REGISTER = json.loads(check.REGISTER.read_text(encoding="utf-8"))


def test_r018_the_register_agrees_with_every_source() -> None:
    assert check.compare(REGISTER, check.observe(ROOT, REGISTER)) == []


def test_r018_every_discrepancy_d1_to_d7_has_a_status_and_a_decision() -> None:
    assert sorted(REGISTER["discrepancies"]) == ["D1", "D2", "D3", "D4", "D5", "D6", "D7"]
    for entry in REGISTER["discrepancies"].values():
        assert entry["status"] in check.STATUSES
        assert entry["decision"].strip()


def test_r018_customer_visible_decisions_are_reserved_to_the_founder_not_taken() -> None:
    statuses = {name: entry["status"] for name, entry in REGISTER["discrepancies"].items()}

    assert {name for name, status in statuses.items() if status == "FOUNDER_RESERVED"} == {"D4", "D6"}


def test_r018_a_language_claimed_without_qualified_coverage_is_a_disagreement() -> None:
    strict = copy.deepcopy(REGISTER)
    strict["discrepancies"]["D5"]["policy"]["claimedPendingQualification"] = []

    problems = check.compare(strict, check.observe(ROOT, strict))

    assert any(problem.startswith("D5.claimedWithoutQualifiedCoverage") for problem in problems)


def test_r018_a_qualified_language_needs_a_competency_case_set() -> None:
    odd = copy.deepcopy(REGISTER)
    odd["discrepancies"]["D5"]["policy"]["qualifiedLanguages"] = ["fr"]

    assert any(problem.startswith("D5.qualifiedOutsideCompetencySet") for problem in check.compare(odd, check.observe(ROOT, odd)))


def test_r018_an_unreviewed_or_unpublished_layer_is_never_in_force() -> None:
    d4 = check.observe(ROOT, REGISTER)["D4"]

    assert d4["l3Pinned"] == ["digital_marketing_expertise@1"]
    assert d4["inForceUnpublishedVersions"] == [] and d4["l4DraftsReferencedByAdmission"] == []
    assert d4["expertiseConsultableStatuses"] == [] and d4["expertiseReviewStatuses"] == ["DRAFT_NOT_REVIEWED"]


def test_r018_an_unadmitted_skill_is_declared_but_never_offered() -> None:
    d1 = check.observe(ROOT, REGISTER)["D1"]

    assert d1["notAdmittedRuleInDiscovery"] is True
    assert d1["notOfferedCapabilities"] == ["ACCOUNT_HEALTH", "NEARBY_READ", "NEARBY_SET"]


def test_r018_the_model_policy_is_provider_neutral_and_its_class_matches_its_content() -> None:
    d6 = check.observe(ROOT, REGISTER)["D6"]

    assert d6["providerNameCompared"] is False and d6["classMatchesPolicyContent"] is True


def test_r018_a_new_skill_declared_but_not_admitted_is_a_disagreement() -> None:
    observed = check.observe(ROOT, REGISTER)
    drifted = copy.deepcopy(observed)
    drifted["D1"]["declaredNotAdmitted"].append("PAID_ADVERTISING")

    problems = check.compare(REGISTER, drifted)

    assert len(problems) == 1 and problems[0].startswith("D1.declaredNotAdmitted")


def test_r018_a_version_string_that_moves_alone_is_a_disagreement() -> None:
    drifted = copy.deepcopy(check.observe(ROOT, REGISTER))
    drifted["D3"]["protocolVersion"]["admission"] = "1.1.0"

    assert [problem.split(":")[0] for problem in check.compare(REGISTER, drifted)] == ["D3.protocolVersion"]


def test_r018_an_overlay_key_the_catalogue_does_not_know_is_a_disagreement() -> None:
    drifted = copy.deepcopy(check.observe(ROOT, REGISTER))
    drifted["D7"]["keysMissingFromCatalogue"] = ["trial_unknown_enabled"]

    assert [problem.split(":")[0] for problem in check.compare(REGISTER, drifted)] == ["D7.keysMissingFromCatalogue"]


def test_r018_a_register_entry_without_a_decision_or_with_an_unknown_status_fails() -> None:
    broken = copy.deepcopy(REGISTER)
    broken["discrepancies"]["D2"]["decision"] = " "
    broken["discrepancies"]["D3"]["status"] = "FIXED"

    problems = check.compare(broken, check.observe(ROOT, REGISTER))

    assert any(problem.startswith("D2: no recorded decision") for problem in problems)
    assert any(problem.startswith("D3: status") for problem in problems)


def test_r018_the_artifact_binding_is_wired_from_deployment_to_platform_and_adapter() -> None:
    d2 = check.observe(ROOT, REGISTER)["D2"]

    assert (
        d2["platformRequiresRunningImageDigestWhenSet"]
        and d2["adapterChecksRunningImageDigest"]
        and d2["deploymentBindsImageDigest"]
    )
    assert d2["referencedByImage"] and d2["referencedByProject"] and d2["referencedByWorkflow"] and d2["canonicalDigestMatches"]
