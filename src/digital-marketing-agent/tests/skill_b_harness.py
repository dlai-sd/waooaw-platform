"""Test harness for the wave 1 skills 13, P9 and P10: drives start and resume the way the router does, and feeds replay fixtures."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §9 (replay scenarios) and §10 of skills 13, P9 and P10
# Constitutional basis: C-041, C-062, C-059

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from jsonschema import Draft202012Validator

from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_manifest import build_registry
from digital_marketing.skill_support_b import is_planned
from digital_marketing.tool_loop import OutputGuard, ToolDeclarations, ToolRequestBuilder, to_v1_1_output
from runtime_contract.tool_loop import validate_tool_requests

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
FIXTURES = ROOT / "tests/fixtures/dma-mesh"
VERSION = "1.0.0"


def fragment(skill_id: str) -> dict[str, Any]:
    """One skill's declarations and block, read from the merged manifests the platform admits."""
    declarations = json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))["declarations"]
    blocks = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    return {
        "declarations": [entry for entry in declarations if entry["skillId"] == skill_id],
        "block": next(block for block in blocks if block["skillId"] == skill_id),
    }


def declarations(skill_id: str) -> ToolDeclarations:
    return ToolDeclarations({"declarations": fragment(skill_id)["declarations"]})


def schema_path(payload_type: str) -> Path:
    return CONTRACTS / "proposal-payloads" / f"{payload_type}.schema.json"


def registry(skill_id: str) -> Any:
    """The skill block of the fragment with the digests of the schema files (the lead fills the placeholders in the manifest)."""
    block = json.loads(json.dumps(fragment(skill_id)["block"]))
    for entry in block["proposalTypes"]:
        path = schema_path(entry["payloadType"])
        entry["schemaDigest"] = "sha256:" + (hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "0" * 64)
    return build_registry([{"skills": [block]}])


def load_fixture(name: str) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    return loaded


@dataclass
class Replay:
    steps: list[list[dict[str, Any]]] = field(default_factory=list)
    output: dict[str, Any] = field(default_factory=dict)
    unfed: list[dict[str, Any]] = field(default_factory=list)

    @property
    def requests(self) -> list[dict[str, Any]]:
        return [request for step in self.steps for request in step]

    def tools(self) -> list[str]:
        return [request["tool"] for request in self.requests]

    def kinds(self) -> list[str]:
        return [proposal["kind"] for proposal in self.output.get("proposals", [])]

    def codes(self, section: str) -> list[str]:
        return [entry["code"] for entry in self.output["ownerMessage"][section]]


def _matches(request: dict[str, Any], match: dict[str, Any]) -> bool:
    args = request["args"]
    for name, wanted in match.items():
        if name == "tool" and request["tool"] != wanted:
            return False
        if name == "source" and args.get("source") != wanted:
            return False
        if name == "kinds" and args.get("kinds") != wanted:
            return False
        if name == "target" and any(args.get("target", {}).get(k) != v for k, v in wanted.items()):
            return False
    return True


def feeder(results: list[dict[str, Any]], unfed: list[dict[str, Any]]) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def feed(request: dict[str, Any]) -> dict[str, Any]:
        for entry in results:
            if _matches(request, entry["match"]):
                return {
                    "id": request["id"],
                    "status": "OK",
                    "data": {},
                    "costRupees": 0,
                    "limitations": [],
                    "untrusted": request["tool"] == "observe.read",
                    **entry["result"],
                }
        unfed.append(request)
        return {
            "id": request["id"],
            "status": "FAILED",
            "data": {},
            "costRupees": 0,
            "limitations": [],
            "errorCode": "not_fed",
            "untrusted": False,
        }

    return feed


def drive(
    module: Any, skill_id: str, operation: str, payload: dict[str, Any], feed: Callable[[dict[str, Any]], dict[str, Any]]
) -> Replay:
    """start, then resume with the results of each step until the operation is done; the state goes through JSON each time."""
    replay = Replay()
    declared = declarations(skill_id)
    start, resume = module.STEPPED_OPERATIONS[(skill_id, operation)]
    planned = start(payload, ToolRequestBuilder(declared, skill_id, VERSION, operation))
    if planned is None:
        replay.output = module.OPERATIONS[(skill_id, operation)](payload)
        return finish(replay, skill_id, operation)
    allowed = declared.tools_for(skill_id, VERSION, operation)
    while True:
        requests = list(planned["tool_requests"])
        validate_tool_requests(requests)
        assert all(request["tool"] in allowed for request in requests)
        replay.steps.append(requests)
        state = json.loads(json.dumps(planned["state"]))
        outcome = resume(state, {request["id"]: feed(request) for request in requests})
        if is_planned(outcome):
            planned = outcome
            continue
        replay.output = outcome
        return finish(replay, skill_id, operation)


def finish(replay: Replay, skill_id: str, operation: str) -> Replay:
    """The 1.1.0 form of the result, checked by the adapter's own guard and by the payload schemas."""
    replay.output = to_v1_1_output((skill_id, operation), replay.output)
    validate_owner_message(replay.output["ownerMessage"])
    envelope = SimpleNamespace(schema_version="1.1.0", skill_id=skill_id, correlation_id="replay")
    OutputGuard(registry(skill_id))(envelope, replay.output)
    assert find_owner_prose(replay.output) == []
    for made in replay.output.get("proposals", []):
        assert made["sideEffects"] == []
        path = schema_path(made["payload"]["type"])
        if path.exists():
            errors = list(Draft202012Validator(json.loads(path.read_text(encoding="utf-8"))).iter_errors(made["payload"]))
            assert not errors, (made["payload"]["type"], [error.message for error in errors])
    return replay


def run(module: Any, skill_id: str, operation: str, payload: dict[str, Any], results: list[dict[str, Any]]) -> Replay:
    unfed: list[dict[str, Any]] = []
    replay = drive(module, skill_id, operation, payload, feeder(results, unfed))
    replay.unfed = unfed
    return replay


def with_result(results: list[dict[str, Any]], match: dict[str, Any], result: dict[str, Any]) -> list[dict[str, Any]]:
    """A copy of the fed results where the entry with this exact match gets another result."""
    changed = json.loads(json.dumps(results))
    for entry in changed:
        if entry["match"] == match:
            entry["result"] = result
            return changed
    raise AssertionError(match)


def run_fixture(module: Any, name: str, turn: str | None = None) -> tuple[dict[str, Any], Replay]:
    """A fixture is one scenario, or several named turns that share its tool results; a turn may name its own operation."""
    fixture = load_fixture(name)
    chosen = next(entry for entry in fixture["turns"] if entry["name"] == turn) if "turns" in fixture else fixture
    view = {
        "skillId": chosen.get("skillId", fixture["skillId"]),
        "operation": chosen.get("operation", fixture["operation"]),
        "payload": chosen["payload"],
        "results": chosen.get("results", fixture.get("results", [])),
        "expect": chosen["expect"],
    }
    unfed: list[dict[str, Any]] = []
    replay = drive(module, view["skillId"], view["operation"], view["payload"], feeder(view["results"], unfed))
    replay.unfed = unfed
    return view, replay


def check_expectations(fixture: dict[str, Any], replay: Replay) -> None:
    """The closed expectations a fixture states: status, requests, proposal kinds, owner message codes and strings that must be absent."""
    expect = fixture["expect"]
    output = replay.output
    assert output["status"] == expect["status"]
    if "kinds" in expect:
        assert replay.kinds() == expect["kinds"]
    if expect.get("noRequests") is True:
        assert replay.requests == []
    for section, codes in expect.get("ownerMessage", {}).items():
        shown = output["ownerMessage"][section]
        if isinstance(codes, list):
            assert set(codes) <= {entry["code"] for entry in shown}, (section, shown)
        else:
            assert (shown["code"] if shown else None) == codes
    for forbidden in expect.get("forbiddenRequests", []):
        assert not any(_matches(request, forbidden) for request in replay.requests), forbidden
    assert replay.tools()[: len(expect.get("firstTools", []))] == expect.get("firstTools", [])
    serialized = json.dumps(output)
    for text in expect.get("absent", []):
        assert text not in serialized, text
    assert replay.unfed == [] or expect.get("allowUnfed") is True, replay.unfed
