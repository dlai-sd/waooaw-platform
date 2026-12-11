"""Replay harness of the WC-217 skills 21, 9 and P1: answers each tool request from a fixture, follows later steps, checks every payload against its schema."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill 21 section 9 and dma-skills-wave-2-pack.md §Skill 9 and §Skill P1 section 9
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R061 to WC217-R101
# Constitutional basis: C-041, C-059, C-062

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from digital_marketing import skill_performance_report as report
from digital_marketing import skill_quarterly_review as review
from digital_marketing import skill_revenue_attribution as attribution
from digital_marketing import tool_loop
from digital_marketing.skill_manifest import build_registry
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolDeclarations
from runtime_contract.tool_loop import Done, NeedsTools, validate_tool_requests

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src" / "digital-marketing-agent" / "contracts"
FIXTURES = ROOT / "tests" / "fixtures" / "dma-mesh"
SKILLS = (review, report, attribution)
MAXIMUM_STEPS = 4


def load_fragment(skill_id: str) -> dict[str, Any]:
    """One skill's declarations and block, read from the merged manifests the platform admits."""
    declarations = json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))["declarations"]
    blocks = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    return {
        "declarations": [entry for entry in declarations if entry["skillId"] == skill_id],
        "block": next(block for block in blocks if block["skillId"] == skill_id),
    }


def schema_path(payload_type: str) -> Path:
    return CONTRACTS / "proposal-payloads" / f"{payload_type}.schema.json"


def schema_digest(payload_type: str) -> str:
    return "sha256:" + hashlib.sha256(schema_path(payload_type).read_bytes()).hexdigest()


def load(name: str) -> dict[str, Any]:
    """A hand-authored replay fixture; one with `base` takes the base fixture and replaces its payload keys and tool results."""
    fixture: dict[str, Any] = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    base = fixture.pop("base", None)
    if base is None:
        return fixture
    merged = load(base)
    merged["scenario"] = fixture["scenario"]
    merged["payload"] = {**merged["payload"], **fixture.get("payload", {})}
    merged["toolResults"] = {**merged["toolResults"], **fixture.get("toolResults", {})}
    return merged


def tool_result(request: dict[str, Any], answer: dict[str, Any]) -> dict[str, Any]:
    data = dict(answer.get("data", {}))
    if "json" in data:
        data["text"] = json.dumps(data.pop("json"))
    result = {
        "id": request["id"],
        "status": answer["status"],
        "data": data,
        "costRupees": 0,
        "limitations": [],
        "untrusted": False,
    }
    if answer.get("errorCode"):
        result["errorCode"] = answer["errorCode"]
    return result


@dataclass
class Harness:
    router: SkillOperationRouter
    guard: OutputGuard
    declarations: ToolDeclarations
    operations: dict[tuple[str, str], Any]
    steps: list[list[dict[str, Any]]] = field(default_factory=list)

    @staticmethod
    def envelope(skill_id: str) -> SimpleNamespace:
        return SimpleNamespace(skill_id=skill_id, skill_version="1.0.0", correlation_id="corr-1", schema_version="1.1.0")

    @property
    def requests(self) -> list[dict[str, Any]]:
        return [request for step in self.steps for request in step]

    def tools(self) -> list[str]:
        return [request["tool"] for request in self.requests]

    def run(self, fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
        payload = {**copy.deepcopy(fixture["payload"]), **changes, "operation": fixture["operation"]}
        return self.run_payload(fixture["skillId"], payload, fixture["toolResults"])

    def run_payload(self, skill_id: str, payload: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
        """Start the operation, answer each step's tool requests from the fixture until it is done, guard the result and
        check every proposal payload against its schema."""
        envelope = self.envelope(skill_id)
        self.steps = []
        started = self.router.start(envelope, payload)
        assert started is not None, "the operation is not in OPERATIONS"
        outcome: NeedsTools | Done = started
        for _ in range(MAXIMUM_STEPS):
            if isinstance(outcome, Done):
                break
            requests = list(validate_tool_requests(outcome.tool_requests))
            self.steps.append(requests)
            by_id = {}
            for request in requests:
                assert request["tool"] in answers, f"the fixture does not answer {request['tool']}"
                assert request["tool"] in self.declarations.tools_for(skill_id, "1.0.0", payload["operation"])
                by_id[request["id"]] = tool_result(request, answers[request["tool"]])
            outcome = self.router.resume(envelope, outcome.state, by_id)
        assert isinstance(outcome, Done)
        output = outcome.output
        self.guard(envelope, output)
        for proposal in output.get("proposals", []):
            schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(proposal["payload"])
        return output


@pytest.fixture
def harness_d(monkeypatch: pytest.MonkeyPatch) -> Harness:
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
            proposal_type["schemaDigest"] = schema_digest(proposal_type["payloadType"])
        blocks.append(block)
    registry = build_registry([{"skills": blocks}])
    return Harness(SkillOperationRouter(registry, declarations, operations), OutputGuard(registry), declarations, operations)
