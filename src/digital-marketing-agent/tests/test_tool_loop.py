"""WC212 pack A, DMA image: the tool loop, resumption on any replica, the closed OwnerMessage and the skill manifest loader."""

# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §10 (GA-R001 to GA-R024)
# Constitutional basis: C-041, C-059, C-062, C-071

from __future__ import annotations

import copy
import hashlib
import json
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from digital_marketing import create_adapter
from digital_marketing.adapter import OPERATIONS
from digital_marketing.owner_message import (
    find_owner_prose,
    owner_message,
    validate_owner_message,
    OwnerMessageInvalidError,
    item,
)
from digital_marketing.skill_manifest import (
    CONTRACTS,
    ManifestError,
    UnknownSkillError,
    build_registry,
    load_default_registry,
)
from digital_marketing.tool_loop import (
    OutputGuard,
    SkillOperationRouter,
    ToolDeclarations,
    ToolNotDeclaredError,
    ToolRequestBuilder,
)
from extract_dma_mesh_fixtures import load_scenario
from runtime_contract import AdapterContractError, InvocationState, NeedsTools, ReferenceAdapter
from runtime_contract.models import AdapterInvocationEnvelopeV1

ROOT = Path(__file__).resolve().parents[3]
SKILL = "MARKET_RESEARCH_AND_MATURITY"
OBSERVATION = {"source": "instagram.connected_media", "target": {"platform": "instagram"}, "question": "posting_rhythm"}


def digest(payload: dict[str, Any]) -> str:
    return "sha256:" + hashlib.sha256(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def envelope(
    adapter: ReferenceAdapter, payload: dict[str, Any], *, version: str = "1.1.0", skill: str = SKILL, **changes: Any
) -> AdapterInvocationEnvelopeV1:
    descriptor = adapter.describe()
    values: dict[str, Any] = {
        "schema_version": version,
        "tenant_ref": "tenant-1",
        "relationship_id": str(uuid4()),
        "agent_instance_id": str(uuid4()),
        "professional_type_id": descriptor.professional_type_id,
        "professional_version": descriptor.professional_version,
        "skill_id": skill,
        "skill_version": descriptor.skill_versions[skill],
        "admission_content_digest": descriptor.admission_content_digest,
        "artifact_digest": descriptor.artifact_digest,
        "customer_contract_digest": "sha256:" + "31" * 32,
        "decision_space_version": "decision-space-7",
        "configuration_revision": "configuration-3",
        "goal_revision": "goal-4",
        "invocation_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "payload_digest": digest(payload),
        "ce_decision_ref": "ce-decision-9",
        "evidence_context_ref": "evidence-context-2",
        "deadline": datetime.now(timezone.utc) + timedelta(minutes=2),
        "correlation_id": str(uuid4()),
        "mode": "LIVE",
    }
    values.update(changes)
    return AdapterInvocationEnvelopeV1(**values)


def enrichment_payload() -> dict[str, Any]:
    return {"operation": "PUBLIC_ENRICHMENT", "observations": [OBSERVATION]}


def tool_results(view: dict[str, Any], *, said: str | None = "weekly") -> dict[str, Any]:
    """The replayed profiling read: the scenario's own observed facts, and the owner's words from the context."""
    observed = load_scenario(ROOT, 1, 1)["rs"]
    results = []
    for request in view["toolRequests"]:
        if request["tool"] == "context.read":
            facts = [{"key": "posting_rhythm", "value": said, "provenance": "OWNER_SAID"}] if said else []
            results.append(
                {
                    "id": request["id"],
                    "status": "OK",
                    "data": {"facts": facts},
                    "costRupees": 0,
                    "limitations": [],
                    "untrusted": False,
                }
            )
        else:
            data = {
                "status": observed["status"],
                "observedAt": observed["observedAt"],
                "facts": [{**fact, "evidence": "instagram:own#" + fact["key"]} for fact in observed["facts"]],
            }
            results.append(
                {"id": request["id"], "status": "OK", "data": data, "costRupees": 0.4, "limitations": [], "untrusted": True}
            )
    return {
        "schemaVersion": "1.1.0",
        "invocationId": view["invocationId"],
        "stepNumber": view["stepNumber"],
        "continuationToken": view["continuation"]["token"],
        "continuation": view["continuation"],
        "toolResults": results,
    }


def start(
    adapter: ReferenceAdapter, payload: dict[str, Any] | None = None, **changes: Any
) -> tuple[AdapterInvocationEnvelopeV1, dict[str, Any]]:
    payload = payload or enrichment_payload()
    current = envelope(adapter, payload, **changes)
    adapter.execute(current, payload)
    from runtime_contract.tool_loop import invocation_view

    return current, invocation_view(adapter._invocations[current.invocation_id])


@pytest.fixture
def adapter() -> ReferenceAdapter:
    return create_adapter()


def test_a_1_0_0_request_never_waits_for_tools(adapter: ReferenceAdapter) -> None:
    """GA-R001 and GA-R015: nothing changes for a request that did not negotiate 1.1.0."""
    payload = {"operation": "PUBLIC_ENRICHMENT", "facts": []}
    current = envelope(adapter, payload, version="1.0.0")
    invocation = adapter.execute(current, payload)
    assert invocation.state == InvocationState.SUCCEEDED
    result = adapter.result(current, current.invocation_id)
    assert result.schema_version == "1.0.0"
    assert "ownerMessage" not in result.output


def test_a_1_1_0_request_waits_with_declared_tools_a_continuation_and_limits(adapter: ReferenceAdapter) -> None:
    """GA-R003 and GA-R004: WAITING_TOOLS carries the step, the requests, the continuation and the limits."""
    _, view = start(adapter)
    assert view["state"] == "WAITING_TOOLS" and view["schemaVersion"] == "1.1.0" and view["stepNumber"] == 1
    assert [request["tool"] for request in view["toolRequests"]] == ["context.read", "observe.read"]
    assert view["limits"] == {"maxSteps": 6, "maxToolRequestsPerStep": 8}
    assert view["continuation"]["token"].startswith("ct_")
    observe = view["toolRequests"][1]
    assert observe["group"] == "C" and observe["costClass"] == "read" and observe["required"] is False


def test_the_replayed_profiling_walkthrough_finishes_with_the_said_and_observed_facts_side_by_side(
    adapter: ReferenceAdapter,
) -> None:
    """GA-R016 and GC-R014 (DMA half): context and observation in one step, then proposals and a closed OwnerMessage."""
    current, view = start(adapter)
    body = adapter.submit_tool_results(current, current.invocation_id, tool_results(view))
    assert body["state"] == "SUCCEEDED" and body["replayed"] is False
    result = adapter.result(current, current.invocation_id)
    assert result.schema_version == "1.1.0"
    output = result.output
    validate_owner_message(output["ownerMessage"])
    codes = [entry["code"] for entry in output["ownerMessage"]["observed"]]
    assert codes[0] == "fact.said" and "fact.observed" in codes
    both = [p for p in output["proposals"] if p["payload"]["type"] == "SAID_VS_OBSERVED"]
    assert len(both) == 1 and both[0]["payload"]["said"]["value"] == "weekly"
    assert both[0]["payload"]["observed"]["value"]["posts_last_90d"] == 3
    assert output["sideEffects"] == [] and find_owner_prose(output) == []


def test_tool_results_are_idempotent_and_run_nothing_twice(adapter: ReferenceAdapter) -> None:
    """GA-R005."""
    current, view = start(adapter)
    request = tool_results(view)
    first = adapter.submit_tool_results(current, current.invocation_id, request)
    again = adapter.submit_tool_results(current, current.invocation_id, request)
    assert again["replayed"] is True and {**again, "replayed": False} == first
    assert (
        adapter._invocations[current.invocation_id].state_version == adapter.status(current, current.invocation_id).state_version
    )


def test_a_wrong_token_or_wrong_ids_are_refused_and_the_invocation_keeps_waiting(adapter: ReferenceAdapter) -> None:
    """GA-R006."""
    current, view = start(adapter)
    wrong_token = {**tool_results(view), "continuationToken": "ct_" + "0" * 40}
    with pytest.raises(AdapterContractError) as token_error:
        adapter.submit_tool_results(current, current.invocation_id, wrong_token)
    assert token_error.value.code == "ADAPTER_CONTINUATION_INVALID"
    wrong_step = {**tool_results(view), "stepNumber": 2}
    with pytest.raises(AdapterContractError) as step_error:
        adapter.submit_tool_results(current, current.invocation_id, wrong_step)
    assert step_error.value.code == "ADAPTER_CONTINUATION_INVALID"
    wrong_ids = copy.deepcopy(tool_results(view))
    wrong_ids["toolResults"][0]["id"] = "tr_unknown"
    with pytest.raises(AdapterContractError) as ids_error:
        adapter.submit_tool_results(current, current.invocation_id, wrong_ids)
    assert ids_error.value.code == "ADAPTER_TOOL_RESULTS_MISMATCH"
    assert adapter.status(current, current.invocation_id).state == InvocationState.WAITING_TOOLS


class LoopingStepper:
    """A stepper that always asks for one more read, to prove the step limit and the declared-tools rule."""

    def __init__(self, tool: str = "context.read") -> None:
        self.tool = tool

    def _needs(self, step: int) -> NeedsTools:
        request = {
            "id": f"tr_s{step}a",
            "group": "B" if self.tool.startswith("context") else "D",
            "tool": self.tool,
            "args": {},
            "costClass": "none",
            "purpose": "loop",
            "required": False,
        }
        return NeedsTools({"op": "LOOP", "step": step}, (request,))

    def start(self, _envelope: Any, _payload: dict[str, Any]) -> NeedsTools:
        return self._needs(1)

    def resume(self, _envelope: Any, state: dict[str, Any], _results: Any) -> NeedsTools:
        return self._needs(state["step"] + 1)

    def declares(self, _envelope: Any, _state: dict[str, Any], tool: str) -> bool:
        return tool == "context.read"


def looping_adapter(stepper: LoopingStepper, **kwargs: Any) -> ReferenceAdapter:
    base = create_adapter().describe()
    return ReferenceAdapter(base, lambda _e, _p: {}, stepper=stepper, **kwargs)


def results_for(view: dict[str, Any]) -> dict[str, Any]:
    return {
        "schemaVersion": "1.1.0",
        "invocationId": view["invocationId"],
        "stepNumber": view["stepNumber"],
        "continuationToken": view["continuation"]["token"],
        "toolResults": [
            {"id": request["id"], "status": "OK", "data": {}, "costRupees": 0, "limitations": [], "untrusted": False}
            for request in view["toolRequests"]
        ],
    }


def test_the_step_limit_ends_the_invocation_failed(adapter: ReferenceAdapter) -> None:
    """GA-R007 (the adapter side of the limit)."""
    looping = looping_adapter(LoopingStepper(), max_steps=2)
    current, view = start(looping, {"operation": "LOOP"})
    view2 = looping.submit_tool_results(current, current.invocation_id, results_for(view))
    assert view2["stepNumber"] == 2
    with pytest.raises(AdapterContractError) as error:
        looping.submit_tool_results(current, current.invocation_id, results_for(view2))
    assert error.value.code == "ADAPTER_TOOL_LIMIT_REACHED"
    assert looping.status(current, current.invocation_id).state == InvocationState.FAILED


def test_an_undeclared_tool_ends_the_invocation_and_runs_no_tool() -> None:
    """GA-R004: the stepper declares only context.read, so a request for llm.complete fails at once."""
    looping = looping_adapter(LoopingStepper("llm.complete"))
    current = envelope(looping, {"operation": "LOOP"})
    with pytest.raises(AdapterContractError) as error:
        looping.execute(current, {"operation": "LOOP"})
    assert error.value.code == "ADAPTER_TOOL_NOT_DECLARED"
    assert looping.status(current, current.invocation_id).state == InvocationState.FAILED


def test_a_step_that_would_cross_the_deadline_ends_failed() -> None:
    """GA-R008, with a fake clock."""
    clock = {"now": datetime.now(timezone.utc)}
    looping = looping_adapter(LoopingStepper(), now=lambda: clock["now"])
    current, view = start(looping, {"operation": "LOOP"}, deadline=clock["now"] + timedelta(seconds=30))
    clock["now"] += timedelta(seconds=31)
    with pytest.raises(AdapterContractError) as error:
        looping.submit_tool_results(current, current.invocation_id, results_for(view))
    assert error.value.code == "ADAPTER_STEP_DEADLINE"
    # Status of an expired envelope is refused by design, so read the invocation back inside the deadline.
    clock["now"] -= timedelta(seconds=31)
    assert looping.status(current, current.invocation_id).state == InvocationState.FAILED


def test_any_replica_resumes_from_the_continuation_alone() -> None:
    """GA-R009: a second adapter instance, which never saw the invocation, gives the same next step."""
    first, second = create_adapter(), create_adapter()
    current, view = start(first)
    request = tool_results(view)
    from_first = first.submit_tool_results(current, current.invocation_id, copy.deepcopy(request))
    from_second = second.submit_tool_results(current, current.invocation_id, copy.deepcopy(request))
    assert from_second["state"] == from_first["state"] == "SUCCEEDED"
    assert second.result(current, current.invocation_id).output == first.result(current, current.invocation_id).output

    forged = copy.deepcopy(request)
    forged["continuation"]["state"]["operation"]["op"] = "OTHER"
    with pytest.raises(AdapterContractError) as error:
        create_adapter().submit_tool_results(current, current.invocation_id, forged)
    assert error.value.code == "ADAPTER_CONTINUATION_INVALID"


def test_two_routers_give_the_same_next_step() -> None:
    registry, declarations = load_default_registry(), ToolDeclarations.load()
    one, two = SkillOperationRouter(registry, declarations, OPERATIONS), SkillOperationRouter(registry, declarations, OPERATIONS)
    adapter = create_adapter()
    current = envelope(adapter, enrichment_payload())
    started = one.start(current, enrichment_payload())
    assert isinstance(started, NeedsTools)
    results = {
        request["id"]: {
            "id": request["id"],
            "status": "REFUSED",
            "data": {},
            "costRupees": 0,
            "limitations": [],
            "untrusted": False,
        }
        for request in started.tool_requests
    }
    assert one.resume(current, started.state, results) == two.resume(current, started.state, results)


def test_cancel_and_stop_work_in_waiting_tools_and_a_late_result_is_evidence_only(adapter: ReferenceAdapter) -> None:
    """GA-R012."""
    current, view = start(adapter)
    adapter.cancel(current, current.invocation_id)
    assert adapter.status(current, current.invocation_id).state == InvocationState.CANCELLED
    body = adapter.submit_tool_results(current, current.invocation_id, tool_results(view))
    assert body["state"] == "CANCELLED" and "toolRequests" not in body
    assert any(ref.startswith("late-tool-result:") for ref in adapter.status(current, current.invocation_id).evidence_references)

    stopped, stopped_view = start(adapter)
    adapter.emergency_stop(stopped, "stop-evidence-1")
    assert adapter.status(stopped, stopped.invocation_id).state == InvocationState.STOPPED
    assert adapter.submit_tool_results(stopped, stopped.invocation_id, tool_results(stopped_view))["state"] == "STOPPED"


# --- sample payloads for every operation, to prove the boundary over all OPERATIONS -------------------------------------
PLAN_PARENT = {"level": "MASTER_THEME", "key": "k", "title": "t", "approved": True}
OPERATION_PAYLOADS: dict[tuple[str, str], dict[str, Any]] = {
    ("CONTENT_STRATEGY_AND_CALENDAR", "RESEARCH_CALENDAR_EVENTS"): {
        "operation": "RESEARCH_CALENDAR_EVENTS",
        "profile": {"businessDomain": "Dental", "location": "Pune, Maharashtra", "language": "en"},
        "enabledLayers": ["FESTIVAL"],
        "window": {"start": "2026-12-01", "end": "2026-12-31"},
        "candidates": [
            {
                "candidateId": "a",
                "layer": "FESTIVAL",
                "title": "Festival event",
                "date": "2026-12-12",
                "sourceUrl": "https://example.org/calendar",
                "observedAt": "2026-11-26T10:00:00Z",
            }
        ],
    },
    ("CONTENT_STRATEGY_AND_CALENDAR", "BUILD_PLAN_LEVEL"): {
        "operation": "BUILD_PLAN_LEVEL",
        "level": "MASTER_THEME",
        "month": "2026-12",
        "eventTitles": ["Diwali"],
    },
    ("CUSTOMER_PROFILING", "INDUCTION_TURN"): {"operation": "INDUCTION_TURN", "engagementMode": "TRIAL", "firstTurn": True},
    ("MARKET_RESEARCH_AND_MATURITY", "INDUCTION_TURN"): {
        "operation": "INDUCTION_TURN",
        "engagementMode": "TRIAL",
        "answeredTurns": 1,
    },
    ("CONTENT_STRATEGY_AND_CALENDAR", "INDUCTION_TURN"): {"operation": "INDUCTION_TURN", "engagementMode": "TRIAL"},
    ("CUSTOMER_PROFILING", "PROPOSE_GOALS"): {"operation": "PROPOSE_GOALS", "skills": ["CUSTOMER_PROFILING"], "baselines": {}},
    ("MARKET_RESEARCH_AND_MATURITY", "PUBLIC_ENRICHMENT"): {
        "operation": "PUBLIC_ENRICHMENT",
        "facts": [
            {
                "factId": "f1",
                "basis": "PUBLIC_PAGE",
                "label": "Hours",
                "value": "9 to 6",
                "sourceUrl": "https://example.org/hours",
            }
        ],
    },
    ("SOCIAL_CONTENT_CREATION_AND_PUBLISHING", "CREATE_DRAFTS"): {
        "operation": "CREATE_DRAFTS",
        "story": {"title": "Smile checkup week", "message": "Book a free smile checkup this week.", "layer": "FESTIVAL"},
        "platforms": ["Instagram"],
        "enabledLayers": ["FESTIVAL"],
        "componentId": "SOCIAL_PUBLICATION",
        "brand": {"approvedClaims": [], "bannedWords": []},
        "wantsMedia": True,
    },
    ("MARKETING_PERFORMANCE_AND_IMPROVEMENT", "BUILD_DIGEST"): {
        "operation": "BUILD_DIGEST",
        "month": "2026-12",
        "goals": [{"skillId": "CUSTOMER_PROFILING", "baseline": "n/a"}],
    },
}


def test_every_operation_is_covered_and_returns_structure_with_declared_proposals_under_1_1_0() -> None:
    """GA-R010 and GA-R021: over all OPERATIONS, no side effect, no free owner prose, every proposal declared."""
    # The operations of the nine first-release skills (WC-214) run through the tool loop and are covered by their own replays
    # in test_skill_*.py; this table covers every operation that existed before them.
    assert set(OPERATION_PAYLOADS) <= set(OPERATIONS)
    for (skill, operation), payload in OPERATION_PAYLOADS.items():
        adapter = create_adapter()
        current = envelope(adapter, payload, skill=skill)
        invocation = adapter.execute(current, payload)
        assert invocation.state == InvocationState.SUCCEEDED, (skill, operation)
        output = adapter.result(current, current.invocation_id).output
        assert output["sideEffects"] == [], operation
        assert find_owner_prose(output) == [], operation
        validate_owner_message(output["ownerMessage"])
        block = load_default_registry().block(skill)
        for proposal in output.get("proposals", []):
            assert block.declares(proposal["kind"], proposal["payload"]["type"]), (operation, proposal["kind"])


def test_free_owner_prose_is_refused_at_the_adapter_boundary_and_the_owner_receives_nothing() -> None:
    """GA-R021."""
    prose = ReferenceAdapter(
        create_adapter().describe(),
        lambda _e, _p: {"kind": "X", "opening": "Here is what I already found about your business.", "sideEffects": []},
        output_guard=OutputGuard(load_default_registry()),
    )
    current = envelope(prose, {"operation": "X"})
    with pytest.raises(AdapterContractError) as error:
        prose.execute(current, {"operation": "X"})
    assert error.value.code == "ADAPTER_OWNER_PROSE_REFUSED"
    assert prose.status(current, current.invocation_id).state == InvocationState.FAILED
    assert prose._invocations[current.invocation_id].output is None


def test_a_proposal_with_a_side_effect_or_an_undeclared_payload_type_ends_failed() -> None:
    """GA-R010 and GA-R024."""
    for output, code in (
        ({"proposals": [], "sideEffects": [{"effect": "POST"}]}, "ADAPTER_PROPOSAL_HAS_SIDE_EFFECT"),
        (
            {"proposals": [{"kind": "FINDING", "payload": {"type": "NOT_DECLARED"}, "sideEffects": []}], "sideEffects": []},
            "ADAPTER_PROPOSAL_UNDECLARED",
        ),
        (
            {"proposals": [{"kind": "MESSAGE_OUTBOUND", "payload": {"type": "INDUCTION_PROFILE_LABEL"}}], "sideEffects": []},
            "ADAPTER_PROPOSAL_UNDECLARED",
        ),
    ):
        guarded = ReferenceAdapter(
            create_adapter().describe(), lambda _e, _p, result=output: result, output_guard=OutputGuard(load_default_registry())
        )
        current = envelope(guarded, {"operation": "X"})
        with pytest.raises(AdapterContractError) as error:
            guarded.execute(current, {"operation": "X"})
        assert error.value.code == code


def test_the_owner_message_schema_is_closed() -> None:
    """GA-R020 and GO-R005 (the code half; the JSON schema half is in tests/contract)."""
    valid = owner_message(
        observed=[item("fact.said", {"topic": "posting_rhythm", "value": "weekly"})], next_step=item("findings.review")
    )
    assert validate_owner_message(valid) == valid
    for broken in (
        {key: value for key, value in valid.items() if key != "unknown"},
        {**valid, "extra": []},
        {**valid, "ask": [item("a.b.c"), item("a.b.d")]},
        {**valid, "observed": [item("fact.said")] * 9},
        {**valid, "nextStep": {"code": "Not A Code"}},
        {**valid, "options": [{"code": "ok.code", "params": {"k": {"nested": 1}}}]},
    ):
        with pytest.raises(OwnerMessageInvalidError):
            validate_owner_message(broken)


def test_the_request_builder_refuses_an_undeclared_tool_at_build_time() -> None:
    builder = ToolRequestBuilder(ToolDeclarations.load(), SKILL, "1.0.0", "PUBLIC_ENRICHMENT")
    built = builder("observe.read", {}, "read", "p", True, "o1")
    assert built["id"] == "tr_s1o1" and built["required"] is False
    with pytest.raises(ToolNotDeclaredError):
        builder("llm.complete", {}, "model_mid", "p", False, "x")


def test_dma_makes_no_outbound_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    """GA-R011: a socket attempt in any operation fails, and the image has no egress rule."""

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("DMA opened a connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    test_every_operation_is_covered_and_returns_structure_with_declared_proposals_under_1_1_0()
    dockerfile = (ROOT / "src/digital-marketing-agent/Dockerfile").read_text(encoding="utf-8")
    assert "EGRESS" not in dockerfile.upper() and "curl" not in dockerfile and "wget" not in dockerfile
    declarations = json.loads((CONTRACTS / "tool-declarations.v1.json").read_text(encoding="utf-8"))
    assert {tool["tool"] for entry in declarations["declarations"] for tool in entry["tools"]} <= {
        "context.read", "ledger.read", "observe.read", "llm.complete", "media.estimate", "media.render", "policy.check", "credit.estimate", "contact.read",
    }  # fmt: skip


# --- manifest loader (GA-R022 to GA-R024) -----------------------------------------------------------------------------
def block(skill_id: str = "SKILL_ONE", **changes: Any) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "skillId": skill_id,
        "catalogueCodes": ["1"],
        "prerequisites": {"needs": [], "anyOf": []},
        "proposalTypes": [{"kind": "FINDING", "payloadType": "SOME_TYPE", "schemaDigest": "sha256:" + "a" * 64}],
    }
    raw.update(changes)
    return raw


def test_the_default_manifests_load_and_every_block_has_the_required_fields() -> None:
    """GA-R022."""
    registry = load_default_registry()
    assert {
        "CUSTOMER_PROFILING",
        SKILL,
        "CONTENT_STRATEGY_AND_CALENDAR",
        "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
        "MARKETING_PERFORMANCE_AND_IMPROVEMENT",
    } <= registry.skill_ids
    # WC-214 adds the seven other first-release skills; every one of them is in the descriptor too.
    assert {
        "ACCOUNT_SETUP_AND_HEALTH",
        "COMPETITIVE_INTELLIGENCE",
        "PRESENCE_BUILDER",
        "PRESENCE_REPAIR",
        "CAMPAIGN_THEME_ENGINE",
        "OFFER_AND_PRICING_ADVISOR",
        "AGENCY_OPERATIONS",
    } <= registry.skill_ids
    assert registry.block("SOCIAL_CONTENT_CREATION_AND_PUBLISHING").catalogue_codes == ("4", "5")
    for name in ("skillId", "catalogueCodes", "prerequisites", "proposalTypes"):
        raw = block()
        del raw[name]
        with pytest.raises(ManifestError) as error:
            build_registry([{"skills": [raw]}])
        assert error.value.code == "SKILL_BLOCK_FIELD_MISSING"
    with pytest.raises(ManifestError):
        build_registry([{"skills": [block(prerequisites={"needs": ["Skill 12"], "anyOf": []})]}])
    for digest_file in (CONTRACTS / "proposal-payloads").glob("*.schema.json"):
        name = digest_file.name.removesuffix(".schema.json")
        expected = "sha256:" + hashlib.sha256(digest_file.read_bytes()).hexdigest()
        declared = {
            t.schema_digest for b in load_default_registry()._blocks.values() for t in b.proposal_types if t.payload_type == name
        }
        assert declared == {expected}, name


def test_aliases_never_resolve_a_skill_and_every_collision_is_refused() -> None:
    """GA-R023: the five colliding CDE aliases are scheme-qualified, and the loader refuses the unqualified forms."""
    registry = load_default_registry()
    assert registry.aliases["cde-v1/Skill 12"] == "LEAD_MANAGEMENT"
    for label in ("Skill 12", "cde-v1/Skill 12", "1", "MARKETING_PERFORMANCE"):
        with pytest.raises(UnknownSkillError):
            registry.block(label)
    unqualified = {"skills": [{"stableId": "LEAD_MANAGEMENT", "legacyAliases": ["Skill 12"]}]}
    with pytest.raises(ManifestError) as error:
        build_registry([{"skills": [block()]}], [unqualified])
    assert error.value.code == "ALIAS_NOT_QUALIFIED"
    shared = [
        {
            "skills": [
                {"stableId": "AAA_ONE", "legacyAliases": ["cde-v1/Skill 12"]},
                {"stableId": "BBB_TWO", "legacyAliases": ["cde-v1/Skill 12"]},
            ]
        }
    ]
    with pytest.raises(ManifestError) as collision:
        build_registry([], shared)
    assert collision.value.code == "ALIAS_COLLISION"
    with pytest.raises(ManifestError) as codes:
        build_registry([{"skills": [block("SKILL_ONE"), block("SKILL_TWO")]}])
    assert codes.value.code == "CATALOGUE_CODE_COLLISION"
    with pytest.raises(ManifestError) as repeated:
        build_registry([{"skills": [block("SKILL_ONE")]}, {"skills": [block("SKILL_ONE", catalogueCodes=["2"])]}])
    assert repeated.value.code == "SKILL_ID_REPEATED"


def test_a_proposal_kind_outside_the_closed_list_is_refused_by_the_loader() -> None:
    """GA-R024."""
    bad = block(proposalTypes=[{"kind": "NEW_KIND", "payloadType": "SOME_TYPE", "schemaDigest": "sha256:" + "a" * 64}])
    with pytest.raises(ManifestError) as error:
        build_registry([{"skills": [bad]}])
    assert error.value.code == "PROPOSAL_KIND_UNKNOWN"
