# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-8 and SD-29 (Layer 1, policy.check)
# Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §5.1, §5.2 (the policy mechanism is reused, not copied)
# Constitutional basis: C-059 (Implementation Traceability), C-062, C-063
"""The text gate's PolicyCheck over the existing constitutional policy mechanism (the delivered `policy.check` handler and Business Platform's
signed check route). The rules stay where the Founder or the domain owner maintains them; no claim phrase is copied here.

The mapping of the real verdict to a refusal of the text:
  ALLOW                                  no policy reason.
  ALLOW_WITH_CHANGES                     CLAIM_NOT_ALLOWED. The original text is refused; the required changes are never applied here, so only a
                                         re-proposed text that is checked again can be shown.
  BLOCK / HOLD_FOR_OWNER                 CLAIM_NOT_ALLOWED when a check carries `claim_prohibited` or a `claims.*` check failed. A verdict about
                                         send time, consent or channel is not a statement about the words and is decided again at the send.
  HOLD_SYSTEM, not_enabled, a handler    raises: the text gate fails closed (TEXT_GATE_UNAVAILABLE).
  refusal, an unknown verdict, an error
There is no personal-data check in the policy mechanism: PUBLIC_PERSONAL_DATA comes from the gate's structured-identifier layer and the semantic
classifier, never from here.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from tool_handlers import ToolContext, ToolOutcome
from tool_handlers.policy import ALLOW, ALLOW_WITH_CHANGES, BLOCK, HOLD_FOR_OWNER, HOLD_SYSTEM

logger = logging.getLogger(__name__)

CLAIM_NOT_ALLOWED = "CLAIM_NOT_ALLOWED"
CLAIM_PROHIBITED_CODE = "claim_prohibited"
CLAIMS_CHECK_PREFIX = "claims."
TOOL = "policy.check"


class PolicyUnavailable(RuntimeError):  # noqa: N818 - a domain condition: the policy mechanism gave no usable verdict, so the gate fails closed
    """The policy mechanism did not give a verdict (system hold, switched off, refused, unreadable)."""


def _claim_failed(checks: Any) -> bool:
    if not isinstance(checks, list):
        return False
    for check in checks:
        if not isinstance(check, Mapping) or check.get("result") != "fail":
            continue
        identifier = check.get("id")
        if check.get("code") == CLAIM_PROHIBITED_CODE or (
            isinstance(identifier, str) and identifier.startswith(CLAIMS_CHECK_PREFIX)
        ):
            return True
    return False


class PolicyToolCheck:
    """PolicyCheck of the text gate. `handler` is the real PolicyToolHandler; `context` gives the tool context of the turn in flight."""

    def __init__(
        self,
        handler: Any,
        context: Callable[[], ToolContext],
        *,
        kind: str = "MESSAGE_REPLY",
        channel: str = "portal",
        domain: str | None = None,
    ) -> None:
        self._handler = handler
        self._context = context
        self._kind, self._channel, self._domain = kind, channel, domain
        self._calls = 0

    def check(self, text: str, language: str) -> list[str]:
        self._calls += 1
        arguments: dict[str, Any] = {
            "kind": self._kind,
            "channel": self._channel,
            "content": {"language": language, "text": text},
            "context": {"domain": self._domain} if self._domain else {},
        }
        outcome: ToolOutcome = self._handler.handle(
            self._context(), {"id": f"gate{self._calls}", "tool": TOOL, "args": arguments}
        )
        if outcome.status != "OK":
            raise PolicyUnavailable(outcome.error_code or outcome.status)
        data = outcome.data
        verdict = data.get("verdict")
        if verdict == HOLD_SYSTEM or data.get("systemHold"):
            raise PolicyUnavailable(HOLD_SYSTEM)
        if verdict == ALLOW:
            return []
        if verdict == ALLOW_WITH_CHANGES:
            return [CLAIM_NOT_ALLOWED]
        if verdict in (BLOCK, HOLD_FOR_OWNER):
            return [CLAIM_NOT_ALLOWED] if _claim_failed(data.get("checks")) else []
        raise PolicyUnavailable("policy_verdict_unknown")


__all__ = ["CLAIM_NOT_ALLOWED", "PolicyToolCheck", "PolicyUnavailable"]
