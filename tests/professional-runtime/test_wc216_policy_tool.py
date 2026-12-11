# Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §5.1, §5.2, §7, §8 (PolicyToolHandler)
# Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R001 and WC216-R015 (the runtime half: a policy service that cannot answer is a system hold)
# constitutional_basis: C-023, C-062, C-063
"""The `policy.check` tool: Business Platform's verdict passes through; anything less than a verdict is a system hold, never an allow."""

from __future__ import annotations

from typing import Any

import pytest

from tool_catalogue import ToolCatalogue
from tool_handlers import ToolContext
from tool_handlers.policy import PolicyToolHandler

CONTEXT = ToolContext(
    environment="demo",
    tenant_ref="11111111-1111-4111-8111-111111111111",
    relationship_id="22222222-2222-4222-8222-222222222222",
    agent_instance_id="agent-1",
    skill_id="CONTENT_DRAFTING",
    skill_version="1.0.0",
    operation="draft_post",
    invocation_id="inv-7",
    step_number=2,
    ce_decision_ref="ce-1",
    evidence_context_ref="ev-1",
    correlation_id="corr-1",
    mode="LIVE",
)
REQUEST = {
    "id": "t1",
    "tool": "policy.check",
    "args": {
        "kind": "MESSAGE_REPLY",
        "channel": "whatsapp",
        "contactId": "c_meera",
        "content": {"language": "en-IN", "text": "Hi Meera, a look made for your day."},
        "context": {"domain": "beauty_artist"},
    },
}


class FakePort:
    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer = answer
        self.bodies: list[dict[str, Any]] = []

    def check(self, context: ToolContext, body: dict[str, Any]) -> dict[str, Any]:
        self.bodies.append(body)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def verdict(name: str, *checks: dict[str, Any]) -> dict[str, Any]:
    return {
        "verdict": name,
        "ruleSetVersion": "2026-12-09.1",
        "artifactDigest": "ab" * 32,
        "checks": list(checks),
        "requiredChanges": [],
        "alternatives": [],
        "handover": None,
    }


def test_the_arguments_of_the_tool_are_the_ones_the_catalogue_allows() -> None:
    ToolCatalogue().validate(REQUEST)


def test_an_allow_passes_through_with_its_rule_set_version_and_the_request_is_bound_to_the_call() -> None:
    port = FakePort(verdict("ALLOW", {"id": "claims.domain", "result": "pass"}))
    outcome = PolicyToolHandler(port, enabled=True).handle(CONTEXT, REQUEST)
    assert (outcome.status, outcome.data["verdict"], outcome.data["ruleSetVersion"]) == ("OK", "ALLOW", "2026-12-09.1")
    body = port.bodies[0]
    assert (body["tenantId"], body["relationshipId"], body["kind"], body["channel"], body["contactId"]) == (
        CONTEXT.tenant_ref,
        CONTEXT.relationship_id,
        "MESSAGE_REPLY",
        "whatsapp",
        "c_meera",
    )
    assert body["requestId"] == "inv-7:2:t1"  # one verdict, one request: it cannot be reused for another (GI-R023)
    assert "when" not in body and "artifactDigest" not in body  # the platform's clock and the platform's digest


def test_a_verdict_that_asks_for_changes_or_holds_for_the_owner_is_returned_as_it_is() -> None:
    changes = verdict("ALLOW_WITH_CHANGES", {"id": "claims.domain", "result": "fail", "rule": "no guaranteed results"})
    changes["requiredChanges"] = [{"from": "Guaranteed glow", "to": "A look made for your day"}]
    outcome = PolicyToolHandler(FakePort(changes), enabled=True).handle(CONTEXT, REQUEST)
    assert (
        outcome.data["verdict"] == "ALLOW_WITH_CHANGES" and outcome.data["requiredChanges"][0]["to"] == "A look made for your day"
    )
    held = PolicyToolHandler(FakePort(verdict("HOLD_FOR_OWNER", {"id": "offer.terms", "result": "fail"})), enabled=True).handle(
        CONTEXT, REQUEST
    )
    assert held.data["verdict"] == "HOLD_FOR_OWNER" and "systemHold" not in held.data


def test_when_the_service_cannot_answer_the_verdict_is_a_system_hold_and_never_an_allow() -> None:
    """WC216-R001, WC216-R015: unreachable, refused, malformed or unknown all end the same way."""
    for answer in (RuntimeError("down"), {"verdict": "MAYBE"}, {}, {"verdict": "HOLD_SYSTEM"}):
        outcome = PolicyToolHandler(FakePort(answer), enabled=True).handle(CONTEXT, REQUEST)
        assert outcome.status == "OK" and outcome.data["verdict"] == "HOLD_SYSTEM" and outcome.data["systemHold"] is True
        assert outcome.data["code"] == "policy_service_unavailable"
        assert outcome.limitations


def test_a_check_that_could_not_run_is_a_system_hold_but_a_model_that_was_down_is_not() -> None:
    unavailable = verdict(
        "HOLD_FOR_OWNER", {"id": "consent.optin", "result": "unavailable", "code": "consent_reader_unavailable"}
    )
    assert PolicyToolHandler(FakePort(unavailable), enabled=True).handle(CONTEXT, REQUEST).data["verdict"] == "HOLD_SYSTEM"
    model = verdict("HOLD_FOR_OWNER", {"id": "claims.domain", "result": "unavailable", "code": "model_unavailable"})
    assert PolicyToolHandler(FakePort(model), enabled=True).handle(CONTEXT, REQUEST).data["verdict"] == "HOLD_FOR_OWNER"


def test_an_answer_that_carries_a_credential_is_never_passed_on() -> None:
    leaky = verdict("ALLOW")
    leaky["ownerNote"] = "api_key: sk-abcdefghijklmnop12345"
    outcome = PolicyToolHandler(FakePort(leaky), enabled=True).handle(CONTEXT, REQUEST)
    assert outcome.data["verdict"] == "HOLD_SYSTEM"


def test_with_the_policy_switched_off_the_tool_refuses_so_no_text_is_proposed() -> None:
    port = FakePort(verdict("ALLOW"))
    outcome = PolicyToolHandler(port, enabled=False).handle(CONTEXT, REQUEST)
    assert (outcome.status, outcome.error_code) == ("REFUSED", "not_enabled") and port.bodies == []


@pytest.mark.parametrize("when", ["2026-12-09T14:08:00+05:30"])
def test_a_time_the_skill_names_is_passed_for_the_platform_to_judge(when: str) -> None:
    port = FakePort(verdict("ALLOW"))
    PolicyToolHandler(port, enabled=True).handle(CONTEXT, {**REQUEST, "args": {**REQUEST["args"], "when": when}})
    assert port.bodies[0]["when"] == when
