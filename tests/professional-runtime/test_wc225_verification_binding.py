# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (759-R05)
# Constitutional basis: C-059 (Implementation Traceability)
"""759-R05: a step completes only on the bound, VERIFIED, evidence-bearing result for its own claim. The closed `waooaw.verdict/v1` result carries no
reference, so the runtime binds correspondence at the call: a result is accepted only for the request just made."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from test_wc225_verification_after_execution import RAN, declaration, verdict_document

from intelligence.adapter_call import AdapterVerify
from intelligence.verification_gate import VERIFIED, BoundVerdict
from intelligence.verification_loop import verify_executions

CAPABILITY = "ALPHA_DRAFT"


def records(count: int = 2) -> list[dict[str, Any]]:
    return [
        {"stepIndex": index, "runId": "run", "action": "PROPOSE", "toolsCalled": RAN, "capability": {"capabilityId": CAPABILITY}}
        for index in range(count)
    ]


def refs(index: int) -> tuple[str, str]:
    return f"run:{index}:{CAPABILITY}", f"run:{index}"


def bound(index: int, verdict: str = VERIFIED, **changes: Any) -> BoundVerdict:
    claim, execution = refs(index)
    return BoundVerdict(claim, execution, verdict_document(verdict, **changes))


class Scripted:
    """A verify callable that answers each request from a prepared list, whatever was asked."""

    def __init__(self, *answers: Any) -> None:
        self.answers, self.requests = list(answers), []

    def __call__(self, request: Any) -> Any:
        self.requests.append(dict(request))
        return self.answers.pop(0)


def echo(request: Any) -> BoundVerdict:
    return BoundVerdict(request["claimRef"], request["executionRef"], verdict_document(VERIFIED))


def test_the_happy_path_completes_each_step_on_its_own_bound_result_and_records_ids_only() -> None:
    found = verify_executions(declaration(), records(), echo)
    for index in (0, 1):
        claim, execution = refs(index)
        assert found[index].completed is True and found[index].verdict == VERIFIED
        assert found[index].slot["claimRef"] == claim and found[index].slot["executionRef"] == execution
        assert found[index].slot["evidenceRefs"] == ["obs-1"] and "page shows" not in repr(found[index].slot)


def test_an_unrelated_verified_result_without_a_reference_completes_nothing() -> None:
    found = verify_executions(declaration(), records(1), Scripted(verdict_document(VERIFIED)))
    assert found[0].completed is False and found[0].verdict == "INDETERMINATE"
    assert found[0].slot["evidenceRefs"] == [] and found[0].slot["claimRef"] == refs(0)[0]


def test_a_result_with_another_claim_or_execution_completes_nothing() -> None:
    other_claim = BoundVerdict("run:1:ALPHA_DRAFT", "run:0", verdict_document(VERIFIED))
    other_execution = BoundVerdict(refs(0)[0], "other-run:0", verdict_document(VERIFIED))
    for answer in (other_claim, other_execution):
        found = verify_executions(declaration(), records(1), Scripted(answer))
        assert found[0].completed is False and found[0].verdict == "INDETERMINATE"


def test_a_stale_result_for_an_earlier_step_does_not_complete_the_next_step() -> None:
    first = bound(0)
    found = verify_executions(declaration(), records(), Scripted(first, first))
    assert found[0].completed is True
    assert found[1].completed is False and found[1].verdict == "INDETERMINATE"


def test_a_cached_result_rewrapped_for_another_step_is_refused() -> None:
    document = verdict_document(VERIFIED)
    answers = (BoundVerdict(*refs(0), document), BoundVerdict(*refs(1), document))
    found = verify_executions(declaration(), records(), Scripted(*answers))
    assert found[0].completed is True and found[1].completed is False


def test_swapped_order_in_a_multi_step_run_completes_neither_step() -> None:
    found = verify_executions(declaration(), records(), Scripted(bound(1), bound(0)))
    assert [found[0].completed, found[1].completed] == [False, False]


def test_a_bound_result_that_is_not_verified_or_has_no_evidence_still_completes_nothing() -> None:
    assert verify_executions(declaration(), records(1), Scripted(bound(0, "NOT_VERIFIED")))[0].completed is False
    assert verify_executions(declaration(), records(1), Scripted(bound(0, evidenceRefs=[])))[0].completed is False


class Call:
    def __init__(self, answer: Any) -> None:
        self.answer = answer

    def run(self, capability: Any, payload: Any, idempotency_ref: str) -> Any:
        return self.answer


def adapter(answer: Any) -> AdapterVerify:
    decl = declaration()
    return AdapterVerify(decl, Call(answer))  # type: ignore[arg-type]


REQUEST = {"executionRef": "run:0", "capabilityId": "ALPHA_CHECK", "target": CAPABILITY, "claimRef": "run:0:ALPHA_DRAFT"}


def test_the_adapter_binds_its_result_to_the_request_and_refuses_an_echoed_other_reference() -> None:
    document = verdict_document(VERIFIED)
    answer = adapter({"verdict": document})(REQUEST)
    assert answer == BoundVerdict("run:0:ALPHA_DRAFT", "run:0", document)
    assert adapter({"verdict": document, "claimRef": "run:0:ALPHA_DRAFT"})(REQUEST) is not None
    assert adapter({"verdict": document, "claimRef": "run:9:ALPHA_DRAFT"})(REQUEST) is None
    assert adapter({"verdict": document, "executionRef": "run:9"})(REQUEST) is None
