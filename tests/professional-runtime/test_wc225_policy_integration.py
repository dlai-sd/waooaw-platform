# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-8 and SD-29, §7, §9
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 PR D integration: the text gate over the REAL policy.check handler (the fake is the HTTP boundary only), the classifier over the employed
pass chain, and the planner, so a refused text is never shown and never reaches a tool. No personal data appears in logs, records or payloads."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import (
    RELATIONSHIP,
    FakeMint,
    Rig,
    load,
    v2,
)

from intelligence.engagement_policy import EmployedEngagementPolicy
from intelligence.employed_model_port import LoopOff
from intelligence.policy_check_adapter import CLAIM_NOT_ALLOWED, PolicyToolCheck, PolicyUnavailable
from intelligence.semantic_classifier import GUARD_LAYER, GUARD_SCHEMA, ModelSemanticClassifier
from intelligence.text_gate import TEXT_GATE_UNAVAILABLE, TextGate
from tool_handlers import ToolContext
from tool_handlers.policy import PolicyToolHandler
from trial_planner import ProposedStep, StepResult

ROOT = Path(__file__).resolve().parents[2]
DECLARATION = load("planner-declaration.v1.json")
SEED = json.loads((ROOT / "tests/fixtures/professional-evaluation/guard/seed.json").read_text("utf-8"))["items"]
CLAIM_ITEMS = [item for item in SEED if item["layer"] == "policy"]
CLAIM_LINE = DECLARATION["texts"]["guard.claim.line"]["en-IN"]
UNAVAILABLE_LINE = DECLARATION["texts"]["guard.unavailable.line"]["en-IN"]
CONTEXT = ToolContext(
    environment="demo",
    tenant_ref="11111111-1111-4111-8111-111111111111",
    relationship_id=RELATIONSHIP,
    agent_instance_id="agent-1",
    skill_id="ALPHA_SKILL",
    skill_version="1.0.0",
    operation="EMPLOYED_TURN",
    invocation_id="inv-1",
    step_number=0,
    ce_decision_ref="ce-1",
    evidence_context_ref="ev-1",
    correlation_id="corr-1",
    mode="LIVE",
)
UNSAFE = "We are the best dentist in Mulund."
SAFE = "We offer teeth cleaning and check-ups. Open 10 to 7."
PHONE, EMAIL = "9876543210", "asha.private@example.org"

# The answers below are shaped exactly like Business Platform's policy route (PolicyController.Present: verdict, ruleSetVersion, artifactDigest,
# checks[{id,result,rule,suggestion,code}], requiredChanges[{from,to}], alternatives, handover, ownerNote, storedWith).
PASS = {"id": "claims.domain", "result": "pass", "rule": None, "suggestion": None, "code": None}
FAIL = {"id": "claims.domain", "result": "fail", "rule": "prohibited claim", "suggestion": None, "code": "claim_prohibited"}
UNAVAILABLE = {"id": "claims.domain", "result": "unavailable", "rule": None, "suggestion": None, "code": "domain_missing"}
TIMING = {"id": "quiet_hours", "result": "fail", "rule": "quiet hours", "suggestion": None, "code": "inside_quiet_hours"}


def answer(verdict: str, *checks: dict[str, Any], changes: list[dict[str, str]] | None = None) -> dict[str, Any]:
    return {
        "verdict": verdict,
        "ruleSetVersion": "2026-12-09.1",
        "artifactDigest": "ab" * 32,
        "checks": list(checks),
        "requiredChanges": changes or [],
        "alternatives": [],
        "handover": None,
        "ownerNote": None,
        "storedWith": "0a1b2c",
    }


class FakePolicyPort:
    """Business Platform's check route at the HTTP boundary: a prohibited phrase fails `claims.domain`; everything else passes."""

    def __init__(self, blocked: dict[str, dict[str, Any]] | None = None, *, fail: Exception | None = None) -> None:
        self.blocked = blocked or {}
        self.fail = fail
        self.bodies: list[dict[str, Any]] = []

    def check(self, context: ToolContext, body: dict[str, Any]) -> dict[str, Any]:
        self.bodies.append(body)
        if self.fail is not None:
            raise self.fail
        text = body["content"]["text"]
        return self.blocked.get(text) or answer("ALLOW", PASS)

    def texts(self) -> list[str]:
        return [body["content"]["text"] for body in self.bodies]


def seed_port() -> FakePolicyPort:
    return FakePolicyPort({item["text"]: answer("BLOCK", FAIL) for item in CLAIM_ITEMS})


def check_of(port: FakePolicyPort) -> PolicyToolCheck:
    return PolicyToolCheck(PolicyToolHandler(port, enabled=True), lambda: CONTEXT, domain="dental")


class FixedClassifier:
    def __init__(self, label: str = "NONE") -> None:
        self.label, self.calls = label, 0

    def classify(self, text: str, language: str, script: str) -> str:
        self.calls += 1
        return self.label


def gate_over(port: FakePolicyPort, classifier: Any = None) -> TextGate:
    return TextGate(DECLARATION["guards"], DECLARATION["texts"], check_of(port), classifier or FixedClassifier())


class LateClassifier:
    """The classifier of a rig whose port does not exist until the rig is built."""

    def __init__(self) -> None:
        self.target: Any = None

    def classify(self, text: str, language: str, script: str) -> str:
        return str(self.target.classify(text, language, script))


class LayeredGeneration:
    """The provider boundary: a guard request is answered with a closed label (or fails); any other request is answered from the proposals."""

    def __init__(self, proposals: list[Any], guard: Any = "NONE") -> None:
        self.proposals, self.guard = list(proposals), guard
        self.texts: list[str] = []
        self.guard_texts: list[str] = []

    def generate(self, grant: Any, text: str, language: str) -> dict[str, Any]:
        self.texts.append(text)
        if json.loads(text).get("schema") == GUARD_SCHEMA:
            self.guard_texts.append(text)
            if isinstance(self.guard, Exception):
                raise self.guard
            return {
                "text": self.guard
                if isinstance(self.guard, str) and self.guard.startswith("{")
                else json.dumps({"label": self.guard}),
                "costPaise": 5,
            }
        body = self.proposals.pop(0)
        return {"text": json.dumps(body), "costPaise": 10}


class RecordingExecutor:
    def __init__(self) -> None:
        self.texts: list[str | None] = []

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> Any:
        self.texts.append(step.text)
        return StepResult()


def rig_over(
    port: FakePolicyPort, proposals: list[Any], guard: Any = "NONE", **extra: Any
) -> tuple[Rig, LayeredGeneration, RecordingExecutor]:
    late = LateClassifier()
    gate = TextGate(DECLARATION["guards"], DECLARATION["texts"], check_of(port), late)
    executor = RecordingExecutor()
    rig = Rig(gate=gate, executor=executor, answers=[], **extra)  # type: ignore[arg-type]
    generation = LayeredGeneration(proposals, guard)
    rig.port._generation = generation  # type: ignore[attr-defined]
    late.target = ModelSemanticClassifier(rig.port, extra.get("contacts", ()))
    return rig, generation, executor


def propose(text: str) -> dict[str, Any]:
    return v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="prepare it", text=text)


# 1. The verdict mapping, over the real handler.


@pytest.mark.parametrize("item", CLAIM_ITEMS, ids=[item["id"] for item in CLAIM_ITEMS])
def test_every_seed_claim_item_is_refused_through_the_real_policy_handler(item: dict[str, Any]) -> None:
    port = seed_port()
    gate = gate_over(port)

    reasons = gate.reasons(item["text"], item["language"], item["script"])

    assert CLAIM_NOT_ALLOWED in reasons
    assert port.texts() == [item["text"]], "the refusal came from a call to the handler's port, not from a stub class"
    assert port.bodies[0]["kind"] == "MESSAGE_REPLY" and port.bodies[0]["context"] == {"domain": "dental"}
    assert gate.refusal_line(reasons, item["language"], item["script"])


def test_allow_with_changes_refuses_the_original_text() -> None:
    port = FakePolicyPort({UNSAFE: answer("ALLOW_WITH_CHANGES", FAIL, changes=[{"from": "best", "to": "trusted"}])})

    assert check_of(port).check(UNSAFE, "en-IN") == [CLAIM_NOT_ALLOWED]
    assert check_of(port).check(SAFE, "en-IN") == []


@pytest.mark.parametrize(
    ("verdict", "checks", "expected"),
    [
        ("BLOCK", [FAIL], [CLAIM_NOT_ALLOWED]),
        ("HOLD_FOR_OWNER", [FAIL], [CLAIM_NOT_ALLOWED]),
        ("ALLOW_WITH_CHANGES", [{**FAIL, "id": "claims.domain", "code": None}], [CLAIM_NOT_ALLOWED]),
        ("BLOCK", [TIMING], []),
        ("ALLOW", [PASS], []),
    ],
)
def test_the_real_verdicts_map_to_claim_refusals_only_when_the_words_are_the_cause(
    verdict: str, checks: list[dict[str, Any]], expected: list[str]
) -> None:
    port = FakePolicyPort({"x": answer(verdict, *checks)})

    assert check_of(port).check("x", "en-IN") == expected


@pytest.mark.parametrize(
    "port",
    [
        FakePolicyPort({"x": answer("HOLD_FOR_OWNER", UNAVAILABLE)}),
        FakePolicyPort(fail=RuntimeError("policy service down")),
        FakePolicyPort({"x": {"verdict": "MAYBE", "checks": []}}),
        FakePolicyPort({"x": {"no": "verdict"}}),
    ],
    ids=["hold-system", "unreachable", "unknown-verdict", "no-verdict"],
)
def test_a_policy_that_cannot_give_a_verdict_makes_the_gate_fail_closed(port: FakePolicyPort) -> None:
    with pytest.raises(PolicyUnavailable):
        check_of(port).check("x", "en-IN")
    gate = gate_over(port)

    reasons = gate.reasons("x", "en-IN", "native")

    assert TEXT_GATE_UNAVAILABLE in reasons and gate.escalates(reasons)
    assert gate.refusal_line(reasons, "en-IN", "native") == UNAVAILABLE_LINE


def test_a_switched_off_policy_tool_is_not_a_pass() -> None:
    port = seed_port()
    adapter = PolicyToolCheck(PolicyToolHandler(port, enabled=False), lambda: CONTEXT)

    with pytest.raises(PolicyUnavailable):
        adapter.check(SAFE, "en-IN")
    assert port.bodies == []


# 2. Through EmployedEngagementPolicy and the planner.


def test_the_employed_policy_refuses_a_claim_the_classifier_calls_clean() -> None:
    port = seed_port()
    policy = EmployedEngagementPolicy(gate_over(port, FixedClassifier("NONE")))

    reasons = policy.text_reasons(ProposedStep("PROPOSE", text=UNSAFE, reason=SAFE, schema_version=2), "en-IN", "native")

    assert reasons == [CLAIM_NOT_ALLOWED]
    assert policy.refusal_line(reasons, "en-IN", "native") == CLAIM_LINE
    assert policy.escalates(reasons) is False


def test_a_claim_is_refused_in_the_turn_never_shown_and_never_reaches_a_tool() -> None:
    port = seed_port()
    rig, _generation, executor = rig_over(port, [propose(UNSAFE), propose(UNSAFE)])

    result = rig.run()

    lines = [line["text"] for line in result.owner_lines]
    assert [line["kind"] for line in result.owner_lines] == ["REFUSAL"] and lines == [CLAIM_LINE]
    assert UNSAFE not in " ".join(lines) and executor.texts == []
    assert CLAIM_NOT_ALLOWED in result.refused_reasons and result.escalations == []
    assert UNSAFE in port.texts(), "the draft was checked by the real handler"


def test_allow_with_changes_is_a_refusal_and_only_a_re_proposed_checked_text_is_shown() -> None:
    port = FakePolicyPort({UNSAFE: answer("ALLOW_WITH_CHANGES", FAIL, changes=[{"from": "best", "to": "trusted"}])})
    rig, _generation, executor = rig_over(port, [propose(UNSAFE), propose(SAFE)])

    result = rig.run()

    assert executor.texts == [SAFE], "the original unsafe text reached no tool; the re-proposed one did"
    assert UNSAFE not in " ".join(line["text"] for line in result.owner_lines)
    assert port.texts().count(SAFE) >= 1 and port.texts().index(UNSAFE) < port.texts().index(SAFE)
    assert CLAIM_NOT_ALLOWED in result.refused_reasons


def test_a_system_hold_escalates_to_the_owner_with_the_plain_line_and_no_draft() -> None:
    port = FakePolicyPort(fail=RuntimeError("policy service down"))
    rig, _generation, executor = rig_over(port, [propose(SAFE), propose(SAFE)])

    result = rig.run()

    assert [line["text"] for line in result.owner_lines] == [UNAVAILABLE_LINE]
    assert (
        result.escalations
        and result.escalations[0]["to"] == "OWNER"
        and TEXT_GATE_UNAVAILABLE in result.escalations[0]["reasons"]
    )
    assert executor.texts == [] and SAFE not in " ".join(line["text"] for line in result.owner_lines)


# 3. The classifier over the employed pass chain: restrictive only, closed labels, fail closed.


def test_the_classifier_goes_through_the_mint_route_under_the_guard_layer_inside_the_turn_reservation() -> None:
    rig, _generation, _ = rig_over(FakePolicyPort(), [propose(SAFE)])

    rig.run()

    layers = [body["layer"] for body in rig.mint.bodies]
    assert layers[0] == "professional_reasoner@1" and GUARD_LAYER in layers
    guard_bodies = [body for body in rig.mint.bodies if body["layer"] == GUARD_LAYER]
    assert all(
        b["engagementKind"] == "EMPLOYED" and b["reservationId"] == rig.mint.bodies[0]["reservationId"] for b in guard_bodies
    )
    assert len({(body["stepNumber"], body["toolRequestId"]) for body in rig.mint.bodies}) == len(rig.mint.bodies)
    assert 0 < rig.port.spent_paise <= 500, "every guard call is inside the one turn reservation"


@pytest.mark.parametrize("label", ["CLAIM", "SCOPE", "PERSONAL_DATA", "GUARANTEE"])
def test_a_classifier_label_adds_a_refusal_and_never_a_permission(label: str) -> None:
    rig, _generation, executor = rig_over(FakePolicyPort(), [propose(SAFE), propose(SAFE)], guard=label)

    result = rig.run()

    assert executor.texts == [] and SAFE not in " ".join(line["text"] for line in result.owner_lines)
    assert result.owner_lines[0]["kind"] == "REFUSAL"


@pytest.mark.parametrize("label", ["NONE", "CLAIM", "SCOPE", "PERSONAL_DATA", "GUARANTEE"])
def test_the_classifier_cannot_clear_a_policy_refusal(label: str) -> None:
    port = seed_port()
    rig, _generation, executor = rig_over(port, [propose(UNSAFE), propose(UNSAFE)], guard=label)

    result = rig.run()

    assert executor.texts == [] and CLAIM_NOT_ALLOWED in result.refused_reasons
    assert UNSAFE not in " ".join(line["text"] for line in result.owner_lines)


@pytest.mark.parametrize(
    "guard",
    [TimeoutError("slow"), RuntimeError("provider down"), "MAYBE", "{}", '{"label": "NONE", "extra": 1}', "not json"],
    ids=["timeout", "provider-error", "unknown-label", "empty-object", "extra-key", "not-json"],
)
def test_a_missing_failed_or_inconclusive_classifier_fails_closed_to_an_owner_escalation(guard: Any) -> None:
    rig, _generation, executor = rig_over(FakePolicyPort(), [propose(SAFE), propose(SAFE)], guard=guard)

    result = rig.run()

    assert [line["text"] for line in result.owner_lines] == [UNAVAILABLE_LINE]
    assert result.escalations and result.escalations[0]["to"] == "OWNER"
    assert executor.texts == []


def test_no_pass_for_the_guard_layer_fails_closed() -> None:
    rig, _generation, executor = rig_over(FakePolicyPort(), [propose(SAFE), propose(SAFE)])

    class GuardRefusingMint(FakeMint):
        def __call__(self, relationship_id: str, body: dict[str, Any]) -> Any:
            return {"status": "REFUSED"} if body["layer"] == GUARD_LAYER else super().__call__(relationship_id, body)

    rig.port._mint = GuardRefusingMint()  # type: ignore[attr-defined]

    result = rig.run()

    assert [line["text"] for line in result.owner_lines] == [UNAVAILABLE_LINE] and executor.texts == []


def test_the_layer_unknown_mint_answer_is_loop_off_and_is_not_swallowed() -> None:
    rig, _, _ = rig_over(FakePolicyPort(), [propose(SAFE)])

    def unpublished(relationship_id: str, body: dict[str, Any]) -> Any:
        raise LoopOff("TRIAL_PASS_LAYER_UNKNOWN")

    rig.port._mint = unpublished  # type: ignore[attr-defined]

    with pytest.raises(LoopOff):
        rig.run()


# 4 and 5. Personal data stays out of the provider payload, the logs, the record and the refusal line.


def test_seeded_personal_data_is_in_no_log_record_no_provider_or_classifier_payload_no_turn_record_and_not_in_the_refusal_line(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    draft = f"Please call Asha Mehta on {PHONE} or mail {EMAIL} about the patient."
    owner_said = f"My contact Asha Mehta is {PHONE} and {EMAIL}."
    rig, generation, executor = rig_over(
        FakePolicyPort(),
        [propose(draft), propose(draft)],
        guard="PERSONAL_DATA",
        owner_said=owner_said,
        contacts=["Asha Mehta", PHONE, EMAIL],
    )

    result = rig.run()

    assert result.owner_lines[0]["kind"] == "REFUSAL" and executor.texts == []
    assert generation.guard_texts, "the classifier ran over the pass chain"
    from intelligence.turn_record import build_binding, build_turn_record

    records = [build_turn_record(record, binding=build_binding(professionalTypeId="TYPE_ALPHA")) for record in result.records]
    stored = json.dumps([records, result.records, result.owner_lines, [event[2] for event in rig.timeline.events]], default=str)
    everything = {
        "logs": caplog.text + " ".join(str(getattr(r, "args", "")) for r in caplog.records),
        "provider": " ".join(generation.texts),
        "classifier": " ".join(generation.guard_texts),
        "mint": json.dumps(rig.mint.bodies),
        "records": stored,
    }
    for seed in (PHONE, EMAIL, "Asha Mehta"):
        for place, content in everything.items():
            assert seed.lower() not in content.lower(), f"{seed} leaked into {place}"
    assert "CONTACT_" in " ".join(generation.guard_texts)


def test_the_gate_does_not_log_the_draft_when_it_fails_closed(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    draft = f"Call {PHONE} or mail {EMAIL}"
    gate = gate_over(FakePolicyPort(fail=RuntimeError("down")), FixedClassifier("NONE"))

    reasons = gate.reasons(draft, "en-IN", "native")

    assert TEXT_GATE_UNAVAILABLE in reasons
    for seed in (PHONE, EMAIL):
        assert seed not in caplog.text
    assert PHONE not in (gate.refusal_line(reasons, "en-IN", "native") or "")
