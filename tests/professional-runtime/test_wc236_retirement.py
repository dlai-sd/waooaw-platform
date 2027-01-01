"""WC-236 R014 and R016: a superseded path is retired only after its replacement is qualified, and a retired path has no caller."""

# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md §WC236-R014, WC236-R016 (retire after qualification, no competing route)
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REGISTER = json.loads((ROOT / "tests/fixtures/wc236-retirement-register.json").read_text(encoding="utf-8"))
ENTRIES = REGISTER["entries"]
SOURCE_SUFFIXES = {".py", ".cs", ".json", ".yaml", ".yml"}


def _source_files() -> list[Path]:
    skipped = {"tests", "node_modules", "bin", "obj", "__pycache__"}
    return [
        path
        for path in (ROOT / "src").rglob("*")
        if path.is_file() and path.suffix in SOURCE_SUFFIXES and not skipped & set(path.relative_to(ROOT / "src").parts)
    ]


def _occurrences(symbol: str, files: list[Path]) -> list[str]:
    return [str(path.relative_to(ROOT)) for path in files if symbol in path.read_text(encoding="utf-8", errors="ignore")]


@pytest.mark.parametrize("entry", ENTRIES, ids=[entry["id"] for entry in ENTRIES])
def test_r014_a_path_is_retired_only_with_a_passed_qualification_and_then_has_no_caller(entry: dict) -> None:
    assert entry["status"] in {"PENDING_QUALIFICATION", "RETIRED"}
    for test_id in entry["qualificationTests"]:
        assert (ROOT / test_id.split("::")[0]).is_file(), test_id
    if entry["status"] == "RETIRED":
        assert entry["qualification"] == "PASSED"
        assert _occurrences(entry["symbol"], _source_files()) == []
    else:
        assert entry["qualification"] != "PASSED"
        assert all((ROOT / name).is_file() for name in entry["files"])
        assert _occurrences(entry["symbol"], [ROOT / name for name in entry["files"]]), "still declared until qualified"


def test_r016_the_retiring_kind_is_not_re_admitted_or_removed_before_its_replacement_is_qualified() -> None:
    retiring = next(entry for entry in ENTRIES if entry["symbol"] == "PROFESSIONAL_RESPONSE")
    others = [entry for entry in ENTRIES if entry is not retiring]
    if retiring["status"] == "RETIRED":
        assert all(entry["status"] == "RETIRED" for entry in others), "no competing route may stay active"
    assert retiring["qualificationTests"], "a replacement qualification test must be named first"
