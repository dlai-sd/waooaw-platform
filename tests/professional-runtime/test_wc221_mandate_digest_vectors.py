"""WC-221 C-01: the mandate digest is computed from shared vectors; the Business Platform test reads the same fixture."""

# Implements: work-contracts/WC-221-ai-native-trial-recovery.md C-01
# Constitutional basis: C-023, C-059, C-063
from __future__ import annotations

import copy
import json
import uuid
from pathlib import Path
from typing import Any

import pytest

from routers.conversation_execution import _mandate_digest
from routers.conversation_models import StartExecutionRequestV1

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "mandate-digest-vectors.json"
PLACEHOLDER = "TO_BE_FILLED_BY_INTEGRATOR"


def _load() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _request(fixture: dict[str, Any], vector: dict[str, Any]) -> StartExecutionRequestV1:
    mandate = copy.deepcopy(fixture["baseMandate"])
    mandate.update(copy.deepcopy(vector["overrides"]))
    return StartExecutionRequestV1.model_validate(
        {
            "schemaVersion": "1.0",
            "messageId": str(uuid.UUID("11111111-1111-1111-1111-111111111111")),
            "decisionSpaceVersion": mandate["decisionSpaceRevision"],
            "locale": "en-IN",
            "operationalMandate": mandate,
            "content": {"schemaVersion": "1.0", "contentType": "TEXT", "text": "hello", "language": "en"},
        }
    )


def _vectors() -> list[dict[str, Any]]:
    return _load()["vectors"]


def test_print_vector_digests() -> None:
    """One-time helper: run with `-s` and copy each digest into expectedDigest of tests/fixtures/mandate-digest-vectors.json."""
    fixture = _load()
    for vector in fixture["vectors"]:
        print(f"DIGEST {vector['name']} {_mandate_digest(_request(fixture, vector))}")


@pytest.mark.parametrize("name", [vector["name"] for vector in _vectors()])
def test_runtime_digest_equals_the_shared_expected_digest(name: str) -> None:
    fixture = _load()
    vector = next(value for value in fixture["vectors"] if value["name"] == name)
    assert vector["expectedDigest"] != PLACEHOLDER, "fill expectedDigest from test_print_vector_digests"
    assert _mandate_digest(_request(fixture, vector)) == vector["expectedDigest"]


def test_vectors_cover_the_characters_the_defect_was_about() -> None:
    purposes = " ".join(value["overrides"].get("operationalPurpose", "") for value in _vectors())
    for character in ["+", "&", '"', "'", "<", ">", "\t", "\n", "\\", "ब", "म", "\U0001f600", "\u2028"]:
        assert character in purposes


def test_the_digest_ignores_only_the_digest_field() -> None:
    fixture = _load()
    vector = fixture["vectors"][0]
    first = _request(fixture, vector)
    changed = copy.deepcopy(vector)
    changed["overrides"]["mandateDigest"] = "sha256:" + "f" * 64
    assert _mandate_digest(_request(fixture, changed)) == _mandate_digest(first)
