"""Replay harness of skills 20, P4 and 19: answers each tool request of each step from a fixture and fails on any other."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §9 and §10 (skills 20 and P4)
# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §9 and §10 (skill 19)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R102 to WC217-R144
# Constitutional basis: C-041, C-059, C-062

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

import pytest
from wave3_replay import CONTRACTS, ZERO_DIGEST, load, tool_result

from digital_marketing import skill_crisis, skill_listings, skill_multi_location, tool_loop
from digital_marketing.skill_manifest import build_registry
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolDeclarations
from runtime_contract.tool_loop import Done, NeedsTools, validate_tool_requests

SKILLS = (skill_crisis, skill_listings, skill_multi_location)
MAXIMUM_STATE_BYTES = 65_536

__all__ = ["WaveE", "build_wave", "load", "load_fragment"]


def load_fragment(skill_id: str) -> dict[str, Any]:
    """One skill's declarations and block, read from the merged manifests the platform admits."""
    declarations = json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))["declarations"]
    blocks = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    return {
        "declarations": [entry for entry in declarations if entry["skillId"] == skill_id],
        "block": next(block for block in blocks if block["skillId"] == skill_id),
    }


def answer_for(request: dict[str, Any], answers: dict[str, Any], seen: dict[str, int]) -> dict[str, Any]:
    """The fixture's answer to one request. A read is answered by `<source>:<first target value>`; a list answers in order."""
    tool = request["tool"]
    assert tool in answers, f"the fixture does not answer {tool}"
    answer = answers[tool]
    if tool == "observe.read":
        args = request["args"]
        key = f"{args['source']}:{next(iter(args['target'].values()))}"
        assert key in answer, f"the fixture does not answer {key}"
        found: dict[str, Any] = answer[key]
        return found
    if isinstance(answer, list):
        seen[tool] = seen.get(tool, 0) + 1
        picked: dict[str, Any] = answer[seen[tool] - 1]
        return picked
    answered: dict[str, Any] = answer
    return answered


@dataclass
class WaveE:
    router: SkillOperationRouter
    guard: OutputGuard
    declarations: ToolDeclarations
    operations: dict[tuple[str, str], Any]
    requests: list[dict[str, Any]] = field(default_factory=list)
    steps: list[list[dict[str, Any]]] = field(default_factory=list)

    @staticmethod
    def envelope(skill_id: str) -> SimpleNamespace:
        return SimpleNamespace(skill_id=skill_id, skill_version="1.0.0", correlation_id="corr-1", schema_version="1.1.0")

    def run(self, fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
        """Start the operation, answer every step's requests from the fixture, resume to the end and pass the output guard."""
        payload = {**copy.deepcopy(fixture["payload"]), **changes, "operation": fixture["operation"]}
        return self.run_payload(fixture["skillId"], payload, fixture["toolResults"])

    def run_payload(self, skill_id: str, payload: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
        envelope = self.envelope(skill_id)
        started = self.router.start(envelope, payload)
        assert started is not None, "the operation is not in OPERATIONS"
        self.requests, self.steps = [], []
        seen: dict[str, int] = {}
        step: Any = started
        while isinstance(step, NeedsTools):
            assert len(json.dumps(step.state)) < MAXIMUM_STATE_BYTES
            requests = list(validate_tool_requests(step.tool_requests))
            self.steps.append(requests)
            self.requests.extend(requests)
            by_id = {request["id"]: tool_result(request, answer_for(request, answers, seen)) for request in requests}
            step = self.router.resume(envelope, step.state, by_id)
        assert isinstance(step, Done)
        output: dict[str, Any] = step.output
        self.guard(envelope, output)
        return output

    def tools(self) -> list[str]:
        return [request["tool"] for request in self.requests]

    def sources(self) -> list[str]:
        return [request["args"]["source"] for request in self.requests if request["tool"] == "observe.read"]


def build_wave(monkeypatch: pytest.MonkeyPatch) -> WaveE:
    """The three skills wired into the router as the adapter wires them after the lead merges the fragments."""
    operations: dict[tuple[str, str], Any] = {}
    for module in SKILLS:
        operations.update(module.OPERATIONS)
        for key, steps in module.STEPPED_OPERATIONS.items():
            monkeypatch.setitem(tool_loop.STEPPED_OPERATIONS, key, steps)
        for key, types in module.PAYLOAD_TYPES.items():
            monkeypatch.setitem(tool_loop.PAYLOAD_TYPES, key, types)
    fragments = [load_fragment(module.SKILL_ID) for module in SKILLS]
    declarations = ToolDeclarations({"declarations": [entry for fragment in fragments for entry in fragment["declarations"]]})
    blocks = []
    for fragment in fragments:
        block = copy.deepcopy(fragment["block"])
        for proposal_type in block["proposalTypes"]:
            proposal_type["schemaDigest"] = ZERO_DIGEST
        blocks.append(block)
    registry = build_registry([{"skills": blocks}])
    return WaveE(SkillOperationRouter(registry, declarations, operations), OutputGuard(registry), declarations, operations)
