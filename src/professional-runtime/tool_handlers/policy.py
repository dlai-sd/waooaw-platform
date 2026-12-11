"""policy.check: the skill's draft goes to Business Platform's policy service before anyone sees it; an unreachable service is a system hold, never an allow."""

# Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §5.1, §5.2, §7, §8 (PolicyToolHandler, fail closed; WC216-R001, WC216-R015)
# Constitutional basis: C-023, C-062, C-063; ADR-067
from __future__ import annotations

import json
from typing import Any, Protocol

from tool_catalogue import CREDENTIAL_LOOKING
from tool_handlers import ToolContext, ToolOutcome

SCHEMA_VERSION = "1.0.0"
ALLOW = "ALLOW"
ALLOW_WITH_CHANGES = "ALLOW_WITH_CHANGES"
HOLD_FOR_OWNER = "HOLD_FOR_OWNER"
BLOCK = "BLOCK"
# A hold the owner cannot approve away: the policy service could not run, so nobody can say the draft is fine (ADR-067, GI-R020).
HOLD_SYSTEM = "HOLD_SYSTEM"
VERDICTS = frozenset({ALLOW, ALLOW_WITH_CHANGES, HOLD_FOR_OWNER, BLOCK, HOLD_SYSTEM})
SERVICE_UNAVAILABLE = "policy_service_unavailable"
# A model that was down is recorded as a finding; it never holds an item on its own (pack I 4.1).
_MODEL_CODES = frozenset({"model_unavailable", "model_result_rejected"})
_FIELDS = (
    "verdict",
    "ruleSetVersion",
    "artifactDigest",
    "checks",
    "requiredChanges",
    "alternatives",
    "handover",
    "ownerNote",
    "storedWith",
)


class PolicyPort(Protocol):  # pragma: no cover
    """Business Platform's signed check route (the `PolicyGateway` of this runtime, called from the loop's own thread). Raises when it cannot answer."""

    def check(self, context: ToolContext, body: dict[str, Any]) -> dict[str, Any]: ...


def _hold_system(*limitations: str) -> ToolOutcome:
    return ToolOutcome(
        data={"verdict": HOLD_SYSTEM, "code": SERVICE_UNAVAILABLE, "systemHold": True},
        limitations=list(limitations) or ["the policy service could not give a verdict; propose no text"],
    )


def _is_system_hold(answer: dict[str, Any]) -> bool:
    """Mirrors Business Platform: a hold with a check that could not answer, other than the model, is a system hold."""
    if answer.get("verdict") != HOLD_FOR_OWNER:
        return False
    checks = answer.get("checks")
    return isinstance(checks, list) and any(
        isinstance(check, dict) and check.get("result") == "unavailable" and check.get("code") not in _MODEL_CODES
        for check in checks
    )


class PolicyToolHandler:
    def __init__(self, port: PolicyPort, *, enabled: bool) -> None:
        self._port = port
        self._enabled = enabled

    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome:
        if not self._enabled:
            # `not_enabled` is a switched-off setting or a defect, never a pass: the skill proposes no outbound text.
            return ToolOutcome.refused("not_enabled")
        args = request["args"]
        body: dict[str, Any] = {
            "schemaVersion": SCHEMA_VERSION,
            "tenantId": context.tenant_ref,
            "relationshipId": context.relationship_id,
            # One request id per call binds the verdict to this request and no other (GI-R023).
            "requestId": f"{context.invocation_id}:{context.step_number}:{request.get('id', '')}",
            "kind": args["kind"],
            "channel": args["channel"],
            "contactId": args.get("contactId"),
            "content": dict(args["content"]),
            "context": dict(args.get("context") or {}),
        }
        if args.get("when") is not None:
            body["when"] = args["when"]
        try:
            answer = self._port.check(context, body)
        except Exception:  # Business Platform unreachable or refused: a hold, with an honest answer and no guess
            return _hold_system()
        verdict = answer.get("verdict") if isinstance(answer, dict) else None
        if verdict not in VERDICTS or CREDENTIAL_LOOKING.search(json.dumps(answer, default=str)) is not None:
            return _hold_system()
        if verdict == HOLD_SYSTEM or _is_system_hold(answer):
            return _hold_system()
        data = {field: answer[field] for field in _FIELDS if field in answer}
        return ToolOutcome(data=data)
