# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-15: the committed export index equals a fresh export of the repository (no drift).

To regenerate after a skill, a layer, the manifest or a pack changes (Docker python runner only):
    python scripts/export_agent_skills.py --index-write
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import export_agent_skills as exporter  # noqa: E402


def test_the_committed_index_equals_a_fresh_export() -> None:
    committed = ROOT / exporter.INDEX_PATH
    assert committed.is_file(), "the export index is not committed: run scripts/export_agent_skills.py --index-write"
    fresh = exporter.build_export(ROOT)
    assert committed.read_bytes() == exporter.index_bytes(fresh), (
        "export index drift: run scripts/export_agent_skills.py --index-write"
    )


def test_the_committed_index_names_every_skill_once() -> None:
    document = json.loads((ROOT / exporter.INDEX_PATH).read_text(encoding="utf-8"))
    blocks = json.loads((ROOT / exporter.BLOCKS).read_text(encoding="utf-8"))
    assert document["schema"] == exporter.INDEX_SCHEMA
    assert [item["skillId"] for item in document["skills"]] == sorted(
        (item["skillId"] for item in blocks["skills"]), key=exporter.skill_name
    )
    assert document["skillCount"] == len(document["skills"]) == 41
    assert document["instructionLayerAbsentCount"] == sum(item["instructionLayer"] == "ABSENT" for item in document["skills"])
