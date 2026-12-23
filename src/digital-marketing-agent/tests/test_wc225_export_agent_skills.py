# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-15: the export of the DMA skills as Agent Skills directories (R039).

Structural validity of an export is not skill competence; nothing here claims how well a skill behaves.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import agent_skills_validator as validator  # noqa: E402
import export_agent_skills as exporter  # noqa: E402

BLOCKS = json.loads((ROOT / exporter.BLOCKS).read_text(encoding="utf-8"))


def _filled(mutate: Any = None) -> dict[str, Any]:
    """The real manifest with a plain description for every skill, so a fault test does not depend on the authored text."""
    document = copy.deepcopy(BLOCKS)
    for block in document["skills"]:
        block.setdefault("description", f"Prepares {block['skillId'].lower()} work for the owner.")
        block.setdefault("whenToUse", "the owner needs this work prepared.")
    if mutate:
        mutate(document)
    return document


@pytest.fixture(scope="module")
def export() -> exporter.ExportResult:
    return exporter.build_export(ROOT)


@pytest.mark.parametrize(
    ("name", "codes"),
    [
        ("customer-profiling", []),
        ("a", []),
        ("x" * 65, ["NAME_TOO_LONG"]),
        ("-lead", ["NAME_EDGE_HYPHEN"]),
        ("lead-", ["NAME_EDGE_HYPHEN"]),
        ("lead--gen", ["NAME_DOUBLE_HYPHEN"]),
        ("Lead", ["NAME_CHARACTERS"]),
        ("lead_gen", ["NAME_CHARACTERS"]),
        ("", ["NAME_EMPTY"]),
    ],
)
def test_the_name_rules(name: str, codes: list[str]) -> None:
    assert validator.name_errors(name) == codes


def test_the_validator_enforces_the_frontmatter_limits() -> None:
    good = '---\nname: a-b\ndescription: "Does it."\nmetadata:\n  k: "v"\n---\nbody\n'
    assert validator.check_text(good, "a-b") == []
    assert validator.check_text(good, "other") == ["NAME_DIRECTORY_MISMATCH"]
    assert "DESCRIPTION_LENGTH" in validator.check_text(good.replace('"Does it."', '"' + "d" * 1025 + '"'), "a-b")
    assert "COMPATIBILITY_LENGTH" in validator.check_text(
        good.replace("metadata:", 'compatibility: "' + "c" * 501 + '"\nmetadata:'), "a-b"
    )
    assert "ALLOWED_TOOLS_PRESENT" in validator.check_text(good.replace("metadata:", 'allowed-tools: "x"\nmetadata:'), "a-b")
    assert "BODY_TOO_LONG" in validator.check_text(good + "line\n" * 500, "a-b")
    assert validator.check_text("no frontmatter", "a-b") == ["FRONTMATTER_MISSING"]


def test_every_skill_is_exported_and_validates(export: exporter.ExportResult, tmp_path: Path) -> None:
    assert export.index["skillCount"] == len(BLOCKS["skills"]) == 41
    exporter.write_tree(export, tmp_path)
    report = validator.validate_tree(tmp_path)
    assert report.checked == 41 and report.errors == {}
    assert report.validator in (validator.IN_REPO, f"{validator.IN_REPO}+{validator.SKILLS_REF}")


def test_the_frontmatter_follows_the_mapping(export: exporter.ExportResult) -> None:
    for entry in export.index["skills"]:
        text = export.files[f"{entry['name']}/SKILL.md"].decode("utf-8")
        data, _body = validator.split_frontmatter(text)
        block = next(item for item in BLOCKS["skills"] if item["skillId"] == entry["skillId"])
        assert list(data) == ["name", "description", "compatibility", "metadata"]
        assert data["name"] == entry["skillId"].lower().replace("_", "-")
        assert data["description"] == f"{block['description'].strip()} Use when {block['whenToUse'].strip()}"
        metadata = data["metadata"]
        assert list(metadata) == [  # type: ignore[call-overload]
            "wao-skill-id",
            "wao-skill-version",
            "wao-manifest-digest",
            "wao-generated",
            "wao-instruction-layer",
        ]
        assert metadata["wao-skill-id"] == entry["skillId"] and metadata["wao-generated"] == "true"  # type: ignore[index]
        assert metadata["wao-instruction-layer"] == entry["instructionLayer"]  # type: ignore[index]
        assert "references/prerequisites.json" in {p.split("/", 1)[1] for p in export.files if p.startswith(entry["name"] + "/")}


def test_allowed_tools_is_never_emitted(export: exporter.ExportResult) -> None:
    assert all(b"allowed-tools" not in data for path, data in export.files.items() if path.endswith("SKILL.md"))


def test_a_skill_with_an_instruction_layer_uses_its_text_and_one_without_is_generated_and_counted(
    export: exporter.ExportResult,
) -> None:
    layers = exporter.layer_map(ROOT)
    present = absent = 0
    for entry in export.index["skills"]:
        body = export.files[f"{entry['name']}/SKILL.md"].decode("utf-8").split("\n---\n", 1)[1]
        source = sorted(
            (ROOT / exporter.LAYERS / f"{layer}.l4.md" for layer in layers.get(entry["skillId"], ())), key=lambda p: p.name
        )
        if entry["instructionLayer"] == "PRESENT":
            present += 1
            assert any(path.is_file() for path in source)
            first = next(path for path in source if path.is_file())
            assert first.read_text(encoding="utf-8").strip().split("\n")[0] in body or "instruction-layer.md" in body
            assert exporter.GENERATED_HEADING not in body
        else:
            absent += 1
            assert not any(path.is_file() for path in source)
            assert exporter.GENERATED_HEADING in body
    assert present + absent == 41
    assert export.index["instructionLayerAbsentCount"] == absent == len(export.absent)


def test_the_references_hold_the_packs_the_declarations_the_payloads_and_the_prerequisites(export: exporter.ExportResult) -> None:
    paths = set(export.files)
    packs = sorted(p.name for p in (ROOT / exporter.PACKS).glob("*"))
    for entry in export.index["skills"]:
        name = entry["name"]
        assert {f"{name}/references/domain-packs/{pack}" for pack in packs} <= paths
        block = next(item for item in BLOCKS["skills"] if item["skillId"] == entry["skillId"])
        for proposal in block["proposalTypes"]:
            assert f"{name}/references/proposal-payloads/{proposal['payloadType']}.schema.json" in paths
        declarations = json.loads(export.files[f"{name}/references/tool-declarations.json"])
        assert declarations and {item["skillId"] for item in declarations} == {entry["skillId"]}
        assert json.loads(export.files[f"{name}/references/prerequisites.json"]) == block["prerequisites"]


def test_the_export_is_byte_identical_across_two_runs(export: exporter.ExportResult) -> None:
    again = exporter.build_export(ROOT)
    assert again.files == export.files and exporter.index_bytes(again) == exporter.index_bytes(export)


def test_a_skill_missing_its_description_or_when_to_use_fails_with_its_id() -> None:
    for key in ("description", "whenToUse"):
        document = _filled(lambda doc, key=key: doc["skills"][3].pop(key))
        skill_id = document["skills"][3]["skillId"]
        with pytest.raises(exporter.ExportError) as caught:
            exporter.build_export(ROOT, document)
        assert any(error.startswith(f"{skill_id}: MISSING_DESCRIPTION") and key in error for error in caught.value.errors)


def test_every_skill_of_the_manifest_has_both_texts() -> None:
    missing = [b["skillId"] for b in BLOCKS["skills"] if not b.get("description") or not b.get("whenToUse")]
    assert missing == []


def test_a_name_collision_and_an_invalid_name_fail_with_the_skill_id() -> None:
    def collide(document: dict[str, Any]) -> None:
        clone = copy.deepcopy(document["skills"][0])
        clone["skillId"] = clone["skillId"].replace("_", "-")
        document["skills"].append(clone)

    with pytest.raises(exporter.ExportError) as caught:
        exporter.build_export(ROOT, _filled(collide))
    assert any("NAME_COLLISION" in error for error in caught.value.errors)

    def invalid(document: dict[str, Any]) -> None:
        document["skills"][1]["skillId"] = "BAD__ID"

    with pytest.raises(exporter.ExportError) as caught:
        exporter.build_export(ROOT, _filled(invalid))
    assert any(error.startswith("BAD__ID: NAME_DOUBLE_HYPHEN") for error in caught.value.errors)


def test_the_index_lists_each_skill_with_its_digests(export: exporter.ExportResult) -> None:
    index = export.index
    assert index["schema"] == "waooaw.agent-skills-export-index/v1" and index["manifestDigest"].startswith("sha256:")
    names = [entry["name"] for entry in index["skills"]]
    assert names == sorted(names)
    for entry in index["skills"]:
        assert set(entry) == {"name", "skillId", "skillVersion", "manifestDigest", "skillMdSha256", "instructionLayer"}
        assert len(entry["skillMdSha256"]) == 64 and entry["instructionLayer"] in ("PRESENT", "ABSENT")


def test_export_skill_writes_one_directory_and_a_multi_layer_skill_has_sorted_headings(tmp_path: Path) -> None:
    path = exporter.export_skill("SOCIAL_CONTENT_CREATION_AND_PUBLISHING", tmp_path)
    assert path == tmp_path / "social-content-creation-and-publishing" and [p.name for p in tmp_path.iterdir()] == [path.name]
    assert validator.validate_skill_directory(path) == []
    body = (path / "SKILL.md").read_text(encoding="utf-8")
    first, second = "## Instruction layer: skill_facebook_page", "## Instruction layer: skill_instagram_publishing"
    assert body.index(first) < body.index(second)
