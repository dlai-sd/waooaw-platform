# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-20
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §3 V2
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-20 and V2: CONTEXT_EXTENSION blocks give facts keyed `ext.<block_id>.<field>`, written SAID or OBSERVED, validated by schema and digest."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import NOW, ROOT

from intelligence.extensions import (
    KEY_PATTERN,
    ExtensionInvalid,
    extension_blocks,
    extension_facts,
    fact_key,
    freshness_windows,
    load_block,
)
from intelligence.fact_classes import STALE, classify
from intelligence.reasoning_contract import canonical_digest

FIXTURES = ROOT / "tests/fixtures/professional-intelligence/professionals"
SCHEMA = {
    "type": "object",
    "properties": {
        "crop": {"type": "string", "enum": ["wheat", "rice"]},
        "acres": {"type": "number", "minimum": 0, "maximum": 1000},
        "visits": {"type": "integer", "minimum": 0},
        "irrigated": {"type": "boolean"},
        "soil_ph": {"type": "number", "x-freshnessSeconds": 86400},
    },
}
RAW = json.dumps(SCHEMA, sort_keys=True).encode()


def declared(digest: str | None = None, **more: Any) -> dict[str, Any]:
    return {
        "blockId": "FARM_CONTEXT",
        "kind": "CONTEXT_EXTENSION",
        "ref": "schemas/farm.json",
        "digest": digest or "sha256:" + hashlib.sha256(RAW).hexdigest(),
        **more,
    }


def read(ref: str) -> bytes:
    assert ref == "schemas/farm.json"
    return RAW


def test_a_block_loads_with_its_schema_and_either_digest_form() -> None:
    block = load_block(declared(), read)
    assert block.block_id == "farm_context" and block.fields() == ("acres", "crop", "irrigated", "soil_ph", "visits")
    assert load_block(declared(canonical_digest(SCHEMA)), read).digest == canonical_digest(SCHEMA)


def test_a_wrong_digest_a_wrong_kind_or_a_bad_schema_refuses_the_block() -> None:
    with pytest.raises(ExtensionInvalid, match="EXTENSION_DIGEST_MISMATCH"):
        load_block(declared("sha256:" + "0" * 64), read)
    with pytest.raises(ExtensionInvalid, match="EXTENSION_KIND_INVALID"):
        load_block(declared(kind="KNOWLEDGE"), read)
    with pytest.raises(ExtensionInvalid, match="EXTENSION_SCHEMA_INVALID"):
        load_block(declared(), lambda ref: b"{}")
    with pytest.raises(ExtensionInvalid, match="EXTENSION_SCHEMA_UNREADABLE"):
        load_block(declared(), lambda ref: b"not json")
    with pytest.raises(ExtensionInvalid, match="EXTENSION_BLOCK_INCOMPLETE"):
        load_block({"kind": "CONTEXT_EXTENSION", "blockId": "X"}, read)


def test_keys_are_dotted_lower_case_and_fit_the_writers_pattern() -> None:
    key = fact_key("FARM_CONTEXT", "crop")
    assert key == "ext.farm_context.crop" and KEY_PATTERN.fullmatch(key) and ":" not in key
    for block, field in (("Bad Block", "crop"), ("farm", "Crop"), ("farm", "x" * 60), ("a" * 60, "crop")):
        with pytest.raises(ExtensionInvalid):
            fact_key(block, field)


def test_facts_are_written_said_or_observed_and_validated_by_the_schema() -> None:
    block = load_block(declared(), read)
    facts = extension_facts(
        block, {"crop": "wheat", "acres": 12.5}, provenance="SAID", evidence_ref="turn:7", observed_at="2026-12-22T09:00:00Z"
    )
    assert [fact["key"] for fact in facts] == ["ext.farm_context.acres", "ext.farm_context.crop"]
    assert all(fact["provenance"] == "SAID" and KEY_PATTERN.fullmatch(fact["key"]) for fact in facts)
    bad: list[tuple[dict[str, Any], str]] = [
        ({"crop": "maize"}, "EXTENSION_VALUE_ENUM"),
        ({"acres": "ten"}, "EXTENSION_VALUE_TYPE"),
        ({"acres": 5000}, "EXTENSION_VALUE_RANGE"),
        ({"visits": 2.5}, "EXTENSION_VALUE_TYPE"),
        ({"visits": True}, "EXTENSION_VALUE_TYPE"),
        ({"unknown": 1}, "EXTENSION_FIELD_UNKNOWN"),
    ]
    for values, code in bad:
        with pytest.raises(ExtensionInvalid, match=code):
            extension_facts(block, values, provenance="OBSERVED", evidence_ref="e", observed_at="2026-12-22T09:00:00Z")
    for provenance in ("OWNER", "INFERRED"):
        with pytest.raises(ExtensionInvalid, match="EXTENSION_PROVENANCE_INVALID"):
            extension_facts(block, {"crop": "rice"}, provenance=provenance, evidence_ref="e", observed_at="2026-12-22T09:00:00Z")


def test_extension_facts_are_ordinary_facts_to_the_fact_classes() -> None:
    block = load_block(declared(), read)
    facts = extension_facts(
        block, {"soil_ph": 6.5}, provenance="OBSERVED", evidence_ref="probe:1", observed_at="2026-12-20T09:00:00Z"
    )
    windows = freshness_windows(block)
    assert windows == {"ext.farm_context.soil_ph": 86400}
    assert [item["kind"] for item in classify(facts, now=NOW, windows=windows)] == [STALE]


def test_only_the_extension_blocks_of_the_domain_blocks_are_read() -> None:
    entries = [{"blockId": "MATURITY", "kind": "KNOWLEDGE", "ref": "x", "digest": "y"}, declared()]
    assert [block.block_id for block in extension_blocks(entries, read)] == ["farm_context"]


def blocks_in(document: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(document, dict):
        if document.get("kind") == "CONTEXT_EXTENSION" and ("blockId" in document or "block_id" in document):
            found.append(document)
        for value in document.values():
            found.extend(blocks_in(value))
    elif isinstance(document, list):
        for value in document:
            found.extend(blocks_in(value))
    return found


@pytest.mark.parametrize("professional", ["tutor", "agriculture"])
def test_the_synthetic_fixture_professionals_declare_extensions_that_load(professional: str) -> None:
    folder = FIXTURES / professional
    if not folder.is_dir():
        pytest.skip("awaiting E-A1: the synthetic fixture professionals are not in place yet")
    declared_blocks = [
        block for path in sorted(folder.rglob("*.json")) for block in blocks_in(json.loads(path.read_text(encoding="utf-8")))
    ]
    if not declared_blocks:
        pytest.skip("awaiting E-A1: the fixture declares no CONTEXT_EXTENSION block yet")
    for block in declared_blocks:
        loaded = load_block(block, lambda ref: (ROOT / ref).read_bytes())
        assert loaded.fields()
        for field in loaded.fields():
            key = fact_key(loaded.block_id, field)
            assert KEY_PATTERN.fullmatch(key) and loaded.schema["properties"][field].get("x-factKey", key) == key
        first = loaded.fields()[0]
        sample = {first: "x"}
        facts = extension_facts(loaded, sample, provenance="SAID", evidence_ref="turn:1", observed_at="2026-12-22T09:00:00Z")
        assert facts[0]["key"] == fact_key(loaded.block_id, first)
        with pytest.raises(ExtensionInvalid):
            extension_facts(loaded, {first: ""}, provenance="OBSERVED", evidence_ref="turn:1", observed_at="2026-12-22T09:00:00Z")
