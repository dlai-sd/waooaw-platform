"""The as-implemented reference architecture is the golden source, and its registered test assets stay real.

Implements: architecture/reference/as-implemented-reference-architecture.md (section 16 change control, section 17 asset registry).
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCUMENT = ROOT / "architecture/reference/as-implemented-reference-architecture.md"
TAG = re.compile(r"^(?:#|//) Architecture-Asset: as-implemented-reference-architecture\.md#", re.MULTILINE)
REGISTRY_ROW = re.compile(r"^\|[^|]*\|[^|]*\|[^|]*\| `(tests/[^`]+)` \|", re.MULTILINE)


def registered_assets() -> set[str]:
    source = DOCUMENT.read_text(encoding="utf-8")
    section = source[source.index("## 17. Registered architecture assets") :]
    return set(REGISTRY_ROW.findall(section))


def tagged_files() -> set[str]:
    found: set[str] = set()
    for path in (ROOT / "tests").rglob("*"):
        if path.suffix not in {".py", ".cs"} or not path.is_file():
            continue
        if TAG.search(path.read_text(encoding="utf-8", errors="ignore")[:600]):
            found.add(path.relative_to(ROOT).as_posix())
    return found


def test_the_reference_architecture_declares_its_golden_source_rules() -> None:
    source = DOCUMENT.read_text(encoding="utf-8")

    assert "GOLDEN SOURCE" in source
    assert "## 16. Golden source and change control" in source
    assert "## 17. Registered architecture assets" in source


def test_every_registered_asset_exists() -> None:
    registered = registered_assets()

    assert registered, "section 17 registers no test assets"
    assert [path for path in sorted(registered) if not (ROOT / path).is_file()] == []


def test_every_tagged_test_is_registered_and_every_registered_test_is_tagged() -> None:
    registered = registered_assets()
    tagged = tagged_files()

    assert sorted(tagged - registered) == []
    assert sorted(registered - tagged) == []
