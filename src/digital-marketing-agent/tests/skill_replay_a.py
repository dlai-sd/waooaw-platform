"""Replay and fragment helpers for the tests of wave 1 skills 0, 1 and 1b: no live provider, every answer comes from the fixture."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §4 SH-12 (replay harness) and §3 (tests)
# Constitutional basis: C-041, C-059, C-062

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import jsonschema
from digital_marketing.owner_message import find_owner_prose, validate_owner_message
from digital_marketing.skill_manifest import SkillRegistry, build_registry
from digital_marketing.tool_loop import OutputGuard, ToolDeclarations, ToolRequestBuilder
from runtime_contract.tool_loop import NeedsTools

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
FIXTURES = ROOT / "tests/fixtures/dma-mesh"
KINDS = frozenset({"FINDING", "PROFILE_LABEL", "GOAL", "PREDICTION", "DIGEST", "CONTENT", "LESSON"})
FORBIDDEN_WORDS = ("password", "passcode", "credential", "sign in", "sign-in", "signin", "login", "log in")


def fragment(skill_id: str) -> dict[str, Any]:
    """One skill's declarations and block, read from the merged manifests the platform admits."""
    declarations = json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))["declarations"]
    blocks = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))["skills"]
    return {
        "declarations": [entry for entry in declarations if entry["skillId"] == skill_id],
        "block": next(block for block in blocks if block["skillId"] == skill_id),
    }


def declarations(*skill_ids: str) -> ToolDeclarations:
    entries = [entry for skill_id in skill_ids for entry in fragment(skill_id)["declarations"]]
    return ToolDeclarations({"declarations": entries})


def _digest(payload_type: str) -> str:
    return "sha256:" + hashlib.sha256((CONTRACTS / "proposal-payloads" / f"{payload_type}.schema.json").read_bytes()).hexdigest()


def registry(*skill_ids: str) -> SkillRegistry:
    """The admitted blocks with the fragments of these skills put in: the same union the lead merges."""
    base = json.loads((CONTRACTS / "skill-blocks.v1.json").read_text(encoding="utf-8"))
    blocks = [block for block in base["skills"] if block["skillId"] not in skill_ids]
    for skill_id in skill_ids:
        block = copy.deepcopy(fragment(skill_id)["block"])
        for entry in block["proposalTypes"]:
            if str(entry["schemaDigest"]).startswith("__DIGEST__:"):
                entry["schemaDigest"] = _digest(str(entry["payloadType"]))
        blocks.append(block)
    return build_registry([{"skills": blocks}])


def load_replay(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class Replay:
    def __init__(self, output: dict[str, Any], steps: list[list[dict[str, Any]]]) -> None:
        self.output = output
        self.steps = steps

    @property
    def requests(self) -> list[dict[str, Any]]:
        return [request for step in self.steps for request in step]

    def tools(self, step: int = 0) -> list[str]:
        return [str(request["tool"]) for request in self.steps[step]]

    def sources(self) -> list[str]:
        return [str(request["args"]["source"]) for request in self.requests if request["tool"] == "observe.read"]

    def kinds(self) -> list[str]:
        return [str(proposal["kind"]) for proposal in self.output["proposals"]]


def _answer(request: dict[str, Any], fed: dict[str, Any], used: dict[str, int]) -> dict[str, Any]:
    tool = str(request["tool"])
    key = f"observe.read:{request['args']['source']}" if tool == "observe.read" else tool
    spec = fed.get(key, {"status": "REFUSED", "errorCode": "tool_not_available", "data": {}})
    if isinstance(spec, list):
        position = used.get(key, 0)
        used[key] = position + 1
        spec = spec[min(position, len(spec) - 1)]
    return {
        "id": request["id"],
        "status": spec.get("status", "OK"),
        "data": spec.get("data", {}),
        "costRupees": 0,
        "limitations": spec.get("limitations", []),
        "errorCode": spec.get("errorCode"),
        "untrusted": True,
    }


def replay(module: Any, skill_id: str, operation: str, payload: dict[str, Any], fed: dict[str, Any]) -> Replay:
    """Start the operation, answer each tool request from the fixture, and resume until it finishes. An undeclared tool fails."""
    key = (skill_id, operation)
    declared = declarations(skill_id)
    start, resume = module.STEPPED_OPERATIONS[key]
    planned = start(copy.deepcopy(payload), ToolRequestBuilder(declared, skill_id, "1.0.0", operation))
    if planned is None:
        return Replay(module.OPERATIONS[key](copy.deepcopy(payload)), [])
    steps: list[list[dict[str, Any]]] = []
    used: dict[str, int] = {}
    state, requests = planned["state"], list(planned["tool_requests"])
    for _ in range(6):
        steps.append(list(requests))
        for request in requests:
            assert request["tool"] in declared.tools_for(skill_id, "1.0.0", operation), request["tool"]
        outcome = resume(state, {request["id"]: _answer(request, fed, used) for request in requests})
        if isinstance(outcome, NeedsTools):
            state, requests = outcome.state, list(outcome.tool_requests)
            continue
        return Replay(outcome, steps)
    raise AssertionError("the tool loop did not finish")


def check_output(output: dict[str, Any], skill_id: str) -> None:
    """What every terminal result must satisfy: no side effect, no free owner prose, closed owner message, declared and valid proposals."""
    assert output["sideEffects"] == []
    assert find_owner_prose(output) == []
    validate_owner_message(output["ownerMessage"])
    envelope = SimpleNamespace(schema_version="1.1.0", skill_id=skill_id, correlation_id="correlation-1")
    OutputGuard(registry(skill_id))(envelope, output)
    for proposal in output["proposals"]:
        assert proposal["kind"] in KINDS
        assert not proposal.get("sideEffects")
        payload = proposal["payload"]
        schema = json.loads((CONTRACTS / "proposal-payloads" / f"{payload['type']}.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(schema).validate(payload)
    text = json.dumps(output).lower()
    assert not any(word in text for word in FORBIDDEN_WORDS)


def unknown_codes(output: dict[str, Any]) -> list[str]:
    return [str(entry["code"]) for entry in output["ownerMessage"]["unknown"]]


def observed_codes(output: dict[str, Any]) -> list[str]:
    return [str(entry["code"]) for entry in output["ownerMessage"]["observed"]]


def ask_code(output: dict[str, Any]) -> str | None:
    ask = output["ownerMessage"]["ask"]
    return None if ask is None else str(ask["code"])


def limitation_sources(output: dict[str, Any]) -> set[str]:
    return {str(entry["source"]) for entry in output["limitations"] if "source" in entry}


def run_fixture(module: Any, name: str, mutate: Any = None) -> tuple[dict[str, Any], Replay]:
    """Run one hand-authored replay fixture and check the expectations it states."""
    fixture = load_replay(name)
    payload = copy.deepcopy(fixture["payload"])
    fed = copy.deepcopy(fixture["toolResults"])
    if mutate is not None:
        mutate(payload, fed)
    skill_id, operation = fixture["skill"], fixture["operation"]
    result = replay(module, skill_id, operation, payload, fed)
    if mutate is None:
        assert_expectations(result, fixture["expect"])
    check_output(result.output, skill_id)
    return fixture, result


def assert_expectations(result: Replay, expect: dict[str, Any]) -> None:
    output = result.output
    if "stepOneTools" in expect:
        assert result.tools(0) == expect["stepOneTools"]
    if "requestedSources" in expect:
        assert result.sources() == expect["requestedSources"]
    for source in expect.get("neverRequestedSources", []):
        assert source not in result.sources()
    if "status" in expect:
        assert output["status"] == expect["status"]
    if "proposalKinds" in expect:
        assert result.kinds() == expect["proposalKinds"]
    for code in expect.get("unknownCodes", []):
        assert code in unknown_codes(output)
    for code in expect.get("observedCodes", []):
        assert code in observed_codes(output)
    if "askCode" in expect:
        assert ask_code(output) == expect["askCode"]
    assert set(expect.get("limitationSources", [])) <= limitation_sources(output)
    for source, status in expect.get("limitationStatus", {}).items():
        assert any(entry.get("source") == source and entry.get("status") == status for entry in output["limitations"])
    for name, value in expect.get("outputEquals", {}).items():
        assert output[name] == value
    keys = {str(proposal["payload"].get("detail", {}).get("key")) for proposal in output["proposals"]}
    assert not keys & set(expect.get("noFindingKeys", []))
