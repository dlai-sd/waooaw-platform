"""Replay harness of the wave 6 skills 8, P6 and PR: answers each tool request from a fixture, follows every step and fails on any other request."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §4 (the replay harness) and §9 of skills 8, P6 and PR
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R142 to WC218-R187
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

from digital_marketing import skill_creator_referral as creator
from digital_marketing import skill_print_collateral as printer
from digital_marketing import skill_visual_content as visual
from digital_marketing import tool_loop
from digital_marketing.skill_manifest import build_registry
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolDeclarations
from runtime_contract.tool_loop import Done, NeedsTools, validate_tool_requests

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src" / "digital-marketing-agent" / "contracts"
FIXTURES = ROOT / "tests" / "fixtures" / "dma-mesh"
PRESETS = ROOT / "src" / "ai-runtime" / "media" / "rule_sets" / "print-presets.v1.json"
SKILLS = (visual, creator, printer)
SKILL_IDS = tuple(module.SKILL_ID for module in SKILLS)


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


def print_presets() -> dict[str, Any]:
    """The platform's versioned print presets, read from the rule-set file; no size is written in any test or fixture."""
    loaded: dict[str, Any] = json.loads(PRESETS.read_text(encoding="utf-8"))
    return loaded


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
class Wave6F:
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
        pool = copy.deepcopy(answers)
        outcome = self.router.start(envelope, payload)
        assert outcome is not None, "the operation is not in OPERATIONS"
        self.steps = []
        while isinstance(outcome, NeedsTools):
            requests = list(validate_tool_requests(outcome.tool_requests))
            self.steps.append(requests)
            for request in requests:
                assert self.router.declares(envelope, outcome.state, request["tool"]), request["tool"]
            by_id = {request["id"]: tool_result(request, self._answer(request, pool)) for request in requests}
            outcome = self.router.resume(envelope, outcome.state, by_id)
        assert isinstance(outcome, Done)
        self.guard(envelope, outcome.output)
        return outcome.output

    @staticmethod
    def _answer(request: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
        """The fixture's answer for one request: by tool, narrowed by contact or channel for a policy check, by retry for a credit
        estimate; a list is answered in order, once per entry."""
        tool, args = request["tool"], request["args"]
        keys = [tool]
        if tool == "policy.check":
            keys = [f"{tool}:{args.get('contactId')}", f"{tool}:{args.get('channel')}", tool]
        elif tool == "contact.read":
            keys = [f"{tool}:{args.get('contactId')}", tool]
        elif tool == "observe.read":
            keys = [f"{tool}:{args.get('source')}", tool]
        for key in keys:
            if key in answers:
                answer = answers[key]
                if isinstance(answer, list):
                    answer = answer.pop(0)
                result: dict[str, Any] = answer
                return result
        raise AssertionError(f"the fixture does not answer {keys[-1]}")

    @property
    def requests(self) -> list[dict[str, Any]]:
        return [request for step in self.steps for request in step]

    def tools(self) -> list[str]:
        return [request["tool"] for request in self.requests]

    def first_step_tools(self) -> list[str]:
        return [request["tool"] for request in self.steps[0]] if self.steps else []

    def of(self, tool: str) -> list[dict[str, Any]]:
        return [request for request in self.requests if request["tool"] == tool]


def build_wave6f(monkeypatch: pytest.MonkeyPatch) -> Wave6F:
    """The three skills wired into the router as the adapter wires them after the lead merges the fragments; each test module
    exposes it as its own `wave6f` fixture."""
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
    return Wave6F(SkillOperationRouter(registry, declarations, operations), OutputGuard(registry), declarations, operations)


def codes(output: dict[str, Any], group: str) -> list[str]:
    entry = output["ownerMessage"][group]
    if entry is None:
        return []
    return [entry["code"]] if isinstance(entry, dict) else [value["code"] for value in entry]


def kinds(output: dict[str, Any]) -> list[str]:
    return [proposal["kind"] for proposal in output["proposals"]]


def types(output: dict[str, Any]) -> list[str]:
    return [proposal["payload"]["type"] for proposal in output["proposals"]]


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


def strings(value: Any) -> list[str]:
    """Every string value (keys excluded) in a nested structure."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for child in value.values() for text in strings(child)]
    if isinstance(value, list):
        return [text for child in value for text in strings(child)]
    return []
