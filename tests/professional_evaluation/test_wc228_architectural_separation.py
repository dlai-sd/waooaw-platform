# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R040 (architectural separation)
"""The separation check classifies every changed path, refuses an added DMA-specific identifier in a reusable core, accepts one in the DMA
implementation, accepts a recorded exception, and ignores a line that already existed. Also: the committed contract simulation equals a fresh run."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import check_architectural_separation as separation  # noqa: E402
from professional_evaluation import contract_simulation  # noqa: E402

CONFIG = separation.load_config()


def _diff(path: str, line: str) -> str:
    return f"+++ b/{path}\n@@ -0,0 +1 @@\n+{line}\n"


def test_every_changed_path_is_classified_to_a_core_and_a_class() -> None:
    rows, unmapped = separation.report(
        [
            "src/professional-runtime/intelligence/text_gate.py",
            "src/digital-marketing-agent/digital_marketing/skill_profiling.py",
            "web/components/operation/ItemCard.tsx",
            "work-contracts/WC-228-dma-intelligence-engineering.md",
            "ROADMAP.md",
        ],
        CONFIG,
    )
    by_path = {row["path"]: row["classification"] for row in rows}
    assert not unmapped
    assert by_path["src/professional-runtime/intelligence/text_gate.py"] == "reusable platform capability"
    assert by_path["src/digital-marketing-agent/digital_marketing/skill_profiling.py"] == "DMA-specific implementation"
    assert by_path["ROADMAP.md"] == "documentation"


def test_a_dma_identifier_added_to_a_reusable_core_is_a_defect() -> None:
    defects = separation.scan(
        separation.added_lines(_diff("src/professional-runtime/intelligence/skill_selector.py", 'if skill == "FIRST_PICTURE":')),
        CONFIG,
    )
    assert [d["identifier"] for d in defects] == ["FIRST_PICTURE"]
    industry = separation.scan(
        separation.added_lines(_diff("src/business-platform/Services/X.cs", "// dental clinics only")), CONFIG
    )
    assert industry and industry[0]["identifier"] == "dental"


def test_the_same_identifier_in_the_dma_implementation_is_not_a_defect() -> None:
    added = separation.added_lines(
        _diff("src/digital-marketing-agent/digital_marketing/skill_x.py", 'OPERATION = "FIRST_PICTURE"')
    )
    assert separation.scan(added, CONFIG) == []


def test_a_recorded_exception_is_honoured_and_only_for_its_file_and_identifier() -> None:
    config = {
        **CONFIG,
        "exceptions": [{"file": "src/professional-runtime/a.py", "identifier": "FIRST_PICTURE", "justification": "x"}],
    }
    ok = separation.scan(separation.added_lines(_diff("src/professional-runtime/a.py", "FIRST_PICTURE")), config)
    other_file = separation.scan(separation.added_lines(_diff("src/professional-runtime/b.py", "FIRST_PICTURE")), config)
    assert ok == [] and len(other_file) == 1


def test_an_unmapped_path_is_reported() -> None:
    config = {**CONFIG, "paths": [rule for rule in CONFIG["paths"] if rule["prefix"] != "."]}
    _rows, unmapped = separation.report(["ROADMAP.md"], config)
    assert unmapped == ["ROADMAP.md"]


def test_the_committed_contract_simulation_equals_a_fresh_run_and_passes() -> None:
    committed = json.loads(contract_simulation.RESULT.read_text(encoding="utf-8"))
    fresh = contract_simulation.simulate()
    assert committed == fresh and fresh["result"] == "PASS" and fresh["failed"] == []
