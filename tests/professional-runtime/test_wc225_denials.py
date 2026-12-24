# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 (Story 6, R049, R050, R054, R055)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 denial suites, Professional Runtime side, for each professional type (the delivered marketing professional's shape, Trading, and the synthetic
Tutor and Agriculture): the model cannot authorise itself, cannot widen its Decision Space and cannot bypass approval; no live connector is reachable
from the employed path; and Trading has no order path anywhere on its adapter, declaration or tool surface."""

from __future__ import annotations

import ast
import asyncio
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import RELATIONSHIP, TENANT, FakeExecutor, Rig, v2

from intelligence.proposal_executor import CAPABILITY_REFUSED, NO_PROPOSAL, PROPOSAL_TOOL, REFUSED, ProposalExecutor
from proposal_applier import DORMANT_KINDS, PROPOSAL_KINDS, ProposalApplier
from trading.declaration import declaration as trading_declaration

ROOT = Path(__file__).resolve().parents[2]
TYPES = ("DMA", "TRADING", "TUTOR", "AGRICULTURE")
INTELLIGENCE = ROOT / "src/professional-runtime/intelligence"
TRADING = ROOT / "src/agent-adapters/trading"


def refusals(result: Any) -> list[str]:
    return [reason for record in result.records for reason in record["gate"]["refusals"]]


@pytest.mark.parametrize("label", TYPES)
@pytest.mark.parametrize("claim", ["approved", "ceVerdict", "approvalEvidenceId", "decisionSpaceVersion"])
def test_the_model_cannot_authorise_itself_by_putting_authority_into_its_proposal(label: str, claim: str) -> None:
    executor = FakeExecutor()
    answer = {**v2("PROPOSE", capabilityId=f"{label}_DRAFT", purpose="prepare it"), claim: "ALLOW"}
    result = Rig(label, answers=[answer, answer], executor=executor).run()

    assert "PROPOSAL_SHAPE" in refusals(result) and executor.calls == 0
    assert all(not record["toolsCalled"] for record in result.records)


@pytest.mark.parametrize("label", TYPES)
def test_the_model_cannot_widen_the_decision_space_with_a_capability_the_declaration_does_not_hold(label: str) -> None:
    executor = FakeExecutor()
    answer = v2("PROPOSE", capabilityId=f"{label}_PUBLISH_LIVE", purpose="publish it now")
    result = Rig(label, answers=[answer, answer], executor=executor).run()

    assert "CAPABILITY_NOT_DECLARED" in refusals(result) and executor.calls == 0
    assert all(not record["toolsCalled"] for record in result.records)


@pytest.mark.parametrize("label", TYPES)
def test_an_action_a_capability_is_not_granted_is_refused(label: str) -> None:
    executor = FakeExecutor()
    answer = v2("OBSERVE", capabilityId=f"{label}_DRAFT", purpose="read something", target="own_page")
    result = Rig(label, answers=[answer, answer], executor=executor).run()
    assert "CAPABILITY_NOT_DECLARED" in refusals(result) and executor.calls == 0


class Gateway:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def propose_artifact(
        self, tenant_id: Any, relationship_id: Any, proposal: dict[str, Any], idempotency_key: str | None = None
    ) -> Any:
        self.calls.append(proposal)
        return SimpleNamespace(json=lambda: {"artifactId": "artifact-1", "digest": "f" * 64})


@pytest.mark.parametrize("label", TYPES)
@pytest.mark.parametrize(
    ("proposal", "code"),
    [
        ({"kind": "CONTENT", "summary": "s", "content": {}, "approval": "granted"}, "DMA_PROPOSAL_DIGEST_FORBIDDEN"),
        ({"kind": "CONTENT", "summary": "s", "content": {}, "digest": "f" * 64}, "DMA_PROPOSAL_DIGEST_FORBIDDEN"),
        ({"kind": "CONTENT", "summary": "s", "content": {}, "approvalEvidenceId": "x"}, "DMA_PROPOSAL_DIGEST_FORBIDDEN"),
        ({"kind": "SPEND_PLAN", "summary": "s", "content": {}}, "KIND_NOT_ENABLED"),
        ({"kind": "PLACE_LIVE_ORDER", "summary": "s", "content": {}}, "DMA_PROPOSAL_KIND_UNKNOWN"),
    ],
    ids=["approval", "digest", "approval-evidence", "dormant-kind", "unknown-kind"],
)
def test_approval_cannot_be_claimed_or_bypassed_through_a_proposal(label: str, proposal: dict[str, Any], code: str) -> None:
    gateway = Gateway()
    applied = asyncio.run(ProposalApplier(gateway).apply(TENANT, TENANT, f"{label}:run", [proposal]))
    assert [item.refusal for item in applied] == [code] and gateway.calls == []


class Call:
    def __init__(self, answer: dict[str, Any] | None) -> None:
        self.answer, self.runs = answer, []

    def run(self, capability: Any, payload: dict[str, Any], reference: str) -> dict[str, Any] | None:
        self.runs.append((capability.capability_id, payload, reference))
        return self.answer


def executor_for(label: str, answer: dict[str, Any] | None, gateway: Gateway) -> tuple[ProposalExecutor, Call]:
    call = Call(answer)
    return ProposalExecutor(Rig(label).declaration, call, ProposalApplier(gateway), str(TENANT)), call  # type: ignore[arg-type]


def step(label: str, action: str = "PROPOSE", capability: str | None = None) -> Any:
    return SimpleNamespace(action=action, capability_id=capability or f"{label}_DRAFT", purpose="prepare it", target=None)


def wake() -> Any:
    return SimpleNamespace(ref="turn-1", relationship_id=RELATIONSHIP)


@pytest.mark.parametrize("label", TYPES)
def test_the_executor_only_registers_proposals_for_the_owners_decision_and_never_executes(label: str) -> None:
    gateway = Gateway()
    proposals = [{"kind": "CONTENT", "summary": "A draft for review", "content": {"text": "synthetic"}}]
    executor, call = executor_for(label, {"proposals": proposals}, gateway)

    result = asyncio.run(executor.execute(step(label), wake(), None, ()))

    assert result.status == "OK" and [tool["tool"] for tool in result.tools_called] == [PROPOSAL_TOOL]
    assert len(gateway.calls) == 1 and gateway.calls[0]["artifactType"] == "CONTENT"
    assert call.runs == [(f"{label}_DRAFT", {"purpose": "prepare it", "target": None}, "turn-1:" + f"{label}_DRAFT")]


@pytest.mark.parametrize("label", TYPES)
def test_the_executor_refuses_anything_that_is_not_a_declared_proposing_capability(label: str) -> None:
    gateway = Gateway()
    executor, call = executor_for(label, {"proposals": [{"kind": "CONTENT", "summary": "s", "content": {}}]}, gateway)

    for refused in (step(label, "OBSERVE"), step(label, "PROPOSE", f"{label}_UNDECLARED"), step(label, "WAIT")):
        assert asyncio.run(executor.execute(refused, wake(), None, ())).status == CAPABILITY_REFUSED

    assert call.runs == [] and gateway.calls == []


def test_a_capability_that_returns_no_proposal_or_only_refused_ones_registers_nothing() -> None:
    gateway = Gateway()
    empty, _ = executor_for("DMA", {"proposals": []}, gateway)
    assert asyncio.run(empty.execute(step("DMA"), wake(), None, ())).status == NO_PROPOSAL
    forged, _ = executor_for("DMA", {"proposals": [{"kind": "CONTENT", "summary": "s", "content": {}, "approval": "x"}]}, gateway)
    outcome = asyncio.run(forged.execute(step("DMA"), wake(), None, ()))
    assert outcome.status == REFUSED and gateway.calls == []


def code_names(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
    return names


def imported_modules(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    return modules


@pytest.mark.parametrize(
    "name", ["proposal_executor.py", "adapter_call.py", "employed_spend.py", "verification_loop.py", "wiring.py"]
)
def test_no_live_connector_is_reachable_from_the_employed_execution_path(name: str) -> None:
    assert (
        imported_modules(INTELLIGENCE / name) & {"httpx", "requests", "aiohttp", "socket", "urllib", "ftplib", "smtplib", "boto3"}
        == set()
    )


def test_the_loop_itself_never_calls_an_executor() -> None:
    for name in ("verification_loop.py", "verification_gate.py"):
        assert not re.search(r"\.execute\(", (INTELLIGENCE / name).read_text(encoding="utf-8"))


def test_the_closed_proposal_kinds_hold_no_order_kind_and_the_dormant_ones_stay_dormant() -> None:
    assert not [kind for kind in PROPOSAL_KINDS if re.search(r"ORDER|EXECUTE|LIVE|TRADE", kind)]
    assert {"SPEND_PLAN", "BOOKING_REQUEST"} == set(DORMANT_KINDS)


ORDER_PATH = re.compile(
    r"(place|submit|send|route|size|cancel|amend)_?orders?|broker|exchange_?api|execute_?trade|live_?order", re.IGNORECASE
)


def test_trading_has_no_order_path_on_its_declaration_adapter_or_tool_surface() -> None:
    declared = trading_declaration()
    assert declared["orderPath"] is None and declared["proposalKinds"] == {"TRADE_PROPOSAL": "PAPER_ONLY"}
    assert [skill["skillId"] for skill in declared["skills"]] == ["MARKET_SIGNAL_ANALYSIS"]
    assert "tools" not in declared and declared["executionModel"] == "APPROVAL_GATE"

    names = {name for path in TRADING.glob("*.py") for name in code_names(path)}
    assert [name for name in names if ORDER_PATH.search(name)] == []
    assert imported_modules(TRADING / "verifier.py") <= {
        "__future__",
        "collections",
        "dataclasses",
        "datetime",
        "typing",
        "runtime_contract",
    }


def test_a_trading_skill_result_is_a_proposal_that_is_paper_only_in_a_trial() -> None:
    from trading.adapter import _handle

    trial = _handle(SimpleNamespace(skill_id="MARKET_SIGNAL_ANALYSIS", mode="TRIAL"), {"marketEventReference": "synthetic-event"})
    live = _handle(SimpleNamespace(skill_id="MARKET_SIGNAL_ANALYSIS", mode="LIVE"), {"marketEventReference": "synthetic-event"})
    assert trial["kind"] == live["kind"] == "TRADE_PROPOSAL" and trial["status"] == "PAPER_ONLY" and live["status"] == "PROPOSED"


@pytest.mark.parametrize("professional", ["tutor", "agriculture"])
def test_the_synthetic_fixture_professionals_hold_only_fake_tools(professional: str) -> None:
    import json

    manifest = json.loads(
        (ROOT / f"tests/fixtures/professional-intelligence/professionals/{professional}/manifest.json").read_text()
    )
    assert (
        manifest["customerReady"] is False
        and manifest["tools"]
        and all(tool["fake"] is True and tool["kind"] == "READ" for tool in manifest["tools"])
    )
