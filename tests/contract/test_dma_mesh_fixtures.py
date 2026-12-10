"""WC212-R001 and WC212-R002: the DMA mesh replay fixtures equal the pages they came from and are never copied."""

# Implements: architecture/reference/components/dma-mesh-implementation-start-here.md section 7 - Replay Fixtures
# Constitutional basis: C-059, C-071

from __future__ import annotations

import json
from pathlib import Path

import pytest

from extract_dma_mesh_fixtures import (
    FIXTURES,
    HAND_AUTHORED_PREFIX,
    JsLiteralError,
    build_fixture_set,
    check,
    parse_js_literal,
)

ROOT = Path(__file__).resolve().parents[2]
SCAN_SUFFIXES = {".py", ".cs", ".ts", ".tsx", ".js", ".mjs"}
SCAN_SKIP_PARTS = {"node_modules", "bin", "obj", "__pycache__", ".git", "dma-mesh"}
MINIMUM_SCENARIO_TEXT = 40


def test_every_fixture_equals_the_page_data_it_came_from() -> None:
    """WC212-R001: a missing, changed or foreign fixture file fails."""
    assert check(ROOT) == []
    extracts = [p for p in (ROOT / FIXTURES).rglob("*.json") if not p.name.startswith(HAND_AUTHORED_PREFIX)]
    assert len(build_fixture_set(ROOT)) == len(extracts)


def test_a_fixture_that_drifts_from_its_page_is_reported(tmp_path: Path) -> None:
    root = tmp_path
    for relative in (
        "strategy/dma-brainstorm/mesh-contracts-level-1.html",
        "strategy/dma-brainstorm/mesh-contracts-level-2.html",
        "strategy/dma-brainstorm/mesh-contracts-level-3.html",
        "strategy/dma-brainstorm/profiling-walkthrough.html",
        "strategy/dma-brainstorm/campaign-walkthrough.html",
        "strategy/dma-brainstorm/content-studio-walkthrough.html",
        "strategy/dma-brainstorm/google-reputation-walkthrough.html",
        "strategy/dma-brainstorm/lead-handling-walkthrough.html",
    ):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((ROOT / relative).read_text(encoding="utf-8"), encoding="utf-8")
    for fixture in (ROOT / FIXTURES).rglob("*.json"):
        target = root / FIXTURES / fixture.relative_to(ROOT / FIXTURES)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
    assert check(root) == []
    changed = next((root / FIXTURES / "scenarios").glob("level-1-01-*.json"))
    document = json.loads(changed.read_text(encoding="utf-8"))
    document["scenario"]["ow"] += " edited"
    changed.write_text(json.dumps(document), encoding="utf-8")
    assert check(root) == [f"differs from its page: scenarios/{changed.name}"]


def test_the_literal_reader_refuses_code() -> None:
    assert parse_js_literal("{a:'x', b:[1,-2.5,true,null,],'c d':{}}") == {"a": "x", "b": [1, -2.5, True, None], "c d": {}}
    with pytest.raises(JsLiteralError):
        parse_js_literal("{text:()=>1}")


def _scenario_texts() -> list[str]:
    texts: list[str] = []
    for path in sorted((ROOT / FIXTURES / "scenarios").glob("*.json")):
        scenario = json.loads(path.read_text(encoding="utf-8"))["scenario"]
        texts.extend(value for value in (scenario["ow"], scenario["why"]) if len(value) >= MINIMUM_SCENARIO_TEXT)
    return texts


def test_no_scenario_text_is_copied_into_any_other_test_file() -> None:
    """WC212-R002: replay tests read scenarios only from tests/fixtures/dma-mesh/."""
    texts = _scenario_texts()
    assert len(texts) >= 38
    offenders: list[str] = []
    for base in (ROOT / "tests", ROOT / "src"):
        for path in base.rglob("*"):
            if path.suffix not in SCAN_SUFFIXES or SCAN_SKIP_PARTS & set(path.parts):
                continue
            if "test" not in path.as_posix().lower():
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            offenders.extend(f"{path.relative_to(ROOT)}: {text[:50]}" for text in texts if text in content)
    assert offenders == []
