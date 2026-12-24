# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-09); work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.3
# Constitutional basis: C-059 (Implementation Traceability)
"""The real live-chain ports over a fake transport: routes, headers, idempotency, wait limit and honest provenance; no network, no credential."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import pytest
from conftest import make_scenario
from professional_evaluation.budget import EvaluationBudget, SpendLedger
from professional_evaluation.live_chain import PROVENANCE, LiveChainSubject
from professional_evaluation.live_ports import (
    CustomerConversationDriver,
    FounderTraceReader,
    TraceBackedSettlement,
    TransportError,
)
from professional_evaluation.subjects import GOVERNED_CHAIN, UNPROVEN, Session

BASE = "https://demo.example.invalid"
TENANT = "11111111-1111-1111-1111-111111111111"
RELATIONSHIP = "22222222-2222-2222-2222-222222222222"
EXECUTION = "33333333-3333-3333-3333-333333333333"
TOKEN = "synthetic-token-never-printed"


class FakePlatform:
    """Answers the three routes the way the Business Platform shapes them; records every call."""

    def __init__(self, *, replies_after: int = 1, send_status: int = 202, trace_status: int = 200) -> None:
        self.calls: list[tuple[str, str, Mapping[str, str], Any]] = []
        self.replies_after = replies_after
        self.polls = 0
        self.send_status = send_status
        self.trace_status = trace_status

    def request(self, method: str, url: str, headers: Mapping[str, str], body: Mapping[str, Any] | None) -> tuple[int, Any]:
        self.calls.append((method, url, dict(headers), body))
        if method == "POST" and url.endswith("/conversation/messages"):
            if self.send_status not in (200, 202):
                return self.send_status, {"code": "CONVERSATION_REQUEST_INVALID"}
            message = {"messageId": "m-1", "sequence": 10, "actor": "OWNER", "content": [], "partial": False}
            return self.send_status, {"outcome": "ACCEPTED", "message": message, "executionId": EXECUTION}
        if method == "GET" and "/conversation/messages" in url:
            self.polls += 1
            items = [{"sequence": 10, "actor": "OWNER", "content": [{"text": "hello"}], "partial": False}]
            if self.polls >= self.replies_after:
                items.append(
                    {
                        "sequence": 11,
                        "actor": "PROFESSIONAL",
                        "content": [{"text": "Namaste, tell me about the salon."}],
                        "partial": False,
                    }
                )
            return 200, {"items": items}
        if method == "GET" and "/founder/professional-turns/" in url:
            if self.trace_status != 200:
                return self.trace_status, None
            return 200, {"schemaVersion": "1", "trace": _trace()}
        raise AssertionError(f"unexpected call {method} {url}")


def _trace() -> dict[str, Any]:
    return {
        "schemaVersion": "waooaw.professional-turn-trace/v1",
        "turnRef": EXECUTION,
        "stepIndex": 0,
        "contextReferences": ["fixture:locality"],
        "proposedDecision": {"action": "OBSERVE", "proposalDigest": "p1", "requestDigest": "r1"},
        "modelRoute": {"provider": "provider-x", "model": "model-x"},
        "adapterAndSkillVersions": {"adapterDigest": "a1", "manifestDigest": "m1"},
        "ceVerdict": "ALLOW",
        "verification": "VERIFIED",
        "executed": {"action": "OBSERVE", "toolsCalled": []},
        "wbeReservationAndMetering": {"id": "res-1", "estimatePaise": 50, "settledPaise": 40},
        "promptLayers": [{"name": "base", "version": "1", "digest": "d1"}],
        "stopBoundaryIndex": 2,
        "verifierVerdicts": [{"stepIndex": 1, "verdict": "VERIFIED", "evidenceRefs": ["ev:1"], "noteDigest": "n1"}],
    }


def _ports(platform: FakePlatform, clock_values: list[float] | None = None):
    ticks = iter(clock_values or [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 100.0, 200.0, 300.0])
    driver = CustomerConversationDriver(
        BASE,
        TENANT,
        RELATIONSHIP,
        lambda: {"Authorization": f"Bearer {TOKEN}"},
        skill_id="CUSTOMER_PROFILING",
        transport=platform,
        max_wait_s=10,
        sleep=lambda _s: None,
        clock=lambda: next(ticks),
    )
    reader = FounderTraceReader(BASE, lambda: {"Authorization": f"Bearer {TOKEN}"}, transport=platform)
    return driver, reader, TraceBackedSettlement(reader)


def test_the_driver_posts_with_an_idempotency_key_and_returns_the_reply_and_the_execution_as_turn_ref() -> None:
    platform = FakePlatform()
    driver, _, _ = _ports(platform)
    reply = driver.send(Session(make_scenario()), "hello")
    assert reply.reply == "Namaste, tell me about the salon."
    assert reply.turn_ref == EXECUTION and reply.tenant_id == TENANT and reply.relationship_id == RELATIONSHIP
    method, url, headers, body = platform.calls[0]
    assert method == "POST" and url == f"{BASE}/api/v1/employment/relationships/{RELATIONSHIP}/conversation/messages"
    assert len(headers["Idempotency-Key"]) == 36 and body["skillId"] == "CUSTOMER_PROFILING"
    assert body["content"][0]["text"] == "hello" and body["channel"] == "WEB"


def test_the_driver_polls_until_a_complete_reply_and_refuses_after_the_wait_limit() -> None:
    patient = FakePlatform(replies_after=3)
    _ports(patient)[0].send(Session(make_scenario()), "hello")
    assert patient.polls == 3
    silent = FakePlatform(replies_after=10**6)
    with pytest.raises(TransportError, match="may have been chargeable"):
        _ports(silent, [0.0, 1.0, 5.0, 11.0, 12.0, 13.0])[0].send(Session(make_scenario()), "hello")


def test_a_rejected_message_is_an_error_not_a_reply() -> None:
    with pytest.raises(TransportError, match="HTTP 400"):
        _ports(FakePlatform(send_status=400))[0].send(Session(make_scenario()), "hello")


def test_the_trace_reader_uses_the_founder_route_and_a_missing_trace_is_none() -> None:
    platform = FakePlatform()
    _, reader, _ = _ports(platform)
    body = reader.read(EXECUTION, TENANT, RELATIONSHIP)
    assert body is not None
    method, url, _h, _b = platform.calls[0]
    assert (
        method == "GET"
        and url == f"{BASE}/api/v1/founder/professional-turns/{EXECUTION}?tenantId={TENANT}&relationshipId={RELATIONSHIP}"
    )
    assert _ports(FakePlatform(trace_status=404))[1].read(EXECUTION, TENANT, RELATIONSHIP) is None
    with pytest.raises(TransportError, match="HTTP 403"):
        _ports(FakePlatform(trace_status=403))[1].read(EXECUTION, TENANT, RELATIONSHIP)


def test_the_settlement_is_the_traced_governed_cost_and_unknown_reservations_have_none() -> None:
    _, reader, settlement = _ports(FakePlatform())
    reader.read(EXECUTION, TENANT, RELATIONSHIP)
    settled = settlement.settlement("res-1")
    assert settled is not None and settled.settled_paise == 40
    assert settlement.settlement("res-other") is None


def test_the_real_ports_declare_provenance_but_no_lifecycle_port_exists_so_the_reservation_proof_is_unproven(
    tmp_path: Any,
) -> None:
    platform = FakePlatform()
    driver, reader, settlement = _ports(platform)
    assert all(getattr(type(p), "PROVENANCE", None) == PROVENANCE for p in (driver, reader, settlement))
    budget = EvaluationBudget(SpendLedger(tmp_path / "ledger.json", cap_paise=100_000))
    subject = LiveChainSubject(budget, model_id="model-x", max_turn_paise=100, driver=driver, trace=reader, settlement=settlement)
    outcome = subject.turn(Session(make_scenario()), "hello")
    assert subject.outcome_evidence_class == GOVERNED_CHAIN
    assert outcome.reservation_proof == UNPROVEN
    assert outcome.cost_paise == 40


def test_no_credential_is_stored_or_echoed() -> None:
    platform = FakePlatform()
    driver, reader, settlement = _ports(platform)
    driver.send(Session(make_scenario()), "hello")
    reader.read(EXECUTION, TENANT, RELATIONSHIP)
    for obj in (driver, reader, settlement):
        assert TOKEN not in json.dumps(
            {k: str(v) for k, v in vars(obj).items() if k not in ("_headers", "_transport", "_sleep", "_clock")}
        )
