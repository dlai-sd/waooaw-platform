# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052, AD-6)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-23: the loop completes a step only on VERIFIED, reading only a `waooaw.verdict/v1` result; the five values are the contract's and the
outcome proof's; the contract does not import the adapter package."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/digital-marketing-agent/tests"))

from wc224_support import APPROVED, ORIGINAL, evidence, hours, observation
from wc225_support import ROOT, TOOLS, FakeDeclarations, synthetic_document

from digital_marketing.outcome_proof.evidence import EvidenceError
from digital_marketing.outcome_proof.verdict import Verdict
from digital_marketing.outcome_proof.verifying import OutcomeProofVerifier
from intelligence import verification_gate as gate
from planner_declaration import PlannerDeclaration
from runtime_contract import verification as contract
from runtime_contract.verification import VerificationInvalid, VerificationRequest, VerificationResult, VerifyingCapability

REQUEST = VerificationRequest("exec-1", "ALPHA_DRAFT", "page:/about", "claim-1")


def result(verdict: str, refs: tuple[str, ...] = ("obs_1",)) -> dict[str, object]:
    return VerificationResult(verdict, "2026-12-22T09:00:00Z", refs, "what was seen").to_document()


def test_the_five_values_and_the_schema_are_the_same_in_the_gate_the_contract_and_the_outcome_proof() -> None:
    assert gate.VERDICTS == contract.VERDICTS == ("VERIFIED", "NOT_VERIFIED", "INDETERMINATE", "CONFLICTING", "NO_CHANGE")
    assert gate.VERDICT_SCHEMA == contract.VERDICT_SCHEMA == "waooaw.verdict/v1"
    assert {item.value for item in Verdict} == set(contract.VERDICTS) and len(Verdict) == 5


def test_completion_only_on_verified() -> None:
    for verdict in gate.VERDICTS:
        completion = gate.complete_on_result(result(verdict))
        assert completion.completed is (verdict == "VERIFIED") and completion.verdict == verdict
        assert completion.line == gate.MEANINGS[verdict] and completion.evidence_refs == ("obs_1",)


def test_anything_that_is_not_a_verdict_result_completes_nothing() -> None:
    wrong = [
        None,
        "done",
        {"text": "It is done, I checked."},
        {**result("VERIFIED"), "schema": "waooaw.verdict/v0"},
        {**result("VERIFIED"), "verdict": "DONE"},
        {**result("VERIFIED"), "evidenceRefs": "obs_1"},
        {**result("VERIFIED"), "extra": 1},
        {key: value for key, value in result("VERIFIED").items() if key != "note"},
    ]
    for raw in wrong:
        completion = gate.complete_on_result(raw)
        assert not completion.completed and completion.verdict == gate.INDETERMINATE


def test_the_verdict_slot_keeps_ids_and_a_digest_never_the_note() -> None:
    slot = gate.verdict_slot(result("CONFLICTING", ("obs_1", "obs_2")))
    assert slot["verdict"] == "CONFLICTING" and slot["evidenceRefs"] == ["obs_1", "obs_2"]
    assert str(slot["noteDigest"]).startswith("sha256:") and "what was seen" not in str(slot)
    assert gate.verdict_slot("garbage")["verdict"] == gate.INDETERMINATE


def test_a_verifying_capability_is_declared_with_verifies() -> None:
    document = synthetic_document("ALPHA")
    document["capabilities"][1]["verifies"] = "ALPHA_DRAFT"
    declaration = PlannerDeclaration.from_document(document, FakeDeclarations(TOOLS))
    assert gate.verifying_capabilities(declaration, "ALPHA_DRAFT") == ["ALPHA_READ"]
    assert gate.to_verify(declaration, ["ALPHA_DRAFT", "ALPHA_DRAFT", "ALPHA_LOOKUP"]) == ["ALPHA_READ"]
    assert gate.to_verify(declaration, ["ALPHA_LOOKUP"]) == []


def test_the_contract_round_trips_and_refuses_what_is_not_of_its_shape() -> None:
    assert VerificationResult.from_document(result("NO_CHANGE")).verdict == "NO_CHANGE"
    assert VerificationRequest.from_document(REQUEST.to_document()) == REQUEST
    with pytest.raises(VerificationInvalid):
        VerificationResult("MAYBE", "2026-12-22T09:00:00Z")
    with pytest.raises(VerificationInvalid):
        VerificationRequest.from_document({"executionRef": "x"})
    with pytest.raises(VerificationInvalid):
        VerificationResult.from_document({"schema": "waooaw.verdict/v1"})


def test_the_contract_does_not_import_the_adapter_package() -> None:
    tree = ast.parse((ROOT / "src/agent-adapters/runtime_contract/verification.py").read_text(encoding="utf-8"))
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
    assert imported and not any("digital_marketing" in name for name in imported)


def test_the_outcome_proof_instance_answers_in_the_common_shape_without_changing_the_proof() -> None:
    now = hours(4)
    verified = OutcomeProofVerifier(lambda request: evidence(later=(observation(APPROVED, hours(3), "obs_2"),)), lambda: now)
    assert isinstance(verified, VerifyingCapability)
    answer = verified.verify(REQUEST)
    assert (
        answer.verdict == "VERIFIED"
        and answer.evidence_refs == ("obs_1", "obs_2")
        and answer.observed_at == "2026-12-21T12:00:00Z"
    )
    assert gate.complete_on_result(answer.to_document()).completed
    unchanged = OutcomeProofVerifier(lambda request: evidence(later=(observation(ORIGINAL, hours(3), "obs_2"),)), lambda: now)
    assert unchanged.verify(REQUEST).verdict == "INDETERMINATE"
    assert not gate.complete_on_result(unchanged.verify(REQUEST).to_document()).completed


def test_no_evidence_or_refused_evidence_is_indeterminate_never_a_guess() -> None:
    def refuse(request: VerificationRequest) -> None:
        raise EvidenceError("refused")

    assert OutcomeProofVerifier(lambda request: None, lambda: hours(4)).verify(REQUEST).verdict == "INDETERMINATE"
    assert OutcomeProofVerifier(refuse, lambda: hours(4)).verify(REQUEST).verdict == "INDETERMINATE"
    # The five values of the outcome proof are the ones the instance can answer with.
    assert {item.value for item in Verdict} == set(contract.VERDICTS)
