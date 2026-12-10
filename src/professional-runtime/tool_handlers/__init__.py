"""Tool handlers of the tool loop: one per group, each running through the platform's own gates and never trusting the skill's hints."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §6.1 (ToolHandler and the handlers of 4.3)
# Constitutional basis: C-023, C-041, C-062

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ToolContext:
    """Who the call is for. Taken from the invocation envelope of the first call, which governs the whole loop."""

    environment: str
    tenant_ref: str
    relationship_id: str
    agent_instance_id: str
    skill_id: str
    skill_version: str
    operation: str
    invocation_id: str
    step_number: int
    ce_decision_ref: str
    evidence_context_ref: str
    correlation_id: str
    mode: str


@dataclass
class ToolOutcome:
    """What a handler returns; the orchestrator turns it into the ToolResultV1 the skill reads."""

    status: str = "OK"
    data: dict[str, Any] = field(default_factory=dict)
    cost_rupees: float = 0.0
    limitations: list[str] = field(default_factory=list)
    error_code: str | None = None
    untrusted: bool = False

    @classmethod
    def refused(cls, error_code: str, *limitations: str) -> ToolOutcome:
        return cls(status="REFUSED", error_code=error_code, limitations=list(limitations))


class ToolHandler(Protocol):  # pragma: no cover
    def handle(self, context: ToolContext, request: dict[str, Any]) -> ToolOutcome: ...
