"""Replay harness of the WC-218 skills 10, 10B, 12 and P7: answers each tool request from a fixture, follows every step, checks each
proposal payload against its schema and fails on any other request."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §10 of skills 10, 10b and 12 (SK-10-R013, SK-10B-R013, SK-12-R013)
# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §9 of Skill P7 (SK-P7-R010, R012, R013, R014)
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

from digital_marketing import skill_ai_answers as ai_answers
from digital_marketing import skill_conversion as conversion
from digital_marketing import skill_local_seo as local_seo
from digital_marketing import skill_website as website
from digital_marketing import tool_loop
from digital_marketing.skill_manifest import build_registry
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolDeclarations
from runtime_contract.tool_loop import Done, NeedsTools, validate_tool_requests

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src" / "digital-marketing-agent" / "contracts"
FIXTURES = ROOT / "tests" / "fixtures" / "dma-mesh"
SKILLS = (local_seo, ai_answers, conversion, website)
SKILL_IDS = tuple(module.SKILL_ID for module in SKILLS)
MAXIMUM_STEPS = 5


def load_fragment(skill_id: str) -> dict[str, Any]:
    """One skill's declarations and block: the fragment file until the lead merges it, the merged manifests afterwards."""
    path = CONTRACTS / "skill-fragments" / f"{skill_id}.json"
    if path.exists():
        loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return loaded
    declarations = json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))["declarations"]
    blocks = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    return {
        "declarations": [entry for entry in declarations if entry["skillId"] == skill_id],
        "block": next(block for block in blocks if block["skillId"] == skill_id),
    }


def schema_path(payload_type: str) -> Path:
    return CONTRACTS / "proposal-payloads" / f"{payload_type}.schema.json"


def schema_digest(payload_type: str) -> str:
    path = schema_path(payload_type)
    return "sha256:" + (hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "0" * 64)


def block_with_digests(skill_id: str) -> dict[str, Any]:
    """The skill block with the digests of the schema files (the lead fills the placeholders when the fragments are merged)."""
    block: dict[str, Any] = copy.deepcopy(load_fragment(skill_id)["block"])
    for proposal_type in block["proposalTypes"]:
        proposal_type["schemaDigest"] = schema_digest(proposal_type["payloadType"])
    return block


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
        "untrusted": request["tool"] == "observe.read",
    }
    if answer.get("errorCode"):
        result["errorCode"] = answer["errorCode"]
    return result


@dataclass
class Wave5D:
    router: SkillOperationRouter
    guard: OutputGuard
    declarations: ToolDeclarations
    operations: dict[tuple[str, str], Any]
    steps: list[list[dict[str, Any]]] = field(default_factory=list)

    @staticmethod
    def envelope(skill_id: str) -> SimpleNamespace:
        return SimpleNamespace(skill_id=skill_id, skill_version="1.0.0", correlation_id="corr-1", schema_version="1.1.0")

    def run(self, fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
        """Start the operation, answer every step's tool requests from the fixture and pass the result through the output guard."""
        payload = {**copy.deepcopy(fixture["payload"]), **changes, "operation": fixture["operation"]}
        return self.run_payload(fixture["skillId"], payload, fixture["toolResults"])

    def run_payload(self, skill_id: str, payload: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
        envelope = self.envelope(skill_id)
        outcome = self.router.start(envelope, payload)
        assert outcome is not None, "the operation is not in OPERATIONS"
        self.steps = []
        for _ in range(MAXIMUM_STEPS):
            if not isinstance(outcome, NeedsTools):
                break
            requests = list(validate_tool_requests(outcome.tool_requests))
            self.steps.append(requests)
            for request in requests:
                assert request["tool"] in self.declarations.tools_for(skill_id, "1.0.0", payload["operation"])
            by_id = {request["id"]: tool_result(request, self._answer(request, answers)) for request in requests}
            outcome = self.router.resume(envelope, outcome.state, by_id)
        assert isinstance(outcome, Done)
        self.guard(envelope, outcome.output)
        for proposal in outcome.output.get("proposals", []):
            schema = json.loads(schema_path(proposal["payload"]["type"]).read_text(encoding="utf-8"))
            Draft202012Validator(schema).validate(proposal["payload"])
        return outcome.output

    @staticmethod
    def _answer(request: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
        tool = request["tool"]
        keys = [f"{tool}:{request['args'].get('source')}", tool] if tool == "observe.read" else [f"{tool}:{request['id']}", tool]
        for key in keys:
            if key in answers:
                answer: dict[str, Any] = answers[key]
                return answer
        raise AssertionError(f"the fixture does not answer {keys[-1]}")

    @property
    def requests(self) -> list[dict[str, Any]]:
        return [request for step in self.steps for request in step]

    def tools(self) -> list[str]:
        return [request["tool"] for request in self.requests]


def build_wave5d(monkeypatch: pytest.MonkeyPatch) -> Wave5D:
    """The four skills wired into the router as the adapter wires them after the lead merges the fragments; each test module
    exposes it as its own `wave5d` fixture."""
    operations: dict[tuple[str, str], Any] = {}
    for module in SKILLS:
        operations.update(module.OPERATIONS)
        for key, steps in module.STEPPED_OPERATIONS.items():
            monkeypatch.setitem(tool_loop.STEPPED_OPERATIONS, key, steps)
        for key, types in module.PAYLOAD_TYPES.items():
            monkeypatch.setitem(tool_loop.PAYLOAD_TYPES, key, types)
    declarations = ToolDeclarations(
        {"declarations": [entry for skill_id in SKILL_IDS for entry in load_fragment(skill_id)["declarations"]]}
    )
    registry = build_registry([{"skills": [block_with_digests(skill_id) for skill_id in SKILL_IDS]}])
    return Wave5D(SkillOperationRouter(registry, declarations, operations), OutputGuard(registry), declarations, operations)


def codes(output: dict[str, Any], group: str) -> list[str]:
    entry = output["ownerMessage"][group]
    return [entry["code"]] if isinstance(entry, dict) else [value["code"] for value in entry]


def kinds(output: dict[str, Any]) -> list[str]:
    return [proposal["kind"] for proposal in output["proposals"]]


def walk(value: Any) -> list[tuple[str, Any]]:
    """Every (key, value) pair in a nested structure, for the checks that a word never appears anywhere in an output."""
    found: list[tuple[str, Any]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            found.append((key, child))
            found.extend(walk(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(walk(child))
    return found
