# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-23
# Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §4 (R052)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-23: after an execution the loop proposes the declared verifying capability and reads only its verdict result. A step is complete only
on VERIFIED; the model's words complete nothing; every other verdict is reported plainly; the platform, not the loop, writes the verdict."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_wc225_dispatch_loop import Client, Generation, Policy, Store, reservation, runtime_body
from wc225_e_support import ERig, propose
from wc225_support import NOW, TOOLS, FakeDeclarations, FakeMint, synthetic_document, v2

from intelligence.employed_runtime import EmployedLoopRuntime
from intelligence.verification_gate import MEANINGS, VERDICT_SCHEMA, VERDICTS, VERIFIED, BoundVerdict
from intelligence.verification_loop import executed_capability, verify_executions
from intelligence.wiring import admitted_from_mandate
from planner_declaration import PlannerDeclaration
from trial_planner import StepResult
from trial_planner_runtime import TenantScope
from trial_ports import PlannerContext
from trial_replay import InMemoryChase, InMemoryFacts, InMemoryObservationPort, InMemoryTimeline, StaticContexts

VERIFIER = "ALPHA_CHECK"
RAN = [{"tool": "observe.read", "source": "own_page", "outcome": "OK"}]


def declaration(*, verifier: bool = True) -> PlannerDeclaration:
    document = synthetic_document("ALPHA")
    if verifier:
        document["capabilities"].append(
            {
                "capabilityId": VERIFIER,
                "skillId": "ALPHA_SKILL",
                "skillVersion": "1.0.0",
                "operation": "CHECK",
                "actions": ["OBSERVE"],
                "trialSafe": False,
                "requires": [],
                "verifies": "ALPHA_DRAFT",
            }
        )
    return PlannerDeclaration.from_document(document, FakeDeclarations({**TOOLS, "CHECK": {"observe.read": True}}))


def verdict_document(verdict: str, **changes: Any) -> dict[str, Any]:
    return {
        "schema": VERDICT_SCHEMA,
        "verdict": verdict,
        "observedAt": "2026-12-22T09:00:00Z",
        "evidenceRefs": ["obs-1"],
        "note": "The page shows the new line.",
        **changes,
    }


class Executor:
    def __init__(self, tools: list[dict[str, Any]] | None = None) -> None:
        self.tools, self.calls = RAN if tools is None else tools, 0

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> StepResult:
        self.calls += 1
        return StepResult(tools_called=list(self.tools))


class Verifier:
    def __init__(self, answer: Any) -> None:
        self.answer, self.requests = answer, []

    def __call__(self, request: Any) -> Any:
        self.requests.append(dict(request))
        if isinstance(self.answer, Exception):
            raise self.answer
        return BoundVerdict(request["claimRef"], request["executionRef"], self.answer)


def executed(
    decl: PlannerDeclaration, *, reason: str = "This is the next useful step.", tools: list[dict[str, Any]] | None = None
) -> Any:
    rig = ERig(lambda request: propose("ALPHA_DRAFT", reason=reason), declaration=decl, executor=Executor(tools))
    return rig.run()


# The verdict decides completion, for each of the five values.


@pytest.mark.parametrize("verdict", VERDICTS)
def test_a_step_completes_only_on_verified_and_every_other_verdict_is_reported_plainly(verdict: str) -> None:
    decl = declaration()
    result = executed(decl)
    verifier = Verifier(verdict_document(verdict))

    found = verify_executions(decl, result.records, verifier)

    assert list(found) == [0] and found[0].completed is (verdict == VERIFIED)
    assert found[0].verdict == verdict and found[0].line == MEANINGS[verdict]
    assert found[0].slot["verdict"] == verdict and found[0].slot["evidenceRefs"] == ["obs-1"]
    assert found[0].slot["noteDigest"].startswith("sha256:") and "page shows" not in repr(found[0].slot)
    assert verifier.requests == [
        {
            "executionRef": f"{result.run_id}:0",
            "capabilityId": VERIFIER,
            "target": "ALPHA_DRAFT",
            "claimRef": f"{result.run_id}:0:ALPHA_DRAFT",
        }
    ]


def test_the_model_words_never_complete_a_step() -> None:
    decl = declaration()
    claim = "Done and verified: the post is live and checked."
    result = executed(decl, reason=claim)
    assert claim in [line["text"] for line in result.owner_lines]
    for verifier in (None, Verifier(None), Verifier(RuntimeError("down"))):
        found = verify_executions(decl, result.records, verifier)
        assert found[0].completed is False and found[0].verdict == "INDETERMINATE"


@pytest.mark.parametrize(
    "answer",
    [
        verdict_document("VERIFIED", extra="done"),
        verdict_document("VERIFIED", schema="waooaw.verdict/v0"),
        verdict_document("DONE"),
        verdict_document("VERIFIED", evidenceRefs="obs-1"),
        "VERIFIED",
        {"verdict": "VERIFIED"},
    ],
    ids=["extra-key", "wrong-schema", "unknown-value", "refs-not-a-list", "bare-word", "no-schema"],
)
def test_a_result_that_is_not_a_verdict_document_completes_nothing(answer: Any) -> None:
    decl = declaration()
    found = verify_executions(decl, executed(decl).records, Verifier(answer))
    assert found[0].completed is False and found[0].verdict == "INDETERMINATE"


def test_a_verifier_that_is_not_offered_is_not_asked() -> None:
    decl = declaration()
    verifier = Verifier(verdict_document("VERIFIED"))
    found = verify_executions(decl, executed(decl).records, verifier, offered=["ALPHA_DRAFT"])
    assert verifier.requests == [] and found[0].completed is False and found[0].verdict == "INDETERMINATE"


def test_only_an_executed_step_with_a_declared_verifier_is_verified() -> None:
    decl = declaration()
    verifier = Verifier(verdict_document("VERIFIED"))
    assert verify_executions(decl, executed(decl, tools=[]).records, verifier) == {}
    assert verify_executions(declaration(verifier=False), executed(declaration(verifier=False)).records, verifier) == {}
    assert verifier.requests == []
    assert executed_capability({"action": "WAIT", "toolsCalled": RAN, "capability": {"capabilityId": "ALPHA_DRAFT"}}) is None
    assert executed_capability({"action": "PROPOSE", "stop": {"reason": "X"}, "toolsCalled": RAN}) is None


def test_the_loop_runs_no_executor_for_the_verification_and_writes_no_verdict() -> None:
    decl = declaration()
    rig = ERig(lambda request: propose("ALPHA_DRAFT"), declaration=decl, executor=Executor())
    result = rig.run()
    assert rig.executor.calls == 1 and "verdict" not in result.records[0]
    verify_executions(decl, result.records, Verifier(verdict_document("VERIFIED")))
    assert rig.executor.calls == 1


# The runtime: the verdict is written into the turn record by the platform and the plain line reaches the owner.


def loop_runtime(decl: PlannerDeclaration, verify: Any, executor: Executor) -> EmployedLoopRuntime:
    facts = InMemoryFacts({"public_observation_notice": True})
    return EmployedLoopRuntime(
        declaration=decl,
        scope=TenantScope(),
        client=Client(),
        facts=facts,
        timeline=InMemoryTimeline(),
        store=Store(),
        chase=InMemoryChase(),
        observation=InMemoryObservationPort({}, facts),
        contexts=StaticContexts(PlannerContext()),
        mint=FakeMint(),
        generation=Generation([v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="prepare it", text="We offer check-ups.")]),
        policy_port=Policy(),
        estimator=lambda _text: 50,
        enabled=lambda: True,
        environment="demo",
        admitted=admitted_from_mandate,
        verify=verify,
        executor=executor,
    )


def run_turn(verify: Any) -> Any:
    decl = declaration()
    return loop_runtime(decl, verify, Executor()).run(runtime_body(), reservation(), uuid.uuid4(), NOW), decl


@pytest.mark.parametrize("verdict", VERDICTS)
def test_the_platform_records_the_verdict_in_the_turn_record_and_tells_the_owner(verdict: str) -> None:
    outcome, _ = run_turn(Verifier(verdict_document(verdict)))
    record = outcome.turn_records[0]
    assert record["verdict"]["verdict"] == verdict and record["verification"] == verdict
    assert outcome.verifications[0].completed is (verdict == VERIFIED)
    assert MEANINGS[verdict] in outcome.lines
    assert "page shows" not in repr(record)


def test_a_verifier_that_fails_is_recorded_as_not_determined_and_nothing_raises() -> None:
    outcome, _ = run_turn(Verifier(RuntimeError("down")))
    assert outcome.turn_records[0]["verdict"]["verdict"] == "INDETERMINATE" and outcome.verifications[0].completed is False


def test_with_no_verifier_wired_nothing_is_verified_and_the_record_slot_stays_empty() -> None:
    outcome, _ = run_turn(None)
    assert outcome.verifications[0].completed is False and outcome.turn_records[0]["verdict"]["verdict"] == "INDETERMINATE"


def test_a_turn_without_a_declared_verifier_is_unchanged() -> None:
    decl = declaration(verifier=False)
    outcome = loop_runtime(decl, None, Executor()).run(runtime_body(), reservation(), uuid.uuid4(), NOW)
    assert outcome.verifications == {} and outcome.turn_records[0]["verdict"] is None


@pytest.mark.parametrize(
    "changes",
    [
        {"evidenceRefs": []},
        {"evidenceRefs": [" "]},
        {"observedAt": ""},
        {"observedAt": "yesterday"},
        {"observedAt": "2026-12-22T09:00:00"},
        {"observedAt": None},
        {"observedAt": "2999-01-01T00:00:00Z"},
    ],
)
def test_a_verified_verdict_without_evidence_or_a_valid_observation_completes_nothing(changes: dict[str, Any]) -> None:
    from intelligence.verification_gate import INDETERMINATE, complete_on_result

    completion = complete_on_result(verdict_document("VERIFIED", **changes))
    assert not completion.completed and completion.verdict == INDETERMINATE and completion.evidence_refs == ()
    assert complete_on_result(verdict_document("VERIFIED")).completed


def test_a_registered_proposal_is_not_an_execution_and_is_never_verified() -> None:
    registered = [{"tool": "proposal.register", "outcome": "REGISTERED"}]
    refused = [{"tool": "proposal.register", "outcome": "REFUSED"}]
    capability = {"capabilityId": "ALPHA_DRAFT"}
    assert executed_capability({"action": "PROPOSE", "toolsCalled": registered, "capability": capability}) is None
    assert executed_capability({"action": "PROPOSE", "toolsCalled": refused, "capability": capability}) is None
    assert executed_capability({"action": "PROPOSE", "toolsCalled": RAN, "capability": capability}) == "ALPHA_DRAFT"
    decl = declaration()
    verifier = Verifier(verdict_document("VERIFIED"))
    assert verify_executions(decl, executed(decl, tools=registered).records, verifier) == {} and verifier.requests == []
