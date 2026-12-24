# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-24 (R055 binding)
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §3 V7
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-24: the version binding the envelope carries fills the eleven elements of the turn record. FULL only when every element is present
and the record is the one the mandate names; otherwise ADMISSION_ONLY, with the schema unchanged."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_f_support import body, build, declaration, run
from wc225_support import v2

from intelligence.turn_record import ADMISSION_ONLY, BINDING_ELEMENTS, FULL, build_binding
from intelligence.wiring import BINDING_SCHEMA, binding_from_envelope
from routers.conversation_models import StartExecutionRequestV1

DIGEST = "sha256:" + "a" * 64
RECORD: dict[str, Any] = {
    "professionalTypeId": "SYNTHETIC_ALPHA",
    "professionalVersion": "1.0.0",
    "admissionContentDigest": "sha256:" + "c" * 64,
    "artifactDigest": "sha256:" + "d" * 64,
    "policyVersion": "policy-3",
    "promptLayerPins": [{"name": "professional_reasoner", "version": "1", "digest": DIGEST}],
    "domainBlockPins": [{"blockId": "synthetic_block", "version": "2", "digest": DIGEST}],
    "contextSchemaVersion": "context-1",
    "toolRegistryDigest": DIGEST,
    "modelProfile": {"id": "profile-a", "digest": DIGEST},
    "costPolicyVersion": "cost-1",
    "pinnedAt": "2026-12-22T09:00:00Z",
    "source": "HIRE",
}
ADMISSION = build_binding(professionalTypeId="SYNTHETIC_ALPHA", professionalVersion="1.0.0")
MANDATE = type(
    "Mandate",
    (),
    {
        "professional_version": "1.0.0",
        "admission_content_digest": RECORD["admissionContentDigest"],
        "artifact_digest": RECORD["artifactDigest"],
    },
)()


def without(name: str) -> dict[str, Any]:
    record = copy.deepcopy(RECORD)
    del record[name]
    return record


def test_a_complete_record_fills_all_eleven_elements_and_is_full() -> None:
    binding = binding_from_envelope(RECORD, MANDATE, ADMISSION)

    assert binding["bindingCompleteness"] == FULL
    assert set(binding) == set(BINDING_ELEMENTS) | {"bindingCompleteness"}
    assert all(binding[name] == RECORD[name] for name in BINDING_ELEMENTS)


def test_empty_pin_lists_are_present_values_and_do_not_make_the_binding_partial() -> None:
    record = {**RECORD, "promptLayerPins": [], "domainBlockPins": []}
    assert binding_from_envelope(record, MANDATE, ADMISSION)["bindingCompleteness"] == FULL


@pytest.mark.parametrize("name", BINDING_ELEMENTS)
def test_any_missing_element_leaves_the_binding_admission_only_with_the_rest_filled(name: str) -> None:
    binding = binding_from_envelope(without(name), MANDATE, ADMISSION)

    assert binding["bindingCompleteness"] == ADMISSION_ONLY and binding[name] is None
    assert [other for other in BINDING_ELEMENTS if other != name and binding[other] is None] == []


@pytest.mark.parametrize(
    "changes",
    [
        {"promptLayerPins": [{"name": "x", "version": "1"}]},
        {"domainBlockPins": "not-a-list"},
        {"modelProfile": {"id": "profile-a"}},
        {"policyVersion": ""},
        {"toolRegistryDigest": 7},
    ],
    ids=["pin-missing-digest", "pins-not-a-list", "profile-without-digest", "empty-text", "not-text"],
)
def test_an_element_that_is_not_well_formed_is_null_never_guessed(changes: dict[str, Any]) -> None:
    binding = binding_from_envelope({**RECORD, **changes}, MANDATE, ADMISSION)
    assert binding["bindingCompleteness"] == ADMISSION_ONLY and binding[next(iter(changes))] is None


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "not-a-mapping",
        {**RECORD, "schema": "waooaw.version-binding/v0"},
        {**RECORD, "professionalVersion": "9.9.9"},
        {**RECORD, "admissionContentDigest": "sha256:" + "0" * 64},
        {**RECORD, "artifactDigest": "sha256:" + "0" * 64},
    ],
    ids=["absent", "not-a-mapping", "wrong-schema", "other-version", "other-admission", "other-artifact"],
)
def test_a_record_that_is_absent_or_is_not_the_mandates_is_not_used(raw: Any) -> None:
    assert binding_from_envelope(raw, MANDATE, ADMISSION) == ADMISSION
    assert ADMISSION["bindingCompleteness"] == ADMISSION_ONLY and all(ADMISSION[name] is None for name in BINDING_ELEMENTS[2:])


def test_the_record_may_name_its_schema() -> None:
    assert binding_from_envelope({"schema": BINDING_SCHEMA, **RECORD}, MANDATE, ADMISSION)["bindingCompleteness"] == FULL


def test_the_turn_record_carries_the_filled_binding_and_the_admission_identity_fields() -> None:
    outcome = run(build(declaration(verifier=False), [v2("WAIT")]), body(binding=RECORD))

    for record in outcome.turn_records:
        assert record["binding"]["bindingCompleteness"] == FULL
        assert record["binding"]["toolRegistryDigest"] == DIGEST and record["binding"]["modelProfile"] == RECORD["modelProfile"]
        assert (record["typeId"], record["version"]) == ("SYNTHETIC_ALPHA", "1.0.0")
        assert (
            record["adapterDigest"] == RECORD["artifactDigest"] and record["manifestDigest"] == RECORD["admissionContentDigest"]
        )


def test_a_turn_without_a_record_keeps_the_admission_only_binding_it_always_had() -> None:
    outcome = run(build(declaration(verifier=False), [v2("WAIT")]))
    assert all(record["binding"]["bindingCompleteness"] == ADMISSION_ONLY for record in outcome.turn_records)
    assert all(record["binding"]["toolRegistryDigest"] is None for record in outcome.turn_records)


def test_the_envelope_model_accepts_the_binding_and_the_snapshot_and_keeps_the_canonical_form_without_them() -> None:
    from test_conversation_execution import _body

    plain = StartExecutionRequestV1.model_validate(_body())
    dumped = plain.model_dump(by_alias=True, mode="json")
    assert "binding" not in dumped and "contextSnapshot" not in dumped

    snapshot = {"generatedAt": "2026-12-22T09:00:00Z", "truncated": False, "kinds": {"facts": []}}
    full = StartExecutionRequestV1.model_validate({**_body(), "binding": RECORD, "contextSnapshot": snapshot})
    again = full.model_dump(by_alias=True, mode="json")
    assert again["binding"] == RECORD and again["contextSnapshot"] == snapshot
