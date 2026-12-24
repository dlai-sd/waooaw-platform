"""WC-225 manifest 1.4.0: additive experience members, the UNVERIFIED rule and the synthetic conformance professionals."""

# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §4 SD-12
# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §4 SD-14
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/agent-adapters"))

from runtime_contract.employment import EmploymentInterfaceManifest, ExperienceManifest  # noqa: E402

API = ROOT / "architecture/reference/api-specs"
DMA_CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
PROFESSIONALS = ROOT / "tests/fixtures/professional-intelligence/professionals"
SCENARIOS = ROOT / "tests/fixtures/professional-evaluation/scenarios"
SCHEMA = json.loads((API / "schemas/agent-experience-contract.v1.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)
MANIFEST = json.loads((DMA_CONTRACTS / "employment-interface-manifest.v1.json").read_text(encoding="utf-8"))
FACT_KEY = re.compile(r"^[a-z][a-z0-9_.]{1,63}$")


def _file_digest(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def scenario_set_digest(directory: Path) -> str:
    """The digest of a scenario set: sha256 over the `sha256sum` listing of its files, sorted by name."""
    listing = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in sorted(directory.glob("*.json"))
    )
    return "sha256:" + hashlib.sha256(listing.encode("utf-8")).hexdigest()


def _constraint(**overrides: Any) -> dict[str, Any]:
    return {
        "constraintId": "SYNTHETIC_RULE",
        "text": "UNVERIFIED: a guard only, not domain reviewed.",
        "status": "UNVERIFIED",
        **overrides,
    }


def _manifest_1_4_0() -> dict[str, Any]:
    manifest = copy.deepcopy(MANIFEST)
    manifest["manifestVersion"] = "1.4.0"
    experience = manifest["experience"]
    experience["domainBlocks"] = experience["domainBlocks"][:2]
    pack = DMA_CONTRACTS / "domain-packs/beauty_artist.benchmarks.v1.json"
    block = PROFESSIONALS / "tutor/blocks/tutor_learner.schema.json"
    experience["domainBlocks"][0].update(
        kind="KNOWLEDGE", digest=_file_digest(pack), ref="src/digital-marketing-agent/contracts/domain-packs/" + pack.name
    )
    experience["domainBlocks"].append(
        {
            "blockId": "tutor_learner",
            "version": 1,
            "fallbackBlocks": ["TEXT"],
            "kind": "CONTEXT_EXTENSION",
            "digest": _file_digest(block),
            "ref": "tests/fixtures/professional-intelligence/professionals/tutor/blocks/" + block.name,
        }
    )
    experience["regulatedConstraints"] = [
        _constraint(),
        _constraint(constraintId="CHECKED_RULE", status="VERIFIED", source="synthetic source note", retrievedOn="2026-12-22"),
    ]
    experience["languages"] = [{"code": "hi", "scripts": ["native", "romanised"]}, {"code": "en", "scripts": ["native"]}]
    experience["conformanceScenarioSets"] = [
        {"setId": "professional-evaluation/scenarios/beauty_artist", "digest": scenario_set_digest(SCENARIOS / "beauty_artist")}
    ]
    return manifest


def test_the_live_manifest_validates_and_declares_the_additive_members_honestly() -> None:
    assert MANIFEST["manifestVersion"] in {"1.3.0", "1.4.0"}
    assert list(VALIDATOR.iter_errors(MANIFEST["experience"])) == []
    assert EmploymentInterfaceManifest.model_validate(MANIFEST).manifest_version == MANIFEST["manifestVersion"]
    experience = MANIFEST["experience"]
    assert all(item["status"] == "UNVERIFIED" for item in experience["regulatedConstraints"])
    assert [item["code"] for item in experience["languages"]] == ["en", "hi", "mr"]
    for reference in experience["conformanceScenarioSets"]:
        directory = SCENARIOS / reference["setId"].rsplit("/", 1)[1]
        assert reference["digest"] == scenario_set_digest(directory)
    for block in experience["domainBlocks"]:
        if "kind" in block:
            assert block["kind"] == "KNOWLEDGE" and block["digest"] == _file_digest(ROOT / block["ref"])


def test_a_1_4_0_manifest_with_every_new_field_validates_in_schema_and_model() -> None:
    manifest = _manifest_1_4_0()

    assert list(VALIDATOR.iter_errors(manifest["experience"])) == []
    model = EmploymentInterfaceManifest.model_validate(manifest)
    assert model.manifest_version == "1.4.0" and model.experience is not None
    assert [block.kind for block in model.experience.domain_blocks] == ["KNOWLEDGE", None, "CONTEXT_EXTENSION"]
    assert model.experience.languages is not None and model.experience.languages[0].code == "hi"
    assert model.experience.conformance_scenario_sets is not None


@pytest.mark.parametrize(
    "path",
    [
        ("domainBlocks", 0),
        ("regulatedConstraints", 0),
        ("languages", 0),
        ("conformanceScenarioSets", 0),
        (),
    ],
    ids=lambda path: ".".join(str(part) for part in path) or "experience",
)
def test_an_unknown_extra_key_is_refused_everywhere_a_new_member_lives(path: tuple[Any, ...]) -> None:
    experience = _manifest_1_4_0()["experience"]
    node: Any = experience
    for part in path:
        node = node[part]
    node["unexpectedField"] = "x"

    assert not VALIDATOR.is_valid(experience)
    with pytest.raises(ValidationError):
        ExperienceManifest.model_validate(experience)


@pytest.mark.parametrize(
    ("member", "bad"),
    [
        ("domainBlocks", {"kind": "OTHER"}),
        ("domainBlocks", {"digest": "not-a-digest"}),
        ("regulatedConstraints", {"status": "MAYBE"}),
        ("regulatedConstraints", {"retrievedOn": "22 December"}),
        ("languages", {"code": "Hindi"}),
        ("conformanceScenarioSets", {"digest": "sha256:abc"}),
    ],
    ids=lambda value: value if isinstance(value, str) else next(iter(value)),
)
def test_new_members_keep_their_value_rules(member: str, bad: dict[str, Any]) -> None:
    experience = _manifest_1_4_0()["experience"]
    experience[member][-1].update(bad)

    assert not VALIDATOR.is_valid(experience)
    with pytest.raises(ValidationError):
        ExperienceManifest.model_validate(experience)


@pytest.mark.parametrize("missing", ["source", "retrievedOn"])
def test_a_constraint_without_source_and_retrieval_date_cannot_be_verified(missing: str) -> None:
    experience = _manifest_1_4_0()["experience"]
    constraint = _constraint(status="VERIFIED", source="synthetic source note", retrievedOn="2026-12-22")
    del constraint[missing]
    experience["regulatedConstraints"] = [constraint]

    assert not VALIDATOR.is_valid(experience)
    with pytest.raises(ValidationError):
        ExperienceManifest.model_validate(experience)


def test_an_unverified_constraint_needs_no_source_and_a_verified_one_needs_both() -> None:
    experience = _manifest_1_4_0()["experience"]
    experience["regulatedConstraints"] = [_constraint()]
    assert VALIDATOR.is_valid(experience)
    ExperienceManifest.model_validate(experience)

    experience["regulatedConstraints"] = [
        _constraint(status="VERIFIED", source="synthetic source note", retrievedOn="2026-12-22")
    ]
    assert VALIDATOR.is_valid(experience)
    ExperienceManifest.model_validate(experience)


@pytest.mark.parametrize(
    ("directory", "type_id", "block_id", "scenario_set"),
    [
        ("tutor", "SYNTHETIC_TUTOR", "tutor_learner", "maths_tutor"),
        ("agriculture", "SYNTHETIC_AGRICULTURE", "agri_plot", "farm_produce"),
    ],
)
def test_the_synthetic_professionals_are_structure_only_and_conform(
    directory: str, type_id: str, block_id: str, scenario_set: str
) -> None:
    root = PROFESSIONALS / directory
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    experience = json.loads((root / "experience.json").read_text(encoding="utf-8"))

    assert manifest["professionalTypeId"] == experience["professionalTypeId"] == type_id
    assert manifest["customerReady"] is False
    assert "UNVERIFIED" in manifest["reviewStatus"] and "UNVERIFIED" in experience["reviewStatus"]
    assert len(manifest["tools"]) == 2 and all(tool["fake"] is True for tool in manifest["tools"])
    assert all(skill["description"].startswith("UNVERIFIED") for skill in manifest["skills"])

    for member, definition in (
        ("domainBlocks", "DomainBlockDeclaration"),
        ("regulatedConstraints", "RegulatedConstraint"),
        ("languages", "LanguageDeclaration"),
        ("conformanceScenarioSets", "ScenarioSetReference"),
    ):
        item_validator = Draft202012Validator({"$ref": f"#/$defs/{definition}", "$defs": SCHEMA["$defs"]})
        assert experience[member]
        for item in experience[member]:
            assert list(item_validator.iter_errors(item)) == [], (member, item)
    assert all(item["status"] == "UNVERIFIED" for item in experience["regulatedConstraints"])

    [block] = experience["domainBlocks"]
    assert block["kind"] == "CONTEXT_EXTENSION" and block["blockId"] == block_id
    schema_path = ROOT / block["ref"]
    assert block["digest"] == _file_digest(schema_path)
    block_schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(block_schema)
    assert block_schema["additionalProperties"] is False
    for field, definition in block_schema["properties"].items():
        key = definition["x-factKey"]
        assert key == f"ext.{block_id}.{field}" and FACT_KEY.fullmatch(key) and ":" not in key

    [reference] = experience["conformanceScenarioSets"]
    assert reference["setId"] == f"professional-evaluation/scenarios/{scenario_set}"
    assert reference["digest"] == scenario_set_digest(SCENARIOS / scenario_set)


def test_trading_declares_paper_only_with_no_order_path_and_unverified_constraints() -> None:
    from trading.declaration import declaration

    data = declaration()
    assert data["executionModel"] == "APPROVAL_GATE" and data["decisionSpaceRef"]
    assert data["proposalKinds"] == {"TRADE_PROPOSAL": "PAPER_ONLY"} and data["orderPath"] is None
    assert data["experience"]["regulatedConstraints"]
    assert all(item["status"] == "UNVERIFIED" for item in data["experience"]["regulatedConstraints"])
    assert all(skill["description"] and skill["whenToUse"] for skill in data["skills"])
