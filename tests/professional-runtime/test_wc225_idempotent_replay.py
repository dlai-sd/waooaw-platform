# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 (Story 6, R049 to R055)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 idempotent replay: the same idempotency key twice gives the first result and one effect, from the planner's own run id down to the proposal
key and the adapter envelope."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import propose
from wc225_support import NOW, TENANT, FakeExecutor, Rig, v2

from intelligence.adapter_call import envelope_for
from planner_declaration import Capability
from proposal_applier import ProposalApplier, idempotency_key

CAPABILITY = Capability("ALPHA_DRAFT", "ALPHA_SKILL", "1.0.0", "DRAFT", ("PROPOSE",), False, (), False, (), None)
MANDATE = SimpleNamespace(
    mandate_id="mandate-1",
    tenant_id="tenant-1",
    relationship_id="rel-1",
    agent_instance_id="agent-1",
    professional_type="SYNTHETIC_ALPHA",
    professional_version="1.0.0",
    admission_content_digest="sha256:" + "c" * 64,
    artifact_digest="sha256:" + "d" * 64,
    customer_contract_digest="sha256:" + "e" * 64,
    constitutional_decision_ref="ce-1",
    constitutional_evidence_ref="ev-1",
    engagement_mode="LIVE",
)


def test_the_same_wake_twice_gives_the_first_result_one_effect_and_no_second_model_call() -> None:
    executor = FakeExecutor()
    rig = Rig(answers=[propose("ALPHA_DRAFT"), v2("WAIT")], executor=executor)

    first = rig.run()
    calls, mints, texts = rig.port.calls, len(rig.mint.bodies), len(rig.generation.texts)
    second = rig.run()

    assert (
        executor.calls == 1 and rig.port.calls == calls and len(rig.mint.bodies) == mints and len(rig.generation.texts) == texts
    )
    assert [(r["stepIndex"], r["action"]) for r in second.records] == [(r["stepIndex"], r["action"]) for r in first.records]
    assert second.run_id == first.run_id


def test_a_different_wake_is_a_different_run() -> None:
    executor = FakeExecutor()
    rig = Rig(answers=[propose("ALPHA_DRAFT"), propose("ALPHA_DRAFT")], executor=executor)
    first, second = rig.run(), rig.run(rig.wake("turn-2"))
    assert first.run_id != second.run_id and executor.calls == 2


class Gateway:
    def __init__(self) -> None:
        self.keys: list[str | None] = []

    async def propose_artifact(
        self, tenant_id: Any, relationship_id: Any, proposal: dict[str, Any], idempotency_key: str | None = None
    ) -> Any:
        self.keys.append(idempotency_key)
        return SimpleNamespace(json=lambda: {"artifactId": "artifact-1", "digest": "f" * 64})


def test_a_proposal_registered_twice_carries_one_key_so_the_platform_makes_one_artifact() -> None:
    gateway = Gateway()
    proposals = [{"kind": "CONTENT", "summary": "A draft for review", "content": {"text": "synthetic"}}] * 2
    applier = ProposalApplier(gateway)

    asyncio.run(applier.apply(TENANT, TENANT, "turn-1:ALPHA_DRAFT", proposals))
    asyncio.run(applier.apply(TENANT, TENANT, "turn-1:ALPHA_DRAFT", proposals))

    assert gateway.keys[:2] != [gateway.keys[0]] * 2
    assert (
        gateway.keys[:2]
        == gateway.keys[2:]
        == [idempotency_key("turn-1:ALPHA_DRAFT", 0), idempotency_key("turn-1:ALPHA_DRAFT", 1)]
    )


def test_an_adapter_operation_for_the_same_reference_has_the_same_key_and_another_reference_has_another() -> None:
    at = datetime(2026, 12, 22, 9, 0, tzinfo=timezone.utc)
    payload = {"operation": "DRAFT"}

    one = envelope_for(MANDATE, CAPABILITY, payload, "turn-1:ALPHA_DRAFT", at)
    again = envelope_for(MANDATE, CAPABILITY, payload, "turn-1:ALPHA_DRAFT", NOW)
    other = envelope_for(MANDATE, CAPABILITY, payload, "turn-2:ALPHA_DRAFT", at)

    assert one.idempotency_key == again.idempotency_key == one.invocation_id != other.idempotency_key
    assert one.payload_digest == again.payload_digest and one.deadline_utc() > at
