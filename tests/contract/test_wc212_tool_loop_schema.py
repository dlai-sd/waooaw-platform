"""WC212-R009, R016 and the loader constants: the v1.1 tool-loop schema binds what DMA actually emits."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.6, §4.7 and §10 (GA-R003, GA-R020, GA-R022)
# Constitutional basis: C-041, C-059, C-071

from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
for relative in ("src/digital-marketing-agent", "src/agent-adapters"):
    sys.path.insert(0, str(ROOT / relative))
os.environ.setdefault("DMA_ARTIFACT_DIGEST", "sha256:" + "ab" * 32)
os.environ.setdefault("DMA_ADMISSION_CONTENT_DIGEST", "sha256:" + "cd" * 32)
os.environ.setdefault("PR_SERVICE_JWT_SECRET", "test-service-assertion")
os.environ.setdefault("PR_WORKLOAD_URI", "spiffe://demo.waooaw.internal/workload/professional-runtime")

from digital_marketing import create_adapter  # noqa: E402
from digital_marketing.skill_manifest import PROPOSAL_KINDS  # noqa: E402
from runtime_contract.models import AdapterInvocationEnvelopeV1  # noqa: E402
from runtime_contract.tool_loop import TOOL_GROUPS, invocation_view  # noqa: E402

SCHEMA_PATH = ROOT / "architecture/reference/api-specs/schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json"
OVERLAY_PATH = ROOT / "architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def validate(name: str, instance: Any) -> None:
    jsonschema.Draft202012Validator({"$ref": f"#/$defs/{name}", "$defs": SCHEMA["$defs"]}).validate(instance)


def invalid(name: str, instance: Any) -> bool:
    return not jsonschema.Draft202012Validator({"$ref": f"#/$defs/{name}", "$defs": SCHEMA["$defs"]}).is_valid(instance)


def start_loop() -> tuple[Any, AdapterInvocationEnvelopeV1, dict[str, Any]]:
    adapter = create_adapter()
    descriptor = adapter.describe()
    payload = {
        "operation": "PUBLIC_ENRICHMENT",
        "observations": [{"source": "site.audit", "target": {"url": "https://example.org"}, "question": "site_speed"}],
    }
    envelope = AdapterInvocationEnvelopeV1(
        schema_version="1.1.0",
        tenant_ref="tenant-1",
        relationship_id=str(uuid4()),
        agent_instance_id=str(uuid4()),
        professional_type_id=descriptor.professional_type_id,
        professional_version=descriptor.professional_version,
        skill_id="MARKET_RESEARCH_AND_MATURITY",
        skill_version="1.0.0",
        admission_content_digest=descriptor.admission_content_digest,
        artifact_digest=descriptor.artifact_digest,
        customer_contract_digest="sha256:" + "31" * 32,
        decision_space_version="decision-space-7",
        configuration_revision="configuration-3",
        goal_revision="goal-4",
        invocation_id=str(uuid4()),
        idempotency_key=str(uuid4()),
        payload_digest="sha256:" + hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest(),
        ce_decision_ref="ce-decision-9",
        evidence_context_ref="evidence-context-2",
        deadline=datetime.now(timezone.utc) + timedelta(minutes=2),
        correlation_id=str(uuid4()),
        mode="LIVE",
    )
    adapter.execute(envelope, payload)
    return adapter, envelope, invocation_view(adapter._invocations[envelope.invocation_id])


def test_waiting_tools_validates_and_other_states_forbid_tool_fields() -> None:
    """WC212-R016 (GA-R003)."""
    _, _, view = start_loop()
    validate("AdapterInvocationV1_1", view)
    validate("ToolRequestV1", view["toolRequests"][1])
    for name in ("stepNumber", "toolRequests", "continuation", "limits"):
        broken = {key: value for key, value in view.items() if key != name}
        assert invalid("AdapterInvocationV1_1", broken), name
    terminal = {**view, "state": "SUCCEEDED"}
    assert invalid("AdapterInvocationV1_1", terminal)
    for forbidden in ("toolRequests", "continuation"):
        done = {
            key: value for key, value in terminal.items() if key not in {"stepNumber", "toolRequests", "continuation", "limits"}
        }
        validate("AdapterInvocationV1_1", done)
        assert forbidden not in done


def test_a_tool_request_with_an_unknown_property_or_a_foreign_group_is_invalid() -> None:
    _, _, view = start_loop()
    observe = view["toolRequests"][1]
    assert invalid("ToolRequestV1", {**observe, "extra": 1})
    assert invalid("ToolRequestV1", {**observe, "group": "D"})
    assert invalid("ToolRequestV1", {**observe, "args": {**observe["args"], "unknown": 1}})
    assert invalid("ToolRequestV1", {**observe, "tool": "publish.post"})


def test_the_terminal_result_carries_owner_content_only_as_the_closed_owner_message() -> None:
    """WC212-R009 (GA-R020): a missing field, an unknown field or a second ask is refused by the schema."""
    adapter, envelope, view = start_loop()
    results = [
        {
            "id": request["id"],
            "status": "OK",
            "data": {"status": "ok", "facts": [{"key": "site_speed", "value": 2.1, "provenance": "OBSERVED"}]}
            if request["tool"] == "observe.read"
            else {"facts": []},
            "costRupees": 0.4,
            "limitations": [],
            "untrusted": request["tool"] == "observe.read",
        }
        for request in view["toolRequests"]
    ]
    adapter.submit_tool_results(
        envelope,
        envelope.invocation_id,
        {
            "schemaVersion": "1.1.0",
            "invocationId": view["invocationId"],
            "stepNumber": 1,
            "continuationToken": view["continuation"]["token"],
            "toolResults": results,
        },
    )
    result = adapter.result(envelope, envelope.invocation_id)
    wire = {
        "schemaVersion": result.schema_version,
        "invocationId": result.invocation_id,
        "state": result.state.value,
        "completionReason": result.completion_reason,
        "output": result.output,
        "outputPayloadDigest": result.output_payload_digest,
        "evidenceReferences": list(result.evidence_references),
        "warnings": list(result.warnings),
        "startedAt": result.started_at.isoformat(),
        "completedAt": result.completed_at.isoformat(),
    }
    validate("AdapterResultV1_1", wire)
    message = wire["output"]["ownerMessage"]
    assert invalid("OwnerMessage", {key: value for key, value in message.items() if key != "unknown"})
    assert invalid("OwnerMessage", {**message, "extra": []})
    assert invalid("OwnerMessage", {**message, "ask": [message["nextStep"], message["nextStep"]]})
    assert invalid("OwnerMessage", {**message, "observed": [message["nextStep"]] * 9})
    broken = copy.deepcopy(wire)
    broken["output"]["ownerMessage"]["extra"] = True
    assert invalid("AdapterResultV1_1", broken)


def test_the_loader_and_the_tool_catalogue_equal_the_schema() -> None:
    """The code constants are copies of the schema's closed lists; a change in one without the other fails here."""
    defs = SCHEMA["$defs"]
    assert set(defs["proposalKind"]["enum"]) == PROPOSAL_KINDS
    assert set(defs["toolName"]["enum"]) == set(TOOL_GROUPS)
    assert {tool: TOOL_GROUPS[tool] for tool in TOOL_GROUPS} == {
        "context.read": "B", "ledger.read": "B", "observe.read": "C", "llm.complete": "D", "media.estimate": "E",
        "media.render": "E", "policy.check": "I", "credit.estimate": "M", "contact.read": "J",
    }  # fmt: skip
    assert set(defs["toolGroup"]["enum"]) == set(TOOL_GROUPS.values())
    overlay = yaml.safe_load(OVERLAY_PATH.read_text(encoding="utf-8"))
    assert "ADAPTER_PROPOSAL_UNDECLARED" in overlay["x-new-error-codes"]


def test_the_admitted_skill_blocks_validate_against_the_identity_schema() -> None:
    """WC212-R011 (GA-R022): the loader's rules are a projection of SkillBlockIdentityV1_1."""
    blocks = json.loads((ROOT / "src/digital-marketing-agent/contracts/skill-blocks.v1.json").read_text(encoding="utf-8"))
    assert blocks["skills"]
    for block in blocks["skills"]:
        validate("SkillBlockIdentityV1_1", block)
    unqualified = {**blocks["skills"][0], "legacyAliases": ["Skill 12"]}
    assert invalid("SkillBlockIdentityV1_1", unqualified)


@pytest.mark.parametrize("path", sorted((ROOT / "src/digital-marketing-agent/contracts/proposal-payloads").glob("*.schema.json")))
def test_every_payload_schema_is_a_valid_json_schema(path: Path) -> None:
    jsonschema.Draft202012Validator.check_schema(json.loads(path.read_text(encoding="utf-8")))
