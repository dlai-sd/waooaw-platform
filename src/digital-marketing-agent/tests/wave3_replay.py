"""Replay harness of the wave 3 skills (TH, OFR, 18): loads a fixture, answers each tool request from it and fails on any other request."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §4 (SH3-9, one replay harness)
# Constitutional basis: C-041, C-059, C-062

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from digital_marketing import tool_loop
from digital_marketing import skill_agency_operations as agency
from digital_marketing import skill_campaign_theme as theme
from digital_marketing import skill_offer_pricing as offer
from digital_marketing.skill_manifest import build_registry
from digital_marketing.tool_loop import OutputGuard, SkillOperationRouter, ToolDeclarations
from runtime_contract.tool_loop import Done, NeedsTools, validate_tool_requests

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src" / "digital-marketing-agent" / "contracts"
FIXTURES = ROOT / "tests" / "fixtures" / "dma-mesh"
SKILLS = (theme, offer, agency)
ZERO_DIGEST = "sha256:" + "0" * 64


def load_fragment(skill_id: str) -> dict[str, Any]:
    """One skill's declarations and block, read from the merged manifests the platform admits."""
    declarations = json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))["declarations"]
    blocks = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    return {
        "declarations": [entry for entry in declarations if entry["skillId"] == skill_id],
        "block": next(block for block in blocks if block["skillId"] == skill_id),
    }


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
class Wave3:
    router: SkillOperationRouter
    guard: OutputGuard
    declarations: ToolDeclarations
    operations: dict[tuple[str, str], Any]
    requests: list[dict[str, Any]] = field(default_factory=list)

    @staticmethod
    def envelope(skill_id: str) -> SimpleNamespace:
        return SimpleNamespace(skill_id=skill_id, skill_version="1.0.0", correlation_id="corr-1", schema_version="1.1.0")

    def run(self, fixture: dict[str, Any], **changes: Any) -> dict[str, Any]:
        """Start the operation, answer its tool requests from the fixture, resume and pass the result through the output guard."""
        payload = {**copy.deepcopy(fixture["payload"]), **changes, "operation": fixture["operation"]}
        return self.run_payload(fixture["skillId"], payload, fixture["toolResults"])

    def run_payload(self, skill_id: str, payload: dict[str, Any], answers: dict[str, Any]) -> dict[str, Any]:
        envelope = self.envelope(skill_id)
        started = self.router.start(envelope, payload)
        assert started is not None, "the operation is not in OPERATIONS"
        self.requests = []
        if isinstance(started, Done):
            output = started.output
        else:
            assert isinstance(started, NeedsTools)
            self.requests = list(validate_tool_requests(started.tool_requests))
            by_id = {}
            for request in self.requests:
                assert request["tool"] in answers, f"the fixture does not answer {request['tool']}"
                by_id[request["id"]] = tool_result(request, answers[request["tool"]])
            resumed = self.router.resume(envelope, started.state, by_id)
            assert isinstance(resumed, Done)
            output = resumed.output
        self.guard(envelope, output)
        return output

    def tools(self) -> list[str]:
        return [request["tool"] for request in self.requests]


@pytest.fixture
def wave3(monkeypatch: pytest.MonkeyPatch) -> Wave3:
    """The three skills wired into the router as the adapter wires them after the lead merges the fragments."""
    operations: dict[tuple[str, str], Any] = {}
    for module in SKILLS:
        operations.update(module.OPERATIONS)
        for key, steps in module.STEPPED_OPERATIONS.items():
            monkeypatch.setitem(tool_loop.STEPPED_OPERATIONS, key, steps)
        for key, types in module.PAYLOAD_TYPES.items():
            monkeypatch.setitem(tool_loop.PAYLOAD_TYPES, key, types)
    fragments = [load_fragment(skill_id) for skill_id in (theme.SKILL_ID, offer.SKILL_ID, agency.SKILL_ID)]
    declarations = ToolDeclarations({"declarations": [entry for fragment in fragments for entry in fragment["declarations"]]})
    blocks = []
    for fragment in fragments:
        block = copy.deepcopy(fragment["block"])
        for proposal_type in block["proposalTypes"]:
            proposal_type["schemaDigest"] = ZERO_DIGEST
        blocks.append(block)
    registry = build_registry([{"skills": blocks}])
    return Wave3(SkillOperationRouter(registry, declarations, operations), OutputGuard(registry), declarations, operations)
