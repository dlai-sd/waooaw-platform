# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-15: progressive disclosure of an exported skill: metadata of all, then one body, then one reference file."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import agent_skills_loader as loader  # noqa: E402
import export_agent_skills as exporter  # noqa: E402


@pytest.fixture(scope="module")
def tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("skills")
    exporter.write_tree(exporter.build_export(ROOT), out)
    return out


def test_each_stage_opens_only_what_it_needs(tree: Path) -> None:
    disclosure = loader.ProgressiveLoader(tree)
    metadata = disclosure.load_metadata()
    assert len(metadata) == 41 and {stage for stage, _ in disclosure.reads} == {"metadata"}
    assert all(item.tokens <= loader.METADATA_TOKEN_CEILING for item in metadata)
    name = metadata[0].name
    body = disclosure.load_body(name)
    assert body.strip() and [stage for stage, _ in disclosure.reads].count("body") == 1
    assert not any(stage == "reference" for stage, _ in disclosure.reads)
    assert loader.estimate_tokens(body) <= loader.BODY_TOKEN_BUDGET and len(body.split("\n")) <= loader.BODY_LINE_BUDGET
    files = disclosure.reference_files(name)
    assert "references/prerequisites.json" in files
    assert disclosure.load_reference(name, "references/prerequisites.json").strip().startswith(("{", "["))
    assert [stage for stage, _ in disclosure.reads].count("reference") == 1


def test_a_reference_outside_references_is_refused(tree: Path) -> None:
    disclosure = loader.ProgressiveLoader(tree)
    name = sorted(p.name for p in tree.iterdir())[0]
    for bad in ("SKILL.md", "../customer-profiling/SKILL.md", "references/../SKILL.md"):
        with pytest.raises(loader.DisclosureError):
            disclosure.load_reference(name, bad)
    with pytest.raises(loader.DisclosureError):
        disclosure.load_body("no-such-skill")
    with pytest.raises(loader.DisclosureError):
        disclosure.load_body("../x")


def test_a_body_over_budget_is_refused(tmp_path: Path) -> None:
    skill = tmp_path / "big-skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text('---\nname: big-skill\ndescription: "A big one."\n---\n' + "line\n" * 600, encoding="utf-8")
    with pytest.raises(loader.DisclosureError):
        loader.ProgressiveLoader(tmp_path).load_body("big-skill")
