"""Adapter side of the tool loop: states a skill asks the platform for what it needs and continues from what comes back."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.2, §4.4, §5 and §6.2
# Implements: adr/ADR-062-professional-runtime-sole-caller-and-adapter-tool-loop.md decisions 2, 3, 6 and 8
# Constitutional basis: C-023, C-035, C-041, C-059, C-062, C-079

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

TOOL_LOOP_VERSION = "1.1.0"
TOOL_LOOP_CAPABILITY = "tool-loop"
DEFAULT_MAX_STEPS = 6
MAXIMUM_STEPS = 12
MAXIMUM_REQUESTS_PER_STEP = 8
MAXIMUM_STATE_BYTES = 65_536

# The closed catalogue of nine (ADR-062 decision 4). There is no tool that writes, sends, publishes, pays or stores.
TOOL_GROUPS: dict[str, str] = {
    "context.read": "B",
    "ledger.read": "B",
    "observe.read": "C",
    "llm.complete": "D",
    "media.estimate": "E",
    "media.render": "E",
    "policy.check": "I",
    "credit.estimate": "M",
    "contact.read": "J",
}
COST_CLASSES = frozenset(
    {"none", "read", "model_local", "model_mid", "model_frontier", "media_image", "media_clip", "media_avatar"}
)
_REQUEST_ID = re.compile(r"^tr_[a-z0-9]{1,32}$")
_REQUEST_KEYS = frozenset({"id", "group", "tool", "args", "costClass", "purpose", "required"})


class ToolLoopError(ValueError):
    """A tool-loop rule was broken; the adapter maps `code` to its stable ADAPTER_ error."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class NeedsTools:
    """The operation cannot go on until the platform has run these tools; `state` is everything it needs to resume."""

    state: dict[str, Any]
    tool_requests: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class Done:
    output: dict[str, Any]


class StepHandler(Protocol):  # pragma: no cover
    """An operation written as pure functions `step(state, results) -> NeedsTools | Done`, never a generator."""

    def start(self, envelope: Any, payload: dict[str, Any]) -> NeedsTools | Done | None:
        """None means the operation does not yield and runs exactly as in 1.0.0."""

    def resume(self, envelope: Any, state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> NeedsTools | Done: ...

    def declares(self, envelope: Any, state: dict[str, Any], tool: str) -> bool: ...


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode("utf-8")


def state_digest(state: Mapping[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(state)).hexdigest()


def issue_continuation(invocation_id: str, step_number: int, state: dict[str, Any]) -> dict[str, Any]:
    """The token is derived from the step and the state, so any replica can verify it without holding anything."""
    if len(canonical_json(state)) > MAXIMUM_STATE_BYTES:
        raise ToolLoopError("ADAPTER_INTERNAL_FAILURE")
    digest = state_digest(state)
    token = "ct_" + hashlib.sha256(f"{invocation_id}|{step_number}|{digest}".encode()).hexdigest()[:40]
    return {"token": token, "stateDigest": digest, "state": state}


def continuation_is_valid(invocation_id: str, step_number: int, continuation: Any) -> bool:
    if not isinstance(continuation, Mapping) or not isinstance(continuation.get("state"), Mapping):
        return False
    try:
        expected = issue_continuation(invocation_id, step_number, dict(continuation["state"]))
    except ToolLoopError:
        return False
    return continuation.get("token") == expected["token"] and continuation.get("stateDigest") == expected["stateDigest"]


def validate_tool_requests(requests: Sequence[Any]) -> tuple[dict[str, Any], ...]:
    """Closed shape only: names from the catalogue of nine, one to eight requests, unique ids; the arguments are checked by the platform."""
    if not 1 <= len(requests) <= MAXIMUM_REQUESTS_PER_STEP:
        raise ToolLoopError("ADAPTER_TOOL_LIMIT_REACHED")
    seen: set[str] = set()
    checked: list[dict[str, Any]] = []
    for request in requests:
        if not isinstance(request, Mapping) or set(request) != _REQUEST_KEYS:
            raise ToolLoopError("ADAPTER_INTERNAL_FAILURE")
        tool, identifier = request["tool"], request["id"]
        if tool not in TOOL_GROUPS or request["group"] != TOOL_GROUPS[tool]:
            raise ToolLoopError("ADAPTER_TOOL_NOT_DECLARED")
        if (
            not isinstance(identifier, str)
            or not _REQUEST_ID.fullmatch(identifier)
            or identifier in seen
            or request["costClass"] not in COST_CLASSES
            or not isinstance(request["args"], Mapping)
            or not isinstance(request["required"], bool)
        ):
            raise ToolLoopError("ADAPTER_INTERNAL_FAILURE")
        seen.add(identifier)
        checked.append(dict(request))
    return tuple(checked)


def invocation_view(invocation: Any, replayed: bool = False) -> dict[str, Any]:
    """The wire body of an invocation; v1.1 fields appear only for a negotiated 1.1.0 invocation in WAITING_TOOLS."""
    view: dict[str, Any] = {
        "schemaVersion": invocation.schema_version,
        "invocationId": invocation.envelope.invocation_id,
        "state": invocation.state.value,
        "stateVersion": invocation.state_version,
        "replayed": replayed,
        "updatedAt": invocation.updated_at.isoformat(),
    }
    if invocation.schema_version == TOOL_LOOP_VERSION and invocation.state.value == "WAITING_TOOLS":
        view["stepNumber"] = invocation.step_number
        view["toolRequests"] = [dict(request) for request in invocation.tool_requests]
        view["continuation"] = invocation.continuation
        view["limits"] = dict(invocation.limits or {})
    return view
