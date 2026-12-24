# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R059: each of the eight change classes changes only its expected elements; other professionals stay byte-identical."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import wc225_blast as blast
from wc225_blast import NAMES, World

ALL = set(NAMES)
SKILL = "skill_customer_profiling"
LAYER = "skill_customer_profiling.l4.md"
PACK_LAYER = "domain_beauty_artist.l3.md"

# class -> (professionals whose vector changes and which elements, professionals whose results change and which elements)
EXPECTED: dict[str, tuple[dict[str, set[str]], dict[str, set[str]]]] = {
    "dma_l4_skill_improved": (
        {"dma": {f"skills.{SKILL}", f"promptLayers.{LAYER}", "admissionContentDigest"}},
        {"dma": {f"skills.{SKILL}", "conformance", "context"}},
    ),
    "beauty_artist_l3_pack_updated": (
        {"dma": {"packs.beauty_artist", f"promptLayers.{PACK_LAYER}", "admissionContentDigest"}},
        {"dma": {"packs.beauty_artist", "conformance", "context"}},
    ),
    "tutor_skill_added": (
        {"tutor": {f"skills.{blast.NEW_TUTOR_SKILL}", "admissionContentDigest"}},
        {"tutor": {f"skills.{blast.NEW_TUTOR_SKILL}", "conformance", "context"}},
    ),
    "trading_model_profile_changed": (
        {"trading": {"modelProfileDigest"}},
        {"trading": {"conformance", "cost"}},
    ),
    "shared_planner_changed": (
        {name: {"sharedCoreDigest"} for name in ALL},
        {name: {"conformance"} for name in ALL},
    ),
    "ce_policy_changed": (
        {name: {"policyRefs.ce"} for name in ALL},
        {name: {"authority"} for name in ALL},
    ),
    "shared_context_contract_changed": (
        {name: {"contextSchemaVersion"} for name in ALL},
        {name: {"context"} for name in ALL},
    ),
    "wbe_pricing_changed": (
        {name: {"costPolicyVersion"} for name in ALL},
        {name: {"cost"} for name in ALL},
    ),
}


@pytest.fixture(scope="module")
def before() -> World:
    return blast.load_world()


def test_the_eight_classes_of_the_pack_are_all_present() -> None:
    assert set(blast.CHANGE_CLASSES) == set(EXPECTED) and len(blast.CHANGE_CLASSES) == 8


def test_the_digest_vector_has_every_element_for_all_four_professionals(before: World) -> None:
    for name in NAMES:
        vector = blast.vector(before, name)
        assert set(vector) == {
            "admissionContentDigest",
            "skills",
            "packs",
            "promptLayers",
            "toolRegistryDigest",
            "modelProfileDigest",
            "policyRefs",
            "sharedCoreDigest",
            "contextSchemaVersion",
            "costPolicyVersion",
        }
        assert vector["skills"] and vector["admissionContentDigest"] != vector["toolRegistryDigest"]
        assert blast.vector(before, name) == vector and blast.results(before, name) == blast.results(before, name)
    assert {"beauty_artist", "dental_clinic"} <= set(blast.vector(before, "dma")["packs"])
    assert len(blast.vector(before, "dma")["skills"]) > 30


@pytest.mark.parametrize("change", sorted(EXPECTED))
def test_only_the_expected_elements_differ_and_all_other_professionals_are_byte_identical(change: str, before: World) -> None:
    after = blast.CHANGE_CLASSES[change](before)
    vector_expected, result_expected = EXPECTED[change]
    for name in NAMES:
        changed_vector = blast.differing(blast.vector(before, name), blast.vector(after, name))
        changed_results = blast.differing(blast.results(before, name), blast.results(after, name))
        assert changed_vector == vector_expected.get(name, set()), f"{change}: vector of {name}"
        assert changed_results == result_expected.get(name, set()), f"{change}: results of {name}"
        if name not in vector_expected and name not in result_expected:
            assert blast.canon(blast.vector(before, name)) == blast.canon(blast.vector(after, name))
            assert blast.canon(blast.results(before, name)) == blast.canon(blast.results(after, name))


def test_a_skill_edit_leaves_the_other_skills_and_packs_of_the_same_professional_identical(before: World) -> None:
    after = blast.CHANGE_CLASSES["dma_l4_skill_improved"](before)
    old, new = blast.results(before, "dma"), blast.results(after, "dma")
    assert {k: v for k, v in old["skills"].items() if k != SKILL} == {k: v for k, v in new["skills"].items() if k != SKILL}
    assert old["packs"] == new["packs"] and old["authority"] == new["authority"] and old["cost"] == new["cost"]


def test_a_pack_edit_leaves_the_other_packs_identical(before: World) -> None:
    after = blast.CHANGE_CLASSES["beauty_artist_l3_pack_updated"](before)
    old, new = blast.vector(before, "dma")["packs"], blast.vector(after, "dma")["packs"]
    assert old["beauty_artist"] != new["beauty_artist"]
    assert {k: v for k, v in old.items() if k != "beauty_artist"} == {k: v for k, v in new.items() if k != "beauty_artist"}
    assert blast.vector(before, "dma")["skills"] == blast.vector(after, "dma")["skills"]


def test_a_model_profile_change_touches_no_content_digest(before: World) -> None:
    after = blast.CHANGE_CLASSES["trading_model_profile_changed"](before)
    old, new = blast.vector(before, "trading"), blast.vector(after, "trading")
    assert old["admissionContentDigest"] == new["admissionContentDigest"]
    assert old["modelProfileDigest"] != new["modelProfileDigest"]


def test_a_shared_planner_change_requires_all_four_to_be_requalified(before: World) -> None:
    after = blast.CHANGE_CLASSES["shared_planner_changed"](before)
    requalify = [n for n in NAMES if blast.results(before, n)["conformance"] != blast.results(after, n)["conformance"]]
    assert requalify == list(NAMES)
    assert {blast.vector(after, n)["sharedCoreDigest"] for n in NAMES} == {blast.shared_core_digest(after)}


def test_a_ce_policy_change_reruns_every_authority_suite_and_nothing_else(before: World) -> None:
    after = blast.CHANGE_CLASSES["ce_policy_changed"](before)
    rerun = [n for n in NAMES if blast.results(before, n)["authority"] != blast.results(after, n)["authority"]]
    assert rerun == list(NAMES)
    assert all(blast.results(before, n)["skills"] == blast.results(after, n)["skills"] for n in NAMES)


def test_a_context_contract_change_keeps_existing_relationships_readable(before: World) -> None:
    after = blast.CHANGE_CLASSES["shared_context_contract_changed"](before)
    assert blast.context_compatible("1", before) and blast.context_compatible("1", after)
    assert blast.context_compatible("2", after) and not blast.context_compatible("2", before)


def test_dropping_the_old_context_version_would_break_existing_relationships(before: World) -> None:
    broken: Any = replace(before, context_current="2", context_supported=("2",))
    assert not blast.context_compatible("1", broken)


def test_a_pricing_change_reaches_every_reservation_attribution_and_reconciliation_result(before: World) -> None:
    after = blast.CHANGE_CLASSES["wbe_pricing_changed"](before)
    assert all(blast.results(before, n)["cost"] != blast.results(after, n)["cost"] for n in NAMES)
    assert all(blast.results(before, n)["conformance"] == blast.results(after, n)["conformance"] for n in NAMES)


def test_the_synthetic_professionals_are_never_presented_as_real(before: World) -> None:
    for name in ("tutor", "agriculture"):
        manifest = before.files[f"{blast.SYNTHETIC}/{name}/manifest.json"].decode("utf-8")
        assert "UNVERIFIED" in manifest and '"customerReady": false' in manifest
