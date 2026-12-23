# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-31 (removal operations excluded)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 static guard: no WC-225 code or test references the WC-213 removal operations or deletes context or ledger rows."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "src/professional-runtime"
SELF = Path(__file__).resolve()
# The names are built from parts so that this guard does not name the operations it forbids.
FORBIDDEN = re.compile(
    "|".join(
        [
            "Erase" + "RelationshipAsync",
            "Purge" + "GoogleDerivedAsync",
            r"erase_relationship",
            r"purge_google",
            r"(delete|remove|purge|erase)_(context|ledger)",
            r"DELETE\s+FROM\s+\w*(context|ledger)",
            r"\bTRUNCATE\b",
            r"DROP\s+TABLE",
        ]
    ),
    re.IGNORECASE,
)


def wc225_files() -> list[Path]:
    tests = ROOT / "tests/professional-runtime"
    files = [
        *sorted((RUNTIME / "intelligence").glob("*.py")),
        RUNTIME / "planner_declaration.py",
        ROOT / "src/agent-adapters/runtime_contract/verification.py",
        ROOT / "src/digital-marketing-agent/digital_marketing/outcome_proof/verifying.py",
        *sorted(tests.glob("test_wc225_*.py")),
        *sorted(tests.glob("wc225_*.py")),
    ]
    return [path for path in files if path.exists() and path.resolve() != SELF]


def test_the_guard_covers_the_loop_the_contract_and_the_tests() -> None:
    names = {path.name for path in wc225_files()}
    assert {"learning.py", "verification_gate.py", "verification.py", "verifying.py", "wc225_support.py"} <= names
    assert any(name.startswith("test_wc225_") for name in names)


def test_no_wc225_file_references_a_removal_operation_or_deletes_context_or_ledger_rows() -> None:
    found = [
        (path.name, number)
        for path in wc225_files()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if FORBIDDEN.search(line)
    ]
    assert found == []
