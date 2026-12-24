# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052, AD-6)
# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 Story 6 R052: the verifying capability is an ordinary skill operation called through the adapter; the platform records the verdict, and a
step is complete only on VERIFIED. Trading reads a paper record back; the synthetic Tutor and Agriculture read fake connectors back."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_f_support import SUBJECT, VERIFIER, Executor, build, declaration, propose_then_wait, run

from intelligence.adapter_call import AdapterCall, AdapterVerify
from intelligence.verification_gate import VERDICTS, VERIFIED
from intelligence.verification_loop import verify_executions
from runtime_contract.verification import VerificationRequest
from trading.verifier import PaperReadback, PaperReadbackVerifier

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("wc225_readback", ROOT / "tests/fixtures/professional-intelligence/readback.py")
assert _spec is not None and _spec.loader is not None
readback = importlib.util.module_from_spec(_spec)
sys.modules["wc225_readback"] = readback
_spec.loader.exec_module(readback)

CLAIM = "run:0:ALPHA_DRAFT"


def request(claim: str = CLAIM) -> VerificationRequest:
    return VerificationRequest("run:0", VERIFIER, SUBJECT, claim)


class Records:
    def __init__(self, record: PaperReadback | None, *, fail: bool = False) -> None:
        self.record, self.fail, self.reads = record, fail, []

    def read(self, execution_ref: str) -> PaperReadback | None:
        self.reads.append(execution_ref)
        if self.fail:
            raise ConnectionError("down")
        return self.record


@pytest.mark.parametrize(
    ("record", "verdict"),
    [
        (PaperReadback("PAPER", "RECORDED", CLAIM, ("ev-1",)), "VERIFIED"),
        (PaperReadback("PAPER", "ABSENT", CLAIM), "NOT_VERIFIED"),
        (PaperReadback("PAPER", "UNCHANGED", CLAIM), "NO_CHANGE"),
        (PaperReadback("PAPER", "RECORDED", "other-claim"), "CONFLICTING"),
        (PaperReadback("LIVE", "RECORDED", CLAIM), "CONFLICTING"),
        (PaperReadback("PAPER", "WEIRD", CLAIM), "INDETERMINATE"),
        (None, "INDETERMINATE"),
    ],
    ids=["verified", "absent", "unchanged", "claim-differs", "not-paper", "unknown-state", "no-record"],
)
def test_the_trading_paper_readback_answers_one_of_the_five_verdicts(record: PaperReadback | None, verdict: str) -> None:
    result = PaperReadbackVerifier(Records(record)).verify(request())
    assert result.verdict == verdict and verdict in VERDICTS
    assert result.to_document()["schema"] == "waooaw.verdict/v1"


def test_an_unreadable_paper_record_is_indeterminate_never_verified() -> None:
    assert PaperReadbackVerifier(Records(None, fail=True)).verify(request()).verdict == "INDETERMINATE"


@pytest.mark.parametrize("connector_name", ["tutor_connector", "agriculture_connector"])
def test_the_synthetic_readbacks_answer_the_five_verdicts_against_their_fake_connectors(connector_name: str) -> None:
    connector = getattr(readback, connector_name)()
    verifier = readback.SimpleReadbackVerifier(connector)
    connector.records = {
        "run:0": {"state": "RECORDED", "claimRef": CLAIM, "evidenceRef": "ev-1"},
        "run:1": {"state": "ABSENT"},
        "run:2": {"state": "UNCHANGED"},
        "run:3": {"state": "RECORDED", "claimRef": "other"},
    }
    verdicts = [
        verifier.verify(VerificationRequest(ref, VERIFIER, SUBJECT, CLAIM)).verdict
        for ref in ("run:0", "run:1", "run:2", "run:3", "run:9")
    ]
    assert verdicts == ["VERIFIED", "NOT_VERIFIED", "NO_CHANGE", "CONFLICTING", "INDETERMINATE"]
    connector.fail = True
    assert verifier.verify(request()).verdict == "INDETERMINATE" and len(connector.reads) == 6


class Gateway:
    """The adapter gateway's `execute`, answering from a verifying capability and recording what it was sent."""

    def __init__(self, verifier: Any, *, stopped: bool = False) -> None:
        self.verifier, self.stopped, self.sent = verifier, stopped, []

    def execute(self, environment: str, activation: Any, envelope: Any, payload: dict[str, Any]) -> Any:
        self.sent.append((environment, activation, envelope, payload))
        if self.stopped:
            raise RuntimeError("ADAPTER_STOPPED")
        asked = VerificationRequest.from_document(payload["request"])
        return {"output": self.verifier.verify(asked).to_document()}


def adapter_verify(gateway: Gateway) -> AdapterVerify:
    from wc225_f_support import mandate

    return AdapterVerify(declaration(), AdapterCall(gateway, "demo", mandate(**_pinned()), "activation"))


def _pinned() -> dict[str, Any]:
    return {
        "professional_type": "SYNTHETIC_ALPHA",
        "admission_content_digest": "sha256:" + "c" * 64,
        "artifact_digest": "sha256:" + "d" * 64,
        "customer_contract_digest": "sha256:" + "e" * 64,
    }


def test_the_verifying_capability_is_called_through_the_adapter_and_its_result_is_returned_untouched() -> None:
    gateway = Gateway(PaperReadbackVerifier(Records(PaperReadback("PAPER", "RECORDED", CLAIM, ("ev-1",)))))

    answer = adapter_verify(gateway)(request().to_document()).result

    assert answer["verdict"] == VERIFIED and answer["evidenceRefs"] == ["ev-1"]
    environment, activation, envelope, payload = gateway.sent[0]
    assert (environment, activation) == ("demo", "activation")
    assert payload["operation"] == "CHECK" and envelope.skill_id == "ALPHA_SKILL" and envelope.mode == "LIVE"


def test_the_same_claim_asked_twice_carries_the_same_idempotency_key() -> None:
    gateway = Gateway(PaperReadbackVerifier(Records(PaperReadback("PAPER", "RECORDED", CLAIM))))
    verify = adapter_verify(gateway)
    verify(request().to_document())
    verify(request().to_document())
    verify(request("another-claim").to_document())
    keys = [envelope.idempotency_key for _, _, envelope, _ in gateway.sent]
    assert keys[0] == keys[1] != keys[2]


def test_a_refused_adapter_call_is_not_a_verdict() -> None:
    assert adapter_verify(Gateway(PaperReadbackVerifier(Records(None)), stopped=True))(request().to_document()) is None
    assert adapter_verify(Gateway(PaperReadbackVerifier(Records(None))))({"capabilityId": "UNKNOWN"}) is None


class EchoRecords:
    """A paper record that names the claim of whatever execution is asked about, in the state it was given (None: the platform holds none)."""

    def __init__(self, state: str | None) -> None:
        self.state = state

    def read(self, execution_ref: str) -> PaperReadback | None:
        return None if self.state is None else PaperReadback("PAPER", self.state, f"{execution_ref}:{SUBJECT}", ("ev-1",))


@pytest.mark.parametrize(
    ("state", "verdict"),
    [("RECORDED", "VERIFIED"), ("ABSENT", "NOT_VERIFIED"), (None, "INDETERMINATE")],
    ids=["verified", "absent", "no-record"],
)
def test_the_platform_records_the_verdict_and_completion_is_only_on_verified(state: str | None, verdict: str) -> None:
    decl = declaration()
    gateway = Gateway(PaperReadbackVerifier(EchoRecords(state)))
    runtime = build(
        decl,
        propose_then_wait(),
        executor=Executor(),
        verify_for=lambda mandate, execution_id: AdapterVerify(
            decl, AdapterCall(gateway, "demo", SimpleNamespace(**{**vars(mandate), **_pinned()}), "activation")
        ),
    )

    outcome = run(runtime)

    step = outcome.verifications[0]
    assert step.verdict == verdict and step.completed is (verdict == VERIFIED)
    assert outcome.turn_records[0]["verdict"]["verdict"] == verdict == outcome.turn_records[0]["verification"]
    assert gateway.sent[0][3]["request"]["capabilityId"] == VERIFIER


def test_a_verdict_over_a_matching_claim_completes_the_step_through_the_gate() -> None:
    decl = declaration()
    records = [
        {
            "stepIndex": 0,
            "runId": "run",
            "action": "PROPOSE",
            "toolsCalled": [{"tool": "t"}],
            "capability": {"capabilityId": SUBJECT},
        }
    ]
    gateway = Gateway(PaperReadbackVerifier(Records(PaperReadback("PAPER", "RECORDED", f"run:0:{SUBJECT}", ("ev-1",)))))
    found = verify_executions(decl, records, adapter_verify(gateway))
    assert found[0].completed is True and found[0].verdict == VERIFIED
